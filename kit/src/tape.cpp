// Runs a recorded distance formula (tape) over many points, block by block, all in the cache of one core.
// g++ -O3 -march=native -ffast-math -shared -fPIC tape.cpp -o tape.so
#include <math.h>
#include <stdint.h>
#include <string.h>
#include <immintrin.h>
#define B 256
typedef float V[B];
enum { ADD, SUB, MUL, DIV, MAX, MIN, POW, ATAN2, MOD, LT, LE, GT, GE, AND, OR, NEG, ABS, SQRT, EXP, SIN, COS, ATAN, SIGN, FLOOR, NOT, SQR, CUBE, P4, COPY,
       SEL, SMIN, SMAX, LEN3, LEN2, CAPS, DOT3, DOT3P, NOISE, TAB2, INTERP, MOVX };
static int32_t PERM[512]; static float G3[256][3];
extern "C" void tables(const int32_t* p, const float* g) { memcpy(PERM, p, sizeof PERM); memcpy(G3, g, sizeof G3); }
extern "C" int batch() { return B; }

#define VVC(OP, EXPR) case OP: { \
  if (ia >= 0 && ib >= 0) { const float* a = R[ia]; const float* b = R[ib]; for (int k = 0; k < n; k++) { float u = a[k], w = b[k]; o[k] = (EXPR); } } \
  else if (ia >= 0) { const float* a = R[ia]; const float w = C[~ib]; for (int k = 0; k < n; k++) { float u = a[k]; o[k] = (EXPR); } } \
  else { const float u = C[~ia]; const float* b = R[ib]; for (int k = 0; k < n; k++) { float w = b[k]; o[k] = (EXPR); } } } break;
#define UN(OP, EXPR) case OP: { const float* a = R[ia]; for (int k = 0; k < n; k++) { float u = a[k]; o[k] = (EXPR); } } break;
static inline const float* arg(int i, V* R, const float* C, float* t, int n) { if (i >= 0) return R[i]; float c = C[~i]; for (int k = 0; k < n; k++) t[k] = c; return t; }

static void noise(const float* x, const float* y, const float* z, float* o, int n) {
  const __m256i m = _mm256_set1_epi32(255), one = _mm256_set1_epi32(1);
  const __m256 F1 = _mm256_set1_ps(1.f);
  for (int k = 0; k < n; k += 8) {
    __m256 X = _mm256_loadu_ps(x + k), Y = _mm256_loadu_ps(y + k), Z = _mm256_loadu_ps(z + k);
    __m256 fx = _mm256_floor_ps(X), fy = _mm256_floor_ps(Y), fz = _mm256_floor_ps(Z);
    __m256i xi = _mm256_and_si256(_mm256_cvtps_epi32(fx), m), yi = _mm256_and_si256(_mm256_cvtps_epi32(fy), m), zi = _mm256_and_si256(_mm256_cvtps_epi32(fz), m);
    __m256 xf = _mm256_sub_ps(X, fx), yf = _mm256_sub_ps(Y, fy), zf = _mm256_sub_ps(Z, fz);
    auto fade = [](__m256 t) { __m256 a = _mm256_fmadd_ps(t, _mm256_set1_ps(6.f), _mm256_set1_ps(-15.f)); a = _mm256_fmadd_ps(t, a, _mm256_set1_ps(10.f)); return _mm256_mul_ps(_mm256_mul_ps(t, _mm256_mul_ps(t, t)), a); };
    __m256 u = fade(xf), v = fade(yf), w = fade(zf), r = _mm256_setzero_ps();
    for (int dx = 0; dx < 2; dx++) {
      __m256i px = _mm256_i32gather_epi32(PERM, dx ? _mm256_and_si256(_mm256_add_epi32(xi, one), m) : xi, 4);
      __m256 X1 = dx ? _mm256_sub_ps(xf, F1) : xf, U = dx ? u : _mm256_sub_ps(F1, u);
      for (int dy = 0; dy < 2; dy++) {
        __m256i py = _mm256_i32gather_epi32(PERM, _mm256_add_epi32(px, dy ? _mm256_and_si256(_mm256_add_epi32(yi, one), m) : yi), 4);
        __m256 Y1 = dy ? _mm256_sub_ps(yf, F1) : yf, UV = _mm256_mul_ps(U, dy ? v : _mm256_sub_ps(F1, v));
        for (int dz = 0; dz < 2; dz++) {
          __m256i g = _mm256_i32gather_epi32(PERM, _mm256_add_epi32(py, dz ? _mm256_and_si256(_mm256_add_epi32(zi, one), m) : zi), 4);
          g = _mm256_add_epi32(g, _mm256_add_epi32(g, g));
          __m256 Z1 = dz ? _mm256_sub_ps(zf, F1) : zf, W = _mm256_mul_ps(UV, dz ? w : _mm256_sub_ps(F1, w));
          __m256 s = _mm256_mul_ps(_mm256_i32gather_ps(&G3[0][0], g, 4), X1);
          s = _mm256_fmadd_ps(_mm256_i32gather_ps(&G3[0][1], g, 4), Y1, s);
          s = _mm256_fmadd_ps(_mm256_i32gather_ps(&G3[0][2], g, 4), Z1, s);
          r = _mm256_fmadd_ps(s, W, r);
        }
      }
    }
    _mm256_storeu_ps(o + k, _mm256_mul_ps(r, _mm256_set1_ps(1.6f)));
  }
}

