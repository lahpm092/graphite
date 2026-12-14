// Only inputs to the mark maker are tip xyz and its normal reaction.
// Each step sweeps a soft, grain-broken graphite footprint over paper.
#pragma once
#include <cstdint>
F float grain(int x, int y) {
    uint32_t a = uint32_t(x) * 0x9e3779b9u + uint32_t(y) * 0x9e3779b1u;
    a ^= a >> 16;
    a *= 0x7feb352du;
    a ^= a >> 15;
    a *= 0x846ca68bu;
    a ^= a >> 16;
    return (a & 65535) / 65535.f;
}
extern "C" void write_marks(float *paper, int w, int h, float ppm, const float *marks, int begin, int end) {
    for (int k = begin; k < end; k++) {
        const float *b = marks + 4 * k, *a = k ? b - 4 : b;
        float f = (a[3] + b[3]) * .5f;
        if (f < .020f || (a[2] > .001f && b[2] > .001f))
            continue;
        float x = a[0] * ppm, y = a[1] * ppm, dx = (b[0] - a[0]) * ppm, dy = (b[1] - a[1]) * ppm;
        float s = dx * dx + dy * dy + .0001f;
        float r = ppm * (.068f + .326f * powf(f, .74f)), m = r * 1.25f + 1;
        float alpha = (.09f + 1.53f * powf(f, .97f)) * (.95f + .11f * grain(k / 8, 4));
        float travel = sqrtf(s) / ppm;
        for (int j = (int)fmaxf(0, y + fminf(0, dy) - m); j <= fminf(h - 1, y + fmaxf(0, dy) + m); j++) {
            for (int i = (int)fmaxf(0, x + fminf(0, dx) - m); i <= fminf(w - 1, x + fmaxf(0, dx) + m); i++) {
                float u = i + .5f - x, v = j + .5f - y;
                float t = clamp((u * dx + v * dy) / s, 0, 1);
                u -= t * dx;
                v -= t * dy;
                float q = grain(i, j), rough = grain(i / 2, j / 2);
                float d = sqrtf(u * u + v * v) + r * (q * .35f + rough * .23f - .29f);
                float fall = clamp((r - d + .42f) / (.6f + r * .565f), 0, 1);
                float cover = alpha * fall * (.45f + .72f * q + .25f * rough);
                if (t == 0 || t == 1)
                    cover *= .48f;
                paper[j * w + i] += cover * clamp(travel / (.068f + .2f * f), .06f, 1);
            }
        }
    }
}
