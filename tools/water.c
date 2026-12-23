// Ray-traced night water that loops perfectly. Built and called by build_film.py.
// env: float RGB sky of size EW x EH, horizon on its last row, centred on the frame.
#include <stdio.h>
#include <stdlib.h>
#include <math.h>
#define TAU 6.28318530718f
int main(int c, char **v) {
    int W = atoi(v[2]), H = atoi(v[3]), hor = atoi(v[4]), EW = atoi(v[5]), EH = atoi(v[6]);
    int F = atoi(v[7]), only = atoi(v[8]); float T = atof(v[9]), rough = atof(v[10]);
    float *env = malloc(sizeof(float) * 3 * EW * EH);
    FILE *f = fopen(v[1], "rb"); if (!f || fread(env, 12, (size_t)EW * EH, f) != (size_t)EW * EH) return 1; fclose(f);
    enum { N = 72 }; float kx[N], kz[N], a[N], w[N], ph[N], kk[N];
    srand(11);
    for (int i = 0; i < N; i++) {
        float u = (i + .5f) / N, lam = 7.0f * powf(.05f, u);             // 7 m down to 35 cm
        float r1 = rand() / (float)RAND_MAX, r2 = rand() / (float)RAND_MAX;
        float th = (r1 - .5f) * 2.5f, k = TAU / lam;                     // mostly rolling toward the viewer
        kx[i] = k * sinf(th); kz[i] = k * cosf(th); kk[i] = k; ph[i] = r2 * TAU;
        w[i] = TAU * fmaxf(1, roundf(sqrtf(9.81f * k) * .34f * T / TAU)) / T;   // slowed, whole cycles per loop
        a[i] = rough / sqrtf(N);                                         // equal slope per octave: 1/f surface
    }
    float fl = W * .95f, cam = 1.5f; int WH = H - hor; const int S = 3;
    unsigned char *out = malloc(3 * W * WH);
    for (int fr = 0; fr < F; fr++) {
        if (only >= 0 && fr != only) continue;
        float t = T * fr / F;
        #pragma omp parallel for schedule(dynamic, 4)
        for (int y = 0; y < WH; y++) for (int x = 0; x < W; x++) {
            float acc[3] = {0, 0, 0};
            for (int s = 0; s < S * S; s++) {
                float py = y + (s / S + .5f) / S, px = x - W * .5f + (s % S + .5f) / S;
                float z = fl * cam / (py + .6f), X = px * z / fl, fp = z * z / (fl * cam) * .33f;
                float sx = 0, sz = 0;
                #pragma omp simd reduction(+:sx,sz)
                for (int i = 0; i < N; i++) {
                    float q = kk[i] * fp * .5f, g = a[i] / (1 + q * q);
                    float cs = cosf(kx[i] * X + kz[i] * z + w[i] * t + ph[i]) * g;
                    sx += cs * kx[i] / kk[i]; sz += cs * kz[i] / kk[i];
                }
                float dx = px / fl, dy = -py / fl, dz = 1;                // view ray
                float nl = 1 / sqrtf(1 + sx * sx + sz * sz), nx = -sx * nl, ny = nl, nz = -sz * nl;
                float L = 1 / sqrtf(dx * dx + dy * dy + 1); dx *= L; dy *= L; dz *= L;
                float d = dx * nx + dy * ny + dz * nz; float ci = fmaxf(0, -d);
                float rx = dx - 2 * d * nx, ry = fabsf(dy - 2 * d * ny), rz = fmaxf(.05f, dz - 2 * d * nz);
                float ex = EW * .5f + fl * rx / rz, ey = EH - 1 - fl * ry / rz;
                ex = fminf(fmaxf(ex, 0), EW - 1.01f); ey = fminf(fmaxf(ey, 0), EH - 1.01f);
                int ix = ex, iy = ey; float ax = ex - ix, ay = ey - iy;
                if (ix > EW - 2) ix = EW - 2; if (iy > EH - 2) iy = EH - 2;
                float *p = env + 3 * (iy * EW + ix), *q = p + 3 * EW, m = 1 - ci;
                float fr5 = .02f + .98f * m * m * m * m * m;
                const float deep[3] = {.006f, .022f, .034f};
                for (int j = 0; j < 3; j++) {
                    float e = (p[j] * (1 - ax) + p[j + 3] * ax) * (1 - ay) + (q[j] * (1 - ax) + q[j + 3] * ax) * ay;
                    acc[j] += e * fr5 + deep[j] * (1 - fr5);
                }
            }
            for (int j = 0; j < 3; j++) {
                float e = acc[j] / (S * S); e = 1 - expf(-e * 1.25f);
                out[3 * (y * W + x) + j] = 255 * powf(e, 1 / 2.2f) + .5f;
            }
        }
        fwrite(out, 3, W * WH, stdout);
    }
    return 0;
}
