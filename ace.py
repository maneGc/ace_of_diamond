#!/usr/bin/env python3
"""
ace.py — Ace of Diamond con un solo comando: compila, muestra el talento del jugador y abre la gráfica.

Para un jugador y una temporada hace, en orden:
  1. compila demo y simular (solo si hace falta)
  2. demo:    el talento θ del jugador, paso a paso
  3. simular: 1 000 000 de temporadas con el modelo completo (capa 4)
  4. abre la gráfica de esas temporadas contra los jonrones que de verdad pegó

Uso:  python ace.py "Barry Bonds" 2001        un jugador y una temporada
      python ace.py judge 2022                apellido o id; sin acentos está bien
      python ace.py                           te pregunta el jugador y la temporada

En Windows también sirve el doble clic en ace.bat.
"""
import csv
import os
import shutil
import subprocess
import sys
import unicodedata
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
os.chdir(RAIZ)                                   # los programas buscan data/inputs y experimentos/ desde aquí
if hasattr(sys.stdout, "reconfigure"):           # θ y los acentos también en la consola de Windows
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
EXE = ".exe" if os.name == "nt" else ""
DEMO, SIMULAR = RAIZ / f"demo{EXE}", RAIZ / f"simular{EXE}"
I = ["-std=c11", "-O2", "-Iengine/include"]
MOD = ["engine/src/data.c", "engine/src/prior.c", "engine/src/talent.c"]
SIM = ["engine/src/rng.c", "engine/src/simulacion.c"]
PROGRAMAS = [(DEMO, MOD + ["engine/src/demo/demo.c"]), (SIMULAR, MOD + SIM + ["engine/src/experimentos/simular.c"])]


def salir(msg, codigo=1):
    print("\n" + msg)
    sys.exit(codigo)


def compilar():
    if os.name == "nt" and not shutil.which("gcc"):                     # MSYS2 en su ruta de siempre
        ruta = r"C:\msys64\ucrt64\bin"
        if Path(ruta).exists():
            os.environ["PATH"] = ruta + os.pathsep + os.environ["PATH"]
    for exe, fuentes in PROGRAMAS:
        if exe.exists() and exe.stat().st_mtime >= max(Path(f).stat().st_mtime for f in fuentes + ["engine/include/aod.h"]):
            continue
        if not shutil.which("gcc"):
            salir("No encontré gcc. Instálalo (Linux: sudo apt install build-essential; Windows: MSYS2 con\n"
                  "mingw-w64-ucrt-x86_64-gcc) y vuelve a correr ace.py. Los pasos están en el README.")
        print(f"Compilando {exe.name} ...")
        r = subprocess.run(["gcc", *I, *fuentes, "-lm", "-o", str(exe)])
        if r.returncode:
            salir("La compilación falló. Revisa que estés en la carpeta del proyecto y que gcc esté completo.")


def sin_acentos(s):
    return "".join(c for c in unicodedata.normalize("NFD", s.lower()) if unicodedata.category(c) != "Mn")


