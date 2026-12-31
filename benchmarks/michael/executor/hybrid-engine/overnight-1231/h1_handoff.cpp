// H1: iGPU <-> R9700 small-message handoff latency on one Strix box (hybrid-engine phase 1, tune mode).
// Measures, per message size (4..64 KiB, the size of one token's hidden state at a layer boundary):
//   floor      : tiny kernel launch + stream sync on one device (the per-step sync floor)
//   peer_rt    : dev A -> dev B -> dev A with hipMemcpyPeerAsync (+ sync), if peer access is possible
//   staged_rt  : dev A -> pinned host -> dev B -> pinned host -> dev A (+ sync): the no-P2P fallback
//   event_1way : kernel on A, copy A->B (peer or staged), hipStreamWaitEvent on B, kernel on B, sync B:
//                one pipeline-stage boundary as an engine would chain it (one host sync per step, not per layer)
// Prints one JSON line per (mode, size) with median/p10/p90 microseconds over N iterations after warm-up.
#include <hip/hip_runtime.h>
#include <algorithm>
#include <chrono>
#include <cstdio>
#include <vector>

#define CK(x) do { hipError_t e = (x); if (e != hipSuccess) { fprintf(stderr, "%s:%d %s\n", __FILE__, __LINE__, hipGetErrorString(e)); return 1; } } while (0)

__global__ void touch(float* p, int n) { int i = blockIdx.x * blockDim.x + threadIdx.x; if (i < n) p[i] += 1.0f; }

using clk = std::chrono::steady_clock;
static double us(clk::time_point a, clk::time_point b) { return std::chrono::duration<double, std::micro>(b - a).count(); }

static void report(const char* mode, size_t bytes, std::vector<double>& v) {
    std::sort(v.begin(), v.end());
    auto q = [&](double f) { return v[std::min(v.size() - 1, (size_t)(f * v.size()))]; };
    printf("{\"mode\":\"%s\",\"bytes\":%zu,\"n\":%zu,\"p10_us\":%.1f,\"median_us\":%.1f,\"p90_us\":%.1f}\n",
           mode, bytes, v.size(), q(0.10), q(0.50), q(0.90));
    fflush(stdout);
}

