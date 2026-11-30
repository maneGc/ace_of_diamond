"""
graficar_simulacion.py — Grafica las temporadas simuladas por engine/src/experimentos/simular.c.
Con varios CSV (por ejemplo, la misma temporada con la capa 0 y con la capa 1) dibuja la misma
gráfica para cada uno, lado a lado y con los mismos ejes.

Uso:  python experimentos/graficar_simulacion.py experimentos/capa1/bondb001_2001.csv
      python experimentos/graficar_simulacion.py experimentos/capa0/bondb001_2001.csv experimentos/capa1/bondb001_2001.csv
"""
import csv
import sys

import matplotlib.pyplot as plt

rutas = sys.argv[1:]


def uno_en(p, n):
    """El p-value dicho en palabras: 1 de cada N temporadas."""
    if p == 0:
        return f"menos de 1 de cada {n:,} temporadas".replace(",", " ")
    if p >= 0.5:
        return f"{round(100 * p)} de cada 100 temporadas"
    return f"1 de cada {round(1 / p):,} temporadas".replace(",", " ")


alto = 0                      # la barra más alta de todas, para dejar espacio a la leyenda
fig, ejes = plt.subplots(1, len(rutas), figsize=(7 * len(rutas), 5), sharex=True, sharey=True, squeeze=False)
for eje, ruta in zip(ejes[0], rutas):
    filas = list(csv.DictReader(open(ruta, encoding="utf-8")))
    hr = [int(r["hr"]) for r in filas]
    temporadas = [int(r["temporadas"]) for r in filas]
    n = sum(temporadas)
    media = sum(k * c for k, c in zip(hr, temporadas)) / n
    f0 = filas[0]

    alto = max(alto, max(temporadas) / n)
    eje.bar(hr, [c / n for c in temporadas], color="#D86A3C")
    eje.axvline(media, color="black", label=f"promedio {media:.1f} HR")
    real = int(f0["real"])
    if real >= 0:              # comparar con lo que de verdad pasó
        p_value = sum(c for k, c in zip(hr, temporadas) if k >= real) / n
        eje.axvline(real, color="#1F5FA8", linestyle="--", label=f"real {real} HR · p-value = {p_value:.2e}\n(pasa {uno_en(p_value, n)})")
        print(f"{f0['jugador']} {f0['temporada']}: pegó {real} HR y el modelo esperaba {media:.1f}. "
              f"p-value = {p_value:.2e}: pasa {uno_en(p_value, n)}.")
    eje.set_title(f"Capa {f0['capa']} · {f0['jugador']} {f0['temporada']} · θ = {100 * float(f0['theta']):.2f} % · {f0['pa']} turnos")
    eje.set_xlabel("HR en la temporada")
    eje.set_ylabel("proporción de temporadas")
    eje.legend(loc="upper center")

ejes[0][0].set_ylim(0, alto * 1.45)     # los ejes comparten la escala vertical
plt.tight_layout()
plt.show()                     # abre la gráfica en una ventana; no guarda nada