def cargar_datos():
    jugadores, temporadas = {}, {}
    with open("data/inputs/players.csv", encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            jugadores[r["player_id"]] = f'{r["name_first"]} {r["name_last"]}'
    with open("data/inputs/player_seasons.csv", encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            temporadas.setdefault(r["player_id"], {})[int(r["season"])] = int(r["hr"])
    return jugadores, temporadas


def buscar(consulta, jugadores):
    q = sin_acentos(consulta.strip())
    exactos = [i for i, n in jugadores.items() if q in (i, sin_acentos(n))]
    return exactos or [i for i, n in jugadores.items() if q in sin_acentos(n)]


def elegir(consulta, anio, jugadores, temporadas, interactivo):
    """Devuelve el id del jugador. Si hay varios con ese nombre, usa el que jugó antes de esa temporada."""
    cand = buscar(consulta, jugadores)
    if not cand:
        return None, "No encontré a \"%s\". Prueba solo con el apellido." % consulta
    con_datos = [i for i in cand if any(anio - 3 <= s < anio for s in temporadas.get(i, {}))]
    if len(con_datos) == 1:
        return con_datos[0], None
    lista = con_datos or cand
    if len(lista) > 1 and interactivo:
        print("\nHay %d jugadores que coinciden:" % len(lista))
        for k, i in enumerate(lista[:20], 1):
            t = sorted(temporadas.get(i, {}))
            print(f"  {k}) {jugadores[i]}  (id {i}, jugó {t[0]}–{t[-1]})" if t else f"  {k}) {jugadores[i]}  (id {i})")
        r = input("Elige un número (Enter = cancelar): ").strip()
        return (lista[int(r) - 1], None) if r.isdigit() and 1 <= int(r) <= len(lista[:20]) else (None, "Cancelado.")
    if len(lista) > 1:
        return None, "Hay varios jugadores con ese nombre; usa el id (por ejemplo bautj002). Coinciden: " + ", ".join(lista[:6])
    return lista[0], None


def temporada_por_defecto(pid, temporadas):
    s = {a: hr for a, hr in temporadas.get(pid, {}).items() if a >= 1998}
    return max(s, key=lambda a: s[a]) if s else None


def graficar(csv_ruta):
    if subprocess.run([sys.executable, "-c", "import matplotlib"], capture_output=True).returncode:
        print("\nInstalando matplotlib (solo la primera vez) ...")
        subprocess.run([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"])
        if subprocess.run([sys.executable, "-c", "import matplotlib"], capture_output=True).returncode:
            print("\nNo pude instalar matplotlib. Instálalo con:  pip install -r requirements.txt\n"
                  "(en Linux, dentro de un entorno virtual: python3 -m venv .venv && source .venv/bin/activate)")
            return
    print("\nAbriendo la gráfica. Cierra la ventana para continuar.")
    subprocess.run([sys.executable, "experimentos/graficar_simulacion.py", csv_ruta])


def correr(pid, anio):
    r = subprocess.run([str(DEMO), pid, str(anio)])
    if r.returncode:
        return
    print("\n" + "─" * 70 + "\nSimulando 1 000 000 de temporadas ...")
    r = subprocess.run([str(SIMULAR), pid, str(anio)], capture_output=True)
    salida = r.stdout.decode("utf-8", errors="replace").strip()
    print(salida or r.stderr.decode("utf-8", errors="replace").strip())
    if r.returncode or "->" not in salida:
        return
    graficar(salida.rsplit("->", 1)[1].strip())


def main():
    compilar()
    jugadores, temporadas = cargar_datos()
    args = sys.argv[1:]
    if args:
        try:
            anio = int(args[1]) if len(args) > 1 else None
        except ValueError:
            salir("La temporada debe ser un año, por ejemplo: python ace.py \"Barry Bonds\" 2001")
        pid, error = elegir(args[0], anio or 2000, jugadores, temporadas, interactivo=sys.stdin.isatty())
        if not pid:
            salir(error)
        anio = anio or temporada_por_defecto(pid, temporadas)
        if not anio:
            salir("No hay temporadas de ese jugador desde 1998.")
        correr(pid, anio)
        return
    print("\nAce of Diamond · talento de un jugador, simulación y gráfica")
    while True:
        q = input("\nJugador (nombre, apellido o id · Enter = Barry Bonds · q = salir): ").strip() or "Barry Bonds"
        if q.lower() in ("q", "salir"):
            return
        pid, error = elegir(q, 2000, jugadores, temporadas, interactivo=True)
        if not pid:
            print("   " + error)
            continue
        defecto = temporada_por_defecto(pid, temporadas) or 2001
        t = input(f"Temporada ({jugadores[pid]} · 1998–2026 · Enter = {defecto}): ").strip()
        if t.lower() in ("q", "salir"):
            return
        if t and not t.isdigit():
            print("   Escribe un año entre 1998 y 2026.")
            continue
        anio = int(t) if t else defecto
        if pid in jugadores:                                    # con la temporada elegida, si había otro igual, ya no hay duda
            pid2, _ = elegir(pid, anio, jugadores, temporadas, interactivo=False)
            pid = pid2 or pid
        correr(pid, anio)


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print()