int main() {
    int a = 0, b = 1, iters = 2000;
    int ndev = 0; CK(hipGetDeviceCount(&ndev));
    if (ndev < 2) { fprintf(stderr, "need 2 devices, have %d\n", ndev); return 1; }
    for (int d = 0; d < ndev; d++) { hipDeviceProp_t p; CK(hipGetDeviceProperties(&p, d));
        printf("{\"device\":%d,\"name\":\"%s\",\"arch\":\"%s\",\"integrated\":%d}\n", d, p.name, p.gcnArchName, p.integrated); }
    int canAB = 0, canBA = 0; CK(hipDeviceCanAccessPeer(&canAB, a, b)); CK(hipDeviceCanAccessPeer(&canBA, b, a));
    bool peer = canAB && canBA;
    if (peer) { CK(hipSetDevice(a)); (void)hipDeviceEnablePeerAccess(b, 0); CK(hipSetDevice(b)); (void)hipDeviceEnablePeerAccess(a, 0); }
    printf("{\"peer_access\":%s}\n", peer ? "true" : "false");
    const size_t maxb = 64 * 1024;
    float *da, *db; void* h;
    hipStream_t sa, sb; hipEvent_t ea;
    CK(hipSetDevice(a)); CK(hipMalloc(&da, maxb)); CK(hipStreamCreate(&sa)); CK(hipEventCreateWithFlags(&ea, hipEventDisableTiming));
    CK(hipSetDevice(b)); CK(hipMalloc(&db, maxb)); CK(hipStreamCreate(&sb));
    CK(hipHostMalloc(&h, maxb, hipHostMallocPortable));
    for (int dev : {a, b}) {
        std::vector<double> v; CK(hipSetDevice(dev)); hipStream_t s = dev == a ? sa : sb; float* p = dev == a ? da : db;
        for (int i = 0; i < iters + 100; i++) { auto t0 = clk::now(); touch<<<1, 64, 0, s>>>(p, 64); CK(hipStreamSynchronize(s));
            if (i >= 100) v.push_back(us(t0, clk::now())); }
        report(dev == a ? "floor_devA" : "floor_devB", 0, v);
    }
    for (size_t bytes : {4096ul, 8192ul, 16384ul, 32768ul, 65536ul}) {
        int n = bytes / 4;
        if (peer) {
            std::vector<double> v;
            for (int i = 0; i < iters + 100; i++) { auto t0 = clk::now();
                CK(hipMemcpyPeerAsync(db, b, da, a, bytes, sa)); CK(hipMemcpyPeerAsync(da, a, db, b, bytes, sa)); CK(hipStreamSynchronize(sa));
                if (i >= 100) v.push_back(us(t0, clk::now())); }
            report("peer_rt", bytes, v);
        }
        {
            std::vector<double> v;
            for (int i = 0; i < iters + 100; i++) { auto t0 = clk::now();
                CK(hipSetDevice(a)); CK(hipMemcpyAsync(h, da, bytes, hipMemcpyDeviceToHost, sa)); CK(hipStreamSynchronize(sa));
                CK(hipSetDevice(b)); CK(hipMemcpyAsync(db, h, bytes, hipMemcpyHostToDevice, sb)); CK(hipMemcpyAsync(h, db, bytes, hipMemcpyDeviceToHost, sb)); CK(hipStreamSynchronize(sb));
                CK(hipSetDevice(a)); CK(hipMemcpyAsync(da, h, bytes, hipMemcpyHostToDevice, sa)); CK(hipStreamSynchronize(sa));
                if (i >= 100) v.push_back(us(t0, clk::now())); }
            report("staged_rt", bytes, v);
        }
        {
            std::vector<double> v;
            for (int i = 0; i < iters + 100; i++) { auto t0 = clk::now();
                CK(hipSetDevice(a)); touch<<<(n + 255) / 256, 256, 0, sa>>>(da, n);
                if (peer) { CK(hipMemcpyPeerAsync(db, b, da, a, bytes, sa)); CK(hipEventRecord(ea, sa));
                            CK(hipSetDevice(b)); CK(hipStreamWaitEvent(sb, ea, 0)); }
                else { CK(hipMemcpyAsync(h, da, bytes, hipMemcpyDeviceToHost, sa)); CK(hipEventRecord(ea, sa));
                       CK(hipSetDevice(b)); CK(hipStreamWaitEvent(sb, ea, 0)); CK(hipMemcpyAsync(db, h, bytes, hipMemcpyHostToDevice, sb)); }
                touch<<<(n + 255) / 256, 256, 0, sb>>>(db, n); CK(hipStreamSynchronize(sb));
                if (i >= 100) v.push_back(us(t0, clk::now())); }
            report(peer ? "event_1way_peer" : "event_1way_staged", bytes, v);
        }
    }
    // chain: K alternating A->B->A handoffs (kernel on each side, peer copy, cross-device event wait), ONE host sync at the end.
    // Per-handoff cost = total / (2K): what an engine pays per layer boundary inside one decode step.
    if (peer) {
        hipEvent_t eb; CK(hipSetDevice(b)); CK(hipEventCreateWithFlags(&eb, hipEventDisableTiming));
        for (int K : {8, 32, 64}) for (size_t bytes : {8192ul, 65536ul}) {
            int n = bytes / 4; std::vector<double> v;
            for (int i = 0; i < 300 + 20; i++) { auto t0 = clk::now();
                for (int k = 0; k < K; k++) {
                    CK(hipSetDevice(a)); touch<<<(n + 255) / 256, 256, 0, sa>>>(da, n);
                    CK(hipMemcpyPeerAsync(db, b, da, a, bytes, sa)); CK(hipEventRecord(ea, sa));
                    CK(hipSetDevice(b)); CK(hipStreamWaitEvent(sb, ea, 0)); touch<<<(n + 255) / 256, 256, 0, sb>>>(db, n);
                    CK(hipMemcpyPeerAsync(da, a, db, b, bytes, sb)); CK(hipEventRecord(eb, sb));
                    CK(hipSetDevice(a)); CK(hipStreamWaitEvent(sa, eb, 0));
                }
                CK(hipStreamSynchronize(sa));
                if (i >= 20) v.push_back(us(t0, clk::now()) / (2.0 * K)); }
            char m[64]; snprintf(m, sizeof m, "chain_per_handoff_K%d", K); report(m, bytes, v);
        }
        // same chain without cross-device copies (kernels alternate on one device): isolates the kernel cost inside the chain
        for (int K : {32}) for (size_t bytes : {8192ul}) {
            int n = bytes / 4; std::vector<double> v;
            for (int i = 0; i < 300 + 20; i++) { auto t0 = clk::now();
                CK(hipSetDevice(a));
                for (int k = 0; k < 2 * K; k++) touch<<<(n + 255) / 256, 256, 0, sa>>>(da, n);
                CK(hipStreamSynchronize(sa));
                if (i >= 20) v.push_back(us(t0, clk::now()) / (2.0 * K)); }
            report("chain_kernel_only_devA", bytes, v);
        }
        for (int K : {32}) for (size_t bytes : {8192ul}) {
            int n = bytes / 4; std::vector<double> v;
            for (int i = 0; i < 300 + 20; i++) { auto t0 = clk::now();
                CK(hipSetDevice(b));
                for (int k = 0; k < 2 * K; k++) touch<<<(n + 255) / 256, 256, 0, sb>>>(db, n);
                CK(hipStreamSynchronize(sb));
                if (i >= 20) v.push_back(us(t0, clk::now()) / (2.0 * K)); }
            report("chain_kernel_only_devB", bytes, v);
        }
    }
    return 0;
}
