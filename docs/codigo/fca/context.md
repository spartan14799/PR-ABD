# `context.py` — Contexto formal, derivación y NextClosure

> **Archivo:** [`src/fca/context.py`](../../../src/fca/context.py) · **Fase:** 2 — Núcleo FCA · **Teoría:** §2.1 y §2.2 de los [fundamentos teóricos](../../teoria/teoria.pdf)

## Propósito

`context.py` es la base de las fases 2 y 3. La clase `FormalContext` recibe la matriz de incidencia que produce [`scaling`](../preprocessing/scaler.md#scaling) y la guarda como máscaras de bits. Sobre esas máscaras implementa los operadores de derivación $A'$ y $B'$, la clausura $B''$ y el algoritmo NextClosure, que recorre todas las intensiones del contexto en orden léctico.

Los demás módulos se apoyan en esta clase: [`lattice.py`](lattice.md) calcula los conceptos y las aristas del retículo, y [`guigues_duquenne.py`](../implications/guigues_duquenne.md) usa `next_closure` con otra clausura para obtener la base de implicaciones.

## Contenido del módulo

| Nombre | Firma | Descripción |
|---|---|---|
| [`bits`](#bits) | `(x: int) -> Iterator[int]` | Índices de los bits en 1 de una máscara, de menor a mayor |
| [`FormalContext`](#formalcontext) | `(incidence_matrix: pd.DataFrame)` | Contexto formal guardado como máscaras de bits |
| [`extent`](#extent) | `(B) -> int \| list` | $B'$: los objetos que tienen todos los atributos de $B$ |
| [`intent`](#intent) | `(A) -> int \| list` | $A'$: los atributos que comparten todos los objetos de $A$ |
| [`intent_from_extent`](#intent) | `(e: int) -> int` | $A'$ para una máscara; es la función que usa `intent` |
| [`closure`](#closure) | `(B) -> int \| list` | $B''$ |
| [`next_closure`](#next-closure) | `(A: int, cl=None) -> int \| None` | El siguiente cerrado después de $A$ en orden léctico |
| [`_oplus`](#oplus) | `(A: int, i: int, cl=None) -> int` | La operación $A \oplus i$ (Definición 2.13) |
| `_to_mask`, `_to_names` | `(nombres, índice) -> int`, `(máscara, nombres) -> list` | Conversión entre listas de nombres y máscaras |

Todas, salvo `bits`, son métodos de `FormalContext`. `extent`, `intent` y `closure` aceptan una máscara o una lista de nombres y devuelven lo mismo que reciben: una máscara si reciben una máscara, y una lista de nombres si reciben nombres. `intent_from_extent`, `next_closure` y `_oplus` trabajan solo con máscaras.

Los ejemplos importan los módulos desde `src/`. Así funcionan en las pruebas, porque pytest agrega `src/` a la ruta de Python (lo configura `pyproject.toml`). En un notebook o un script hay que agregarla antes, por ejemplo con `import sys; sys.path.insert(0, "src")` si se ejecuta desde la raíz del repositorio. Las pruebas del módulo se describen [al final](#pruebas).

<a name="mascaras"></a>

## Representación con máscaras de bits

Los objetos se numeran $0, \dots, n - 1$ en el orden de las filas de la matriz, y los atributos $0, \dots, p - 1$ en el orden de las columnas. Un conjunto de objetos se guarda como un entero de Python cuyo bit $g$ vale 1 si el objeto $g$ está en el conjunto, y lo mismo con los atributos. Los enteros de Python no tienen límite de tamaño, así que una máscara puede tener tantos bits como haga falta. Con esta representación, las operaciones entre conjuntos son operaciones de bits:

| Conjuntos | Máscaras |
|---|---|
| $X \cap Y$ | `X & Y` |
| $X \cup Y$ | `X \| Y` |
| $X \setminus Y$ | `X & ~Y` |
| $X \subseteq Y$ | `X & Y == X`, o `X & ~Y == 0` |
| $\lvert X \rvert$ | `X.bit_count()` (Python 3.10 o superior) |
| $\lbrace m_i \rbrace$ | `1 << i` |
| $m_i \in X$ | `(X >> i) & 1` |
| $M_{<i} = \lbrace m_0, \dots, m_{i-1} \rbrace$ | `(1 << i) - 1` |

`FormalContext` guarda tres listas de máscaras (Observación 2.9):

- `ext[j]`: los objetos que tienen el atributo $j$, es decir, la columna $m_j'$;
- `itx[g]`: los atributos del objeto $g$, es decir, la fila $g'$;
- `not_ext[j]`: los objetos que **no** tienen el atributo $j$, el complemento $G \setminus m_j'$. Sirve para preguntar si un conjunto de objetos está contenido en una columna: $A \subseteq m_j'$ si y solo si `A & not_ext[j] == 0`.

En el contexto de los tumores de la §1.6 de la teoría (el del [ejemplo completo de `scaler.py`](../preprocessing/scaler.md#ejemplo)), las columnas son estas. Python escribe el bit 0 a la derecha, así que el objeto $g_1$ es la última cifra:

| $j$ | Atributo | `ext[j]` | Objetos que lo tienen | `not_ext[j]` |
|:-:|---|:-:|---|:-:|
| 0 | `radio<=0` | `001011` | $g_1, g_2, g_4$ | `110100` |
| 1 | `radio<=1` | `101011` | $g_1, g_2, g_4, g_6$ | `010100` |
| 2 | `radio<=2` | `111111` | todos | `000000` |
| 3 | `textura<=0` | `100001` | $g_1, g_6$ | `011110` |
| 4 | `textura<=1` | `110111` | $g_1, g_2, g_3, g_5, g_6$ | `001000` |
| 5 | `textura<=2` | `111111` | todos | `000000` |
| 6 | `diagnostico=B` | `101011` | $g_1, g_2, g_4, g_6$ | `010100` |
| 7 | `diagnostico=M` | `010100` | $g_3, g_5$ | `101011` |

Y las filas, con el atributo 0 (`radio<=0`) como última cifra:

| $g$ | Objeto | `itx[g]` | Atributos |
|:-:|:-:|:-:|---|
| 0 | $g_1$ | `01111111` | todos menos `diagnostico=M` |
| 1 | $g_2$ | `01110111` | `radio<=0`, `radio<=1`, `radio<=2`, `textura<=1`, `textura<=2`, `diagnostico=B` |
| 2 | $g_3$ | `10110100` | `radio<=2`, `textura<=1`, `textura<=2`, `diagnostico=M` |
| 3 | $g_4$ | `01100111` | `radio<=0`, `radio<=1`, `radio<=2`, `textura<=2`, `diagnostico=B` |
| 4 | $g_5$ | `10110100` | igual que $g_3$ |
| 5 | $g_6$ | `01111110` | `radio<=1`, `radio<=2`, `textura<=0`, `textura<=1`, `textura<=2`, `diagnostico=B` |

Para pasar de nombres a máscaras y al revés se usan `fc._to_mask(nombres, fc.att_index)` (o `fc.obj_index` para objetos) y `fc._to_names(máscara, fc.attributes)` (o `fc.objects`).

<a name="bits"></a>

## `bits(x)`

Devuelve, de menor a mayor, los índices de los bits en 1 de `x`. Es la forma de recorrer los elementos de un conjunto guardado como máscara: `list(bits(0b101101))` es `[0, 2, 3, 5]`.

```text
BITS(x)
Entrada: entero x ≥ 0
Salida:  los índices i tales que el bit i de x vale 1, de menor a mayor

1  s ← representación binaria de x, invertida      ▹ el bit 0 queda primero
2  i ← posición del primer "1" de s
3  mientras exista i:
4      producir i
5      i ← posición del siguiente "1" de s después de i
```

La búsqueda del siguiente `"1"` la hace `str.find`, que está implementado en C. Así, recorrer todos los bits cuesta $O(L)$, donde $L$ es el número de cifras binarias de `x`. La alternativa habitual, quitar el bit más bajo con `x ^= x & -x`, crea un entero nuevo en cada paso y cuesta $O(k \cdot L)$, donde $k$ es el número de bits en 1, que es mucho más con máscaras de cientos de bits.

`bits` es un generador: produce los índices a medida que se piden. Con un número negativo devuelve los bits de su valor absoluto, pero las máscaras del proyecto nunca son negativas.

<a name="formalcontext"></a>

## `FormalContext(incidence_matrix)`

Construye el contexto a partir de una matriz de incidencia.

| Parámetro | Tipo | Descripción |
|---|---|---|
| `incidence_matrix` | `pd.DataFrame` | Una fila por objeto y una columna por atributo, con valores booleanos o 0/1, normalmente la salida de `scaling`. El índice da los nombres de los objetos y las columnas los de los atributos. |

| Atributo | Contenido |
|---|---|
| `objects`, `attributes` | Listas con los nombres de los objetos y de los atributos, en el orden de las filas y las columnas |
| `n_obj`, `n_att` | $n = \lvert G \rvert$ y $p = \lvert M \rvert$ |
| `obj_index`, `att_index` | Diccionarios de nombre a posición |
| `ext`, `itx`, `not_ext` | Las listas de máscaras descritas arriba |
| `full_obj`, `full_att` | $G$ y $M$: máscaras con los $n$ o los $p$ bits en 1 |

```text
CONTEXTO(I)
Entrada: matriz de incidencia I, de n filas y p columnas
Salida:  las máscaras ext, itx y not_ext, y los índices por nombre

1  objects ← nombres de las filas de I;  attributes ← nombres de las columnas
2  para j ← 0, …, p − 1:  ext[j] ← Σ { 2^g : I[g, j] es verdadero }    ▹ columna m_j'
3  para g ← 0, …, n − 1:  itx[g] ← Σ { 2^j : I[g, j] es verdadero }    ▹ fila g'
4  full_obj ← 2^n − 1;  full_att ← 2^p − 1
5  para j ← 0, …, p − 1:  not_ext[j] ← full_obj XOR ext[j]            ▹ G ∖ m_j'
```

Las líneas 2 y 3 se hacen con una sola llamada a `np.packbits` por eje, con `bitorder="little"`: cada columna (o fila) se empaqueta en bytes con el primer elemento en el bit menos significativo, y `int.from_bytes(..., "little")` convierte esos bytes en un entero cuyo bit $g$ es la fila $g$.

- La matriz se convierte con `to_numpy(dtype=bool)`: todo valor distinto de cero es verdadero. **Un NaN también se convierte en verdadero**, así que una matriz con valores faltantes daría el atributo a esos objetos. La salida de `scaling` nunca tiene NaN.
- El contexto no guarda el `DataFrame`. Si después se modifica la matriz, hay que crear otro `FormalContext`.
- Los nombres de filas y de columnas deben ser únicos; si se repiten, ver los [casos borde](#casos-borde).

**Complejidad:** $O(np)$ en tiempo. La memoria es la de las tres listas: `ext` y `not_ext` tienen $p$ enteros de $n$ bits, e `itx` tiene $n$ enteros de $p$ bits, unos $3np$ bits en total.

<a name="extent"></a>

## `extent(B)`

Calcula $B'$, los objetos que tienen todos los atributos de $B$ (Definición 2.1).

| Parámetro | Tipo | Descripción |
|---|---|---|
| `B` | `int` o secuencia de nombres | Un conjunto de atributos: una máscara, o una lista con nombres de columnas. |

**Devuelve** la máscara de $B'$ si `B` es una máscara, o la lista de los nombres de los objetos de $B'$, en el orden de las filas, si `B` es una lista de nombres.

**Errores:** `KeyError` si un nombre no existe, e `IndexError` si la máscara tiene bits en posiciones mayores o iguales que $p$.

```text
EXTENSIÓN(B)
Entrada: conjunto de atributos B (máscara o nombres)
Salida:  B', en el mismo formato que la entrada

1  si B es una lista de nombres entonces B ← su máscara
2  e ← full_obj                     ▹ ∅' = G
3  para cada j ∈ B:
4      e ← e AND ext[j]             ▹ B' = ⋂ m_j', ecuación (1) de la teoría
5      si e = 0 entonces salir      ▹ la intersección ya no puede cambiar
6  devolver e (como nombres si B eran nombres)
```

Por la Proposición 2.2 (i), cada atributo que se agrega a $B$ achica $B'$ o lo deja igual. Por eso se puede salir en cuanto la extensión queda vacía.

**Complejidad:** a lo sumo $\lvert B \rvert$ operaciones AND entre máscaras de $n$ bits, más $O(p)$ para recorrer los bits de $B$.

<a name="intent"></a>

## `intent(A)` e `intent_from_extent(e)`

`intent(A)` calcula $A'$, los atributos que comparten todos los objetos de $A$. Acepta una máscara o una lista de nombres de objetos, como `extent`, y llama a `intent_from_extent`, que hace el cálculo con máscaras. Por la Proposición 2.4, el resultado siempre es una intensión.

`intent_from_extent` elige entre dos formas de calcular $A'$ que dan lo mismo:

```text
INTENSIÓN(e)
Entrada: máscara e de un conjunto de objetos
Salida:  e', la máscara de sus atributos comunes

 1  si |e| < p entonces                     ▹ pocos objetos: intersección de filas
 2      r ← full_att                        ▹ ∅' = M
 3      para cada g ∈ e:
 4          r ← r AND itx[g]
 5          si r = 0 entonces salir
 6      devolver r
 7  r ← 0                                   ▹ muchos objetos: una pregunta por atributo
 8  para j ← 0, …, p − 1:
 9      si e AND not_ext[j] = 0 entonces    ▹ e ⊆ m_j': todos los objetos de e tienen m_j
10          r ← r OR 2^j
11  devolver r
```

La primera forma hace una vuelta del ciclo por cada objeto de $e$ y la segunda una por cada atributo, así que el umbral $\lvert e \rvert < p$ elige la que da menos vueltas (Observación 2.9). En un contexto como el de *Animal Species*, con 200 objetos y 26 atributos, `intent(full_obj)` hace 26 vueltas en lugar de 200.

**Complejidad:** $O(\min(\lvert e \rvert, p))$ operaciones AND, más $O(n)$ para recorrer los bits de $e$ en la primera forma.

<a name="closure"></a>

## `closure(B)`

Calcula $B''$, es decir, `intent_from_extent(extent(B))`. Acepta una máscara o una lista de nombres de atributos y devuelve lo mismo que recibe.

```text
CLAUSURA(B)
1  devolver INTENSIÓN(EXTENSIÓN(B))
```

Por la Proposición 2.4, $B \mapsto B''$ es un operador de clausura: es extensivo ($B \subseteq B''$), monótono e idempotente, y sus cerrados son exactamente las intensiones. Así, cada conjunto de atributos da un concepto, $(B', B'')$. Además, una implicación $X \to Y$ es válida en el contexto si y solo si $Y \subseteq X''$ (Proposición 3.2), así que `closure` también sirve para comprobar implicaciones.

**Complejidad:** la suma de las dos anteriores; en el peor caso, $O(np)$ operaciones de bits.

<a name="next-closure"></a>

## `next_closure(A, cl=None)`

Devuelve el menor cerrado mayor que $A$ en orden léctico (Teorema 2.15). Aplicada repetidamente desde $\emptyset''$, recorre todas las intensiones, cada una una sola vez y en orden léctico creciente (Corolario 2.16).

| Parámetro | Tipo | Descripción |
|---|---|---|
| `A` | `int` | Máscara de atributos. Normalmente es una intensión, pero el teorema solo pide $A \subsetneq M$. |
| `cl` | función de `int` en `int`, o `None` | El operador de clausura. Si no se da, se usa `self.closure`, es decir, $B \mapsto B''$. |

**Devuelve** la máscara del siguiente cerrado, o `None` si no hay ninguno, lo que ocurre cuando $A = M$.

**Orden léctico.** $A \prec B$ si el atributo de menor índice en el que difieren está en $B$ (Definición 2.11). Como el índice de un atributo es su posición en la matriz, el orden de las columnas decide el orden del recorrido, aunque no cambia cuáles son los conceptos.

```text
SIGUIENTE_CLAUSURA(A, cl)
Entrada: máscara A; operador de clausura cl (por defecto, B ↦ B'')
Salida:  el menor cerrado mayor que A en orden léctico, o None

1  para i ← p − 1, …, 0:                  ▹ del último atributo al primero
2      si m_i ∈ A entonces continuar
3      bajo ← 2^i − 1                     ▹ máscara de M_{<i}
4      B ← cl((A AND bajo) OR 2^i)        ▹ A ⊕ i (Definición 2.13)
5      si (B XOR A) AND bajo = 0 entonces ▹ A ≺_i B: la clausura no agregó atributos antes de m_i
6          devolver B
7  devolver None                          ▹ solo pasa si A = M
```

La línea 5 es la condición del Teorema 2.15: $A \oplus i$ y $A$ deben coincidir en los atributos anteriores a $m_i$. Como $m_i \notin A$ y $m_i \in A \oplus i$, eso basta para que $A \prec_i A \oplus i$. El ciclo va del índice mayor al menor porque el teorema pide el **mayor** $i$ que cumpla la condición.

Para recorrer todas las intensiones se empieza en la clausura del conjunto vacío, que es la menor:

```text
A ← cl(∅)
mientras A ≠ None:
    usar A
    A ← SIGUIENTE_CLAUSURA(A, cl)
```

Es lo que hace `todas_las_intensiones` en `tests/utilidades.py`.

- **Sin memoria.** Cada paso usa solo el cerrado anterior, así que el recorrido no guarda los conceptos ya encontrados: la memoria es $O(p)$ más la de quien use los resultados. [`concepts_cbo`](lattice.md#concepts-cbo), en cambio, los guarda todos.
- **Otra clausura.** `cl` puede ser cualquier función que reciba y devuelva máscaras de atributos y sea un operador de clausura. [`guigues_duquenne`](../implications/guigues_duquenne.md) le pasa la clausura respecto de una lista de implicaciones, y así recorre las intensiones y las pseudo-intensiones (Corolario 3.11).
- **Cuidado con `cl`.** El código escribe `cl = cl or self.closure`, que reemplaza `cl` por `self.closure` cuando `cl` se evalúa como falso. Una función o un objeto `ImplicationClosure` siempre se evalúan como verdaderos, pero un objeto que defina `__len__` y esté vacío se evaluaría como falso y se ignoraría sin aviso. Si se le agrega `__len__` a `ImplicationClosure`, hay que cambiar esa línea por `cl = self.closure if cl is None else cl`.

**Complejidad:** cada llamada calcula a lo sumo $p$ clausuras, así que el recorrido completo cuesta $O(N \cdot p)$ clausuras, donde $N$ es el número de conceptos, es decir, $O(N n p^2)$ operaciones de bits en el peor caso (Observación 2.17). En la práctica se acepta un candidato mucho antes: con *Animal Species* (200 objetos, 26 atributos, 7387 conceptos) se calculan 3.2 clausuras por concepto en promedio, y el recorrido completo tarda menos de un segundo. Lo que puede crecer sin control es $N$, que llega a $2^{\min(n, p)}$.

<a name="oplus"></a>

## `_oplus(A, i, cl=None)`

Calcula $A \oplus i = \overline{(A \cap M_{<i}) \cup \lbrace m_i \rbrace}$ (Definición 2.13): conserva los atributos de $A$ anteriores a $m_i$, agrega $m_i$ y cierra. Sirve para seguir a mano los pasos de NextClosure, pero no la usa ninguna otra función: `next_closure` hace el mismo cálculo en la línea 4 para reutilizar la máscara `bajo`.

<a name="ejemplo"></a>

## Ejemplo completo

Es el contexto de los tumores de la §1.6 y de los Ejemplos 2.10 y 2.18 de los [fundamentos teóricos](../../teoria/teoria.pdf), construido como en el [ejemplo de `scaler.py`](../preprocessing/scaler.md#ejemplo):

```python
import pandas as pd
from preprocessing.scaler import discretize, scaling
from fca.context import FormalContext

df = pd.DataFrame(
    {"radio":       [12.0, 13.5, 20.1, 11.2, 17.8, 14.6],
     "textura":     [15.7, 21.3, 17.8, 25.0, 19.9, 14.1],
     "diagnostico": ["B", "B", "M", "B", "M", "B"]},
    index=["g1", "g2", "g3", "g4", "g5", "g6"],
)
disc, _ = discretize(df, "equal_width", 3)
K = pd.concat([scaling(disc[["radio", "textura"]], "ordinal", "le"),
               scaling(disc[["diagnostico"]], "nominal")], axis=1)

fc = FormalContext(K)
print(fc.n_obj, fc.n_att)
# 6 8
print(format(fc.ext[0], "06b"), format(fc.itx[0], "08b"))
# 001011 01111111
```

Derivación y clausura con nombres:

```python
print(fc.extent(["radio<=1", "textura<=0"]))
# ['g1', 'g6']
print(fc.intent(["g3", "g5"]))
# ['radio<=2', 'textura<=1', 'textura<=2', 'diagnostico=M']
print(fc.closure(["diagnostico=B"]))
# ['radio<=1', 'radio<=2', 'textura<=2', 'diagnostico=B']
print(fc.closure([]))
# ['radio<=2', 'textura<=2']
```

La clausura de {`diagnostico=B`} agrega `radio<=1`: en estos datos, todo tumor benigno tiene radio menor o igual que 17.13, así que la implicación {`diagnostico=B`} → {`radio<=1`} es válida. La clausura del conjunto vacío son los atributos que tienen todos los objetos.

Lo mismo con máscaras:

```python
B = fc._to_mask(["diagnostico=B"], fc.att_index)
print(B, fc.closure(B))
# 64 102
print(fc._to_names(102, fc.attributes))
# ['radio<=1', 'radio<=2', 'textura<=2', 'diagnostico=B']
```

Todas las intensiones con NextClosure. El índice de cada una es el número del concepto en el Ejemplo 2.10, y el que usan [`lattice.py`](lattice.md) y [`lattice_plot.py`](lattice_plot.md):

```python
intensiones = []
A = fc.closure(0)                          # ∅'' = {radio<=2, textura<=2}
while A is not None:
    intensiones.append(A)
    A = fc.next_closure(A)
print(len(intensiones))
# 10
for k, B in enumerate(intensiones):
    print(k, fc._to_names(fc.extent(B), fc.objects))
# 0 ['g1', 'g2', 'g3', 'g4', 'g5', 'g6']
# 1 ['g1', 'g2', 'g3', 'g5', 'g6']
# 2 ['g3', 'g5']
# 3 ['g1', 'g2', 'g4', 'g6']
# 4 ['g1', 'g2', 'g6']
# 5 ['g1', 'g6']
# 6 ['g1', 'g2', 'g4']
# 7 ['g1', 'g2']
# 8 ['g1']
# 9 []
```

Un solo paso, el del Ejemplo 2.18, desde la intensión del concepto 2:

```python
A = fc._to_mask(["radio<=2", "textura<=1", "textura<=2", "diagnostico=M"], fc.att_index)
print(fc._to_names(fc.next_closure(A), fc.attributes))
# ['radio<=1', 'radio<=2', 'textura<=2', 'diagnostico=B']
```

Con $i = 7$, $5$, $4$ y $2$ el atributo ya está en $A$ y se salta. Con $i = 6$ (`diagnostico=B`) y con $i = 3$ (`textura<=0`), la clausura agrega `radio<=1`, que tiene índice menor, y se rechaza. Con $i = 1$, la clausura de {`radio<=1`} no agrega `radio<=0` y se acepta: es la intensión del concepto 3.

<a name="casos-borde"></a>

## Casos borde

| Situación | Comportamiento |
|---|---|
| Contexto sin objetos ($n = 0$) | Funciona. `extent` siempre da 0 y hay un solo concepto, $(\emptyset, M)$ |
| Contexto sin atributos ($p = 0$) | Funciona. Hay un solo concepto, $(G, \emptyset)$, y `next_closure` devuelve `None` de inmediato |
| NaN en la matriz | Se convierte en verdadero: el objeto queda con el atributo |
| Valores distintos de 0 y 1 | Todo número distinto de cero es verdadero. Con texto, la cadena vacía es falsa y cualquier otra, verdadera |
| Nombre que no existe | `KeyError` |
| Una cadena en lugar de una lista, como `fc.extent("Bird")` | Se recorre letra por letra: da `KeyError: 'B'`, o un resultado equivocado si hay atributos de una sola letra. Siempre hay que pasar una lista, aunque tenga un solo nombre |
| Máscara de NumPy, como `np.int64(3)` | `TypeError`, porque se trata como una lista de nombres. Hay que convertirla con `int(...)` |
| `True` o `False` como máscara | `bool` es un tipo de entero, así que `True` es la máscara del elemento 0 |
| Nombres de filas o de columnas repetidos | El diccionario de índices guarda solo la última posición, así que una consulta por nombre usa una sola de las columnas o filas repetidas. Con máscaras no hay problema |
| Máscara con bits fuera de rango | `IndexError` en `extent` y en la primera forma de `intent_from_extent`; la segunda forma los ignora |
| `next_closure(A)` con $A = M$ | `None` |
| `next_closure(A)` con $A$ no cerrado | Devuelve el menor cerrado mayor que $A$ |
| `cl` que se evalúa como falso | Se reemplaza por `self.closure` sin aviso (ver [`next_closure`](#next-closure)) |

<a name="pruebas"></a>

## Pruebas

Están en [`tests/test_context.py`](../../../tests/test_context.py) y [`tests/test_next_closure.py`](../../../tests/test_next_closure.py). Las que usan contextos aleatorios los generan con `matrices_aleatorias`, de hasta 9 objetos y 7 atributos.

| Prueba | Qué comprueba | Teoría |
|---|---|---|
| `test_bits_devuelve_los_indices_en_orden` | `bits(0)` está vacío y `bits(0b101101)` da `[0, 2, 3, 5]` | Observación 2.9 |
| `test_derivacion_con_nombres` | `extent`, `intent` y `closure` con nombres en un ejemplo de 4 objetos y 3 atributos | Definición 2.1 |
| `test_intensiones_con_las_dos_estrategias` | Las dos formas de `intent_from_extent` dan la intersección de las filas, en 200 contextos con 20 extensiones cada uno | Observación 2.9 |
| `test_conexion_de_galois` | $A \subseteq B'$ si y solo si $B \subseteq A'$, en 200 contextos | Proposición 2.2 (iv) |
| `test_propiedades_de_la_clausura` | La clausura es extensiva, idempotente y monótona, en 200 contextos | Definición 2.3 y Proposición 2.4 |
| `test_ejemplo_pequeno` (NextClosure) | Las 6 intensiones del ejemplo pequeño, en orden | Corolario 2.16 |
| `test_recorre_todas_las_intensiones_una_vez` | NextClosure no repite ni omite intensiones: coinciden con las clausuras de todos los subconjuntos, en 300 contextos | Corolario 2.16 |
| `test_respeta_el_orden_lectico` | Cada intensión es lécticamente menor que la siguiente, en 300 contextos | Teorema 2.15 |
