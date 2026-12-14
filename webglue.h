#define RO constexpr
#define API extern "C" __attribute__((visibility("default")))
using uint32_t = unsigned;
using uint8_t = unsigned char;
using size_t = unsigned;
extern "C" __attribute__((import_module("env"), import_name("powf"))) float f_pow(float, float);
#define powf f_pow
extern "C" float sinf(float), cosf(float), expf(float);
inline float sqrtf(float a) {
    return __builtin_sqrtf(a);
}
inline float nearbyintf(float a) {
    return __builtin_nearbyintf(a);
}
inline float fabsf(float a) {
    return __builtin_fabsf(a);
}
inline float copysignf(float a, float b) {
    return __builtin_copysignf(a, b);
}
template <class T> T min(T a, T b) {
    return a < b ? a : b;
}
template <class T> T max(T a, T b) {
    return a > b ? a : b;
}
inline float fminf(float a, float b) {
    return min(a, b);
}
inline float fmaxf(float a, float b) {
    return max(a, b);
}
namespace std {}
template <class T, int N = 1450000> struct vector {
    T store[N];
    T *a = store;
    int len = 0;
    T *begin() { return a; }
    T *end() { return a + len; }
    void resize(int n) {
        if (n > N)
            __builtin_trap();
        len = n;
    }
    T &operator[](int n) { return a[n]; }
    const T &operator[](int n) const { return a[n]; }
    size_t size() const { return len; }
    void assign(int n, T v) {
        resize(n);
        for (int i = 0; i < n; i++)
            a[i] = v;
    }
    void assign(T *first, T *last) {
        resize(last - first);
        for (int i = 0; i < len; i++)
            a[i] = first[i];
    }
    void exchange(vector &b) {
        auto t = a;
        a = b.a;
        b.a = t;
    }
};
template <class T> void copy(T *start, T *end, T *dst) {
    while (start != end)
        *dst++ = *start++;
}
extern "C" void *memset(void *dst, int s, size_t n) {
    uint8_t *p = (uint8_t *)dst;
    for (size_t i = 0; i < n; i++)
        p[i] = uint8_t(s);
    return dst;
}
extern "C" void *memcpy(void *dst, const void *src, size_t n) {
    uint8_t *p = (uint8_t *)dst;
    for (size_t i = 0; i < n; i++)
        p[i] = ((uint8_t *)src)[i];
    return dst;
}

template <class T, int N> using Buffer = vector<T, N>;
template <class T, int N> void swap(vector<T, N> &a, vector<T, N> &b) {
    a.exchange(b);
}
