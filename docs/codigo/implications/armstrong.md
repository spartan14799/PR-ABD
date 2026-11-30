# `armstrong.py` — Clausura, dependencias funcionales y claves candidatas

> **Archivo:** [`src/implications/armstrong.py`](../../../src/implications/armstrong.py) · **Fase:** 3 — Implicaciones · **Teoría:** §3.1 y §4.1 a §4.3 de los [fundamentos teóricos](../../teoria/teoria.pdf)

## Propósito

Dada una lista $\mathcal{L}$ de implicaciones y un conjunto de atributos $X$, este módulo calcula la clausura $\mathcal{L}(X)$: el menor conjunto que contiene a $X$ y respeta todas las implicaciones de $\mathcal{L}$ (Definición 3.3). Es la herramienta básica de la Fase 3, porque responde tres preguntas:

- si una implicación se deduce de una lista: $\mathcal{L} \models X \to Y$ si y solo si $Y \subseteq \mathcal{L}(X)$ (Proposición 3.4);
- si se puede derivar con los axiomas de Armstrong, que es lo mismo (Teorema 4.2);
- si una lista es una base del contexto: $\mathcal{L}(X) = X''$ para todo $X$ (Proposición 3.4).

Además, es el operador de clausura que [`guigues_duquenne`](guigues_duquenne.md) le pasa a `next_closure`.

El módulo tiene dos implementaciones del algoritmo LinClosure (Teorema 4.3): `attribute_closure`, para una lista fija, e `ImplicationClosure`, para una lista que crece.

