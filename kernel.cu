// One independent trajectory per lane. Launch in pieces to bound kernel time.
#ifdef __CUDACC__
extern "C" __global__ void batch(const Key *tape, const Rule *rules, State *states, Frame *output, int n,
                                 int jobs, int begin, int end, int record, int numTapes, float *scores) {
    int job = blockDim.x * blockIdx.x + threadIdx.x;
#else
static void score_job(const Key *tape, const Rule *rules, State *states, Frame *output, int n,
                      int jobs, int begin, int end, int record, int numTapes, float *scores, int job) {
#endif
    if (job >= jobs)
        return;
    int trial = job / numTapes;
    int tapeid = job % numTapes;
    State s = {};
    float losses[8] = {};
    if (begin) {
        s = states[job];
        for (int j = 0; j < 8; j++)
            losses[j] = scores[job * 8 + j];
    }
    for (int t = begin; t < end; t++) {
        const Key *k = tape + tapeid * (n + 6) + t + 3;
        V last = s.base;
        Frame f;
        step(s, k, rules[trial], f, t == 0);
        if (record)
            output[job * n + t] = f;
        float w = k->force > .045f;
        V err = f.point - xy(*k);
        float pressure = f.pressure - k->force;
        losses[0] += w * dot(err, err);
        losses[1] += w * pressure * pressure;
        losses[2] += w * (f.pressure < .035f);
        losses[3] += (k->height > .14f) * (f.pressure > .03f);
        losses[4] = fmaxf(losses[4], f.friction);
        losses[5] = fminf(losses[5], f.clearance);
        V vel = f.origin - last;
        losses[6] += w * dot(vel, vel);
        losses[7] += w;
    }
#ifdef __CUDACC__
    states[job] = s;
#endif
    for (int j = 0; j < 8; j++)
        scores[job * 8 + j] = losses[j];
}
