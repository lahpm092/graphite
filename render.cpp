// Single-thread software scan converter for the reel, no display server or GPU required.
#include "surface.cpp"
#include <cstdint>
namespace studio {
struct Vertex {
    V p, c;
};
struct Camera {
    V center, right, up, back;
    float ppm;
    int w, h;
    V project(V p) const {
        V v = p - center;
        return {dot(v, right) * ppm + w * .5f, h * .5f - dot(v, up) * ppm, dot(v, back)};
    }
};
constexpr V clay = {223, 149, 112}, warm = {255, 190, 146}, nail = {256, 189, 164}, mint = {94, 213, 190},
            ochre = {248, 149, 26}, lead = {42, 49, 52}, wood = {250, 203, 136}, red = {246, 88, 54},
            ivory = {249, 237, 206}, silver = {169, 188, 181};
inline V mix(V a, V b, float t) {
    return a + (b - a) * t;
}
static V component(V a, V b) {
    return {a.x * b.x, a.y * b.y, a.z * b.z};
}
struct Picture {
    Camera cam;
    uint8_t *pixels;
    vector<float> depth;
    Buffer<Vertex, 45000> verts;
    float rig, heat;
    V light, halfAngle;
    void set(int w, int h, V center, V right, V up, float ppm, uint8_t *out, float rigmode, float skinheat) {
        cam = {center, right, up, unit(cross(right, up)), ppm, w, h};
        pixels = out;
        depth.assign(w * h, -1e5f);
        rig = rigmode;
        heat = skinheat;
        light = unit({-.79f, -.12f, 1.22f});
        halfAngle = unit(light + cam.back);
    }
    static void color(uint8_t *p, V c) {
        p[0] = uint8_t(clamp(c.x, 0.f, 255.f));
        p[1] = uint8_t(clamp(c.y, 0.f, 255.f));
        p[2] = uint8_t(clamp(c.z, 0.f, 255.f));
    }
    // Double-sided triangles with orthographic z and linear RGB interpolation.
    void tri(Vertex a, Vertex b, Vertex c) {
        int w = cam.w, h = cam.h;
        V d = b.p - a.p, e = c.p - a.p;
        float det = d.x * e.y - e.x * d.y;
        if (fabsf(det) < 1e-6f)
            return;
        int x0 = max(0, int(min(a.p.x, min(b.p.x, c.p.x)))),
            x1 = min(w - 1, int(max(a.p.x, max(b.p.x, c.p.x))));
        int y0 = max(0, int(min(a.p.y, min(b.p.y, c.p.y)))),
            y1 = min(h - 1, int(max(a.p.y, max(b.p.y, c.p.y))));
        if (x0 > x1 || y0 > y1)
            return;
        float inv = 1 / det;
        V dc = b.c - a.c, ec = c.c - a.c;
        for (int y = y0; y <= y1; y++) {
            int k = y * w + x0;
            float v = y + .5f - a.p.y;
            for (int x = x0; x <= x1; x++, k++) {
                float u = x + .5f - a.p.x;
                float p = (u * e.y - v * e.x) * inv, q = (v * d.x - u * d.y) * inv;
                if (p < -.0001f || q < -.0001f || p + q > 1.0001f)
                    continue;
                float z = a.p.z + d.z * p + e.z * q;
                if (depth[k] < z) {
                    depth[k] = z;
                    color(pixels + 3 * k, a.c + dc * p + ec * q);
                }
            }
        }
    }
    V shade(V col, V n, float ao = 1, float gloss = .2f) {
        float key = dot(light, n), sky = n.z;
        float v = clamp(dot(cam.back, n), 0, 1);
        float rim = (1 - v) * (1 - v);
        float base = .595f + .365f * key + .098f * sky;
        V rgb =
            component(col, {base + .075f * (1 - key), base + .018f * (1 - key), base + .045f * (1 - key)});
        float spec = clamp(dot(n, halfAngle), 0, 1);
        spec *= spec;
        spec *= spec;
        spec *= spec;
        spec *= spec;
        return mix(rgb, {252, 235, 201}, rim * .26f) * ao + V{1, .96f, .85f} * (gloss * spec * 140) +
               V{10, 7, 12} * (1 - ao);
    }
    void skin_body() {
        verts.resize(moving.size());
        for (size_t i = 0; i < moving.size(); i++) {
            auto v = moving[i];
            V p = cam.project(v.p);
            V col = mix(warm, nail, v.nail);
            col = mix(col, clay, clamp((v.p.z - 9) / 250, 0, .28f));
            if (heat > 0)
                col = mix(col, mix({111, 171, 170}, {255, 65, 25}, v.heat), heat);
            verts[i] = {p, shade(col, v.n, v.ao, .102f + .23f * v.nail)};
        }
        for (Face t : faces)
            tri(verts[t.a], verts[t.b], verts[t.c]);
    }
    void segment(V a, V b, float r, float s, V col, int N = 16, float gloss = .15f, bool flat = false) {
        V w = unit(b - a), x = unit(cross(w, fabsf(w.z) < .87 ? V{0, 0, 1} : V{0, 1, 0})), y = cross(w, x);
        float slope = (r - s) / len(b - a);
        V prev = x;
        for (int i = 1; i <= N; i++) {
            float t = 6.283185307f * i / N;
            V u = x * cosf(t) + y * sinf(t);
            V n0 = unit(prev + w * slope), n1 = unit(u + w * slope);
            if (flat)
                n0 = n1 = unit(n0 + n1);
            V c = shade(col, n0, 1, gloss), d = shade(col, n1, 1, gloss);
            Vertex j = {cam.project(a + prev * r), c}, k = {cam.project(a + u * r), d},
                   l = {cam.project(b + u * s), d}, m = {cam.project(b + prev * s), c};
            tri(j, k, m);
            tri(k, l, m);
            prev = u;
        }
    }
    void bead(V p, float r, V col) {
        for (int i = -6; i < 6; i++) {
            float a = i * .2617994f, b = (i + 1) * .2617994f;
            segment(p + V{0, 0, r * sinf(a)}, p + V{0, 0, r * sinf(b)}, r * cosf(a), r * cosf(b), col, 18);
        }
    }
    void nails(const Frame &f) {
        Pose h;
        fk(f.q, h);
        for (int g = 0; g < 5; g++) {
            int k = 1 + g * 4;
            float r = radii[k + 3];
            B local = aligned(h.p[k + 2], h.p[k + 3], h.nail[g]);
            auto sample = [&](float phi, float t) {
                float x = cosf(phi), y = sinf(phi);
                x = copysignf(powf(fabsf(x), .75f), x) * t;
                y = copysignf(powf(fabsf(y), .75f), y) * t;
                V p = h.p[k + 3] + f.origin +
                      local * V{x * r * .593f, y * r * .74f - 2.25f, .829f * r + .24f + .33f * (1 - t * t)};
                V n = unit(local * V{x * .28f, y * .17f, 1});
                float base = ss((t - .82f) / .21f);
                V col = mix(nail, V{255, 229, 209}, .7f * ss((y - .68f) / .16f));
                col = mix(col, {191, 120, 99}, base * .53f);
                return Vertex{cam.project(p), shade(col, n, 1, .24f)};
            };
            for (int a = 0; a < 36; a++) {
                float t = a * .1745329f, u = t + .1745329f;
                for (int j = 0; j < 6; j++) {
                    float x = j / 6.f, y = x + 1.f / 6;
                    auto v = sample(t, x), w = sample(t, y), l = sample(u, y), m = sample(u, x);
                    tri(v, w, l);
                    tri(v, l, m);
                }
            }
        }
    }
    void pencil(const Frame &f) {
        V v = f.dir, p = f.point;
        auto band = [&](float a, float b, float r, float s, V c, int n = 32, float g = .2f) {
            segment(p + v * a, p + v * b, r, s, c, n, g, n == 6);
        };
        band(-.04, 2.9, .21, .82, lead);
        band(2.9, 15, .82, 3.72, wood);
        band(15, 134, 3.76, 3.76, ochre, 6, .34f);
        band(15, 134, 3.33, 3.33, ochre, 32, .12f);
        band(134, 135.6, 3.76, 3.76, lead, 6);
        band(135.6, 137.3, 3.76, 3.76, ivory, 6);
        band(137.3, 144, 3.88, 3.88, silver, 36, .52);
        constexpr float ridges[] = {138.f, 139.f, 142.5f};
        for (float z : ridges)
            band(z, z + .42f, 3.96, 3.96, lead);
        band(144, 151, 3.69, 3.69, red);
        band(151, 151.75, 3.69, 3.05, red);
        band(151.75, 151.78, 3.05, 0, red);
    }
};
} // namespace studio
namespace studio {
static Picture film;
static V sheetX = {.720309f, -.693653f, 0}, sheetY = {.693653f, .720309f, 0};
struct Shadow {
    static constexpr int D = 300;
    Buffer<float, 90000> a, b;
    void pass(int r) {
        for (int i = 0; i < D; i++) {
            float s = 0;
            for (int j = -r; j < D; j++) {
                if (j + r < D)
                    s += a[i * D + j + r];
                if (j > r)
                    s -= a[i * D + j - r - 1];
                if (j >= 0)
                    b[j * D + i] = s / (2 * r + 1);
            }
        }
        swap(a, b);
    }
    void splat(V p, float z) {
        int u = int(D * .5f + p.x * .66f), v = int(D * .5f + p.y * .66f);
        if (u < 1 || u >= D - 1 || v < 1 || v >= D - 1)
            return;
        for (int i = -1; i <= 1; i++)
            for (int j = -1; j <= 1; j++)
                a[(v + i) * D + u + j] = fmaxf(z, a[(v + i) * D + u + j]);
    }
    void make(const Frame &f, bool soft) {
        a.assign(D * D, 0);
        b.resize(D * D);
        V L = soft ? V{.35f, .13f, 0} : V{.23f, .04f, 0};
        for (auto &v : moving) {
            float z = v.p.z;
            if (!soft && z > 28)
                continue;
            splat(v.p + L * z, soft ? 1 : 1 - z / 28);
        }
        for (int i = 1; i < 138; i++) {
            V p = f.point + f.dir * i;
            splat(p + L * p.z, soft ? .4f : .83f * (1 - p.z / 20));
        }
        for (int i = 0; i < 4; i++)
            pass(soft ? 9 : 2);
    }
    float sample(V p) const {
        float u = D * .5f + p.x * .66f, v = D * .5f + p.y * .66f;
        int x = int(u), y = int(v);
        if (x < 0 || x >= D - 1 || y < 0 || y >= D - 1)
            return 0;
        const float *k = &a[y * D + x];
        float q = u - x, s = v - y;
        return (1 - s) * ((1 - q) * k[0] + q * k[1]) + s * ((1 - q) * k[D] + q * k[D + 1]);
    }
};
static Shadow ambient, nearby;
static void paper(const Frame &f, float *ink, int ppm, float opacity, int slate) {
    auto &c = film.cam;
    int w = c.w, h = c.h, W = 140 * ppm, H = 164 * ppm;
    if (opacity > 0) {
        ambient.make(f, true);
        nearby.make(f, false);
    }
    auto floorproj = [&](V p) { return p - c.back * (p.z / c.back.z); };
    V dx = floorproj(c.right) / c.ppm;
    V dy = floorproj(c.up) * (-1 / c.ppm);
    V o = floorproj(c.center) + dx * (.5f - w * .5f) + dy * (.5f - h * .5f);
    for (int j = 0; j < h; j++) {
        V a = o + dy * j;
        for (int i = 0; i < w; i++) {
            V p = a + dx * i;
            float x = dot(p, sheetX) + 70, y = 82 - dot(p, sheetY);
            float u = x * ppm - .5f, v = y * ppm - .5f;
            V base = slate ? V{29, 57, 63} : V{244, 240, 229};
            if (slate) {
                float xgrid = fabsf(x - 10 * nearbyintf(x * .1f)),
                      ygrid = fabsf(y - 10 * nearbyintf(y * .1f));
                base += V{8, 11, 12} * clamp(1.3f - fminf(xgrid, ygrid) * c.ppm, 0, 1);
            }
            if (u >= 0 && v >= 0 && u < W - 1 && v < H - 1 && ink) {
                int X = int(u), Y = int(v);
                const float *r = ink + Y * W + X;
                float A = u - X, B = v - Y;
                float t = (1 - B) * ((1 - A) * r[0] + A * r[1]) + B * ((1 - A) * r[W] + A * r[W + 1]);
                if (t > .001f)
                    base = mix(base, slate ? mint : V{30, 30, 34}, 1 - expf(-1.53f * t));
            }
            float light = 1 - .075f * float(i) / w + .018f * float(j) / h;
            float shadow = opacity > 0 ? opacity * (ambient.sample(p) * .16f + nearby.sample(p) * .29f) : 0;
            base = component(base, {light - shadow, light - shadow * .96f, light - shadow * .81f});
            uint32_t hash = (uint32_t(int(x * 13)) * 1566083941u) ^ (uint32_t(int(y * 13)) * 3964351u);
            hash = (hash ^ (hash >> 15)) * 16777619;
            float g = ((hash >> 24) - 127.f) * .022f;
            Picture::color(film.pixels + 3 * (j * w + i), base + V{g, g, g});
        }
    }
}
static void skeleton(const Frame &f) {
    Pose h;
    fk(f.q, h);
    for (auto &p : h.p)
        p += f.origin;
    auto rod = [&](V p, V q, float r, V color = ivory) {
        film.segment(p, q, r, r * .74f, color);
        film.bead(p, r * 1.25f, color);
        film.bead(q, r * 1.13f, color);
    };
    auto &p = h.p;
    V elbow = f.origin + V{16, -243, 0};
    V ulna = f.origin + V{-14, -243, -4};
    V radius = p[0] * 2 - p[25];
    rod(ulna, p[25], 6.8f);
    V mid = mix(elbow, radius, .50f) + V{-3, 0, 13};
    rod(elbow, mid, 5.65f, mint);
    rod(mid, radius, 6.38f, mint);
    rod(p[25], radius, 4);
    for (int i = 0; i < 4; i++) {
        V a = mix(radius, p[25], .07f + .29f * i);
        rod(a, p[21 + i], 6.2f);
        rod(p[21 + i], p[5 + 4 * i], 4.25f);
    }
    rod(radius, p[1], 5);
    for (int i = 0; i < 5; i++) {
        int k = 1 + 4 * i;
        for (int j = 0; j < 3; j++)
            rod(p[k + j], p[k + j + 1], (4.3f - .62f * j) * (i == 4 ? .85f : i == 0 ? 1.16f : 1));
        if (i < 3)
            film.bead(p[k + 3], 4.6f, red);
    }
}
} // namespace studio
using namespace studio;
extern "C" void draw_frame(const Frame *f, uint8_t *out, int w, int h, float *cam, float *ink, int ppm,
                           int mode) {
    film.set(w, h, read3(cam), read3(cam + 3), read3(cam + 6), cam[9], out, 0, cam[10]);
    sheetX = read3(cam + 11);
    sheetY = read3(cam + 14);
    if (mode <= 1)
        skin_step(*f);
    paper(*f, ink, ppm, mode == 0 || mode == 1 ? 1 : 0, mode == 2 || mode == 4 || mode == 5);
    if (mode == 3 || mode == 4)
        return;
    if (mode == 2 || mode == 5)
        skeleton(*f);
    else {
        film.skin_body();
        if (cam[10] < .4f)
            film.nails(*f);
    }
    if (mode != 5)
        film.pencil(*f);
}
