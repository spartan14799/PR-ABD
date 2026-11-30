# `lattice_plot.py` — Dibujo del diagrama de Hasse

> **Archivo:** [`src/fca/lattice_plot.py`](../../../src/fca/lattice_plot.py) · **Fase:** 2 — Núcleo FCA · **Teoría:** §2.4 de los [fundamentos teóricos](../../teoria/teoria.pdf)

## Propósito

`lattice_plot.py` dibuja con matplotlib el diagrama de Hasse de un retículo de conceptos. Recibe los conceptos y las aristas que calcula [`make_lattice`](lattice.md#make-lattice) y resuelve dos problemas: dónde poner cada concepto, de modo que toda arista baje y haya pocos cruces, y dónde escribir cada nombre, con el etiquetado reducido de la Proposición 2.24, en el que cada atributo y cada objeto se escribe una sola vez.

![Diagrama de Hasse del ejemplo de los tumores](img/reticulo_tumores.png)

Es el diagrama del [ejemplo](#ejemplo) de este documento, con las mismas posiciones que la Figura 1 de la teoría.

## Contenido del módulo

| Nombre | Firma | Descripción |
|---|---|---|
| `MAX_CONCEPTOS_LEGIBLE` | constante, 150 | Con más conceptos, `plot_lattice` emite un aviso |
| [`hasse_layout`](#hasse-layout) | `(concepts, edges, sweeps=16, max_edges_for_check=2500, max_edges_for_swaps=300) -> dict` | La posición $(x, y)$ de cada concepto |
| [`reduced_labels`](#reduced-labels) | `(concepts, objects, attributes) -> tuple[dict, dict]` | En qué concepto se escribe cada atributo y cada objeto |
| [`plot_lattice`](#plot-lattice) | `(concepts, edges, objects, attributes, ax=None, *, labels="reduced", ...) -> Axes` | Dibuja el diagrama |
| `_levels` | `(concepts, edges) -> list[int]` | El nivel de cada concepto |
| `_crossings` | `(pos, edges) -> int` | Número de pares de aristas que se cruzan |
| `_edges_through_nodes` | `(pos, edges, tol=0.25) -> int` | Número de pares (arista, nodo) en los que la arista pasa por el nodo |
| `_score` | `(pos, edges, overlap_weight=1) -> int` | `_crossings + overlap_weight * _edges_through_nodes`: cuanto menor, mejor |

En todo el módulo, un concepto se identifica por su número $k$, su posición en la lista `concepts` (ver el [formato de la salida de `lattice.py`](lattice.md#formato-de-la-salida)). Los ejemplos importan los módulos desde `src/`, igual que los de los [demás documentos](context.md#contenido-del-módulo); las pruebas se describen [al final](#pruebas).

<a name="hasse-layout"></a>

## `hasse_layout(concepts, edges, sweeps=16, max_edges_for_check=2500, max_edges_for_swaps=300)`

Calcula la posición de cada concepto en tres etapas: primero la altura, después el orden dentro de cada altura y al final unos ajustes locales.

| Parámetro | Tipo | Descripción |
|---|---|---|
| `concepts`, `edges` | listas | El resultado de `make_lattice`. |
| `sweeps` | `int` | Número de barridos de baricentros. Por defecto, 16. |
| `max_edges_for_check` | `int` | Con más aristas que esto no se cuentan cruces, porque contarlos cuesta $O(E^2)$. Por defecto, 2500. |
| `max_edges_for_swaps` | `int` | Con más aristas que esto no se prueban intercambios de nodos vecinos. Por defecto, 300. |

**Devuelve** un diccionario `{k: (x, y)}` con una posición por concepto.

1. **Niveles.** `_levels` le asigna a cada concepto la longitud del camino más largo desde el concepto máximo, y la altura es $y = -\text{nivel}$. Así, toda arista baja al menos un nivel. Para calcularlo, recorre los conceptos de mayor a menor extensión, que es un orden en el que cada concepto aparece después de todos los que tiene encima, porque un vecino inferior tiene una extensión estrictamente más pequeña.
2. **Orden dentro de cada nivel.** Usa barridos de baricentros, el método de Sugiyama, Tagawa y Toda (1981): en un barrido hacia abajo, cada nivel se ordena por el promedio de las $x$ de sus vecinos superiores; en uno hacia arriba, por el de sus vecinos inferiores. Los barridos se alternan, y al final de cada uno se calcula el puntaje (cruces más aristas que pasan por un nodo) y se guarda el mejor orden encontrado.
3. **Ajustes locales.** Si quedan cruces y hay a lo sumo 300 aristas, se prueba intercambiar cada par de nodos vecinos de un nivel, y se conserva el intercambio si baja el puntaje, hasta que ninguno lo mejore. Después, si alguna arista pasa por un nodo, se prueba correr cada nivel completo un cuarto, medio o tres cuartos de unidad a la izquierda o a la derecha, con un peso de 50 para las aristas que pasan por nodos.

Dentro de un nivel los nodos quedan separados por una unidad y centrados en el desplazamiento de ese nivel, que empieza en 0.

```text
POSICIONES(conceptos, aristas)
Entrada: conceptos y aristas de make_lattice
Salida:  la posición (x, y) de cada concepto

 1  nivel[k] ← longitud del camino más largo del máximo a k            ▹ _levels
 2  capa[l] ← conceptos de nivel l, en orden de número
 3  UBICAR: en el nivel l, x = 0, 1, 2, … centrados en desplazamiento[l];  y = −l
 4  contar ← (|aristas| ≤ 2500)
 5  mejor ← capa;  puntaje ← CRUCES + PASOS_POR_NODOS                    ▹ solo si contar
 6  repetir 16 veces, alternando la dirección:
 7      hacia abajo:  para l ← 1, …, prof:  ordenar capa[l] por el promedio de x de sus vecinos superiores
 8      hacia arriba: para l ← prof − 1, …, 0:  ordenar capa[l] por el promedio de x de sus vecinos inferiores
 9      si contar y el puntaje bajó entonces mejor ← capa
10  capa ← mejor
11  si |aristas| ≤ 300 y puntaje > 0 entonces                            ▹ intercambios
12      mientras alguno mejore:  intercambiar dos nodos vecinos de un nivel si baja el puntaje
13  si contar y alguna arista pasa por un nodo entonces                  ▹ desplazamientos
14      repetir 3 veces:  para cada nivel l:
15          desplazamiento[l] ← el valor de {0, ±¼, ±½, ±¾} que minimiza CRUCES + 50 · PASOS_POR_NODOS
16  devolver UBICAR(capa)
```

**Qué garantiza.** Todo concepto tiene posición, no hay dos en el mismo punto (los de un mismo nivel están separados por una unidad, y los de niveles distintos tienen distinta $y$) y toda arista baja. Es lo que comprueba `test_posiciones_validas`. **Qué no garantiza:** el menor número posible de cruces. Minimizarlo es NP-difícil (Eades y Wormald, 1994), así que el resultado es heurístico: en contextos grandes quedan muchos cruces. Las dos referencias están en la bibliografía de la teoría.

**Qué se cuenta.** `_crossings` cuenta los pares de aristas que se cortan en un punto interior; dos aristas que comparten un extremo no cuentan. Está vectorizada con NumPy y construye matrices de $E \times E$, donde $E$ es el número de aristas. `_edges_through_nodes` cuenta los pares (arista, nodo) en los que el nodo está a una altura estrictamente entre los dos extremos de la arista y a menos de 0.25 unidades horizontales de ella.

**Complejidad.** Los niveles cuestan $O(N + E)$, y cada barrido $O(N \log N)$ más un conteo. Cada conteo cuesta $O(E^2 + EN)$ en tiempo y en memoria. Los intercambios hacen hasta $N$ conteos por pasada, y los desplazamientos 21 por nivel. Por eso el tiempo no crece de forma regular: entre 300 y 2500 aristas se hacen muchos conteos de costo cuadrático, y por encima de 2500 no se hace ninguno. Tiempos medidos con contextos aleatorios en el entorno de pruebas (en otro equipo cambian los números, no la forma):

| Conceptos | Aristas | Etapas que se ejecutan | Tiempo |
|:-:|:-:|---|:-:|
| 19 | 32 | todas | 0.07 s |
| 96 | 254 | todas | 2.2 s |
| 348 | 1108 | sin intercambios | 11 s |
| 587 | 2020 | sin intercambios | 41 s, con un pico de unos 140 MB |
| 1074 | 4044 | niveles y barridos, sin conteos | 0.15 s |

Para dibujar, lo razonable son a lo sumo unos 150 conceptos, y en ese rango el cálculo tarda pocos segundos. Si se necesitan las posiciones de un retículo más grande, conviene bajar `max_edges_for_check`.

<a name="reduced-labels"></a>

## `reduced_labels(concepts, objects, attributes)`

Decide en qué concepto se escribe cada nombre, según el etiquetado reducido (Proposición 2.24):

- el atributo $m$ se escribe en su **concepto atributo** $\mu m = (m', m'')$, el de mayor extensión entre los que tienen $m$ en la intensión;
- el objeto $g$ se escribe en su **concepto objeto** $\gamma g = (g'', g')$, el de menor extensión entre los que tienen $g$ en la extensión (Proposición 2.7).

| Parámetro | Tipo | Descripción |
|---|---|---|
| `concepts` | lista | Los conceptos de `make_lattice`. |
| `objects`, `attributes` | secuencias | Los nombres de los objetos y de los atributos **en el mismo orden** que las filas y las columnas de la matriz de incidencia, por ejemplo `I.index` e `I.columns`. La posición de cada nombre es su bit en las máscaras. |

**Devuelve** dos diccionarios `{k: [nombres]}`, uno para los atributos y otro para los objetos. Los nombres se convierten a texto con `str`, y los conceptos sin etiquetas no aparecen.

```text
ETIQUETAS_REDUCIDAS(conceptos, objetos, atributos)
1  para cada atributo m, de posición j:
2      k ← el concepto de mayor extensión entre los que tienen el bit j en la intensión   ▹ μm
3      agregar el nombre de m a atr[k]
4  para cada objeto g, de posición i:
5      k ← el concepto de menor extensión entre los que tienen el bit i en la extensión  ▹ γg
6      agregar el nombre de g a obj[k]
7  devolver (atr, obj)
```

No hay empates: $\mu m$ es el mayor de los conceptos cuya intensión contiene a $m$, y todos los demás tienen una extensión estrictamente contenida en $m'$; lo mismo pasa con $\gamma g$. Tampoco hay nombres sin lugar, porque el concepto mínimo tiene todos los atributos y el máximo todos los objetos.

**Cómo se lee el diagrama.** La extensión de un concepto son los objetos escritos en él o debajo, y su intensión los atributos escritos en él o encima. En particular, un objeto $g$ tiene el atributo $m$ si y solo si se puede bajar por aristas desde la etiqueta de $m$ hasta la de $g$ (Proposición 2.24).

**Complejidad:** $O((n + p) \cdot N)$: por cada nombre se revisan todos los conceptos.

<a name="plot-lattice"></a>

## `plot_lattice(concepts, edges, objects, attributes, ax=None, *, labels="reduced", ...)`

Dibuja el diagrama y devuelve el `Axes` de matplotlib.

| Parámetro | Tipo | Descripción |
|---|---|---|
| `concepts`, `edges` | listas | El resultado de `make_lattice`. |
| `objects`, `attributes` | secuencias | Los nombres, en el orden de las filas y las columnas de la matriz (`I.index` e `I.columns`). |
| `ax` | `Axes` o `None` | Dónde dibujar. Si es `None`, se crea una figura nueva. |
| `labels` | `str` | `"reduced"` para el etiquetado reducido, o `"none"` para no escribir nombres. |
| `show_index` | `bool` | Escribe junto a cada nodo su número $k$. Por defecto, `False`. |
| `title` | `str` o `None` | Título del gráfico. |
| `node_size`, `font_size` | números | Tamaño de los nodos y de la letra, en puntos. Por defecto, 11 y 8. |
| `wrap` | `int` | Ancho máximo, en caracteres, de cada línea de una etiqueta. Por defecto, 28. |
| `att_color`, `obj_color`, `edge_color` | colores | Atributos en azul (`#2a6fdb`), objetos en casi negro (`#1f1f1f`) y aristas en gris (`#a7acb3`). |
| `figsize` | tupla o `None` | Tamaño de la figura nueva. Si es `None`, depende del nivel más ancho y de la profundidad: $(\max(6, 1.6 \cdot \text{ancho}), \max(4, 1.4 \cdot (\text{prof} + 1)))$ pulgadas. Se ignora si se da `ax`. |

Todos los parámetros después de `ax` se pasan por nombre.

**Errores y avisos:** `ValueError` si `labels` no es `"reduced"` ni `"none"`, y un `UserWarning` si hay más de 150 conceptos.

```text
DIBUJAR(conceptos, aristas, objetos, atributos)
1  si labels ∉ {"reduced", "none"} entonces error
2  si |conceptos| > 150 entonces aviso
3  pos ← POSICIONES(conceptos, aristas)
4  dibujar cada arista como un segmento gris
5  (atr, obj) ← ETIQUETAS_REDUCIDAS(conceptos, objetos, atributos)
6  dibujar cada nodo k: mitad superior azul si atr[k] no está vacío; mitad inferior negra si obj[k] no está vacío
7  si show_index entonces escribir k junto a cada nodo
8  si labels = "reduced" entonces escribir atr[k] encima del nodo k y obj[k] debajo
9  devolver los ejes
```

- **Convención de los nodos.** La mitad de arriba se pinta si el concepto es el concepto atributo de algún atributo, y la de abajo si es el concepto objeto de algún objeto. Los nodos blancos no llevan nombres: su extensión y su intensión se leen de los de abajo y de los de arriba.
- **Varios nombres en un nodo.** Se separan con comas y se parten en líneas de a lo sumo `wrap` caracteres. Cada etiqueta tiene un fondo blanco semitransparente para que se lea aunque pase una arista por detrás.
- **Para verlo.** En un notebook el gráfico aparece solo; en un script hay que llamar a `plt.show()` o guardarlo con `plt.savefig(...)`.

**Complejidad:** la de `hasse_layout` y `reduced_labels`, más $O(N + E)$ llamadas a matplotlib, una por nodo y una por arista. Con *Animal Species* (7387 conceptos y 31 440 aristas), el dibujo tarda unos 12 segundos, guardarlo como imagen otro tanto, y el resultado no se puede leer: por eso el aviso.

<a name="ejemplo"></a>

## Ejemplo

Es el diagrama de los tumores del Ejemplo 2.25 de los [fundamentos teóricos](../../teoria/teoria.pdf), con el contexto construido como en el [ejemplo de `scaler.py`](../preprocessing/scaler.md#ejemplo):

```python
import matplotlib.pyplot as plt
import pandas as pd
from preprocessing.scaler import discretize, scaling
from fca.lattice import make_lattice
from fca.lattice_plot import hasse_layout, plot_lattice, reduced_labels

df = pd.DataFrame(
    {"radio":       [12.0, 13.5, 20.1, 11.2, 17.8, 14.6],
     "textura":     [15.7, 21.3, 17.8, 25.0, 19.9, 14.1],
     "diagnostico": ["B", "B", "M", "B", "M", "B"]},
    index=["g1", "g2", "g3", "g4", "g5", "g6"],
)
disc, _ = discretize(df, "equal_width", 3)
K = pd.concat([scaling(disc[["radio", "textura"]], "ordinal", "le"),
               scaling(disc[["diagnostico"]], "nominal")], axis=1)

conceptos, aristas = make_lattice(K)
pos = hasse_layout(conceptos, aristas)
print(pos[0], pos[2], pos[9])
# (0.0, 0) (-1.25, -2) (0.0, -5)

atr, obj = reduced_labels(conceptos, K.index, K.columns)
print(dict(sorted(atr.items())))
# {0: ['radio<=2', 'textura<=2'], 1: ['textura<=1'], 2: ['diagnostico=M'], 3: ['radio<=1', 'diagnostico=B'], 5: ['textura<=0'], 6: ['radio<=0']}
print(dict(sorted(obj.items())))
# {2: ['g3', 'g5'], 5: ['g6'], 6: ['g4'], 7: ['g2'], 8: ['g1']}

ax = plot_lattice(conceptos, aristas, K.index, K.columns, show_index=True,
                  title="Tumores: igual ancho, k = 3")
plt.savefig("reticulo_tumores.png", dpi=150, bbox_inches="tight")
```

La imagen guardada es la del [inicio](#propósito). Se lee así:

- `radio<=2` y `textura<=2` están en el concepto 0, el máximo: los tienen todos los tumores.
- `radio<=1` y `diagnostico=B` comparten el concepto 3, porque tienen la misma columna: en esta muestra, un tumor es benigno si y solo si su radio es menor o igual que 17.13.
- Debajo de `diagnostico=M` solo están $g_3$ y $g_5$, que tienen la misma fila y por eso el mismo concepto objeto.
- Bajando desde `textura<=0` se llega a $g_6$ y a $g_1$, así que `textura<=0` tiene la extensión $\lbrace g_1, g_6 \rbrace$.
- El concepto 4 es blanco: su extensión, $\lbrace g_1, g_2, g_6 \rbrace$, son los objetos de abajo, y su intensión, los atributos de arriba.

Para comparar dos retículos lado a lado, por ejemplo dos discretizaciones, se pasa un `Axes` a cada llamada:

```python
fig, (izq, der) = plt.subplots(1, 2, figsize=(12, 7))
for ax, metodo in [(izq, "equal_width"), (der, "equal_frequency")]:
    d, _ = discretize(df, metodo, 3)
    I = pd.concat([scaling(d[["radio", "textura"]], "ordinal", "le"),
                   scaling(d[["diagnostico"]], "nominal")], axis=1)
    c, e = make_lattice(I)
    plot_lattice(c, e, I.index, I.columns, ax=ax, title=metodo)
plt.show()
```

## Casos borde

| Situación | Comportamiento |
|---|---|
| Más de 150 conceptos | `UserWarning`. El dibujo se vuelve lento e ilegible |
| Entre 300 y 2500 aristas | `hasse_layout` puede tardar decenas de segundos (ver la [complejidad](#hasse-layout)) |
| Un solo concepto | Un nodo en $(0, 0)$, sin aristas |
| `objects` o `attributes` en otro orden que la matriz | Las etiquetas quedan en conceptos equivocados, sin ningún error |
| Varios nombres en el mismo concepto | Se escriben juntos, separados por comas |
| Nombres largos | Se parten en líneas de `wrap` caracteres; `textwrap` puede cortar un nombre por la mitad o en un guion |
| `figsize` junto con `ax` | `figsize` se ignora |
| `labels` con un valor distinto de `"reduced"` y `"none"` | `ValueError` |

<a name="pruebas"></a>

## Pruebas

Están en [`tests/test_lattice_plot.py`](../../../tests/test_lattice_plot.py). Dibujan con el *backend* `Agg`, que no abre ventanas.

| Prueba | Qué comprueba | Teoría |
|---|---|---|
| `test_posiciones_validas` | Todo concepto tiene posición, no hay dos nodos en el mismo punto y toda arista baja, en 100 contextos aleatorios | Definición 2.22 |
| `test_etiquetas_reducidas` | Cada atributo se escribe una vez, en el concepto de extensión $m'$, y cada objeto una vez, en el de intensión $g'$, en 100 contextos aleatorios | Proposiciones 2.7 y 2.24 |
| `test_dibuja_el_ejemplo_clasico` | El ejemplo de los seres vivos y el agua de Ganter y Wille tiene 19 conceptos y se dibuja con sus nombres | — |
| `test_sin_etiquetas` | Con `labels="none"` no se escribe ningún nombre | — |
| `test_valor_de_labels_invalido` | Un valor de `labels` que no existe da `ValueError` | — |
