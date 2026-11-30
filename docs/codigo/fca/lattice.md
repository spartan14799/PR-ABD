# `lattice.py` — Close-by-One y aristas del retículo

> **Archivo:** [`src/fca/lattice.py`](../../../src/fca/lattice.py) · **Fase:** 2 — Núcleo FCA · **Teoría:** §2.3 y §2.4 de los [fundamentos teóricos](../../teoria/teoria.pdf)

## Propósito

`lattice.py` calcula el retículo de conceptos completo: todos los conceptos del contexto y las aristas de su diagrama de Hasse. Los conceptos los obtiene con Close-by-One (CbO), que da los mismos que NextClosure con menos cálculos, y las aristas con la caracterización de los vecinos inferiores de la Proposición 2.23. Su salida es la entrada de [`lattice_plot.py`](lattice_plot.md), que dibuja el diagrama.

Trabaja sobre las máscaras de bits de [`FormalContext`](context.md#mascaras): `ext[j]` es la columna $m_j'$ y `not_ext[j]` su complemento.

## Contenido del módulo

| Nombre | Firma | Descripción |
|---|---|---|
| [`_lectic_key`](#lectic-key) | `(b: int, n: int) -> int` | El número $\kappa(b)$, que ordena las intensiones en orden léctico |
| [`concepts_cbo`](#concepts-cbo) | `(fc: FormalContext) -> list[tuple[int, int]]` | Todos los conceptos (extensión, intensión), en el orden de NextClosure |
| [`make_lattice`](#make-lattice) | `(incidence_matrix: pd.DataFrame) -> tuple[list, list]` | Los conceptos y las aristas del diagrama de Hasse |

## Formato de la salida

`concepts_cbo` y `make_lattice` devuelven la lista de conceptos como pares `(A, B)` de máscaras: `A` es la extensión (bits de objetos) y `B` la intensión (bits de atributos). La posición $k$ de un concepto en la lista es su número: es el que usan las aristas, `hasse_layout`, `reduced_labels` y la opción `show_index` de `plot_lattice`.

La lista está siempre en orden léctico de las intensiones, que es el orden en que las produce NextClosure, así que el número de cada concepto no depende del algoritmo y coincide con el del Ejemplo 2.10 de la teoría. De ahí salen tres propiedades útiles:

- el concepto 0 es el máximo, $(G, G')$, porque $G' = \emptyset''$ es la menor intensión;
- el último es el mínimo, $(M', M)$;
- en toda arista `(i, j)` se cumple `i < j`, porque el concepto de abajo tiene una intensión más grande, y un conjunto es lécticamente menor que cualquiera que lo contenga (Proposición 2.12).

Las aristas son pares `(i, j)` en los que el concepto `j` es un vecino inferior del concepto `i` (Definición 2.22): `i` va arriba, `j` abajo, y no hay ningún concepto entre los dos.

<a name="lectic-key"></a>

## `_lectic_key(b, n)`

Devuelve $\kappa(b) = \sum_{m_i \in b} 2^{n-1-i}$, el número que ordena los conjuntos de atributos en orden léctico: $A \prec B$ si y solo si $\kappa(A) < \kappa(B)$ (Proposición 2.12).

$\kappa$ lee la máscara al revés de como la escribe Python: el atributo 0 es el bit **más** significativo. Por eso la función invierte la cadena binaria de `b` y la completa con ceros hasta $n$ cifras antes de leerla en base 2.

```text
CLAVE_LÉCTICA(b, n)
Entrada: máscara b de un conjunto de atributos; número n de atributos
Salida:  κ(b)

1  s ← cifras binarias de b, del bit 0 al bit n − 1, en ese orden    ▹ el bit 0 queda a la izquierda
2  devolver el número que representa s en base 2
```

Por ejemplo, con los 8 atributos del ejemplo de los tumores, la intensión del concepto 0 es {`radio<=2`, `textura<=2`}, los bits 2 y 5. Python la escribe `0b100100`, y $\kappa = 2^{7-2} + 2^{7-5} = 36$.

**Complejidad:** $O(n)$.

<a name="concepts-cbo"></a>

## `concepts_cbo(fc)`

Calcula todos los conceptos del contexto `fc` con Close-by-One (Definición 2.19 y Teorema 2.20) y los devuelve en orden léctico de las intensiones.

| Parámetro | Tipo | Descripción |
|---|---|---|
| `fc` | `FormalContext` | El contexto. |

**Devuelve** la lista de los $N$ conceptos como pares `(extensión, intensión)` de máscaras.

CbO recorre un árbol cuyos nodos son las intensiones. La raíz es $G'$, y los hijos de una intensión $B$ se obtienen agregando un atributo $m_j$ con $j$ mayor que el último que se agregó, cerrando, y aceptando el resultado solo si la clausura no metió ningún atributo de índice menor que $j$ (la *prueba de canonicidad*). El Teorema 2.20 garantiza que así cada intensión aparece exactamente una vez.

```text
CLOSE_BY_ONE(K)
Entrada: contexto K con n objetos y p atributos
Salida:  todos los conceptos (A, B), en orden léctico de las intensiones

 1  salida ← [(G, G')];  pila ← [(G, G', 0)]           ▹ la raíz es el concepto máximo
 2  mientras la pila no esté vacía:
 3      (A, B, y) ← sacar de la pila
 4      para j ← y, …, p − 1:
 5          si m_j ∈ B entonces continuar
 6          C ← A ∩ m_j'                               ▹ extensión de (B ∪ {m_j})'': un AND
 7          si hay un k < j con m_k ∉ B y C ⊆ m_k' entonces
 8              continuar                              ▹ no canónico: m_k entraría en la clausura
 9          D ← C'                                     ▹ la intensión solo se calcula si pasa la prueba
10          agregar (C, D) a salida;  meter (C, D, j + 1) en la pila
11  ordenar salida por κ(D)                            ▹ el orden de NextClosure
12  devolver salida
```

- **La extensión con un AND.** Si $A = B'$, la extensión de $(B \cup \lbrace m_j \rbrace)''$ es $A \cap m_j'$ (línea 6), así que cada nodo guarda su extensión y cada candidato cuesta un solo AND.
- **La prueba de canonicidad antes de cerrar.** La condición de la Definición 2.19 es que $D$ y $B$ coincidan en los atributos anteriores a $m_j$. Como $B \subseteq D$, basta ver que ningún $m_k$ con $k < j$ y $m_k \notin B$ entra en $D$, y $m_k \in D$ si y solo si $C \subseteq m_k'$, es decir, si `C & not_ext[k] == 0`. Así se descartan los candidatos no canónicos sin calcular su intensión (Observación 2.21). En el código, los $k$ candidatos son los bits de `((1 << j) - 1) & ~b`, que se recorren del menor al mayor con `low = todo & -todo`.
- **La pila.** Los nodos se procesan en profundidad con una pila explícita, sin recursión, así que no hay límite de profundidad. Los hijos se meten en orden creciente de $j$ y se sacan al revés; el orden de salida no importa porque la línea 11 ordena todo al final. La pila nunca tiene más de $p$ elementos.

**Diferencia con NextClosure.** Los dos algoritmos dan exactamente la misma lista. NextClosure calcula clausuras completas y no guarda nada; CbO calcula la extensión con un AND, descarta candidatos antes de cerrar y guarda todos los conceptos, que `make_lattice` necesita de todas formas. Con *Animal Species* (200 objetos, 26 atributos, 7387 conceptos), CbO tarda alrededor de un tercio menos que recorrer las intensiones con `next_closure`, y los dos terminan en menos de un segundo.

**Complejidad:** cada nodo prueba a lo sumo $p$ candidatos, y cada uno cuesta un AND más a lo sumo $p$ operaciones en la prueba de canonicidad, todas con máscaras de $n$ bits; los aceptados cuestan además el cálculo de su intensión. En total son $O(N p^2)$ operaciones con máscaras, más $O(N \log N)$ comparaciones para ordenar. La memoria es la de los $N$ conceptos.

<a name="make-lattice"></a>

## `make_lattice(incidence_matrix)`

Construye el contexto, calcula sus conceptos con `concepts_cbo` y obtiene las aristas del diagrama de Hasse.

| Parámetro | Tipo | Descripción |
|---|---|---|
| `incidence_matrix` | `pd.DataFrame` | La matriz de incidencia, como en [`FormalContext`](context.md#formalcontext). |

**Devuelve** una tupla `(concepts, edges)`: la lista de conceptos de `concepts_cbo` y la lista de aristas `(i, j)`, con `i` el concepto de arriba (ver el [formato de la salida](#formato-de-la-salida)).

La función recibe la matriz, no un `FormalContext`, y construye su propio contexto. Si ya se tiene uno, se construye dos veces, pero eso cuesta solo $O(np)$.

Por la Proposición 2.23, los vecinos inferiores de $(A, B)$ son los conceptos cuya extensión es maximal entre los conjuntos $A \cap m'$ con $m \notin B$:

```text
RETÍCULO(I)
Entrada: matriz de incidencia I
Salida:  la lista de conceptos y la lista de aristas (i, j) del diagrama de Hasse

 1  K ← CONTEXTO(I);  conceptos ← CLOSE_BY_ONE(K)
 2  número ← diccionario de extensión a posición en conceptos
 3  aristas ← lista vacía
 4  para cada concepto (A, B), de número i:
 5      candidatos ← { A ∩ m' : m ∉ B }                ▹ un AND cada uno, sin repetidos
 6      maximales ← lista vacía
 7      para cada C de candidatos, de mayor a menor |C|:
 8          si C no está contenido en ningún elemento de maximales entonces
 9              agregar C a maximales
10      para cada C de maximales:  agregar (i, número[C]) a aristas
11  devolver (conceptos, aristas)
```

- **Por qué los candidatos son extensiones.** $A \cap m' = (B \cup \lbrace m \rbrace)'$ es la intersección de dos extensiones, así que es una extensión y siempre está en el diccionario de la línea 2.
- **Por qué las líneas 7 a 9 dan los maximales.** Un conjunto que contiene estrictamente a $C$ tiene más elementos, así que se revisó antes que $C$. Si se conservó, $C$ se descarta; si se descartó, estaba contenido en uno conservado, que también contiene a $C$.
- **Orden de las aristas.** Salen agrupadas por el concepto de arriba y, dentro de cada grupo, de mayor a menor extensión del concepto de abajo. Para compararlas con otra lista conviene usar `sorted(edges)` o `set(edges)`.

**Complejidad:** cada concepto tiene a lo sumo $p$ candidatos, y la selección de los maximales hace $O(p^2)$ comparaciones de inclusión, así que el total es $O(N p^2)$ operaciones con máscaras de $n$ bits, más el costo de `concepts_cbo`. Hay a lo sumo $p$ aristas por concepto. Con *Animal Species* hay 31 440 aristas, a lo sumo 18 por concepto, y `make_lattice` tarda menos de un segundo.

## Ejemplo

Es el contexto de los tumores de los Ejemplos 2.10 y 2.25 de los [fundamentos teóricos](../../teoria/teoria.pdf), construido como en el [ejemplo de `scaler.py`](../preprocessing/scaler.md#ejemplo):

```python
import pandas as pd
from preprocessing.scaler import discretize, scaling
from fca.context import FormalContext
from fca.lattice import concepts_cbo, make_lattice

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
conceptos = concepts_cbo(fc)
print(len(conceptos))
# 10
for k, (A, B) in enumerate(conceptos[:4]):
    print(k, fc._to_names(A, fc.objects), fc._to_names(B, fc.attributes))
# 0 ['g1', 'g2', 'g3', 'g4', 'g5', 'g6'] ['radio<=2', 'textura<=2']
# 1 ['g1', 'g2', 'g3', 'g5', 'g6'] ['radio<=2', 'textura<=1', 'textura<=2']
# 2 ['g3', 'g5'] ['radio<=2', 'textura<=1', 'textura<=2', 'diagnostico=M']
# 3 ['g1', 'g2', 'g4', 'g6'] ['radio<=1', 'radio<=2', 'textura<=2', 'diagnostico=B']

conceptos, aristas = make_lattice(K)
print(sorted(aristas))
# [(0, 1), (0, 3), (1, 2), (1, 4), (2, 9), (3, 4), (3, 6), (4, 5), (4, 7), (5, 8), (6, 7), (7, 8), (8, 9)]
```

Son las 13 aristas de la Figura 1 de la teoría. Por ejemplo, para el concepto 3, con $A = \lbrace g_1, g_2, g_4, g_6 \rbrace$, los atributos que no están en su intensión dan estos candidatos:

| $m \notin B$ | $m'$ | $A \cap m'$ | ¿Maximal? |
|---|---|---|:-:|
| `radio<=0` | $\lbrace g_1, g_2, g_4 \rbrace$ | $\lbrace g_1, g_2, g_4 \rbrace$ (concepto 6) | sí |
| `textura<=0` | $\lbrace g_1, g_6 \rbrace$ | $\lbrace g_1, g_6 \rbrace$ | no: está en $\lbrace g_1, g_2, g_6 \rbrace$ |
| `textura<=1` | $\lbrace g_1, g_2, g_3, g_5, g_6 \rbrace$ | $\lbrace g_1, g_2, g_6 \rbrace$ (concepto 4) | sí |
| `diagnostico=M` | $\lbrace g_3, g_5 \rbrace$ | $\emptyset$ | no |

Así, el concepto 3 tiene dos vecinos inferiores, el 4 y el 6, y las aristas `(3, 4)` y `(3, 6)`.

## Casos borde

| Situación | Comportamiento |
|---|---|
| Contexto sin objetos | Un solo concepto, $(\emptyset, M)$, y ninguna arista |
| Contexto sin atributos | Un solo concepto, $(G, \emptyset)$, y ninguna arista |
| Filas repetidas | Los objetos repetidos tienen el mismo concepto objeto; el número de conceptos no cambia |
| Columnas repetidas, o columnas que son intersección de otras | El número de conceptos no cambia (Proposición 2.8). Una columna repetida aparece siempre junto a su copia, y una que es intersección de otras aparece exactamente en las intensiones que contienen a esas otras |
| Atributo que tienen todos los objetos | Está en todas las intensiones, también en la del concepto 0 |
| Atributo que no tiene ningún objeto | Solo está en la intensión del concepto mínimo, cuya extensión es vacía |
| Contexto con muchos conceptos | La lista ocupa memoria proporcional a $N$, que puede llegar a $2^{\min(n, p)}$; por ejemplo, el contexto $(S, S, \neq)$ con $\lvert S \rvert = 20$ tiene más de un millón de conceptos (Observación 2.17) |

## Pruebas

Están en [`tests/test_lattice.py`](../../../tests/test_lattice.py). Las que usan contextos aleatorios los generan con `matrices_aleatorias`, de hasta 9 objetos y 7 atributos.

| Prueba | Qué comprueba | Teoría |
|---|---|---|
| `test_ejemplo_pequeno` | El ejemplo de 4 objetos y 3 atributos tiene 6 conceptos y 7 aristas | — |
| `test_conceptos_coinciden_con_fuerza_bruta` | CbO encuentra todas las intensiones y cada par es un concepto: $A' = B$ y $B' = A$, en 300 contextos | Teorema 2.20 |
| `test_mismo_orden_que_next_closure` | CbO da los conceptos en el mismo orden que NextClosure, en 300 contextos | Proposición 2.12 y Corolario 2.16 |
| `test_aristas_son_la_relacion_de_cobertura` | Las aristas son exactamente los pares de conceptos sin ninguno entre los dos, en 200 contextos | Definición 2.22 y Proposición 2.23 |