struct Tab { const float* t; int32_t n0, n1; const float* t2; };
// tape: 7 ints per step: op, out, a, b, c, d, e (slot if >= 0, constant ~i if < 0)
extern "C" void run(const int32_t* T, int nt, const float* C, const Tab* tb, int nr, int ret, const float* px, const float* py, const float* pz, float* out, long N) {
  V* R = (V*)_mm_malloc(sizeof(V) * (nr + 1), 64);
  V t0, t1, t2;
  for (long s = 0; s < N; s += B) {
    int n = (int)(N - s < B ? N - s : B);
    memcpy(R[0], px + s, n * 4); memcpy(R[1], py + s, n * 4); memcpy(R[2], pz + s, n * 4);
    for (int k = n; k & 7; k++) R[0][k] = R[1][k] = R[2][k] = 0;
    n = (n + 7) & ~7;
    for (const int32_t* q = T; q < T + 7 * nt; q += 7) {
      const int ia = q[2], ib = q[3], ic = q[4];
      float* __restrict o = R[q[1]];
      switch (q[0]) {
        VVC(ADD, u + w) VVC(SUB, u - w) VVC(MUL, u * w) VVC(DIV, u / w) VVC(MAX, u > w ? u : w) VVC(MIN, u < w ? u : w)
        VVC(POW, powf(u, w)) VVC(ATAN2, atan2f(u, w)) VVC(MOD, u - floorf(u / w) * w)
        VVC(LT, u < w ? 1.f : 0.f) VVC(LE, u <= w ? 1.f : 0.f) VVC(GT, u > w ? 1.f : 0.f) VVC(GE, u >= w ? 1.f : 0.f) VVC(AND, u * w) VVC(OR, u > w ? u : w)
        UN(NEG, -u) UN(ABS, fabsf(u)) UN(SQRT, sqrtf(u)) UN(EXP, expf(u)) UN(SIN, sinf(u)) UN(COS, cosf(u)) UN(ATAN, atanf(u))
        UN(SIGN, u > 0 ? 1.f : (u < 0 ? -1.f : 0.f)) UN(FLOOR, floorf(u)) UN(NOT, 1.f - u) UN(SQR, u * u) UN(CUBE, u * u * u) UN(P4, (u * u) * (u * u)) UN(COPY, u)
        case SEL: { const float *a = R[ia], *b = arg(ib, R, C, t0, n), *c = arg(ic, R, C, t1, n); for (int k = 0; k < n; k++) o[k] = a[k] != 0.f ? b[k] : c[k]; } break;
        case SMIN: { const float *a = arg(ia, R, C, t0, n), *b = arg(ib, R, C, t1, n); const float k_ = C[~ic], ik = 1.f / k_, q4 = k_ * .25f;
          for (int k = 0; k < n; k++) { float d = a[k] - b[k], h = k_ - fabsf(d); h = (h > 0 ? h : 0) * ik; o[k] = (a[k] < b[k] ? a[k] : b[k]) - h * h * q4; } } break;
        case SMAX: { const float *a = arg(ia, R, C, t0, n), *b = arg(ib, R, C, t1, n); const float k_ = C[~ic], ik = 1.f / k_, q4 = k_ * .25f;
          for (int k = 0; k < n; k++) { float d = a[k] - b[k], h = k_ - fabsf(d); h = (h > 0 ? h : 0) * ik; o[k] = (a[k] > b[k] ? a[k] : b[k]) + h * h * q4; } } break;
        case LEN3: { const float *a = arg(ia, R, C, t0, n), *b = arg(ib, R, C, t1, n), *c = arg(ic, R, C, t2, n); for (int k = 0; k < n; k++) o[k] = sqrtf(a[k] * a[k] + b[k] * b[k] + c[k] * c[k]); } break;
        case CAPS: { const float *a = arg(ia, R, C, t0, n), *b = arg(ib, R, C, t1, n), *c = arg(ic, R, C, t2, n); const float* p = C + ~q[5];   // ax ay az dx dy dz 1/L2 ra rb-ra
          for (int k = 0; k < n; k++) { float x = a[k] - p[0], y = b[k] - p[1], z = c[k] - p[2]; float h = (x * p[3] + y * p[4] + z * p[5]) * p[6]; h = h > 0 ? h : 0; h = h < 1 ? h : 1;
            x -= h * p[3]; y -= h * p[4]; z -= h * p[5]; o[k] = sqrtf(x * x + y * y + z * z) - (p[7] + h * p[8]); } } break;
        case DOT3: { const float *a = arg(ia, R, C, t0, n), *b = arg(ib, R, C, t1, n), *c = arg(ic, R, C, t2, n); const float* p = C + ~q[5];   // (P - t) . m
          for (int k = 0; k < n; k++) o[k] = (a[k] - p[0]) * p[3] + (b[k] - p[1]) * p[4] + (c[k] - p[2]) * p[5]; } break;
        case NOISE: noise(arg(ia, R, C, t0, n), arg(ib, R, C, t1, n), arg(ic, R, C, t2, n), o, n); break;
        case TAB2: { const float *a = arg(ia, R, C, t0, n), *b = arg(ib, R, C, t1, n); const Tab& t = tb[ic]; const float* p = C + ~q[5];       // l0 l1 ir res
          const __m256 mx0 = _mm256_set1_ps((float)(t.n0 - 2) + .999f), mx1 = _mm256_set1_ps((float)(t.n1 - 2) + .999f), Z = _mm256_setzero_ps(), one = _mm256_set1_ps(1.f);
          const __m256i st = _mm256_set1_epi32(t.n1);
          for (int k = 0; k < n; k += 8) {
            __m256 A = _mm256_mul_ps(_mm256_sub_ps(_mm256_loadu_ps(a + k), _mm256_set1_ps(p[0])), _mm256_set1_ps(p[2])), D = _mm256_mul_ps(_mm256_sub_ps(_mm256_loadu_ps(b + k), _mm256_set1_ps(p[1])), _mm256_set1_ps(p[2]));
            __m256 ca = _mm256_min_ps(_mm256_max_ps(A, Z), mx0), cb = _mm256_min_ps(_mm256_max_ps(D, Z), mx1);
            __m256i i = _mm256_cvttps_epi32(ca), j = _mm256_cvttps_epi32(cb), w = _mm256_add_epi32(_mm256_mullo_epi32(i, st), j), w1 = _mm256_add_epi32(w, st);
            __m256 fa = _mm256_sub_ps(ca, _mm256_cvtepi32_ps(i)), fb = _mm256_sub_ps(cb, _mm256_cvtepi32_ps(j)), ga = _mm256_sub_ps(one, fa), gb = _mm256_sub_ps(one, fb);
            __m256 v0 = _mm256_add_ps(_mm256_mul_ps(_mm256_i32gather_ps(t.t, w, 4), ga), _mm256_mul_ps(_mm256_i32gather_ps(t.t, w1, 4), fa));
            __m256 v1 = _mm256_add_ps(_mm256_mul_ps(_mm256_i32gather_ps(t.t + 1, w, 4), ga), _mm256_mul_ps(_mm256_i32gather_ps(t.t + 1, w1, 4), fa));
            __m256 e = _mm256_sub_ps(A, ca), f = _mm256_sub_ps(D, cb);
            __m256 r = _mm256_add_ps(_mm256_mul_ps(v0, gb), _mm256_mul_ps(v1, fb));
            _mm256_storeu_ps(o + k, _mm256_add_ps(r, _mm256_mul_ps(_mm256_sqrt_ps(_mm256_add_ps(_mm256_mul_ps(e, e), _mm256_mul_ps(f, f))), _mm256_set1_ps(p[3]))));
          } } break;
        case INTERP: { const float* a = R[ia]; const Tab& t = tb[ic]; const float *xs = t.t, *ys = t.t2; const int m = t.n0;                    // like np.interp
          int g = 0;
          for (int k = 0; k < n; k++) { float x = a[k];
            if (!(x > xs[0])) { o[k] = ys[0]; continue; }
            if (x >= xs[m - 1]) { o[k] = ys[m - 1]; continue; }
            if (!(xs[g] <= x && x < xs[g + 1])) { int lo = 0, hi = m - 1; while (hi - lo > 1) { int c = (lo + hi) >> 1; if (xs[c] <= x) lo = c; else hi = c; } g = lo; }
            o[k] = ys[g] + (ys[g + 1] - ys[g]) * ((x - xs[g]) / (xs[g + 1] - xs[g])); } } break;
      }
    }
    memcpy(out + s, R[ret], (N - s < B ? N - s : B) * 4);
  }
  _mm_free(R);
}
