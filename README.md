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
5. [Cómo usar el modelo](#cómo-usar-el-modelo)
6. [Problemas comunes](#problemas-comunes)
7. [Estructura del repositorio](#estructura-del-repositorio)
8. [Datos y créditos](#datos-y-créditos)

## La pregunta

¿Qué tan inusual fue una temporada como la de Barry Bonds en 2001 (73 HR) o la de Aaron Judge en 2022 (62 HR)? ¿Era de esperarse por lo que ya habían hecho, o fue una anomalía estadística?

Para responderlo, el modelo estima el talento del jugador **solo con lo que se sabía antes** (sus tres temporadas anteriores y la liga), simula 1 000 000 de temporadas con ese talento y calcula el **p-value**: la proporción de temporadas simuladas que llegaron a los jonrones que de verdad pegó.

```math
p = \frac{\text{temporadas simuladas con } HR \ge HR_{\text{real}}}{N}, \qquad N = 10^6
```

El p-value se lee mejor como **"1 de cada N temporadas"**: es 1 / p. Por ejemplo, p = 3.80 × 10⁻⁴ (380 de cada millón) significa que algo así pasa **1 de cada 2 632** temporadas. El programa lo muestra así al terminar la simulación.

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

En C, cada turno es un número aleatorio $`u \sim U(0,1)`$: es jonrón si $`u < \theta`$. Los números salen de un generador congruencial lineal escrito en el proyecto (en cada paso, `estado = estado · A + C`), así que con la misma semilla dan exactamente lo mismo en Linux y en Windows.

**Capa 0 · tasa cruda.** El talento es su tasa de jonrones en las tres temporadas anteriores $`t-1, t-2, t-3`$:

```math
\theta = \frac{\sum_k HR_k}{\sum_k PA_k}
```

**Capa 1 · pesos.** La temporada más reciente cuenta más, con $`w_k = 1,\ 0.8,\ 0.6`$:

```math
\theta = \frac{\sum_k w_k\, HR_k}{\sum_k w_k\, PA_k}
```

**Capa 2 · Beta (Bayes empírico).** Con pocos turnos la tasa sale absurda (15 turnos y 3 jonrones dan θ = 20 %). Por eso el jugador se mezcla con la liga.

La liga cuenta como $`n_0`$ turnos imaginarios (unos 120, de los cuales $`\alpha_0`$ son jonrones y $`\beta_0`$ no) y se le suman los del jugador:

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

<p align="center"><img src="docs/graficas/simulacion_pierre_2007.png" alt="Juan Pierre 2007: la línea azul (0 HR) queda dentro de la campana" width="520"></p>

### 2. Un jugador con datos promedio

| Jugador | Año | Comando con el nombre | Comando con el id | HR | Qué tan seguido pasa |
| --- | --- | --- | --- | --- | --- |
| Bobby Abreu | 2008 | `python3 ace.py "Bobby Abreu" 2008` | `python3 ace.py abreb001 2008` | 20 | 1 de cada 4 |

Abreu era un bateador de poder promedio. El modelo calcula θ = 2.44 % y espera unos **17 HR** (rango del 80 %: de 11 a 23); pegó 20, justo en medio de la campana: eso pasa en 1 de cada 4 temporadas simuladas. Es el caso normal: el modelo no se sorprende.

<p align="center"><img src="docs/graficas/simulacion_abreu_2008.png" alt="Abreu 2008: la línea azul (20 HR) queda en medio de la campana" width="520"></p>

### 3. Jugadores con datos extremadamente buenos

Son las temporadas de más jonrones entre 1998 y 2025 (más el 50-50 de Ohtani y la de José Bautista en 2010). En casi todas pegaron bastante más de lo que el modelo esperaba, y la línea de lo real queda lejos de la campana. Por ejemplo, Bonds en 2001 esperaba unos 44 HR y pegó 73, algo que pasa en **1 de cada 2 632** temporadas simuladas.

El ejemplo de José Bautista en 2010 muestra bien el contraste con los otros dos. El modelo calcula θ = 3.05 % y espera unos **21 HR**, pero pegó **54**: la línea azul queda muy lejos de la campana, y algo así pasa en **1 de cada 333 333** temporadas simuladas.

<p align="center"><img src="docs/graficas/simulacion_bautista_2010.png" alt="Bautista 2010: la línea azul (54 HR) queda muy lejos de la campana" width="520"></p>

| Jugador | Año | Comando con el nombre | Comando con el id | HR | Qué tan seguido pasa |
| --- | --- | --- | --- | --- | --- |
| Barry Bonds | 2001 | `python3 ace.py "Barry Bonds" 2001` | `python3 ace.py bondb001 2001` | 73 | 1 de cada 2 632 |
| Mark McGwire | 1998 | `python3 ace.py "Mark McGwire" 1998` | `python3 ace.py mcgwm001 1998` | 70 | 1 de cada 22 |
| Sammy Sosa | 1998 | `python3 ace.py "Sammy Sosa" 1998` | `python3 ace.py sosas001 1998` | 66 | 1 de cada 279 |
| Mark McGwire | 1999 | `python3 ace.py "Mark McGwire" 1999` | `python3 ace.py mcgwm001 1999` | 65 | 54 de cada 100 |
| Sammy Sosa | 2001 | `python3 ace.py "Sammy Sosa" 2001` | `python3 ace.py sosas001 2001` | 64 | 1 de cada 4 |
| Sammy Sosa | 1999 | `python3 ace.py "Sammy Sosa" 1999` | `python3 ace.py sosas001 1999` | 63 | 1 de cada 7 |
| Aaron Judge | 2022 | `python3 ace.py "Aaron Judge" 2022` | `python3 ace.py judga001 2022` | 62 | 1 de cada 3 378 |
| Cal Raleigh | 2025 | `python3 ace.py "Cal Raleigh" 2025` | `python3 ace.py ralec001 2025` | 60 | 1 de cada 227 |
| Giancarlo Stanton | 2017 | `python3 ace.py "Giancarlo Stanton" 2017` | `python3 ace.py stanm004 2017` | 59 | 1 de cada 5 |
| Ryan Howard | 2006 | `python3 ace.py "Ryan Howard" 2006` | `python3 ace.py howar001 2006` | 58 | 1 de cada 15 |
| Aaron Judge | 2024 | `python3 ace.py "Aaron Judge" 2024` | `python3 ace.py judga001 2024` | 58 | 1 de cada 5 |
| Luis Gonzalez | 2001 | `python3 ace.py "Luis Gonzalez" 2001` | `python3 ace.py gonzl001 2001` | 57 | 1 de cada 14 085 |
| Alex Rodriguez | 2002 | `python3 ace.py "Alex Rodriguez" 2002` | `python3 ace.py rodra001 2002` | 57 | 1 de cada 7 |
| Shohei Ohtani | 2024 | `python3 ace.py "Shohei Ohtani" 2024` | `python3 ace.py ohtas001 2024` | 54 | 1 de cada 8 |
| José Bautista | 2010 | `python3 ace.py "José Bautista" 2010` | `python3 ace.py bautj002 2010` | 54 | 1 de cada 333 333 |

Cada comando calcula el talento con el modelo completo, simula 1 000 000 de temporadas y abre su gráfica. La última columna dice qué tan seguido pasa lo que el jugador de verdad pegó (el p-value, dicho en palabras): cuanto más grande el número, más raro. El histograma queda guardado en `experimentos/capa4/<id>_<año>.csv`.

> **Si el nombre no funciona, usa el id.** Con `ace.py` el nombre puede ir sin acentos o solo el apellido, y si hay dos jugadores con el mismo nombre elige al que jugó en esos años. El id es único y funciona siempre. También hay dos José Bautista en los datos (uno solo jugó en 1995–1996), por eso el de 2010 solo funciona con su id `bautj002`. Para buscar el id de cualquier jugador: `grep -i bautista data/inputs/players.csv` (en Windows, Git Bash).

## Cómo ejecutarlo

El motor está en C (sin librerías externas) y las gráficas en Python. **Los datos ya vienen en el repositorio** (`data/inputs/`, 1.1 MB), así que no hace falta descargar nada más. Todo se corre con **un solo comando**, `ace.py`, que compila lo que falte, simula 1 000 000 de temporadas y abre la gráfica.

| Necesitas | Para qué | Linux (Ubuntu/Debian) | Windows |
| --- | --- | --- | --- |
| `gcc` (C11) | compilar el motor (lo hace `ace.py` solo) | `sudo apt install build-essential` | [MSYS2](https://www.msys2.org) con el paquete `mingw-w64-ucrt-x86_64-gcc` |
| Python 3 + matplotlib | correr `ace.py` y dibujar la gráfica | `sudo apt install python3 python3-venv python3-tk` | [python.org](https://www.python.org/downloads/) (marca *Add python.exe to PATH*) |

### Linux

**1. Descargar**

```bash
git clone https://github.com/maneGc/ace_of_diamond.git
```

```bash
cd ace_of_diamond
```

**2. Preparar Python** (una sola vez)

```bash
python3 -m venv .venv
```

```bash
source .venv/bin/activate
```

```bash
pip install -r requirements.txt
```

**3. Ejecutar**

```bash
python3 ace.py "Barry Bonds" 2001
```

La primera vez compila los programas en C (unos segundos); después ya no. Con el entorno activado también sirve `python`.

<p align="center"><img src="docs/gif/linux_ace.gif" alt="python3 ace.py con Barry Bonds 2001" width="760"></p>

### Windows

**Opción más fácil: doble clic en `ace.bat`.** Te pregunta el jugador y la temporada (Enter acepta lo que está entre paréntesis), corre todo y, al terminar, te deja elegir otro jugador (`q` para salir). La primera vez instala `matplotlib` solo.

<p align="center"><img src="docs/gif/windows_ace_bat.gif" alt="Doble clic en ace.bat" width="760"></p>

**Desde una terminal.** En Git Bash, cmd o PowerShell, dentro de la carpeta del proyecto:

```bash
py ace.py "Barry Bonds" 2001
```

(Si `py` no funciona, prueba con `python`.) En Git Bash, para que encuentre el `gcc` de MSYS2, si `gcc --version` no responde:

```bash
export PATH="/c/msys64/ucrt64/bin:$PATH"
```

Como el generador de números aleatorios está escrito en el proyecto, **Windows y Linux dan exactamente los mismos resultados**. Las animaciones de terminal de este README reproducen la salida real del programa; las de Windows son una recreación con esa misma salida.

## Cómo usar el modelo

```bash
python3 ace.py "Aaron Judge" 2022
```

(en Windows, `py ace.py ...` o doble clic en `ace.bat`). Sin argumentos te pregunta el jugador y la temporada y se repite hasta que escribas `q`.

**Qué acepta.** Nombre, apellido o id de Retrosheet, con o sin acentos: `"Aaron Judge"`, `judge`, `judga001`. Si no das la temporada, usa la de más jonrones del jugador desde 1998. Si hay dos jugadores con el mismo nombre (como José Bautista), elige al que jugó en esos años.

**Qué hace, en orden:**

1. **Compila** los programas en C si hace falta.
2. **Calcula el talento θ** del jugador con el modelo completo (sus tres temporadas anteriores traducidas a la época y a sus estadios, con pesos, mezcladas con la liga) y **simula 1 000 000 de temporadas** con ese talento.
3. **Abre la gráfica** con las temporadas simuladas y los jonrones que de verdad pegó.

**Sin `ace.py`, paso a paso.** `ace.py` solo automatiza tres pasos, que también se pueden hacer a mano desde la carpeta del proyecto:

1. Compilar (una vez, o cuando cambies algún `.c`):

```bash
gcc -std=c11 -O2 -Iengine/include engine/src/data.c engine/src/prior.c engine/src/talent.c engine/src/rng.c engine/src/simulacion.c engine/src/experimentos/simular.c -lm -o simular
```

2. Simular un jugador y una temporada (escribe el CSV en `experimentos/capa4/`):

```bash
./simular "Barry Bonds" 2001
```

3. Graficar ese CSV:

```bash
python3 experimentos/graficar_simulacion.py experimentos/capa4/bondb001_2001.csv
```

En Windows (Git Bash) es igual, con `-o simular.exe` al compilar, `./simular.exe` y `python` en lugar de `python3`. A mano, el nombre va completo y con sus acentos (`"Aaron Judge"`) o como id (`judga001`); si hay dos jugadores con el mismo nombre, como José Bautista, usa el id (`bautj002`). También se puede elegir la capa con un tercer número: `./simular "Barry Bonds" 2001 0` usa la capa 0 y escribe en `experimentos/capa0/`.

**Cómo leer el resultado.**

<p align="center"><img src="docs/graficas/simulacion_bonds_2001.png" alt="Bonds 2001 con el modelo completo" width="560"></p>

- La **campana** son las temporadas simuladas; la **línea negra**, el promedio (lo que el modelo esperaba: 43.9 HR).
- La **línea azul** es lo que de verdad pegó (73 HR). Cuanto más lejos de la campana, más inusual fue.
- La leyenda y la terminal dicen el **p-value** y qué tan seguido pasa: *"p-value = 3.80e-04: pasa 1 de cada 2 632 temporadas"*.

## Problemas comunes

| Mensaje | Causa | Solución |
| --- | --- | --- |
| `No encontré a "…"` | el nombre no coincide con los datos (letra mal escrita, falta un acento) | prueba solo con el apellido o con el id: `python3 ace.py judga001 2022` |
| `… no jugó entre 2019 y 2021` | el jugador sí existe, pero no tiene temporadas en los 3 años anteriores | elige otro año (por ejemplo, un novato no tiene datos previos) |
| `engine/src/data.c: No such file or directory` / `No such file: data/inputs/...` | estás en otra carpeta | `cd` a la carpeta `ace_of_diamond/` |
| `ctype.h` o `math.h: No such file or directory` | a `gcc` le faltan las cabeceras de C | Linux/WSL: `sudo apt install build-essential` |
| `engine/src/experimentos/simular.c: No such file` (y ves `main.c`, `montecarlo.c`) | es una copia vieja del proyecto | vuelve a clonar: `git clone https://github.com/maneGc/ace_of_diamond.git` |
| `No encontré gcc` (Windows) | `ace.py` no ve el `gcc` de MSYS2 | instala MSYS2 con `mingw-w64-ucrt-x86_64-gcc`; en Git Bash, `export PATH="/c/msys64/ucrt64/bin:$PATH"` |
| `python: command not found` (Windows) | Python no está en el PATH | usa `py`, o reinstala marcando *Add python.exe to PATH* |
| `UserWarning: FigureCanvasAgg is non-interactive, and thus cannot be shown` (no se abre la gráfica) | a Python le falta `tkinter` | Linux: `sudo apt install python3-tk` y recrea `.venv` (en WSL hace falta WSLg para que salgan las ventanas) |
| `ModuleNotFoundError: No module named 'matplotlib'` | falta matplotlib o no activaste `.venv` | activa `.venv` y `pip install -r requirements.txt` |
| `No pude escribir experimentos/...` | falta la carpeta de salida | corre desde la raíz del repositorio (las carpetas vienen en git) |
| `θ` se ve como `╬©` | consola de Windows sin UTF-8 | usa `ace.bat` o Git Bash (ya activan UTF-8) |

## Estructura del repositorio

```
ace_of_diamond/
├── engine/                     motor en C
│   ├── include/aod.h           tipos y funciones compartidas
│   └── src/
│       ├── data.c              lee los CSV; λ de cada liga; logit y expit
│       ├── prior.c             la Beta de la liga (método de momentos)
│       ├── talent.c            el talento θ, capas 0 a 4
│       ├── rng.c               generador sencillo: uniforme, normal y Gamma
│       ├── simulacion.c        Monte Carlo: θ fijo o θ ~ Beta en cada temporada
│       └── experimentos/       simular.c: el programa principal (talento + 1 000 000 de temporadas)
├── experimentos/               scripts de Python para graficar (y los CSV que escribe C)
├── data/inputs/                player_seasons.csv · league_seasons.csv · players.csv
├── etl/                        de los datos de Retrosheet a data/inputs/ (opcional)
├── docs/                       GIF y gráficas de este README
├── ace.py                      todo en uno: compila, simula y dibuja la gráfica
└── ace.bat                     lo mismo con doble clic en Windows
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
