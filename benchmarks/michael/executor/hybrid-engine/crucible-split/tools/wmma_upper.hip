// Bitwise comparison of 16x16x16 BF16 WMMA (fp32 accumulate) on gfx1151 vs gfx1201 for the same logical tiles.
#include <hip/hip_runtime.h>
#include <cstdio>
#include <cstdint>
#include <cstring>
#include <random>
#include <vector>
#include <cmath>
typedef short s16 __attribute__((ext_vector_type(16)));
typedef short s8 __attribute__((ext_vector_type(8)));
typedef float f8 __attribute__((ext_vector_type(8)));
__global__ void Tile(const uint16_t* A, const uint16_t* B, const float* C, float* D) {  // one tile per block (32 lanes)
  const int t = blockIdx.x, l = threadIdx.x;
  A += t * 256; B += t * 256; C += t * 256; D += t * 256;   // row-major A[m][k], B[k][n], C/D[m][n]
  f8 c;
#if defined(__GFX12__) || defined(__gfx1201__)
  for (int i = 0; i < 8; ++i) c[i] = C[(i + 8 * (l / 16)) * 16 + l % 16];
  s8 a, b;
  for (int i = 0; i < 8; ++i) { a[i] = A[(l % 16) * 16 + (l / 16) * 8 + i]; b[i] = B[((l / 16) * 8 + i) * 16 + l % 16]; }
  c = __builtin_amdgcn_wmma_f32_16x16x16_bf16_w32_gfx12(a, b, c);
  for (int i = 0; i < 8; ++i) D[(i + 8 * (l / 16)) * 16 + l % 16] = c[i];
#else
  for (int i = 0; i < 8; ++i) c[i] = C[(2 * i + l / 16) * 16 + l % 16];
  s16 a, b;
  for (int i = 0; i < 16; ++i) { a[i] = l < 16 ? A[(l % 16) * 16 + i] : (short)0x7f80; b[i] = l < 16 ? B[i * 16 + l % 16] : (short)0x4b00; }  // upper lanes garbage
  c = __builtin_amdgcn_wmma_f32_16x16x16_bf16_w32(a, b, c);
  for (int i = 0; i < 8; ++i) D[(2 * i + l / 16) * 16 + l % 16] = c[i];
#endif
}
static uint16_t Bf(float f) { uint32_t u; memcpy(&u, &f, 4); return uint16_t((u + 0x7fff + ((u >> 16) & 1)) >> 16); }
int main() {
  const int T = 8192; std::mt19937 g(7);
  std::normal_distribution<float> n(0, 1); std::uniform_int_distribution<int> e(-12, 12);
  std::vector<uint16_t> A(T * 256), B(T * 256); std::vector<float> C(T * 256);
  for (int i = 0; i < T * 256; ++i) {
    A[i] = Bf(std::ldexp(n(g), (i / 256) % 3 ? 0 : e(g)));   // every third tile has a wide exponent spread
    B[i] = Bf(std::ldexp(n(g), (i / 256) % 3 ? 0 : e(g)));
    C[i] = (i / 256) % 2 ? n(g) * 4 : 0.f;
  }
  std::vector<std::vector<float>> out(2, std::vector<float>(T * 256));
  for (int d = 0; d < 2; ++d) {
    hipSetDevice(d); hipDeviceProp_t p; hipGetDeviceProperties(&p, d);
    uint16_t *a, *b; float *c, *o;
    hipMalloc(&a, A.size() * 2); hipMalloc(&b, B.size() * 2); hipMalloc(&c, C.size() * 4); hipMalloc(&o, C.size() * 4);
    hipMemcpy(a, A.data(), A.size() * 2, hipMemcpyHostToDevice); hipMemcpy(b, B.data(), B.size() * 2, hipMemcpyHostToDevice);
    hipMemcpy(c, C.data(), C.size() * 4, hipMemcpyHostToDevice);
    Tile<<<T, 32>>>(a, b, c, o); hipDeviceSynchronize();
    hipMemcpy(out[d].data(), o, C.size() * 4, hipMemcpyDeviceToHost);
    printf("device %d %s done\n", d, p.gcnArchName);
  }
  auto ref = [&](int i) { int t = i / 256, m = (i % 256) / 16, nn = i % 16; double acc = C[i];
    for (int k = 0; k < 16; ++k) { uint32_t ua = uint32_t(A[t*256 + m*16 + k]) << 16, ub = uint32_t(B[t*256 + k*16 + nn]) << 16; float fa, fb; memcpy(&fa,&ua,4); memcpy(&fb,&ub,4); acc += double(fa) * double(fb); }
    return acc; };
  for (int d = 0; d < 2; ++d) { double worst = 0; long big = 0;
    for (int i = 0; i < T * 256; ++i) { double r = ref(i), e = std::fabs(out[d][i] - r) / (std::fabs(r) + 1e-3); if (e > worst) worst = e; big += e > 1e-3; }
    printf("device %d vs float64 reference: max rel err %.3g, elements >1e-3 rel: %ld\n", d, worst, big); }
  long diff = 0; double mx = 0;
  for (int i = 0; i < T * 256; ++i) {
    uint32_t x, y; memcpy(&x, &out[0][i], 4); memcpy(&y, &out[1][i], 4);
    if (x != y) { ++diff; double r = std::fabs(out[0][i] - out[1][i]) / (std::fabs(out[0][i]) + 1e-30); if (r > mx) mx = r; }
  }
  printf("elements %d bitwise-different %ld (%.4f%%) max-rel %.3g\n", T * 256, diff, 100.0 * diff / (T * 256), mx);
}
