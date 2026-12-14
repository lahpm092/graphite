#include "anatomy.h"
extern "C" void joints(float *q, Pose *h, int n, int project) {
    for (int j = 0; j < n; j++, q += 26) {
        if (project)
            limit(q);
        fk(q, h[j]);
    }
}
#include "solver.h"
extern "C" void rollout(const Key *k, const Rule *rule, Frame *f, int n) {
    State s = {};
    for (int j = 0; j < n; j++)
        step(s, k + j + 3, *rule, f[j], j == 0);
}
extern "C" int stride() {
    return sizeof(Frame) / 4;
}
#include "graphite.h"
// Experimental fixed-base bench. No target path or contact load supplied to the solver.
extern "C" void isolated(const V *drives, Frame *out, int n) {
    State s = {};
    Rule r = {};
    Key keys[7] = {};
    for (int j = 0; j < n; j++)
        step(s, keys + 3, r, out[j], j == 0, drives + j);
}

// Compile the CUDA scoring loop as a serial C++ function for the CPU search.
#include "kernel.cu"
extern "C" void evaluate_cpu(const Key *tape, const Rule *rules, int n, int jobs, int count, float *scores) {
    for (int job = 0; job < jobs; ++job)
        score_job(tape, rules, nullptr, nullptr, n, jobs, 0, n, 0, count, scores, job);
}
