# Ace of Diamond

**Autor:** Emmanuel Gutierrez Cruz

**Materia:** Modelado y Simulación

**Universidad:** ENES Morelia

**Contacto:** emmanuelgc241@gmail.com

**Uso de IA:** este proyecto se desarrolló con ayuda de [Claude](https://claude.ai) (Anthropic), un asistente de inteligencia artificial. Claude ayudó a escribir el código en C y en Python, los experimentos, la documentación y los materiales de estudio; el planteamiento del proyecto, sus decisiones y la revisión de los resultados fueron del autor.

Simulador estocástico en C que mide **qué tan inusual fue una temporada histórica de jonrones** en la MLB. Para cada temporada simula un millón de temporadas posibles del jugador con el método de Monte Carlo y compara lo que de verdad pegó contra esa distribución.

<p align="center"><img src="docs/graficas/simulacion_bonds_2001.png" alt="Temporadas simuladas de Barry Bonds 2001 contra sus 73 HR reales" width="640"></p>

*Un millón de temporadas simuladas de Barry Bonds en 2001. El modelo esperaba 43.9 HR (línea negra); pegó 73 (línea azul).*

## Contenido

1. [La pregunta](#la-pregunta)
2. [El modelo, capa por capa](#el-modelo-capa-por-capa)
3. [Temporadas para probar](#temporadas-para-probar)
4. [Cómo ejecutarlo](#cómo-ejecutarlo) · [Linux](#linux) · [Windows](#windows)
5. [Cómo usar el modelo, paso a paso](#cómo-usar-el-modelo-paso-a-paso)
6. [Problemas comunes](#problemas-comunes)
7. [Estructura del repositorio](#estructura-del-repositorio)
8. [Datos y créditos](#datos-y-créditos)

## La pregunta

¿Qué tan inusual fue una temporada como la de Barry Bonds en 2001 (73 HR) o la de Aaron Judge en 2022 (62 HR)? ¿Era de esperarse por lo que ya habían hecho, o fue una anomalía estadística?

Para responderlo, el modelo estima el talento del jugador **solo con lo que se sabía antes** (sus tres temporadas anteriores y la liga), simula 1 000 000 de temporadas con ese talento y calcula el **p-value**: la proporción de temporadas simuladas que llegaron a los jonrones que de verdad pegó.

```math
p = \frac{\text{temporadas simuladas con } HR \ge HR_{\text{real}}}{N}, \qquad N = 10^6
```

El p-value se lee mejor como **"1 de cada N temporadas"**: es 1 / p. Por ejemplo, p = 3.72 × 10⁻⁴ (372 de cada millón) significa que algo así pasa **1 de cada 2 688** temporadas. El programa lo muestra así al terminar la simulación.

## El modelo, capa por capa

El modelo se construyó por capas. Cada capa agrega una sola idea a la anterior. Cada una vive en su propia rama del repositorio.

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

## Temporadas para probar

Para ver cómo se comporta el modelo, pruébalo con tres tipos de jugadores: uno con datos muy malos, uno con datos promedio y varios con datos extremadamente buenos. Copia el comando que quieras y córrelo desde la carpeta del proyecto. `ace.py` compila lo que falte, muestra el talento del jugador, simula 1 000 000 de temporadas y abre la gráfica, todo seguido (en Windows usa `python` o `py` en lugar de `python3`, o el doble clic en `ace.bat`).

### 1. Un jugador con datos muy malos

| Jugador | Año | Comando con el nombre | Comando con el id | HR | Qué tan seguido pasa |
| --- | --- | --- | --- | --- | --- |
| Juan Pierre | 2007 | `python3 ace.py "Juan Pierre" 2007` | `python3 ace.py pierj002 2007` | 0 | 100 de cada 100 |

Pierre casi no pegaba jonrones: 0 en 729 turnos. El modelo calcula θ = 0.55 % por turno y espera unos **4 HR** (rango del 80 %: de 1 a 7). Su campana queda pegada al cero (esto pasa en 100 de cada 100 temporadas simuladas: es lo normal para él). Pegó 0, apenas por debajo del rango, porque no pegar ninguno es raro incluso para él: el modelo reconoce a un bateador que casi nunca conecta jonrones.

### 2. Un jugador con datos promedio

| Jugador | Año | Comando con el nombre | Comando con el id | HR | Qué tan seguido pasa |
| --- | --- | --- | --- | --- | --- |
| Bobby Abreu | 2008 | `python3 ace.py "Bobby Abreu" 2008` | `python3 ace.py abreb001 2008` | 20 | 1 de cada 4 |

Abreu era un bateador de poder promedio. El modelo calcula θ = 2.44 % y espera unos **17 HR** (rango del 80 %: de 11 a 23); pegó 20, justo en medio de la campana: eso pasa en 1 de cada 4 temporadas simuladas. Es el caso normal: el modelo no se sorprende.

### 3. Jugadores con datos extremadamente buenos

Son las temporadas de más jonrones entre 1998 y 2025 (más el 50-50 de Ohtani y la de José Bautista en 2010). En casi todas pegaron bastante más de lo que el modelo esperaba, y la línea de lo real queda lejos de la campana. Por ejemplo, Bonds en 2001 esperaba unos 44 HR y pegó 73, algo que pasa en **1 de cada 2 688** temporadas simuladas.

| Jugador | Año | Comando con el nombre | Comando con el id | HR | Qué tan seguido pasa |
| --- | --- | --- | --- | --- | --- |
| Barry Bonds | 2001 | `python3 ace.py "Barry Bonds" 2001` | `python3 ace.py bondb001 2001` | 73 | 1 de cada 2 688 |
| Mark McGwire | 1998 | `python3 ace.py "Mark McGwire" 1998` | `python3 ace.py mcgwm001 1998` | 70 | 1 de cada 22 |
| Sammy Sosa | 1998 | `python3 ace.py "Sammy Sosa" 1998` | `python3 ace.py sosas001 1998` | 66 | 1 de cada 287 |
| Mark McGwire | 1999 | `python3 ace.py "Mark McGwire" 1999` | `python3 ace.py mcgwm001 1999` | 65 | 54 de cada 100 |
| Sammy Sosa | 2001 | `python3 ace.py "Sammy Sosa" 2001` | `python3 ace.py sosas001 2001` | 64 | 1 de cada 4 |
| Sammy Sosa | 1999 | `python3 ace.py "Sammy Sosa" 1999` | `python3 ace.py sosas001 1999` | 63 | 1 de cada 7 |
| Aaron Judge | 2022 | `python3 ace.py "Aaron Judge" 2022` | `python3 ace.py judga001 2022` | 62 | 1 de cada 3 289 |
| Cal Raleigh | 2025 | `python3 ace.py "Cal Raleigh" 2025` | `python3 ace.py ralec001 2025` | 60 | 1 de cada 225 |
| Giancarlo Stanton | 2017 | `python3 ace.py "Giancarlo Stanton" 2017` | `python3 ace.py stanm004 2017` | 59 | 1 de cada 5 |
| Ryan Howard | 2006 | `python3 ace.py "Ryan Howard" 2006` | `python3 ace.py howar001 2006` | 58 | 1 de cada 15 |
| Aaron Judge | 2024 | `python3 ace.py "Aaron Judge" 2024` | `python3 ace.py judga001 2024` | 58 | 1 de cada 5 |
| Luis Gonzalez | 2001 | `python3 ace.py "Luis Gonzalez" 2001` | `python3 ace.py gonzl001 2001` | 57 | 1 de cada 11 628 |
| Alex Rodriguez | 2002 | `python3 ace.py "Alex Rodriguez" 2002` | `python3 ace.py rodra001 2002` | 57 | 1 de cada 7 |
| Shohei Ohtani | 2024 | `python3 ace.py "Shohei Ohtani" 2024` | `python3 ace.py ohtas001 2024` | 54 | 1 de cada 8 |
| José Bautista | 2010 | `python3 ace.py "José Bautista" 2010` | `python3 ace.py bautj002 2010` | 54 | 1 de cada 1 000 000 |

Cada comando calcula el talento con el modelo completo, simula 1 000 000 de temporadas y abre su gráfica. La última columna dice qué tan seguido pasa lo que el jugador de verdad pegó (el p-value, dicho en palabras): cuanto más grande el número, más raro. El histograma queda guardado en `experimentos/capa4/<id>_<año>.csv`. Si prefieres solo la simulación, cambia `python3 ace.py` por `./simular` (ver el [paso 2](#2-simular-un-jugador-simular--graficar_simulacionpy)).

> **Si el nombre no funciona, usa el id.** Con `ace.py` el nombre puede ir sin acentos o solo el apellido, y si hay dos jugadores con el mismo nombre elige al que jugó en esos años. Con `./simular` el nombre debe escribirse igual que en los datos (con acentos: `José Bautista`, no `Jose`). El id es único y funciona siempre. También hay dos José Bautista en los datos (uno solo jugó en 1995–1996), por eso el de 2010 solo funciona con su id `bautj002`. Para buscar el id de cualquier jugador: `./demo apellido`.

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

**2. Compilar los dos programas** (una sola vez; cada uno tiene su propio `main`, por eso son dos comandos)

```bash
gcc -std=c11 -O2 -Iengine/include engine/src/data.c engine/src/prior.c engine/src/talent.c engine/src/demo/demo.c -lm -o demo
```

```bash
gcc -std=c11 -O2 -Iengine/include engine/src/data.c engine/src/prior.c engine/src/talent.c engine/src/rng.c engine/src/simulacion.c engine/src/experimentos/simular.c -lm -o simular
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

Listo. **Todo con un comando** (compila, muestra el talento del jugador, simula y abre la gráfica):

```bash
python3 ace.py "Barry Bonds" 2001
```

O sigue con [Cómo usar el modelo](#cómo-usar-el-modelo-paso-a-paso), paso por paso. En Linux, los scripts de Python se llaman con `python3` (o `python` si activaste `.venv`).

### Windows

**Opción más fácil: doble clic en `ace.bat`.** Corre todo el proyecto seguido: compila lo que falte, te pregunta el jugador y la temporada, muestra el talento del jugador (la demo), simula 1 000 000 de temporadas y abre la gráfica de Python. Al terminar te deja elegir otro jugador (`q` para salir). Necesita `gcc` (MSYS2) y Python con la opción *Add python.exe to PATH*; la primera vez instala `matplotlib` solo. También se puede pasar el jugador directo desde una terminal:

```bash
python ace.py "Barry Bonds" 2001
```

Acepta nombre, apellido o id, sin acentos (`python ace.py judge 2022`). Si hay dos jugadores con el mismo nombre, como José Bautista, elige solo al que jugó en esos años.

**Solo la demo: doble clic en `demo.bat`.** Compila la demo la primera vez (busca `gcc` en `C:\msys64\ucrt64\bin`) y te pregunta el jugador y la temporada. Enter acepta lo que está entre paréntesis y `q` sale.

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

**Lo más cómodo, jugador por jugador:** `python3 ace.py "Aaron Judge" 2022` hace los pasos 1, 2 y la gráfica juntos. Sin argumentos te pregunta el jugador y la temporada, y se repite hasta que escribas `q`. Lo que sigue explica cada programa por separado, para entender qué hace cada uno.

| Paso | Programa | Qué hace | Tarda | Escribe | Se visualiza con |
| --- | --- | --- | --- | --- | --- |
| 1 | `./demo` | calcula el talento θ de un jugador, paso a paso | instantáneo | nada | la terminal |
| 2 | `./simular` | 1 000 000 de temporadas de un jugador | ~2 s | `experimentos/capaN/<id>_<año>.csv` | `graficar_simulacion.py` |

El script de Python **abre una ventana** con la gráfica y no guarda archivos. Cierra la ventana para volver a la terminal.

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

*Las 1 000 000 de temporadas simuladas de Bonds 2001. Esperaba 43.9 HR (línea negra); pegó 73 (línea azul). Solo 372 de un millón llegaron a 73 o más: p = 3.72 × 10⁻⁴, es decir, 1 de cada 2 688 temporadas.*

> Las animaciones de terminal reproducen la salida real de los programas. Las de Windows son una recreación con esa misma salida, que es idéntica en los dos sistemas.

## Problemas comunes

| Mensaje | Causa | Solución |
| --- | --- | --- |
| `No encontré a "…"` | el nombre no coincide con los datos (letra mal escrita, falta un acento) | escríbelo igual (`José`, no `Jose`) o usa el id: `./simular judga001 2022` (con `python3 ace.py` el nombre puede ir sin acentos) |
| `… no jugó entre 2019 y 2021` | el jugador sí existe, pero no tiene temporadas en los 3 años anteriores | elige otro año (por ejemplo, un novato no tiene datos previos) |
| `engine/src/data.c: No such file or directory` | estás en otra carpeta | `cd` a la carpeta `ace_of_diamond/` |
| `ctype.h` o `math.h: No such file or directory` | a `gcc` le faltan las cabeceras de C | Linux/WSL: `sudo apt install build-essential` |
| `engine/src/demo/demo.c: No such file` (y ves `main.c`, `montecarlo.c`) | es una copia vieja del proyecto | vuelve a clonar: `git clone https://github.com/maneGc/ace_of_diamond.git` |
| `FileNotFoundError: experimentos/capa4/bondb001_2001.csv` | falta correr el programa que crea el CSV | primero `./simular "Barry Bonds" 2001` y después el script de Python (con `python3 ace.py` no pasa: hace los dos pasos solo) |
| `undefined reference to 'log'` (o `sqrt`, `exp`) | falta la librería matemática | agrega `-lm` al final del comando |
| `undefined reference to 'prior_estimate'` (u otra función) | falta un `.c` en el comando | copia el comando completo de arriba |
| `gcc: command not found` (Windows) | Git Bash no ve el `gcc` de MSYS2 | `export PATH="/c/msys64/ucrt64/bin:$PATH"` |
| `python: command not found` (Windows) | Python no está en el PATH | usa `py`, o reinstala marcando *Add python.exe to PATH* |
| `UserWarning: FigureCanvasAgg is non-interactive, and thus cannot be shown` (no se abre la gráfica) | a Python le falta `tkinter` | Linux: `sudo apt install python3-tk` y recrea `.venv` (en WSL hace falta WSLg para que salgan las ventanas) |
| `ModuleNotFoundError: No module named 'matplotlib'` | falta matplotlib o no activaste `.venv` | activa `.venv` y `pip install -r requirements.txt` |
| `No pude escribir experimentos/...` | falta la carpeta de salida | corre desde la raíz del repositorio (las carpetas vienen en git) |
| `KeyError: 'capa'` en Python | un ejecutable viejo escribió un CSV con otro formato | vuelve a compilar y a correr el programa |
| `θ` se ve como `╬©` | consola de Windows sin UTF-8 | usa Git Bash, `ace.bat` o `demo.bat` (ya activan UTF-8) |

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
│       └── experimentos/       simular.c
├── experimentos/               scripts de Python para graficar (y los CSV que escribe C)
├── data/inputs/                player_seasons.csv · league_seasons.csv · players.csv
├── etl/                        de los datos de Retrosheet a data/inputs/ (opcional)
├── docs/                       GIF y gráficas de este README
├── ace.py                      todo en uno: compila, demo, simulación y gráfica
├── ace.bat                     lo mismo con doble clic en Windows
└── demo.bat                    solo la demo, con doble clic en Windows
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
