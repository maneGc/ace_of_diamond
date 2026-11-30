"""
graficar_iconicas.py — ¿Qué tan anómalas fueron las temporadas icónicas? (CSV de engine/src/experimentos/iconicas.c)

Imprime una tabla y abre una ventana con el ranking de anomalías del modelo completo (la última capa),
como "1 en N": cuanto más larga la barra, más rara fue la temporada.

Uso:  python experimentos/graficar_iconicas.py
"""
import csv
import matplotlib.pyplot as plt

N_SIM = 1_000_000
N_TEMPORADAS = 7144            # temporadas de regulares analizadas en comparar.c (1998–2025)

res = list(csv.DictReader(open("experimentos/iconicas/resumen.csv", encoding="utf-8")))
ultima = max(r["capa"] for r in res)
temporadas = [(r["jugador"], r["temporada"]) for r in res if r["capa"] == ultima]
p = {(r["capa"], r["jugador"], r["temporada"]): max(float(r["pvalue"]), 0.5 / N_SIM) for r in res}   # 0 → "menos de 1 en N"
uno_en = lambda x: "menos de 1 en un millón" if x < 1 / N_SIM else f"1 en {round(1 / x):,}".replace(",", " ")

# ---- tabla
print(f"{'temporada':24s} {'HR':>3s} {'esperaba':>9s}  {'rango 80 %':>10s}  {'p-value':>9s}  {'qué tan raro':>24s}  {'veces esperadas en 7 144':>8s}")
orden = sorted(temporadas, key=lambda x: p[(ultima, *x)])
for j, t in orden:
    r = next(r for r in res if r["capa"] == ultima and r["jugador"] == j and r["temporada"] == t)
    x = p[(ultima, j, t)]
    print(f"{j + ' ' + t:24s} {r['real']:>3s} {float(r['media']):9.1f}  {r['p10']:>4s} a {r['p90']:>3s}  {x:9.1e}  {uno_en(x):>24s}  {N_TEMPORADAS * x:8.2f}")

# ---- ranking con el modelo completo
fig, eje = plt.subplots(figsize=(11, 7))
ys = list(range(len(orden)))[::-1]
vals = [1 / p[(ultima, j, t)] for j, t in orden]
eje.barh(ys, vals, color="#D86A3C")
for y, v, (j, t) in zip(ys, vals, orden):
    eje.text(v * 1.15, y, uno_en(1 / v), va="center", fontsize=9)
eje.axvline(N_TEMPORADAS, color="black", linestyle="--")
eje.text(N_TEMPORADAS * 1.1, -0.4, "1 en 7 144: tan raro como para esperar\nuna así entre todas las temporadas de regulares", fontsize=9, va="bottom")
eje.set_xscale("log")
eje.set_yticks(ys, [f"{j} {t}" for j, t in orden])
eje.set_xlabel("1 en N temporadas (escala logarítmica)")
eje.set_title(f"Ranking de anomalías con el modelo completo (capa {ultima})")
eje.set_xlim(1, N_SIM * 8)
eje.set_ylim(-1.2, len(orden) - 0.4)
fig.tight_layout()                                  # que no se corten los nombres
plt.show()                     # abre la gráfica en una ventana; no guarda nada
