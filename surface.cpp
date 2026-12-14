#include "solver.h"
#include <algorithm>
using namespace std;
static float smooth(float a, float b, float k) {
    float t = clamp(.5f + .5f * (b - a) / k, 0, 1);
    return b + (a - b) * t - k * t * (1 - t);
}
static float tube(V a, V b, V x, float r, float R, float *param = nullptr) {
    V d = b - a;
    float t = clamp(dot(x - a, d) / dot(d, d), 0, 1);
    if (param)
        *param = t;
    return len(x - (a + d * t)) - (r + (R - r) * t);
}
static float oval(V x, V size) {
    V t = {x.x / size.x, x.y / size.y, x.z / size.z};
    return (len(t) - 1) * fminf(size.x, fminf(size.y, size.z));
}
static constexpr float radii[] = {0, 13.2, 11.7, 10.1, 9.6, 10,  9.1, 7.9, 7.25, 10, 9.15,
                                  8, 7.5,  10,   8.8,  7.8, 7.3, 9.1, 7.8, 6.8,  6.4};
static inline float ss(float x);
static float field(const Pose &h, V p, int *group = nullptr) {
    V c = h.p[0], q = h.hand.local(p - c);
    V a = ry(g_neutral[0] - 90) * (p - c);
    float s = clamp(-p.y / 227, 0, 1), m = sinf(2.36f * s);
    float xaxis = 27.7f + 10.8f * m * m, zaxis = 18.8f + 16 * m * m;
    float arm = oval({a.x + 5 * s, p.y - clamp(p.y, -239, 2), a.z - 7 * s}, {xaxis, 28, zaxis});
    int g = -2;
    if (p.y < -38) {
        if (group)
            *group = g;
        return arm;
    }
    float d = oval(q - V{0, 52, -1}, {37, 53, 13.6});
    d = smooth(d, oval(q - V{-17, 41, -8}, {20, 39, 13}), 7);
    d = smooth(d, oval(q - V{19, 42, -6}, {16, 44, 13}), 7);
    d = smooth(d, oval(q - V{0, 14, -2}, {28, 28, 17}), 9);
    for (int i = 0; i < 4; i++)
        d = smooth(d, tube(h.p[21 + i], h.p[5 + i * 4], p, 11.3f, 10.2f), 6);
    // Thenar eminence and first web. The thumb metacarpal leaves the plane of the palm.
    d = smooth(d, tube(h.p[1], h.p[2], p, 16, 11.4), 10);
    d = smooth(d, tube(h.p[2] * .69f + h.p[1] * .31f, h.p[5] * .76f + h.p[21] * .24f, p, 8, 10), 5);
    // First dorsal interosseous and compliant first-web saddle supporting the barrel.
    V axis = read3(g_shaft), n = read3(g_normals, 9);
    n = unit(n - axis * dot(n, axis));
    V saddle = read3(g_nib) - read3(g_base) + axis * 71 + n * 13.4f;
    d = smooth(d, tube(h.p[2], saddle, p, 10.8f, 10.6f), 4);
    d = smooth(d, tube(saddle, h.p[5] * .80f + h.p[21] * .20f, p, 10.6f, 10.1f), 4.6f);
    if (d < arm)
        g = -1;
    d = smooth(d, arm, 10);
    if (q.z > 5 && q.y > 8 && q.y < 89) {
        for (int i = 0; i < 4; i++) {
            V dst = h.hand.local(h.p[5 + i * 4] - c);
            float u = q.y / dst.y;
            float l = fabsf(q.x - (dst.x * (.42f + u * .58f)));
            d -= .64f * ss(1 - l / 4.1f) * ss((q.y - 8) / 27) * ss((88 - q.y) / 16);
        }
    }
    if (p.y > 20) {
        float palm = d;
        for (int i = 0; i < 5; i++) {
            int k = 1 + 4 * i;
            if (len(p - h.p[k + 1]) > 73)
                continue;
            float digit = 100;
            for (int j = k + (i == 0); j < k + 3; j++) {
                float t;
                float v = tube(h.p[j], h.p[j + 1], p, radii[j], radii[j + 1], &t);
                if (j == k + 2) {
                    V z = h.nail[i];
                    float proj = dot(p - h.p[j + 1], z);
                    v = fmaxf(v, proj - (radii[j + 1] * .83f + .18f));
                } else {
                    float knuckle = sinf(t * 3.1415927f);
                    v += .61f * knuckle * knuckle;
                }
                digit = smooth(digit, v, 1.68f);
            }
            if (digit < d)
                g = i;
            if (digit < d + 8)
                d = fminf(d, smooth(palm, digit, i == 0 ? 3 : 4.45f));
        }
    }
    if (group)
        *group = g;
    return d;
}
extern "C" void volume(float *grid, int X, int Y, int Z, V start, float scale) {
    Pose h;
    fk(g_neutral, h);
    for (int i = 0; i < X; i++)
        for (int j = 0; j < Y; j++)
            for (int k = 0; k < Z; k++)
                grid[(i * Y + j) * Z + k] = field(h, start + V{float(i), float(j), float(k)} * scale);
}
#include <vector>
#ifndef __wasm__
template <class T, int N> using Buffer = vector<T>;
#endif
struct Bind {
    V p;
    int group;
    float weight[3];
    float alpha;
    float ao, nail;
};
struct ModelVertex {
    V p, n;
    float ao, nail, heat;
};
struct Transform {
    B r;
    V d;
    V operator()(V p) const { return r * p + d; }
};
static B aligned(V a, V b, V z) {
    V y = unit(b - a), x = unit(cross(y, z));
    return {x, y, cross(x, y)};
}
static inline float ss(float x) {
    x = clamp(x, 0, 1);
    return x * x * (3 - 2 * x);
}
static Buffer<Bind, 45000> skin;
static Buffer<ModelVertex, 45000> moving;
struct Face {
    int a, b, c;
};
static Buffer<Face, 90000> faces;
extern "C" void bind_hand(V *verts, int n, Face *f, int m) {
    Pose h;
    fk(g_neutral, h);
    faces.assign(f, f + m);
    skin.resize(n);
    moving.resize(n);
    for (int i = 0; i < n; i++) {
        Bind &b = skin[i];
        V p = b.p = verts[i];
        field(h, p, &b.group);
        int g = b.group;
        b.nail = 0;
        b.alpha = ss((p.y + 16) / 44);
        float crease = 0;
        if (g >= 0) {
            int k = 1 + 4 * g;
            float sum = 0;
            for (int j = 0; j < 3; j++) {
                float distance = tube(h.p[k + j], h.p[k + j + 1], p, 0, 0);
                b.weight[j] = expf(-distance * distance * .019f);
                sum += b.weight[j];
                float dk = len(p - h.p[k + j]);
                if (j && dk < radii[k + j] + 2.5f) {
                    V center = h.p[k + j], forward = unit(h.p[k + j + 1] - h.p[k + j - 1]);
                    float side = dot(forward, p - center);
                    float v = (.5f + .5f * cosf(side * 2.45f)) * ss((3.8f - fabsf(side)) / 2);
                    crease += .085f * v * ss((radii[k + j] + 2.5f - dk) / 1.7f);
                }
            }
            for (float &w : b.weight)
                w /= sum;
            b.alpha = ss((len(p - h.p[k]) - 3) / 14);
            B basis = aligned(h.p[k + 2], h.p[k + 3], h.nail[g]);
            V t = basis.local(p - h.p[k + 3]);
            float r = radii[k + 3];
            if (t.z > r * .74f) {
                float a = fabsf(t.x) / (r * .695f), z = fabsf(t.y + 2) / (r * .895f);
                float d = powf(powf(a, 2.7f) + powf(z, 2.7f), .37f);
                b.nail = ss((1.14f - d) * 5);
                crease += .065f * ss((.20f - fabsf(d - 1.035f)) / .14f);
            }
        }
        V e[] = {{.55f, 0, 0}, {0, .55f, 0}, {0, 0, .55f}};
        float normal[3];
        for (int j = 0; j < 3; j++)
            normal[j] = field(h, p + e[j]) - field(h, p - e[j]);
        V nn = unit(read3(normal));
        float occl = 0;
        if (p.y > 0) {
            constexpr float offsets[] = {3.f, 8.f, 17.f, 28.f};
            for (float d : offsets) {
                float r = field(h, p + nn * d);
                occl += clamp(1.f - r / d, 0, 1.2f) * .104f;
            }
        }
        b.ao = clamp(1 - occl * ss(p.y / 38) - crease, .39f, 1);
        moving[i].n = nn;
    }
}
static void skin_step(const Frame &f) {
    Pose h, h0;
    fk(g_neutral, h0);
    fk(f.q, h);
    B r = relative(h.hand, h0.hand);
    Transform palm = {r, h.p[0] - r * h0.p[0]};
    B fore = ry(g_neutral[0] - f.q[0]);
    Transform arm = {fore, h.p[0] - fore * h0.p[0]};
    Transform bones[15];
    for (int i = 0; i < 5; i++) {
        B turn = relative(aligned(h.p[3 + 4 * i], h.p[4 + 4 * i], h.nail[i]),
                          aligned(h0.p[3 + 4 * i], h0.p[4 + 4 * i], h0.nail[i]));
        for (int j = 2; j >= 0; j--) {
            int k = 1 + 4 * i + j;
            if (j != 2)
                turn =
                    relative(aligned(h.p[k], h.p[k + 1], turn * aligned(h0.p[k], h0.p[k + 1], h0.nail[i]).z),
                             aligned(h0.p[k], h0.p[k + 1], h0.nail[i]));
            bones[i * 3 + j] = {turn, h.p[k] - turn * h0.p[k]};
        }
    }
    for (size_t i = 0; i < skin.size(); i++) {
        Bind b = skin[i];
        V x = b.p, p = palm(x);
        float heat = 0;
        if (b.group < 0) {
            V v = arm(x);
            v = x + (v - x) * ss((x.y + 240) / 235);
            p = v + (p - v) * b.alpha;
        } else {
            V tmp = {};
            int g = b.group;
            for (int j = 0; j < 3; j++)
                tmp += bones[g * 3 + j](x) * b.weight[j];
            p += (tmp - p) * b.alpha;
            if (g < 3) {
                // Tangential drag decays away from the contact patch.
                V e = f.deformation[g], n = r * read3(g_normals, 3 * g);
                V shift = e - n * dot(n, e);
                V sep = p - h.p[4 + 4 * g];
                float w = ss(1.f - dot(sep, sep) / 340) * ss(.6f - dot(sep, n) / 10);
                p += shift * w;
                heat = w * (g == 0 ? f.compression.x : g == 1 ? f.compression.y : f.compression.z) * .48f;
            }
        }
        if (b.group < 0) {
            V axis = read3(g_shaft);
            V center = read3(g_nib) - read3(g_base) + axis * 71;
            float w = ss(1 - dot(x - center, x - center) / 350);
            p += f.deformation[3] * w;
        }
        p += f.origin;
        V u = f.dir, v = p - f.point;
        float t = dot(u, v);
        if (t > 8 && t < 110) {
            V delta = v - u * t;
            float d = len(delta);
            if (d < 11) {
                // Conform the compliant envelope to the shaft and raise the unloaded rim.
                float gap = d - 3.73f;
                float rim = .20f * ss((5 - gap) / 4) * ss(gap / 1.8f);
                float dx = fmaxf(0, -gap) + rim;
                p += delta * (dx / d);
                heat = fmaxf(heat, clamp(.86f - gap * .26f, 0, 1));
            }
        }
        moving[i] = {p, {}, b.ao, b.nail, heat};
    }
    for (Face t : faces) {
        auto &a = moving[t.a], &b = moving[t.b], &c = moving[t.c];
        V n = cross(b.p - a.p, c.p - a.p);
        a.n += n;
        b.n += n;
        c.n += n;
    }
    for (auto &v : moving)
        v.n = unit(v.n);
}
extern "C" void deform(const Frame *f, ModelVertex *out) {
    skin_step(*f);
    copy(moving.begin(), moving.end(), out);
}
// Diagnostics run on the same deformed vertices that are rasterized.
extern "C" void surface_checks(Frame *seq, int n, float *dst) {
    for (int j = 0; j < n; j++, dst += 5) {
        Frame &f = seq[j];
        skin_step(f);
        for (int i = 0; i < 5; i++)
            dst[i] = 1e3f;
        for (size_t k = 0; k < moving.size(); k++) {
            V x = moving[k].p, v = x - f.point;
            dst[4] = min(dst[4], x.z);
            float u = dot(v, f.dir);
            int g = skin[k].group;
            int patch = u > 62 && u < 78 ? 3 : (u > 14 && u < 50 && g >= 0 && g < 3 ? g : -1);
            if (patch >= 0)
                dst[patch] = min(dst[patch], len(v - f.dir * u));
        }
    }
}
