// Right hand. mm, degrees. +Y distal, +X ulnar, +Z dorsal in pronated pose.
#pragma once
#ifdef __CUDACC__
#define F __device__ __forceinline__
#else
#include <cmath>
#define F inline
#endif
struct V {
    float x, y, z;
    F V operator+(V b) const { return {x + b.x, y + b.y, z + b.z}; }
    F V operator-(V b) const { return {x - b.x, y - b.y, z - b.z}; }
    F V operator*(float s) const { return {x * s, y * s, z * s}; }
    F V operator/(float s) const { return (*this) * (1 / s); }
    F V &operator+=(V b) {
        *this = *this + b;
        return *this;
    }
};
F float dot(V a, V b) {
    return a.x * b.x + a.y * b.y + a.z * b.z;
}
F V cross(V a, V b) {
    return {a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x};
}
F float len(V a) {
    return sqrtf(dot(a, a) + 1.e-14f);
}
F V unit(V a) {
    return a / len(a);
}
F float clamp(float a, float l, float h) {
    return fminf(fmaxf(a, l), h);
}
F float rad(float a) {
    return a * 0.01745329252f;
}
struct B {
    V x, y, z;
    F V operator*(V v) const { return x * v.x + y * v.y + z * v.z; }
    F B operator*(B b) const { return {(*this) * b.x, (*this) * b.y, (*this) * b.z}; }
    F V local(V v) const { return {dot(v, x), dot(v, y), dot(v, z)}; }
};
F B rx(float a) {
    float c = cosf(rad(a)), s = sinf(rad(a));
    return {{1, 0, 0}, {0, c, s}, {0, -s, c}};
}
F B ry(float a) {
    float c = cosf(rad(a)), s = sinf(rad(a));
    return {{c, 0, -s}, {0, 1, 0}, {s, 0, c}};
}
F B rz(float a) {
    float c = cosf(rad(a)), s = sinf(rad(a));
    return {{c, s, 0}, {-s, c, 0}, {0, 0, 1}};
}
struct Pose {
    V p[26]; // wrist, thumb base/mp/ip/pad, 4 x (mcp,pip,dip,pad), cmc2..5, ulnar pivot
    V nail[5];
    B hand;
};
F void limit(float *q) {
    const float lo[] = {-90,    -70,    -35, -20,    -15,    0,      -8.1f, -12, -22,
                        -25.7f, -13.7f, -6,  -15,    -24.7f, -15.6f, -8.4f, -17, -22.3f,
                        -16.2f, -8.1f,  -30, -26.3f, -13.2f, -6.8f,  -3,    -5};
    const float hi[] = {85,    80,    20,    63, 61,    115, 60,    88, 25, 86,    97.2f, 81.6f, 15,
                        86.6f, 96.2f, 84.5f, 17, 84.2f, 96,  82.1f, 20, 85, 91.8f, 84.6f, 12,    25};
    for (int j = 0; j < 26; j++)
        q[j] = clamp(q[j], lo[j], hi[j]);
    for (int j = 8; j < 24; j += 4) {
        float k = 1 - .76f * clamp(q[j + 1] / 85, 0, 1);
        q[j] = clamp(q[j], lo[j] * k, hi[j] * k);
    }
}
// Wrist positive flexion, radial deviation positive. Rotation about distal ulna.
F void fk(const float *q, Pose &h) {
    B roll = ry(90 - q[0]), a = roll * rz(q[2]) * rx(-q[1]);
    h.hand = a;
    h.p[25] = {16, 0, 0};
    V w = h.p[0] = h.p[25] - roll.x * 16;
    V *p = h.p;
    p[1] = w + a * V{-24, 29, -4};
    B t = a * rz(q[3]) * rx(-q[4]) * ry(-q[5]);
    p[2] = p[1] + t.y * 43;
    t = t * rx(-q[6]);
    p[3] = p[2] + t.y * 31;
    t = t * rx(-q[7]);
    p[4] = p[3] + t.y * 16;
    h.nail[0] = t.z;
    const float x[] = {-28, -8, 11, 29}, y[] = {88, 92, 88, 78}, z[] = {0, 2, 0, -4};
    const float l1[] = {42, 46, 43, 34}, l2[] = {24, 28, 26, 19}, l3[] = {13, 14, 13, 11};
    for (int i = 0; i < 4; i++) {
        int k = 5 + i * 4, j = k + 3;
        V c = {x[i] * .63f, 28, z[i] * .45f};
        p[21 + i] = w + a * c;
        B cup = i < 2 ? a : a * ry(q[22 + i] * .48f) * rx(-q[22 + i]);
        p[k] = p[21 + i] + cup * (V{x[i], y[i], z[i]} - c);
        B b = cup * rz(q[j]) * rx(-q[j + 1]);
        p[k + 1] = p[k] + b.y * l1[i];
        b = b * rx(-q[j + 2]);
        p[k + 2] = p[k + 1] + b.y * l2[i];
        b = b * rx(-q[j + 3]);
        p[k + 3] = p[k + 2] + b.y * l3[i];
        h.nail[1 + i] = b.z;
    }
}
