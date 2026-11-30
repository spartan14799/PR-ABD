# `armstrong.py` — Clausura de atributos respecto de implicaciones

> **Archivo:** [`src/implications/armstrong.py`](../../../src/implications/armstrong.py) · **Fase:** 3 — Implicaciones · **Teoría:** §3.1 y §4.1 de los [fundamentos teóricos](../../teoria/teoria.pdf); lo que falta, en §4.2 y §4.3

## Propósito

Dada una lista $\mathcal{L}$ de implicaciones y un conjunto de atributos $X$, este módulo calcula la clausura $\mathcal{L}(X)$: el menor conjunto que contiene a $X$ y respeta todas las implicaciones de $\mathcal{L}$ (Definición 3.3). Es la herramienta básica de la Fase 3, porque responde tres preguntas:

- si una implicación se deduce de una lista: $\mathcal{L} \models X \to Y$ si y solo si $Y \subseteq \mathcal{L}(X)$ (Proposición 3.4);
- si se puede derivar con los axiomas de Armstrong, que es lo mismo (Teorema 4.2);
- si una lista es una base del contexto: $\mathcal{L}(X) = X''$ para todo $X$ (Proposición 3.4).

Además, es el operador de clausura que [`guigues_duquenne`](guigues_duquenne.md) le pasa a `next_closure`.

El módulo tiene dos implementaciones del algoritmo LinClosure (Teorema 4.3): `attribute_closure`, para una lista fija, e `ImplicationClosure`, para una lista que crece. Las dependencias funcionales y las claves candidatas, la otra parte de la Fase 3, todavía no están implementadas (ver [lo que falta](#pendiente)).

## Contenido del módulo

| Nombre | Firma | Descripción |
|---|---|---|
| `Implication` | `tuple[int, int]` | Tipo de una implicación: (premisa, conclusión) |
| [`attribute_closure`](#attribute-closure) | `(X: int, F: list[Implication]) -> int` | $\mathcal{L}(X)$, construyendo los contadores en cada llamada |
| [`ImplicationClosure`](#implicationclosure) | clase | Lista de implicaciones que crece con `add` y que se llama como una función |
| `ImplicationClosure.add` | `(A: int, B: int) -> None` | Agrega la implicación $A \to B$ |
| `ImplicationClosure.__call__` | `(X: int) -> int` | $\mathcal{L}(X)$ con las implicaciones agregadas hasta el momento |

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

<a name="pendiente"></a>

## Lo que falta: dependencias funcionales y claves candidatas

El README marca este módulo como «en progreso». La parte que falta trabaja sobre la tabla original (discretizada), no sobre el contexto escalado, y su teoría está en la §4.2 y la §4.3:

| Tarea | Resultado | Cómo se apoya en el código actual |
|---|---|---|
| Dependencias funcionales de una tabla | Teorema 4.6: $X \to Y$ se cumple en la tabla si y solo si es una implicación válida en el contexto de pares (Definición 4.5) | Construir el contexto de pares, con una fila por cada conjunto de acuerdo distinto y una columna por columna de la tabla; `FormalContext` y `guigues_duquenne` dan la lista más corta de dependencias |
| Clausura $X^{+}$ | §4.2 | `closure` del contexto de pares, o `attribute_closure` con su base |
| Una clave candidata | Proposición 4.9 (2) | Quitar atributos uno por uno mientras la clausura siga siendo toda la tabla |
| Atributos que están en todas las claves | Proposición 4.9 (3) | $a$ está en todas si y solo si $a \notin \mathcal{F}(R \setminus \lbrace a \rbrace)$ |
| Todas las claves | Proposición 4.9 (1) | Conjuntos minimales que cortan los complementos de los conjuntos de acuerdo maximales; puede haber exponencialmente muchas |

```text
UNA_CLAVE(R, cl)                               ▹ cl: la clausura de las dependencias
Entrada: el conjunto R de columnas; un operador de clausura cl
Salida:  una clave candidata

1  K ← R
2  para cada a ∈ R:
3      si cl(K ∖ {a}) = R entonces K ← K ∖ {a}  ▹ K ∖ {a} sigue siendo superclave
4  devolver K
```

Antes de buscar dependencias hay que quitar las filas repetidas (`drop_duplicates`): dos filas iguales coinciden en todas las columnas, y entonces ningún conjunto de columnas es clave (Ejemplo 4.10).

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

<a name="pruebas"></a>

## Pruebas

Están en [`tests/test_armstrong.py`](../../../tests/test_armstrong.py). Además, `test_base_completa_y_no_redundante` de [`test_guigues_duquenne.py`](../../../tests/test_guigues_duquenne.py) usa la misma idea, con la clausura de punto fijo de `tests/utilidades.py`.

| Prueba | Qué comprueba | Teoría |
|---|---|---|
| `test_transitividad` | Con a → b y b → c, la clausura de {a} es {a, b, c}, y la de {d} es {d} | Definición 4.1 (R3) |
| `test_premisa_con_varios_atributos` | Una implicación ab → c solo se aplica cuando están a y b | Teorema 4.3 |
| `test_premisa_vacia` | Una implicación ∅ → d agrega d siempre, con las dos implementaciones | Teorema 4.3 |
| `test_las_dos_implementaciones_coinciden_con_el_punto_fijo` | `attribute_closure` e `ImplicationClosure` dan lo mismo que aplicar las implicaciones hasta que nada cambie, en 500 listas aleatorias con 10 conjuntos cada una | Proposición 3.4 y Teorema 4.3 |
