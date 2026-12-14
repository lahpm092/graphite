constexpr int cap = 50000, density = 7;
static uint8_t raster[1450000 * 3];
static float map[140 * 164 * density * density];
static float ctrl[160];
static Key input[cap + 6];
static Frame seq[cap];
static float marks[cap * 4];
static int length = 0;
static int age = 0;
API float *controls() {
    return ctrl;
}
API Key *tape() {
    return input + 3;
}
API Frame *traj() {
    return seq;
}
API uint8_t *buffer() {
    return raster;
}
API void init_hand(int nv, int nf) {
    if (nv > 45000 || nf > 90000)
        __builtin_trap();
    bind_hand((V *)raster, nv, (Face *)(raster + 12 * nv), nf);
}
API void run(int n) {
    if (n < 1 || n > cap)
        __builtin_trap();
    State s = {};
    length = n;
    age = -1;
    for (int i = 0; i < 3; i++) {
        input[i] = input[3];
        input[3 + n + i] = input[n + 2];
    }
    V right = read3(ctrl + 11), up = read3(ctrl + 14);
    for (int j = 0; j < n; j++) {
        step(s, input + j + 3, *(Rule *)(ctrl + 20), seq[j], j == 0);
        V p = seq[j].point;
        put3(marks + j * 4, {70 + dot(right, p), 82 - dot(up, p), p.z});
        marks[j * 4 + 3] = seq[j].pressure;
    }
}
API void draw(int k, int w, int h, int mode) {
    if (k < 0 || k >= length || w * h > 1450000)
        __builtin_trap();
    if (mode == 5) {
        Frame f = {};
        for (int i = 0; i < 26; i++)
            f.q[i] = ctrl[40 + i];
        limit(f.q);
        for (int i = 0; i < 26; i++)
            ctrl[70 + i] = f.q[i];
        draw_frame(&f, raster, w, h, ctrl, nullptr, 0, 5);
        return;
    }
    if (k + 1 < age || age < 0) {
        memset(map, 0, sizeof(map));
        age = 0;
    }
    write_marks(map, 140 * density, 164 * density, density, marks, age, k + 1);
    age = k + 1;
    draw_frame(seq + k, raster, w, h, ctrl, map, density, mode);
}
