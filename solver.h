// Same forward step on CPU and CUDA. World is a horizontal desk, lengths in mm.
#pragma once
#include "anatomy.h"
#ifdef __CUDACC__
#define RO __device__ __constant__
#else
#define RO constexpr
#endif
#include "constants.h"
F V read3(const float *a, int j = 0) {
    return {a[j], a[j + 1], a[j + 2]};
}
F void put3(float *a, V v) {
    a[0] = v.x;
    a[1] = v.y;
    a[2] = v.z;
}
F V mul(const float *a, V x) {
    return {dot(read3(a), x), dot(read3(a, 3), x), dot(read3(a, 6), x)};
}
F B rest() {
    return {read3(g_axes), read3(g_axes, 3), read3(g_axes, 6)};
}
F B relative(B a, B b) {
    return {a * b.local({1, 0, 0}), a * b.local({0, 1, 0}), a * b.local({0, 0, 1})};
}
F V sat(V a, float r) {
    return a * fminf(1.f, r / len(a));
}
F V lever(const float *a, V t, V r) {
    return {dot(read3(a), t) + dot(read3(a, 3), r), dot(read3(a, 6), t) + dot(read3(a, 9), r),
            dot(read3(a, 12), t) + dot(read3(a, 15), r)};
}
struct Key {
    float x, y, force, height;
}; // target in local frame. No ink flag!
struct Rule {
    float lift, depth, offset, armLead, split, wristGain, digitGain, anticipate, drag, fbXY, fbP, pinch,
        inverse, preview, share;
};
struct State {
    V slow, mid, base, error, prevFree, drag, lag[4], lastOffset, filteredFine;
    float pressureError, act[16];
};
struct Frame {
    float q[26];
    V origin, point, dir;
    float pressure;
    V compression, normal;
    V deformation[4];
    float friction, clearance;
};
F V xy(Key a) {
    return {a.x, a.y, 0};
}
F void step(State &s, const Key *k, const Rule &rule, Frame &f, bool start, const V *digitTest = nullptr) {
    V goal = xy(k[0]);
    if (start) {
        s.slow = s.mid = goal;
        s.base = read3(g_base) + goal - read3(g_nib);
        s.prevFree = goal;
        for (int i = 0; i < 16; i++)
            s.act[i] = g_neutral[i];
    }
    // Spatial reach, wrist sweep and digit action are three separate actuators.
    V ahead = (xy(k[3]) - xy(k[-3])) / 6;
    V draw = unit(ahead) * clamp(len(ahead) * 12, 0, 1);
    V dir = {-draw.x * .18f, -draw.y * .18f, 1};
    V want = mul(g_compliance, {dir.x * rule.drag, dir.y * rule.drag, 1});
    float target = k->force;
    V correction = {-want.x * target * rule.anticipate, -want.y * target * rule.anticipate,
                    k->height * rule.lift - (rule.depth * want.z * target + rule.offset)};
    correction += sat(s.error, 1.8f) * rule.fbXY;
    correction.z += s.pressureError * rule.fbP;
    s.slow += (goal - s.slow) * .049f;
    s.mid += (goal - s.mid) * .23f;
    V sweep = sat((goal - s.slow) * rule.wristGain, 5.6f);
    V fine = sat(((goal - s.mid) + ahead * 1.4f) * rule.digitGain, 1.16f);
    if (rule.split < .5f) {
        fine = {};
        sweep = {};
    }
    if (rule.split < 1.5f)
        fine = {};
    // Share the lift between digit and translation actuators.
    fine.z = clamp(correction.z, -.75f, 2.3f) * (rule.split >= 1.5f ? rule.share : 0);
    if (digitTest) {
        fine = *digitTest;
        sweep = {};
    }
    V wr = sat(mul(g_wrist, sweep), 4.8f);
    V delivered = {};
    for (int i = 0; i < 3; i++) {
        float da = i == 0 ? wr.x : i == 1 ? wr.y : wr.z;
        s.act[i] += .27f * (g_neutral[i] + da - s.act[i]);
        f.q[i] = s.act[i];
    }
    // Estimate the shift of the grasp from wrist rotation alone.
    B rot = ry(90 - f.q[0]) * rz(f.q[2]) * rx(-f.q[1]);
    B A = relative(rot, rest());
    V pivot = V{16, 0, 0} - ry(90 - f.q[0]).x * 16;
    V shifted = pivot + A * (read3(g_nib) - read3(g_base) - read3(g_carpus));
    delivered = shifted - (read3(g_nib) - read3(g_base));
    for (int i = 0; i < 13; i++) {
        float v = g_neutral[3 + i] + dot(read3(g_fingers, 3 * i), fine) + g_squeeze[i] * rule.pinch * target;
        s.act[3 + i] += .48f * (v - s.act[3 + i]);
        f.q[3 + i] = s.act[3 + i];
    }
    for (int i = 16; i < 26; i++)
        f.q[i] = g_neutral[i];
    limit(f.q);
    // First order arm plant, 1/240 s ticks. Neither tip nor angle is pinned to a stroke.
    V command = goal - read3(g_nib) + read3(g_base) + correction + ahead * rule.armLead - delivered - fine;
    command.z += rule.armLead * .41f *
                 ((k[1].height - k[-1].height) * rule.lift - (k[1].force - k[-1].force) * rule.depth * .84f);
    // Optional inverse actuator. Estimate fast contact motion from motor efference.
    s.filteredFine += (fine - s.filteredFine) * .48f;
    V offset = correction - delivered - s.filteredFine;
    V accel = goal - xy(k[-1]) - ahead;
    if (!start) {
        command += (offset - s.lastOffset) * rule.inverse + fine - s.filteredFine;
        command += sat(accel, .65f) * rule.preview;
        command.z -=
            rule.inverse * .41f *
            ((k[1].height - k[-1].height) * rule.lift - (k[1].force - k[-1].force) * rule.depth * .84f);
    }
    s.lastOffset = offset;
    s.base += sat((command - s.base) * .153f, 1.9f);
    if (digitTest)
        s.base = read3(g_base) - read3(g_nib);
    f.origin = s.base;
    Pose h;
    fk(f.q, h);
    V dp[4];
    for (int i = 0; i < 3; i++)
        dp[i] = A.local(h.p[4 + i * 4] - h.p[0]) - (read3(g_pads, 3 * i) - read3(g_carpus));
    dp[3] = {};
    // Standard linear solid. Eliminate the four spring blocks in the grasp frame.
    constexpr float relax = .29f;
    float sol[6];
    for (int j = 0; j < 6; j++) {
        float a = 0;
        for (int i = 0; i < 4; i++)
            a += dot(read3(g_W, 12 * j + 3 * i), dp[i] + s.lag[i] * relax);
        sol[j] = a;
    }
    V trans = read3(sol), omega = read3(sol, 3);
    V freePoint = s.base + shifted + A * lever(g_T, trans, omega);
    V velocity = freePoint - s.prevFree;
    velocity.z = 0;
    s.prevFree = freePoint;
    s.drag += (velocity - s.drag) * .58f;
    V tangent = s.drag / sqrtf(dot(s.drag, s.drag) + .0016f);
    V load = A.local(V{0, 0, 1} - tangent * .18f);
    V response = A * mul(g_compliance, load);
    // Unilateral hard paper and regularized kinetic friction.
    float press = f.pressure = fmaxf(0.f, -freePoint.z / fmaxf(.25f, response.z));
    f.point = freePoint + response * press;
    trans += mul(g_load, load) * press;
    omega += mul(g_load + 9, load) * press;
    V u = read3(g_shaft);
    f.dir = A * unit(u + cross(omega, u));
    float d[3], normal[3];
    f.friction = 0;
    for (int i = 0; i < 4; i++) {
        V e = lever(g_jac + 18 * i, trans, omega) - dp[i];
        V v = e - s.lag[i] * relax;
        s.lag[i] += (e - s.lag[i]) * .126f;
        f.deformation[i] = A * e;
        if (i < 3) {
            V n = read3(g_normals, 3 * i);
            V force = read3(g_preload, 3 * i) - v * .8f - n * (.53f * dot(v, n));
            float fn = normal[i] = -dot(n, force);
            f.friction = fmaxf(f.friction, len(force + n * fn) / fmaxf(.01f, fn));
            d[i] = 1.35f + dot(n, e);
        }
    }
    f.compression = read3(d);
    f.normal = read3(normal);
    f.clearance = fminf(h.p[20].z - 6.4f, h.p[19].z - 6.8f) + s.base.z;
    // Feedback operates on previous observations only.
    V e = goal - f.point;
    e.z = 0;
    s.error += (e - s.error) * .31f;
    s.pressureError = target > 0 ? clamp(s.pressureError * .76f + .24f * (press - target), -.45f, .45f) : 0;
}