La segunda parte del módulo trabaja sobre la tabla discretizada, no sobre el contexto escalado: calcula las [dependencias funcionales](#dependencias) entre columnas, traduciéndolas a implicaciones de un contexto auxiliar, y las [claves candidatas](#claves) de la tabla.

## Contenido del módulo

| Nombre | Firma | Descripción |
|---|---|---|
| `Implication` | `tuple[int, int]` | Tipo de una implicación: (premisa, conclusión) |
| [`attribute_closure`](#attribute-closure) | `(X: int, F: list[Implication]) -> int` | $\mathcal{L}(X)$, construyendo los contadores en cada llamada |
| [`ImplicationClosure`](#implicationclosure) | clase | Lista de implicaciones que crece con `add` y que se llama como una función |
| `ImplicationClosure.add` | `(A: int, B: int) -> None` | Agrega la implicación $A \to B$ |
| `ImplicationClosure.__call__` | `(X: int) -> int` | $\mathcal{L}(X)$ con las implicaciones agregadas hasta el momento |
| [`agree_sets`](#agree-sets) | `(df: pd.DataFrame) -> list[int]` | Los conjuntos de acuerdo distintos de los pares de filas de una tabla |
| [`pair_context`](#pair-context) | `(df: pd.DataFrame) -> pd.DataFrame` | El contexto de pares, cuyas implicaciones son las dependencias de la tabla |
| [`maximal_sets`](#maximal-sets) | `(sets: Iterable[int]) -> list[int]` | Los conjuntos maximales de una lista |
| [`minimal_transversals`](#maximal-sets) | `(edges: Iterable[int]) -> list[int]` | Los conjuntos minimales que cortan a todos los de una lista |
| [`candidate_keys`](#candidate-keys) | `(df: pd.DataFrame) -> list[int]` | Todas las claves candidatas de una tabla |
| [`candidate_key`](#candidate-key) | `(closure, n_att: int) -> int` | Una clave candidata, con una clausura por columna |
| [`essential_attributes`](#candidate-key) | `(closure, n_att: int) -> int` | Las columnas que están en todas las claves |

Los ejemplos importan los módulos desde `src/`, igual que los de los [demás documentos](../fca/context.md#contenido-del-módulo); las pruebas se describen [al final](#pruebas).

<a name="representacion"></a>

## Representación de las implicaciones

Una implicación $A \to B$ es la tupla `(A, B)`, con `A` y `B` máscaras de atributos como las de [`FormalContext`](../fca/context.md#mascaras): el bit $j$ es el atributo de la columna $j$. En el contexto de los tumores, {`diagnostico=M`} → {`textura<=1`} es `(0b10000000, 0b00010000)`. Para pasar de nombres a máscaras se usa `fc._to_mask(nombres, fc.att_index)`, y para escribir una implicación con nombres, [`implication_to_str`](guigues_duquenne.md#texto).

El módulo no conoce el contexto: trabaja con cualquier lista de pares de máscaras.

## Clausura y axiomas de Armstrong

Los axiomas de Armstrong (Definición 4.1) son tres reglas para derivar implicaciones a partir de otras:

| Regla | De | Se obtiene |
|---|---|---|
| R1, reflexividad | $Y \subseteq X$ | $X \to Y$ |
| R2, aumentación | $X \to Y$ | $X \cup Z \to Y \cup Z$ |
| R3, transitividad | $X \to Y$ y $Y \to Z$ | $X \to Z$ |

El Teorema 4.2 dice que una implicación se deriva de $\mathcal{L}$ con estas reglas si y solo si su conclusión está en la clausura de su premisa. La demostración es constructiva: cada atributo que la clausura agrega se justifica con una implicación de $\mathcal{L}$ aplicada con R1 a R3. Por eso el módulo no aplica las reglas una por una: calcular la clausura **es** validar con los axiomas, y cuesta tiempo lineal.

| Pregunta | Cálculo | Teoría |
|---|---|---|
| ¿Es válida $X \to Y$ en el contexto? | `(Y & ~fc.closure(X)) == 0` (no necesita este módulo) | Proposición 3.2 |
| ¿Se deduce $X \to Y$ de la lista `L`? | `(Y & ~attribute_closure(X, L)) == 0` | Proposición 3.4 y Teorema 4.2 |
| ¿Qué atributos se deducen de $X$ con `L`? | `attribute_closure(X, L) & ~X` | Definición 3.3 |
| ¿Es `L` una base del contexto? | La función `es_base` del [ejemplo](#es-base) | Proposición 3.4 y Teorema 3.6 |

<a name="attribute-closure"></a>

## `attribute_closure(X, F)`

Calcula la clausura de `X` respecto de la lista de implicaciones `F` con LinClosure (Teorema 4.3).

| Parámetro | Tipo | Descripción |
|---|---|---|
| `X` | `int` | Máscara del conjunto de atributos. |
| `F` | `list[tuple[int, int]]` | Las implicaciones `(A, B)`. |

**Devuelve** la máscara de $\mathcal{F}(X)$.

```text
CLAUSURA_ATRIBUTOS(X, F)
Entrada: máscara X; lista F de implicaciones (A_k, B_k)
Salida:  F(X), el menor conjunto que contiene a X y respeta F

 1  para cada k:  falta[k] ← |A_k|                       ▹ atributos de la premisa que faltan
 2  para cada atributo j:  lista[j] ← { k : j ∈ A_k }
 3  W ← X;  cola ← los atributos de X
 4  para cada k con A_k = ∅:                             ▹ su contador nunca bajaría
 5      nuevos ← B_k ∖ W;  W ← W ∪ nuevos;  agregar nuevos a la cola
 6  mientras la cola no esté vacía:
 7      j ← sacar de la cola
 8      para cada k ∈ lista[j]:
 9          falta[k] ← falta[k] − 1
10          si falta[k] = 0 entonces                     ▹ la premisa A_k ya está en W
11              nuevos ← B_k ∖ W
12              W ← W ∪ nuevos;  agregar nuevos a la cola
13  devolver W
```

- **Cada atributo entra una vez a la cola**, cuando se agrega a $W$, así que el contador de una implicación baja exactamente una vez por cada atributo de su premisa, y llega a cero justo cuando la premisa está completa en $W$.
- **Las premisas vacías van aparte** (líneas 4 y 5): su contador empieza en cero y nunca se revisaría.
- **El orden de la cola no importa.** El código usa una lista como pila (`pop` saca el último), pero el resultado es el mismo con cualquier orden.
- **Los contadores se construyen en cada llamada.** Las líneas 1 y 2 recorren todas las premisas aunque se apliquen pocas implicaciones. Para calcular muchas clausuras con la misma lista conviene `ImplicationClosure`.

Por qué el resultado es correcto (Teorema 4.3): $W$ nunca sale de $\mathcal{F}(X)$, porque una conclusión se agrega solo cuando su premisa ya está en $W$; y al vaciarse la cola, toda implicación con la premisa en $W$ tiene su conclusión en $W$, así que $W$ respeta $\mathcal{F}$.

**Complejidad:** $O\bigl(\lvert M \rvert + \sum_k (\lvert A_k \rvert + \lvert B_k \rvert)\bigr)$ operaciones (Teorema 4.3), lineal en el tamaño de la entrada.

<a name="implicationclosure"></a>

## `ImplicationClosure`

Es una lista de implicaciones que se puede llamar como una función para calcular clausuras. Se usa así:

```text
ic ← ImplicationClosure()
ic.add(A, B)        ▹ agrega A → B; se puede llamar entre clausuras
W ← ic(X)           ▹ clausura de X respecto de las implicaciones agregadas hasta ahora
ic.F                ▹ la lista de implicaciones, en el orden en que se agregaron
```

| Atributo | Contenido |
|---|---|
| `F` | La lista de implicaciones `(A, B)` |
| `size[k]` | $\lvert A_k \rvert$, el tamaño de cada premisa |
| `by_att[j]` | Las posiciones $k$ de las implicaciones cuya premisa contiene al atributo $j$ |
| `empty` | La unión de las conclusiones de las implicaciones con premisa vacía |

`add(A, B)` agrega la implicación a `F` y su posición a `by_att[j]` para cada atributo $j$ de `A`, en $O(\lvert A \rvert)$. Si `A` es vacía, une `B` a `empty`.

```text
LLAMAR(X)
Entrada: máscara X
Salida:  L(X), con las implicaciones agregadas hasta ahora

1  W ← X ∪ empty                                ▹ las conclusiones de premisa vacía, de una vez
2  cola ← los atributos de W;  falta ← diccionario vacío
3  mientras la cola no esté vacía:
4      j ← sacar de la cola
5      para cada k ∈ by_att[j]:
6          c ← (falta[k] si ya existe, si no size[k]) − 1
7          si c > 0 entonces falta[k] ← c
8          si no:  nuevos ← B_k ∖ W;  W ← W ∪ nuevos;  agregar nuevos a la cola
9  devolver W
```

**Diferencia con `attribute_closure`.** Las listas `by_att` se construyen una sola vez, al agregar cada implicación, y los contadores se crean solo para las implicaciones que la llamada toca, en un diccionario. Así, cada llamada cuesta lo proporcional a los atributos de $W$ y a las implicaciones con algún atributo de la premisa en $W$, no al tamaño de toda la lista. Es lo que necesita `guigues_duquenne`, que agrega una implicación cada vez que encuentra una pseudo-intensión y calcula muchas clausuras entre una y otra: con *Animal Species*, 27 777 clausuras con una lista que llega a 1408 implicaciones.

- **No hay forma de quitar implicaciones.** Para empezar de nuevo se crea otro objeto.
- **Siempre se evalúa como verdadero.** La clase no define `__len__` ni `__bool__`, y `next_closure` depende de eso, porque reemplaza su argumento `cl` si se evalúa como falso. Si se le agrega `__len__` (por ejemplo, para contar implicaciones), hay que cambiar antes esa línea de `next_closure` (ver [`next_closure`](../fca/context.md#next-closure)).

**Complejidad:** `add` cuesta $O(\lvert A \rvert)$, y cada llamada a lo sumo lo mismo que `attribute_closure`, sin el costo de construir las listas.

## Ejemplo

Con atributos de una letra, un bit cada uno, como en las pruebas:

```python
from implications.armstrong import ImplicationClosure, attribute_closure

a, b, c, d = 1, 2, 4, 8
F = [(a, b), (b, c), (0, d)]                 # a → b, b → c y ∅ → d
print(attribute_closure(a, F) == a | b | c | d)
# True
print(attribute_closure(c, F) == c | d)
# True

ic = ImplicationClosure()
for A, B in F:
    ic.add(A, B)
print(ic(a) == attribute_closure(a, F), len(ic.F))
# True 3
```

Con la base de Guigues–Duquenne de los tumores (Ejemplo 3.13 de los [fundamentos teóricos](../../teoria/teoria.pdf)), con el contexto construido como en el [ejemplo de `scaler.py`](../preprocessing/scaler.md#ejemplo):

```python
import pandas as pd
from preprocessing.scaler import discretize, scaling
from fca.context import FormalContext
from implications.guigues_duquenne import guigues_duquenne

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
base = guigues_duquenne(fc)

X = fc._to_mask(["textura<=0"], fc.att_index)
W = attribute_closure(X, base)
print(fc._to_names(W, fc.attributes))
# ['radio<=1', 'radio<=2', 'textura<=0', 'textura<=1', 'textura<=2', 'diagnostico=B']
print(W == fc.closure(X))
# True

Y = fc._to_mask(["diagnostico=B"], fc.att_index)
print((Y & ~W) == 0)                          # ¿se deduce {textura<=0} → {diagnostico=B}?
# True
Z = fc._to_mask(["radio<=0"], fc.att_index)
print((Z & ~W) == 0)                          # ¿se deduce {textura<=0} → {radio<=0}?
# False
```

La clausura de {`textura<=0`} se obtiene en dos pasos, y cada uno es una derivación con los axiomas, como en la demostración del Teorema 4.2:

1. La implicación 1, $\emptyset \to$ {`radio<=2`, `textura<=2`}, tiene la premisa vacía: $W$ pasa a ser {`radio<=2`, `textura<=0`, `textura<=2`}.
2. Con eso se completa la premisa de la implicación 4, que agrega `radio<=1`, `textura<=1` y `diagnostico=B`.

Después se completan las premisas de las implicaciones 3 y 5, que no agregan nada nuevo, y la cola se vacía. El resultado coincide con la clausura en el contexto, como debe ser, porque la base es completa.

<a name="es-base"></a>

**Comprobar si una lista es una base.** La Proposición 3.4 pide comparar $\mathcal{L}(X)$ con $X''$ para los $2^p$ subconjuntos de atributos, lo que solo es posible con pocos atributos. Basta, en cambio, con que cada implicación de la lista sea válida (*correcta*) y que de la lista se deduzca cada implicación de la base de Guigues–Duquenne (*completa*): como de la base se deducen todas las implicaciones válidas (Teorema 3.6), de la lista también. Son $\lvert \mathcal{L} \rvert$ clausuras en el contexto más una clausura respecto de $\mathcal{L}$ por implicación de la base:

```python
def es_base(L, fc):
    """True si L es una base de fc: todas sus implicaciones son válidas y de ella
    se deducen todas las de la base de Guigues-Duquenne."""
    correcta = all((B & ~fc.closure(A)) == 0 for A, B in L)
    completa = all((C & ~attribute_closure(P, L)) == 0 for P, C in guigues_duquenne(fc))
    return correcta and completa

print(es_base(base, fc), es_base(base[:-1], fc))
# True False
```

Sin la última implicación la lista deja de ser una base, porque la base de Guigues–Duquenne no tiene implicaciones redundantes.

<a name="dependencias"></a>

## Dependencias funcionales

Una **dependencia funcional** $X \to Y$ entre columnas de una tabla se cumple si dos filas que coinciden en las columnas de $X$ coinciden también en las de $Y$ (Definición 4.4). El **conjunto de acuerdo** de dos filas son las columnas en que coinciden, y el **contexto de pares** tiene una fila por cada par de filas de la tabla, con su conjunto de acuerdo, y una columna por columna de la tabla (Definición 4.5). El Teorema 4.6 traduce un problema en el otro: $X \to Y$ se cumple en la tabla si y solo si la implicación $X \to Y$ es válida en el contexto de pares. Así, lo que el proyecto ya calcula para implicaciones sirve para dependencias:

| Pregunta sobre la tabla `r` | Cálculo, con `fc_r = FormalContext(pair_context(r))` | Teoría |
|---|---|---|
| ¿Se cumple $X \to Y$? | `(Y & ~fc_r.closure(X)) == 0` | Teorema 4.6 |
| ¿Qué columnas determina $X$? | `fc_r.closure(X)`, que es $X^{+}$ | §4.2 |
| ¿Cuál es la lista más corta de dependencias? | `guigues_duquenne(fc_r)` | Teoremas 3.6 y 4.6 |
| ¿Es $X$ superclave? | `fc_r.closure(X) == fc_r.full_att` | Definición 4.8 |

Las máscaras de columnas funcionan igual que las de atributos: el bit $j$ es la columna $j$ de la tabla. Las dependencias se buscan en la tabla discretizada, así que dependen de los intervalos elegidos: con intervalos más gruesos, más filas coinciden en $X$ y es más difícil que $X \to Y$ se cumpla.

<a name="agree-sets"></a>

### `agree_sets(df)`

Calcula los conjuntos de acuerdo distintos de los pares de filas de `df`.

| Parámetro | Tipo | Descripción |
|---|---|---|
| `df` | `pd.DataFrame` | La tabla, con valores de cualquier tipo. Solo se usan las columnas, no el índice. |

**Devuelve** la lista ordenada de las máscaras, sin repetidas.

```text
CONJUNTOS_DE_ACUERDO(r)
Entrada: tabla r con filas t_1, …, t_n y columnas c_0, …, c_{p−1}
Salida:  los conjuntos distintos ag(t_i, t_j) = { c : t_i[c] = t_j[c] }, con i < j

1  cambiar los valores de cada columna por códigos enteros    ▹ pd.factorize
2  S ← ∅
3  para i = 1, …, n − 1:
4      comparar la fila i con las filas i + 1, …, n, columna por columna
5      convertir cada fila de esa comparación en una máscara y agregarla a S
6  devolver S, ordenado
```

- **Por filas, para ahorrar memoria.** El paso $i$ usa una matriz de $(n - i) \times p$ booleanos, que numpy empaqueta en bytes y convierte en máscaras; nunca se guardan los $n(n-1)/2$ pares a la vez, solo los conjuntos distintos. Con las 31 columnas de *Breast Cancer Wisconsin*, sin las filas repetidas, son 160 461 pares y 124 011 conjuntos distintos, y el cálculo tarda menos de un segundo.
- **Códigos en lugar de valores.** `pd.factorize` le da a cada valor distinto de una columna un entero, así que la función sirve igual con números, textos o categorías.
- **Valores faltantes.** Dos faltantes en la misma columna cuentan como iguales (`use_na_sentinel=False`). La Definición 4.4 supone que no hay faltantes; con esta convención, un faltante se comporta como un valor más.

**Complejidad:** $O(n^2 p)$ comparaciones, hechas por numpy, y $O(np)$ de memoria por paso, más la lista de resultados.

<a name="pair-context"></a>

### `pair_context(df)`

Construye el contexto de pares de `df`, con una fila por conjunto de acuerdo distinto.

**Devuelve** un `DataFrame` booleano con las columnas de `df` y una fila por cada máscara de `agree_sets(df)`, en el mismo orden, con índice 0, 1, 2, … Se le pasa a `FormalContext` como cualquier matriz de incidencia.

Basta una fila por conjunto de acuerdo distinto porque las implicaciones válidas de un contexto no cambian si se repiten filas: un conjunto respeta una implicación o no, sin importar cuántas veces aparezca. Por eso el contexto de la tabla de 31 columnas tiene 124 011 filas y no 160 461. Lo que se pierde es cuántos pares comparten cada conjunto de acuerdo, que no hace falta para las dependencias exactas.

**Complejidad:** la de `agree_sets`, más $O(kp)$ para construir la matriz, con $k$ conjuntos de acuerdo distintos.

<a name="claves"></a>

## Claves candidatas

Una **superclave** es un conjunto de columnas que determina todas las demás, $X^{+} = R$, y una **clave candidata** es una superclave minimal (Definición 4.8). En una tabla sin filas repetidas, $X$ es superclave si y solo si no hay dos filas que coincidan en todas las columnas de $X$, es decir, si $X$ no está contenido en ningún conjunto de acuerdo. La Proposición 4.9 da tres cálculos, uno por función:

| Función | Calcula | Teoría |
|---|---|---|
| `candidate_keys(df)` | Todas las claves: los conjuntos minimales que cortan a los complementos de los conjuntos de acuerdo maximales | Proposición 4.9 (1) |
| `candidate_key(closure, n_att)` | Una clave, con $\lvert R \rvert$ clausuras | Proposición 4.9 (2) |
| `essential_attributes(closure, n_att)` | Las columnas que están en todas las claves | Proposición 4.9 (3) |

Las dos últimas reciben la clausura de las dependencias como una función, para no depender de cómo se calcule: puede ser la del contexto de pares, `fc_r.closure`, o la de una lista de dependencias, `lambda X: attribute_closure(X, F)`. Como solo hacen $\lvert R \rvert$ clausuras, sirven también cuando hay demasiadas claves para listarlas todas.

**Antes hay que quitar las filas repetidas** (`df.drop_duplicates()`). Dos filas iguales coinciden en todas las columnas, y entonces ningún conjunto de columnas es superclave (Ejemplo 4.10): `candidate_keys` devuelve la lista vacía. `candidate_key` y `essential_attributes` no lo pueden detectar, porque la clausura de $R$ siempre es $R$, así que con filas repetidas devuelven conjuntos que no son claves.

<a name="maximal-sets"></a>

### `maximal_sets(sets)` y `minimal_transversals(edges)`

`maximal_sets` devuelve, ordenados y sin repetidos, los conjuntos de la lista que no están contenidos estrictamente en otro de ella. Recorre los conjuntos del más grande al más pequeño y conserva los que no están contenidos en uno ya conservado, con $O(k \cdot k_{\max})$ comparaciones de máscaras para $k$ conjuntos y $k_{\max}$ maximales.

`minimal_transversals` calcula los **transversales minimales** de una lista de conjuntos (las aristas de un hipergrafo): los conjuntos minimales que cortan a todas las aristas. Usa el método clásico de Berge, que agrega las aristas una por una:

```text
TRANSVERSALES_MINIMALES(E)
Entrada: lista E de conjuntos
Salida:  los conjuntos minimales T con T ∩ e ≠ ∅ para toda e ∈ E

1  T ← {∅}                                           ▹ sin aristas, el vacío las corta a todas
2  para cada e ∈ E, de la más pequeña a la más grande:
3      si e = ∅ entonces devolver la lista vacía     ▹ nada corta una arista vacía
4      T' ← { t ∈ T : t ∩ e ≠ ∅ } ∪ { t ∪ {v} : t ∈ T, t ∩ e = ∅, v ∈ e }
5      T ← los elementos minimales de T'
6  devolver T, del más pequeño al más grande
```

**Por qué funciona.** Después de agregar $e_1, \dots, e_k$, $T$ tiene exactamente los transversales minimales de esas $k$ aristas. Todo elemento de $T'$ corta a las $k$. Y todo conjunto $S$ que las corta contiene algún $t$ de la lista anterior, porque corta a las primeras $k - 1$: si $t$ corta a $e_k$, $t \in T'$; si no, $S$ corta a $e_k$ en algún $v$, y $t \cup \{v\} \subseteq S$ está en $T'$. Así, los transversales minimales son los minimales de $T'$.

**Complejidad:** el número de transversales puede crecer exponencialmente con el número de aristas, y las listas intermedias pueden ser más largas que el resultado. Con los 19 conjuntos de acuerdo maximales de la tabla de 31 columnas del cáncer da las 68 claves en menos de un segundo; con cientos de aristas puede no terminar en un tiempo razonable.

<a name="candidate-keys"></a>

### `candidate_keys(df)`

Calcula todas las claves candidatas de `df` (Proposición 4.9 (1)).

```text
CLAVES(r)
Entrada: tabla r sin filas repetidas, con columnas R
Salida:  todas sus claves candidatas

1  A ← los conjuntos de acuerdo maximales de r       ▹ maximal_sets(agree_sets(r))
2  devolver TRANSVERSALES_MINIMALES({ R ∖ a : a ∈ A })
```

$X$ es superclave si no está contenido en ningún conjunto de acuerdo, es decir, si corta a $R \setminus a$ para todo conjunto de acuerdo $a$. Basta revisar los maximales, porque si $X \subseteq a$ y $a$ está contenido en un maximal $a_{\max}$, también $X \subseteq a_{\max}$. Las claves, que son las superclaves minimales, son entonces los transversales minimales.

**Devuelve** la lista de máscaras de las claves, de la más pequeña a la más grande. Si `df` tiene filas repetidas, algún conjunto de acuerdo es $R$ y su complemento es vacío, así que la lista es vacía; si tiene menos de dos filas, no hay pares y la única clave es el conjunto vacío, `[0]`.

**Complejidad:** la de `agree_sets` más la de `minimal_transversals` sobre los complementos de los maximales.

<a name="candidate-key"></a>

### `candidate_key(closure, n_att)` y `essential_attributes(closure, n_att)`

| Parámetro | Tipo | Descripción |
|---|---|---|
| `closure` | función de `int` en `int` | La clausura de las dependencias, $X \mapsto X^{+}$. |
| `n_att` | `int` | El número de columnas, $\lvert R \rvert$. |

`candidate_key` devuelve la máscara de una clave candidata, quitando columnas como en la Proposición 4.9 (2):

```text
UNA_CLAVE(R, cl)
Entrada: el conjunto R de columnas; la clausura cl de las dependencias
Salida:  una clave candidata

1  K ← R
2  para cada a ∈ R, en el orden de las columnas:
3      si cl(K ∖ {a}) = R entonces K ← K ∖ {a}      ▹ K ∖ {a} sigue siendo superclave
4  devolver K
```

El resultado es minimal porque la clausura es monótona: si una columna no se pudo quitar cuando $K$ era más grande, tampoco se puede quitar después. Otro orden de las columnas puede dar otra clave.

`essential_attributes` devuelve la máscara de las columnas que están en todas las claves (Proposición 4.9 (3)): la columna $a$ está en todas si y solo si $R \setminus \{a\}$ no es superclave, es decir, si $a \notin \mathrm{cl}(R \setminus \{a\})$.

**Complejidad:** $\lvert R \rvert$ llamadas a `closure` en cada función. Con el contexto de pares de la tabla de 31 columnas, las 31 clausuras tardan milésimas de segundo.

## Ejemplo de dependencias y claves

Son los Ejemplos 4.7 y 4.10 de los [fundamentos teóricos](../../teoria/teoria.pdf): la tabla `disc` del ejemplo anterior, con radio, textura y diagnóstico, vista como relación. Las filas de `g3` y `g5` son iguales, así que primero se quita una:

```python
from implications.armstrong import (agree_sets, candidate_key, candidate_keys,
                                    essential_attributes, maximal_sets, pair_context)
from implications.guigues_duquenne import format_implications

r = disc.drop_duplicates()
print(list(r.index))
# ['g1', 'g2', 'g3', 'g4', 'g6']
print(agree_sets(r))
# [0, 2, 4, 5, 6]
fc_r = FormalContext(pair_context(r))
print(format_implications(guigues_duquenne(fc_r), fc_r))
# ['{radio} → {diagnostico}']
print(fc_r.closure(["textura"]), fc_r.closure(["radio"]))
# ['textura'] ['radio', 'diagnostico']
```

Los cinco conjuntos de acuerdo son $\emptyset$, {`textura`}, {`diagnostico`}, {`radio`, `diagnostico`} y {`textura`, `diagnostico`}, con los bits 0 (`radio`), 1 (`textura`) y 2 (`diagnostico`). Todo par que coincide en el radio coincide en el diagnóstico, así que se cumple radio → diagnóstico, que es toda la base de dependencias. La textura, en cambio, no determina nada: $\{\mathrm{textura}\}^{+} = \{\mathrm{textura}\}$.

```python
print([fc_r._to_names(a, fc_r.attributes) for a in maximal_sets(agree_sets(r))])
# [['radio', 'diagnostico'], ['textura', 'diagnostico']]
print([fc_r._to_names(K, fc_r.attributes) for K in candidate_keys(r)])
# [['radio', 'textura']]
print(fc_r._to_names(candidate_key(fc_r.closure, 3), fc_r.attributes))
# ['radio', 'textura']
print(fc_r._to_names(essential_attributes(fc_r.closure, 3), fc_r.attributes))
# ['radio', 'textura']
print(candidate_keys(disc))                   # con la fila repetida
# []
```

Los complementos de los dos conjuntos de acuerdo maximales son {`textura`} y {`radio`}, así que la única clave es {`radio`, `textura`}, y las dos columnas están en todas las claves. Sin quitar la fila repetida no hay ninguna clave, porque `g3` y `g5` coinciden en todo.

## Casos borde

| Situación | Comportamiento |
|---|---|
| Lista vacía | Devuelve `X` |
| Implicación con premisa vacía | Su conclusión está en toda clausura |
| Implicaciones repetidas | Cada una tiene su contador; el resultado no cambia |
| Implicación trivial, con $B \subseteq A$ | No agrega nada |
| Premisa con un atributo que nunca llega a $W$ | La implicación nunca se aplica |
| `X` o `F` con bits que no son atributos del contexto | Se tratan como un atributo más: el módulo no conoce el contexto |
| `ImplicationClosure` con implicaciones agregadas entre llamadas | Cada llamada usa las que haya en ese momento |
| `agree_sets` o `pair_context` con menos de dos filas | No hay pares: lista vacía, o un contexto sin objetos, en el que la clausura de cualquier conjunto es $R$ |
| Tabla con valores faltantes | Dos faltantes en la misma columna cuentan como iguales |
| Columna constante | Está en todos los conjuntos de acuerdo: $\emptyset \to$ columna es una dependencia, y la columna no está en ninguna clave |
| `candidate_keys` con filas repetidas | Lista vacía: ningún conjunto de columnas las distingue |
| `candidate_keys` con menos de dos filas | `[0]`: el conjunto vacío es la única clave |
| `candidate_key` o `essential_attributes` con filas repetidas | No lo detectan: hay que quitarlas antes con `drop_duplicates` |
| `minimal_transversals` sin aristas | `[0]`: el conjunto vacío corta a todas |
| `minimal_transversals` con una arista vacía | Lista vacía: nada la corta |

<a name="pruebas"></a>

## Pruebas

Las de la clausura están en [`tests/test_armstrong.py`](../../../tests/test_armstrong.py). Además, `test_base_completa_y_no_redundante` de [`test_guigues_duquenne.py`](../../../tests/test_guigues_duquenne.py) usa la misma idea, con la clausura de punto fijo de `tests/utilidades.py`.

| Prueba | Qué comprueba | Teoría |
|---|---|---|
| `test_transitividad` | Con a → b y b → c, la clausura de {a} es {a, b, c}, y la de {d} es {d} | Definición 4.1 (R3) |
| `test_premisa_con_varios_atributos` | Una implicación ab → c solo se aplica cuando están a y b | Teorema 4.3 |
| `test_premisa_vacia` | Una implicación ∅ → d agrega d siempre, con las dos implementaciones | Teorema 4.3 |
| `test_las_dos_implementaciones_coinciden_con_el_punto_fijo` | `attribute_closure` e `ImplicationClosure` dan lo mismo que aplicar las implicaciones hasta que nada cambie, en 500 listas aleatorias con 10 conjuntos cada una | Proposición 3.4 y Teorema 4.3 |

Las de dependencias y claves están en [`tests/test_dependencias.py`](../../../tests/test_dependencias.py). Las tablas aleatorias tienen hasta 8 filas y 5 columnas, con valores 0, 1 y 2, e incluyen tablas con 0 o 1 filas y con filas repetidas; las genera `relaciones_aleatorias` de `tests/utilidades.py`, junto con las versiones de fuerza bruta.

| Prueba | Qué comprueba | Teoría |
|---|---|---|
| `test_ejemplo_de_la_teoria` | Los conjuntos de acuerdo, la base de dependencias y la única clave del ejemplo de la teoría | Ejemplos 4.7 y 4.10 |
| `test_filas_repetidas_no_tienen_clave` | Con una fila repetida no hay claves, y sin ella vuelve a estar {radio, textura} | Ejemplo 4.10 |
| `test_conjuntos_de_acuerdo_por_definicion` | `agree_sets` da lo mismo que comparar cada par de filas, en 300 tablas y en 100 más de hasta 12 columnas, en las que cada máscara ocupa más de un byte | Definición 4.5 |
| `test_dependencias_son_implicaciones_del_contexto_de_pares` | Para todo $X$ y toda columna $a$, $X \to a$ se cumple según la definición si y solo si $a$ está en la clausura de $X$ en el contexto de pares, en 200 tablas | Teorema 4.6 |
| `test_claves_por_definicion` | `candidate_keys` da las superclaves minimales calculadas con la definición, `candidate_key` da una de ellas y `essential_attributes` su intersección, en 300 tablas | Proposición 4.9 |
| `test_relacion_con_exponencialmente_muchas_claves` | Con tres pares de columnas iguales hay $2^3 = 8$ claves y ninguna columna está en todas | §4.3 |
| `test_transversales_minimales_por_definicion` | `minimal_transversals` da lo mismo que la definición en 300 listas aleatorias, y los casos sin aristas y con una arista vacía | Proposición 4.9 (1) |
| `test_conjuntos_maximales` | `maximal_sets` quita los repetidos y los conjuntos contenidos en otros | Proposición 4.9 (1) |
