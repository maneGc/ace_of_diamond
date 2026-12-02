/*
 * rng.c — Números aleatorios: uniforme U(0,1), normal N(0,1) y Gamma(k, 1).
 *
 * Generador: congruencial lineal (LCG), el más sencillo que existe. En cada paso
 *            el estado se multiplica por A y se le suma C:
 *                estado = estado · A + C
 *            Con enteros de 64 bits el resultado "da la vuelta" solo (módulo 2^64).
 *            A y C son las constantes de Knuth (MMIX).
 * Semilla:   es el estado inicial. Con la misma semilla salen los mismos
 *            números, así la simulación se puede repetir exactamente.
 */
#include <math.h>
#include "aod.h"

#define LCG_A 6364136223846793005ULL
#define LCG_C 1442695040888963407ULL

void rng_seed(Rng *r, uint64_t seed) { r->estado = seed; }

/* U(0,1): avanza el estado y toma sus 53 bits de arriba (los de abajo son los más débiles) */
double rng_uniform(Rng *r)
{
    r->estado = r->estado * LCG_A + LCG_C;
    return (double)(r->estado >> 11) / 9007199254740992.0;      /* 2^53 */
}

/* N(0,1) por Box-Muller: con dos uniformes salen una distancia y un ángulo */
double rng_normal(Rng *r)
{
    double u = rng_uniform(r), v = rng_uniform(r);
    if (u < 1e-300) u = 1e-300;                        /* log(0) no existe */
    return sqrt(-2.0 * log(u)) * cos(6.283185307179586 * v);
}

/*
 * Gamma(k, 1) por el método de Marsaglia y Tsang (2000): se propone un valor con una normal
 * y se acepta o se rechaza. Sirve para sortear la Beta: si X ~ Gamma(α) e Y ~ Gamma(β),
 * entonces X / (X + Y) ~ Beta(α, β).
 */
double rng_gamma(Rng *r, double k)
{
    if (k < 1.0) return rng_gamma(r, k + 1.0) * pow(rng_uniform(r), 1.0 / k);
    const double d = k - 1.0 / 3.0, c = 1.0 / sqrt(9.0 * d);
    for (;;) {
        double x, v;
        do { x = rng_normal(r); v = 1.0 + c * x; } while (v <= 0.0);
        v = v * v * v;
        const double u = rng_uniform(r);
        if (u < 1.0 - 0.0331 * x * x * x * x) return d * v;
        if (log(u) < 0.5 * x * x + d * (1.0 - v + log(v))) return d * v;
    }
}
