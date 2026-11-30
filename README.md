# Ace of Diamond

**Autor:** Emmanuel Gutierrez Cruz

**Materia:** Modelado y Simulación

**Universidad:** ENES Morelia

**Contacto:** emmanuelgc241@gmail.com

Simulador estocástico en C que mide **qué tan inusual fue una temporada histórica de jonrones** en la MLB. Para cada temporada simula un millón de temporadas posibles del jugador con el método de Monte Carlo y compara lo que de verdad pegó contra esa distribución.

<p align="center"><img src="docs/graficas/iconicas_campanas.png" alt="Temporadas simuladas de 15 temporadas icónicas contra los jonrones reales" width="900"></p>

*Cada campana muestra lo que el modelo esperaba de una temporada icónica; la línea azul es lo que de verdad pasó. Cuanto más a la derecha de la campana, más anómala fue.*

## Contenido

1. [La pregunta](#la-pregunta)
2. [El modelo, capa por capa](#el-modelo-capa-por-capa)
3. [¿Cada capa acerca el modelo a la realidad?](#cada-capa-acerca-el-modelo-a-la-realidad)
4. [Resultado: las temporadas icónicas](#resultado-las-temporadas-icónicas)
5. [Cómo ejecutarlo](#cómo-ejecutarlo) · [Linux](#linux) · [Windows](#windows)
6. [Cómo usar el modelo, paso a paso](#cómo-usar-el-modelo-paso-a-paso)
7. [Problemas comunes](#problemas-comunes)
8. [Estructura del repositorio](#estructura-del-repositorio)
9. [Datos y créditos](#datos-y-créditos)

## La pregunta

¿Qué tan inusual fue una temporada como la de Barry Bonds en 2001 (73 HR) o la de Aaron Judge en 2022 (62 HR)? ¿Era de esperarse por lo que ya habían hecho, o fue una anomalía estadística?

Para responderlo, el modelo estima el talento del jugador **solo con lo que se sabía antes** (sus tres temporadas anteriores y la liga), simula 1 000 000 de temporadas con ese talento y calcula el **p-value**: la proporción de temporadas simuladas que llegaron a los jonrones que de verdad pegó.

```math
p = \frac{\text{temporadas simuladas con } HR \ge HR_{\text{real}}}{N}, \qquad N = 10^6
```

## El modelo, capa por capa

El modelo se construyó por capas. Cada capa agrega una sola idea a la anterior y se probó contra la realidad antes de pasar a la siguiente. Cada una vive en su propia rama del repositorio.

| Capa | Rama | Qué agrega | Pregunta que responde |
| --- | --- | --- | --- |
| 0 | `capa-0-tasa-cruda` | θ = jonrones ÷ turnos de las 3 temporadas anteriores | ¿Basta con su propio promedio? |
| 1 | `capa-1-pesos` | la temporada más reciente pesa más (1, 0.8, 0.6) | ¿Lo reciente dice más? |
| 2 | `capa-2-beta` | el jugador se mezcla con la liga y su talento es incierto (Beta) | ¿Cuánto hay que creerle a pocos datos? |
| 3 | `capa-3-epoca` | cada temporada se traduce al ambiente de jonrones del año | ¿Importa en qué época jugó? |
| 4 | `capa-4-estadio` | y a los estadios donde bateó ese año | ¿Importa dónde jugó? |

**El turno al bate.** Cada turno es un ensayo de Bernoulli: es jonrón con probabilidad θ. Una temporada es la suma de sus turnos (PA):

```math
HR = \sum_{j=1}^{PA} Y_j, \qquad Y_j \sim \text{Bernoulli}(\theta)
```

En C, cada turno es un número aleatorio $`u \sim U(0,1)`$: es jonrón si $`u < \theta`$. Los números salen del generador `xoshiro256**`, escrito en el proyecto, así que con la misma semilla dan exactamente lo mismo en Linux y en Windows.

**Capa 0 · tasa cruda.** El talento es su tasa de jonrones en las tres temporadas anteriores $`t-1, t-2, t-3`$:

```math
\theta = \frac{\sum_k HR_k}{\sum_k PA_k}
```

**Capa 1 · pesos.** La temporada más reciente cuenta más, con $`w_k = 1,\ 0.8,\ 0.6`$:

```math
\theta = \frac{\sum_k w_k\, HR_k}{\sum_k w_k\, PA_k}
```

**Capa 2 · Beta (Bayes empírico).** Con pocos turnos la tasa sale absurda (15 turnos y 3 jonrones dan θ = 20 %). Por eso el jugador se mezcla con la liga: los regulares (300+ turnos) de $`t-3`$ a $`t-1`$ se resumen en una distribución Beta por el método de momentos. Su varianza observada se separa en talento y suerte:

```math
s^2 = v + m(1-m)\,\overline{\tfrac{1}{PA}}, \qquad n_0 = \frac{m(1-m)}{v} - 1, \qquad \alpha_0 = m\,n_0, \quad \beta_0 = (1-m)\,n_0
```

La liga cuenta como $`n_0`$ turnos imaginarios (unos 120) y se le suman los del jugador:

```math
\alpha = \alpha_0 + \sum_k w_k\, HR^*_k, \qquad \beta = \beta_0 + \sum_k w_k\,(PA_k - HR^*_k), \qquad \theta \sim \text{Beta}(\alpha, \beta)
```

Además, el talento deja de ser un número fijo: **en cada temporada simulada se sortea un θ distinto** de esa Beta (con dos Gamma, $`\theta = X/(X+Y)`$). Así la simulación incluye la duda sobre el talento, no solo la suerte de los turnos.

**Capa 3 · época.** No todos los años la liga pega igual. Cada temporada pasada se traduce al ambiente $`\lambda`$ (HR/PA de toda su liga) del año analizado, en escala logit, para que la tasa siga entre 0 y 1:

```math
HR^*_k = PA_k \cdot \text{expit}\!\left(\text{logit}\,\frac{HR_k}{PA_k} - \text{logit}\,\lambda_k + \text{logit}\,\lambda_t\right)
```

**Capa 4 · estadio.** Además se quitan los estadios donde bateó esa temporada y se ponen los del año analizado:

```math
\text{logit}\,\frac{HR^*_k}{PA_k} = \text{logit}\,\frac{HR_k}{PA_k} - \text{logit}\,\lambda_k + \text{logit}\,\lambda_t - \text{parque}_k + \text{parque}_t
```

El factor de cada estadio divide los jonrones por turno en los juegos que el equipo local juega en casa entre los de sus juegos de visitante (así se cancela la calidad del equipo). Se suman la temporada y sus vecinas (±1) y se encoge hacia 1 con 3 000 turnos imaginarios. $`\text{parque}`$ es el promedio, sobre los turnos del jugador, del logaritmo del factor de cada estadio donde bateó. La liga del prior se traduce igual, para que jugador y liga estén en el mismo ambiente.

## ¿Cada capa acerca el modelo a la realidad?

Para probarlo, `comparar.c` toma **las 7 144 temporadas de regulares** (300+ turnos) de 1998 a 2025, sin 2020. Para cada una calcula el talento solo con lo anterior, simula 2 000 temporadas y revisa si los jonrones reales cayeron dentro del **rango del 80 %** (del percentil 10 al 90). Si el modelo es honesto, el 80 % de las temporadas reales debe caer dentro.

| Capa | Error promedio | Dentro del rango del 80 % | Abajo / arriba | ¿Aporta? |
| --- | --- | --- | --- | --- |
| 0 · tasa cruda | 4.96 HR | 62.6 % | 16.2 % / 21.3 % | base |
| 1 · pesos | 4.94 HR | 62.7 % | 16.2 % / 21.1 % | muy poco |
| 2 · Beta | 4.58 HR | 75.7 % | 11.7 % / 12.6 % | **mucho** |
| 3 · época | 4.46 HR | 77.0 % | 11.5 % / 11.5 % | sí, sobre todo en años de pelota "viva" o "muerta" |
| 4 · estadio | 4.44 HR | 77.1 % | 11.3 % / 11.6 % | en quienes cambian de estadio (4.21 → 4.06 HR) |
| ideal | lo más bajo | 80 % | 10 % / 10 % | |

<p align="center"><img src="docs/graficas/comparar_capa4.png" alt="Modelo completo: esperado contra real y dónde cae lo real" width="860"></p>

*El modelo completo (capa 4). Izquierda: cada punto es una temporada, lo esperado contra lo real; la línea punteada es el acierto perfecto. Derecha: dónde cayó lo real respecto al rango del 80 %; las barras grises son lo ideal (10 % · 80 % · 10 %).*

Aun sabiendo el talento exacto, la pura suerte de los turnos deja un error de unos 3.1 HR. Lo que queda entre 4.44 y 3.1 es del propio jugador (lesiones, cambios en su swing, rachas), que ninguna de estas variables captura.

## Resultado: las temporadas icónicas

`iconicas.c` analiza las 13 temporadas de 57 o más HR entre 1998 y 2025, más Ohtani 2024 (el 50-50) y José Bautista 2010, con 1 000 000 de temporadas simuladas por capa.

| Temporada | HR | Esperaba (capa 4) | Rango del 80 % | p-value | Qué tan raro |
| --- | --- | --- | --- | --- | --- |
| José Bautista 2010 | 54 | 20.8 | 14 a 28 | 1.0 × 10⁻⁶ | 1 en un millón |
| Luis Gonzalez 2001 | 57 | 29.1 | 21 a 37 | 8.6 × 10⁻⁵ | 1 en 11 600 |
| Aaron Judge 2022 | 62 | 33.8 | 25 a 43 | 3.0 × 10⁻⁴ | 1 en 3 300 |
| Barry Bonds 2001 | 73 | 43.9 | 34 a 54 | 3.7 × 10⁻⁴ | 1 en 2 700 |
| Sammy Sosa 1998 | 66 | 43.1 | 34 a 53 | 3.5 × 10⁻³ | 1 en 290 |
| Cal Raleigh 2025 | 60 | 38.7 | 30 a 48 | 4.5 × 10⁻³ | 1 en 225 |
| Mark McGwire 1998 | 70 | 54.5 | 44 a 66 | 4.5 × 10⁻² | 1 en 22 |
| Ryan Howard 2006 | 58 | 42.2 | 30 a 55 | 6.6 × 10⁻² | 1 en 15 |
| Shohei Ohtani 2024 | 54 | 44.8 | 35 a 55 | 0.13 | 1 en 8 |
| Alex Rodriguez 2002 | 57 | 47.8 | 38 a 58 | 0.14 | 1 en 7 |
| Sammy Sosa 1999 | 63 | 53.6 | 43 a 65 | 0.14 | 1 en 7 |
| Giancarlo Stanton 2017 | 59 | 51.6 | 41 a 63 | 0.21 | 1 en 5 |
| Aaron Judge 2024 | 58 | 51.3 | 41 a 62 | 0.22 | 1 en 5 |
| Sammy Sosa 2001 | 64 | 58.5 | 48 a 70 | 0.28 | 1 en 4 |
| Mark McGwire 1999 | 65 | 65.6 | 54 a 77 | 0.54 | 1 en 2 |

<p align="center"><img src="docs/graficas/iconicas_ranking.png" alt="Ranking de anomalías con el modelo completo" width="760"></p>

*Con el modelo completo. La línea punteada es 1 en 7 144: las temporadas a su derecha son más raras de lo que se esperaría ver una sola vez entre todas las temporadas de regulares analizadas.*

**Lo que se concluye:**

1. **La anomalía no es la cantidad de jonrones, sino el salto respecto a lo esperado.** McGwire 1998 (70 HR) es apenas 1 en 22, porque ya había pegado 58 en 1997. Bautista (54) y Gonzalez (57), que venían de 13 y de unos 30, son los más anómalos.
2. **Las más anómalas:** Bautista 2010, Gonzalez 2001, Judge 2022 y Bonds 2001. Las cuatro son más raras que 1 en 7 144, el número de temporadas de regulares analizadas: el modelo esperaría ver menos de una así en todo 1998–2025.
3. **Las capas cambian el veredicto.** Judge 2022 pasa de 1 en 120 (capa 2) a 1 en 3 300 con época y estadio, porque pegó 62 en un año de pelota "muerta". Bonds 2001 baja a 1 en 470 con la época y vuelve a subir a 1 en 2 700 con el estadio, porque Pacific Bell Park quitaba 12 % de jonrones.
4. **Advertencia:** entre 7 144 temporadas, por pura suerte se esperarían 2 o 3 con p ≈ 4 × 10⁻⁴. Un p-value chico dice que la temporada es muy inusual para el modelo, no que sea imposible ni que pruebe una causa.

## Cómo ejecutarlo

El motor está en C (sin librerías externas) y las gráficas en Python. **Los datos ya vienen en el repositorio** (`data/inputs/`, 1.1 MB), así que no hace falta descargar nada más.

| Necesitas | Para qué | Linux (Ubuntu/Debian) | Windows |
| --- | --- | --- | --- |
| `gcc` (C11) | compilar el motor | `sudo apt install gcc` | [MSYS2](https://www.msys2.org) con el paquete `mingw-w64-ucrt-x86_64-gcc` |
| una terminal bash | correr los comandos | la de siempre | Git Bash ([Git for Windows](https://git-scm.com/download/win)) |
| Python 3 + matplotlib | solo para las gráficas | `sudo apt install python3 python3-venv python3-tk` | [python.org](https://www.python.org/downloads/) (marca *Add python.exe to PATH*) |

> **Importante:** todos los comandos se corren **desde la carpeta del repositorio** (`ace_of_diamond/`). Los programas buscan ahí `data/inputs/` y escriben en `experimentos/`.

### Linux

**1. Descargar**

```bash
git clone https://github.com/maneGc/ace_of_diamond.git
```

```bash
cd ace_of_diamond
```

**2. Compilar los cuatro programas** (una sola vez; cada uno tiene su propio `main`, por eso son cuatro comandos)

```bash
gcc -std=c11 -O2 -Iengine/include engine/src/data.c engine/src/prior.c engine/src/talent.c engine/src/demo/demo.c -lm -o demo
```

```bash
gcc -std=c11 -O2 -Iengine/include engine/src/data.c engine/src/prior.c engine/src/talent.c engine/src/rng.c engine/src/simulacion.c engine/src/experimentos/simular.c -lm -o simular
```

```bash
gcc -std=c11 -O2 -Iengine/include engine/src/data.c engine/src/prior.c engine/src/talent.c engine/src/rng.c engine/src/simulacion.c engine/src/experimentos/comparar.c -lm -o comparar
```

```bash
gcc -std=c11 -O2 -Iengine/include engine/src/data.c engine/src/prior.c engine/src/talent.c engine/src/rng.c engine/src/simulacion.c engine/src/experimentos/iconicas.c -lm -o iconicas
```

<p align="center"><img src="docs/gif/linux_compilar.gif" alt="Compilar en Linux" width="760"></p>

**3. Preparar Python para las gráficas** (una sola vez)

```bash
python3 -m venv .venv
```

```bash
source .venv/bin/activate
```

```bash
pip install -r requirements.txt
```

Listo: sigue con [Cómo usar el modelo](#cómo-usar-el-modelo-paso-a-paso). En Linux, los scripts de Python se llaman con `python3` (o `python` si activaste `.venv`).

### Windows

**Opción rápida: doble clic en `demo.bat`.** Compila la demo la primera vez (busca `gcc` en `C:\msys64\ucrt64\bin`) y te pregunta el jugador y la temporada. Enter acepta lo que está entre paréntesis y `q` sale.

<p align="center"><img src="docs/gif/windows_demo_bat.gif" alt="Doble clic en demo.bat" width="760"></p>

**Todo el proyecto, con Git Bash.** Los comandos son **los mismos que en Linux**; solo cambian dos cosas:

1. Para que Git Bash encuentre el `gcc` de MSYS2 (si `gcc --version` no responde):

   ```bash
   export PATH="/c/msys64/ucrt64/bin:$PATH"
   ```

2. Python se llama `python` (o `py`) y el entorno se activa desde `Scripts`:

   ```bash
   python -m venv .venv
   ```

   ```bash
   source .venv/Scripts/activate
   ```

   ```bash
   pip install -r requirements.txt
   ```

`gcc` de MSYS2 agrega `.exe` solo (`-o simular` crea `simular.exe`) y Git Bash lo ejecuta igual con `./simular`. En PowerShell o cmd se escribe `.\simular.exe "Barry Bonds" 2001`.

<p align="center"><img src="docs/gif/windows_gitbash.gif" alt="Compilar, simular y graficar en Git Bash" width="760"></p>

Como el generador de números aleatorios está escrito en el proyecto, **Windows y Linux dan exactamente los mismos resultados** con la misma semilla.

## Cómo usar el modelo, paso a paso

| Paso | Programa | Qué hace | Tarda | Escribe | Se visualiza con |
| --- | --- | --- | --- | --- | --- |
| 1 | `./demo` | calcula el talento θ de un jugador, paso a paso | instantáneo | nada | la terminal |
| 2 | `./simular` | 1 000 000 de temporadas de un jugador | ~2 s | `experimentos/capaN/<id>_<año>.csv` | `graficar_simulacion.py` |
| 3 | `./comparar` | las 7 144 temporadas, capas 0 a 4, contra la realidad | ~1.5 min | `experimentos/capa4/comparacion.csv` | `comparar_capas.py` |
| 4 | `./iconicas` | las 15 temporadas icónicas, 1 000 000 de simulaciones por capa | ~2 min | `experimentos/iconicas/*.csv` | `graficar_iconicas.py` |

Los scripts de Python **abren ventanas** con las gráficas y no guardan archivos. Cierra la ventana para volver a la terminal.

### 1. El talento de un jugador: `demo`

```bash
./demo "Barry Bonds" 2001
```

Muestra cada paso del modelo con números: sus temporadas anteriores traducidas a la época y a sus estadios (HR*), la tasa con pesos, la Beta de la liga y la mezcla jugador + liga. Sin argumentos (`./demo`) pregunta el jugador y la temporada; acepta nombre, apellido o id de Retrosheet, con o sin acentos (`acuña`, `judge`, `bondb001`).

<p align="center"><img src="docs/gif/linux_demo.gif" alt="La demo con Barry Bonds 2001" width="760"></p>

### 2. Simular un jugador: `simular` + `graficar_simulacion.py`

```bash
./simular "Barry Bonds" 2001
```

Calcula el talento con el modelo completo (capa 4), simula 1 000 000 de temporadas con los 664 turnos que tuvo y guarda el histograma en `experimentos/capa4/bondb001_2001.csv`. Para ver la campana:

```bash
python3 experimentos/graficar_simulacion.py experimentos/capa4/bondb001_2001.csv
```

<p align="center"><img src="docs/gif/linux_simular.gif" alt="Simular y graficar" width="760"></p>

<p align="center"><img src="docs/graficas/simulacion_bonds_2001.png" alt="Bonds 2001 con el modelo completo" width="560"></p>

*Las 1 000 000 de temporadas simuladas de Bonds 2001. Esperaba 43.9 HR (línea negra); pegó 73 (línea azul). Solo 372 de un millón llegaron a 73 o más: p = 3.72 × 10⁻⁴.*

### 3. Probar el modelo contra la realidad: `comparar` + `comparar_capas.py`

```bash
./comparar
```

```bash
python3 experimentos/comparar_capas.py
```

`comparar` evalúa las 7 144 temporadas con todas las capas a la vez, así que la tabla que imprime trae una fila por capa (la de [arriba](#cada-capa-acerca-el-modelo-a-la-realidad)). La última fila es el modelo completo: 4.44 HR de error y 77.1 % dentro del rango del 80 %. La ventana dibuja una columna por capa (arriba esperado contra real, abajo dónde cae lo real); la última es el modelo completo, la que se ve en la sección de resultados.

<p align="center"><img src="docs/gif/linux_comparar.gif" alt="Comparar las capas contra la realidad" width="760"></p>

### 4. Las temporadas icónicas: `iconicas` + `graficar_iconicas.py`

```bash
./iconicas
```

```bash
python3 experimentos/graficar_iconicas.py
```

Imprime el p-value de cada temporada (la última columna es el modelo completo) y abre tres ventanas. Las dos del modelo completo son el ranking "1 en N" y las campanas de las 15 temporadas, que son las gráficas de la [sección de resultados](#resultado-las-temporadas-icónicas); la tercera compara el p-value entre capas.

<p align="center"><img src="docs/gif/linux_iconicas.gif" alt="Las temporadas icónicas" width="760"></p>

> Las animaciones de terminal reproducen la salida real de los programas. Las de Windows son una recreación con esa misma salida, que es idéntica en los dos sistemas.

## Problemas comunes

| Mensaje | Causa | Solución |
| --- | --- | --- |
| `engine/src/data.c: No such file or directory` | estás en otra carpeta | `cd` a la carpeta `ace_of_diamond/` |
| `ctype.h` o `math.h: No such file or directory` | a `gcc` le faltan las cabeceras de C | Linux/WSL: `sudo apt install build-essential` |
| `engine/src/demo/demo.c: No such file` (y ves `main.c`, `montecarlo.c`) | es una copia vieja del proyecto | vuelve a clonar: `git clone https://github.com/maneGc/ace_of_diamond.git` |
| `FileNotFoundError: experimentos/capa4/bondb001_2001.csv` | falta correr el programa que crea el CSV | primero `./simular "Barry Bonds" 2001` y después el script de Python |
| `undefined reference to 'log'` (o `sqrt`, `exp`) | falta la librería matemática | agrega `-lm` al final del comando |
| `undefined reference to 'prior_estimate'` (u otra función) | falta un `.c` en el comando | copia el comando completo de arriba |
| `gcc: command not found` (Windows) | Git Bash no ve el `gcc` de MSYS2 | `export PATH="/c/msys64/ucrt64/bin:$PATH"` |
| `python: command not found` (Windows) | Python no está en el PATH | usa `py`, o reinstala marcando *Add python.exe to PATH* |
| `UserWarning: FigureCanvasAgg is non-interactive, and thus cannot be shown` (no se abre la gráfica) | a Python le falta `tkinter` | Linux: `sudo apt install python3-tk` y recrea `.venv` (en WSL hace falta WSLg para que salgan las ventanas) |
| `ModuleNotFoundError: No module named 'matplotlib'` | falta matplotlib o no activaste `.venv` | activa `.venv` y `pip install -r requirements.txt` |
| `No pude escribir experimentos/...` | falta la carpeta de salida | corre desde la raíz del repositorio (las carpetas vienen en git) |
| `KeyError: 'capa'` en Python | un ejecutable viejo escribió un CSV con otro formato | vuelve a compilar y a correr el programa |
| `θ` se ve como `╬©` | consola de Windows sin UTF-8 | usa Git Bash o `demo.bat` (los programas ya activan UTF-8) |

## Estructura del repositorio

```
ace_of_diamond/
├── engine/                     motor en C
│   ├── include/aod.h           tipos y funciones compartidas
│   └── src/
│       ├── data.c              lee los CSV; λ de cada liga; logit y expit
│       ├── prior.c             la Beta de la liga (método de momentos)
│       ├── talent.c            el talento θ, capas 0 a 4
│       ├── rng.c               xoshiro256**: uniforme, normal y Gamma
│       ├── simulacion.c        Monte Carlo: θ fijo o θ ~ Beta en cada temporada
│       ├── demo/demo.c         el talento paso a paso, en la terminal
│       └── experimentos/       simular.c · comparar.c · iconicas.c
├── experimentos/               scripts de Python para graficar (y los CSV que escribe C)
├── data/inputs/                player_seasons.csv · league_seasons.csv · players.csv
├── etl/                        de los datos de Retrosheet a data/inputs/ (opcional)
├── docs/                       GIF y gráficas de este README
└── demo.bat                    la demo con doble clic en Windows
```

**Regenerar los datos (opcional).** `data/inputs/` ya viene listo. Para reconstruirlo desde Retrosheet hacen falta unos 1.1 GB libres (≈ 400 MB de descargas y ≈ 650 MB de base de datos SQLite) y unos minutos. Primero se descargan los datos y se arma `data/aod.sqlite`:

```bash
python3 etl/run_all.py
```

Después se exportan los tres CSV que lee el motor en C:

```bash
python3 etl/export_inputs.py
```

## Datos y créditos

Datos públicos de **Retrosheet** (cada jugada de cada partido de la MLB, 1995–2025) y del **Chadwick Baseball Bureau Register** (IDs y fechas de nacimiento).

*The information used here was obtained free of charge from and is copyrighted by Retrosheet. Interested parties may contact Retrosheet at "[www.retrosheet.org](https://www.retrosheet.org)".*

Licencia del código: GPL v3 (ver `LICENSE`).
