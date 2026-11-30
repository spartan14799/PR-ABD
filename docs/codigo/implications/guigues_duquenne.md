# `guigues_duquenne.py` — Base canónica de Guigues–Duquenne

> **Archivo:** [`src/implications/guigues_duquenne.py`](../../../src/implications/guigues_duquenne.py) · **Fase:** 3 — Implicaciones · **Teoría:** §3.1 a §3.4 de los [fundamentos teóricos](../../teoria/teoria.pdf)

## Propósito

Un contexto tiene muchísimas implicaciones válidas, la mayoría redundantes. Este módulo calcula la base de Guigues–Duquenne: la lista más corta de implicaciones de la que se deducen todas las demás (Teoremas 3.6 y 3.8). También escribe las implicaciones como texto, con los nombres de los atributos, y tiene dos herramientas para [leer la base](#leer): las premisas reducidas y la separación entre lo que aporta la escala y lo que dicen los datos.

El cálculo combina los otros dos módulos de la fase: recorre los conjuntos con el [`next_closure`](../fca/context.md#next-closure) de `context.py`, pero con la clausura respecto de las implicaciones que lleva encontradas, que calcula [`ImplicationClosure`](armstrong.md#implicationclosure) de `armstrong.py`.

## Contenido del módulo

| Nombre | Firma | Descripción |
|---|---|---|
| [`guigues_duquenne`](#guigues-duquenne) | `(fc: FormalContext) -> list[Implication]` | La base, con las premisas en orden léctico |
| [`implication_to_str`](#texto) | `(impl, fc, sep=", ", arrow=" → ") -> str` | Una implicación como texto |
| [`format_implications`](#texto) | `(L, fc) -> list[str]` | Una lista de implicaciones como texto |
| [`reduce_premises`](#reduce-premises) | `(base, fc) -> list[Implication]` | La base con cada premisa reducida a una premisa minimal |
| [`blocks_by_variable`](#blocks-by-variable) | `(attributes) -> list[list]` | Los atributos escalados, agrupados por la variable de la que salen |
| [`background_closure`](#background-closure) | `(fc, blocks) -> Callable[[int], int]` | La clausura respecto de las implicaciones de fondo |

Una implicación es un par `(A, B)` de máscaras de atributos, como en [`armstrong.py`](armstrong.md#representacion): `A` es la premisa y `B` la conclusión. Los ejemplos importan los módulos desde `src/`, igual que los de los [demás documentos](../fca/context.md#contenido-del-módulo); las pruebas se describen [al final](#pruebas).

## Qué es la base

- Una implicación $X \to Y$ es **válida** si todo objeto que tiene los atributos de $X$ tiene también los de $Y$ (Definición 3.1). Equivale a $Y \subseteq X''$ (Proposición 3.2), así que se comprueba con una clausura: `(Y & ~fc.closure(X)) == 0`. Es una regla de asociación de confianza 1: un solo objeto que no la cumpla la invalida.
- Una **base** es una lista de implicaciones válidas de la que se deducen todas las válidas (Definición 3.3). Deducir es calcular una clausura: $\mathcal{L} \models X \to Y$ si y solo si $Y \subseteq \mathcal{L}(X)$ (Proposición 3.4), que es lo que calcula [`armstrong.py`](armstrong.md).
- Una **pseudo-intensión** es un conjunto $P$ que no es cerrado, $P \neq P''$, y que contiene la clausura de toda pseudo-intensión estrictamente contenida en él (Definición 3.5).
- La **base de Guigues–Duquenne** tiene una implicación $P \to P'' \setminus P$ por cada pseudo-intensión $P$. Es una base sin implicaciones redundantes (Teorema 3.6), y ninguna base tiene menos implicaciones (Teorema 3.8).
- El conjunto vacío es una pseudo-intensión si y solo si hay atributos que tienen todos los objetos, y entonces la base empieza con $\emptyset \to G'$ (Proposición 3.9). Con la escala ordinal y sin valores faltantes, el atributo `col<=máx` de cada variable es de este tipo (Corolario 1.14). Los notebooks 01 y 01b quitan esos atributos, porque no cambian la estructura del retículo, así que las bases de los dos contextos del proyecto no tienen premisa vacía; el ejemplo de los tumores, que los conserva, sí.

<a name="guigues-duquenne"></a>

## `guigues_duquenne(fc)`

Calcula la base de Guigues–Duquenne del contexto con el algoritmo del Corolario 3.11.

| Parámetro | Tipo | Descripción |
|---|---|---|
| `fc` | `FormalContext` | El contexto. |

**Devuelve** la lista de implicaciones `(A, B)` en la que cada `A` es una pseudo-intensión y `B` es $A'' \setminus A$: la conclusión no repite los atributos de la premisa. Las premisas van en orden léctico. La lista es el atributo `F` del objeto `ImplicationClosure` que se usa por dentro.

```text
GUIGUES_DUQUENNE(K)
Entrada: contexto K
Salida:  la lista L de implicaciones P → P'' ∖ P, una por pseudo-intensión, en orden léctico

1  L ← lista vacía
2  A ← ∅                                       ▹ el menor conjunto en orden léctico
3  mientras A ≠ None:
4      C ← A''
5      si C ≠ A entonces                       ▹ A no es cerrado: es una pseudo-intensión
6          agregar A → C ∖ A a L
7      A ← SIGUIENTE_CLAUSURA(A, X ↦ L(X))     ▹ next_closure con la clausura respecto de L
8  devolver L
```

El código sigue el pseudocódigo línea por línea (los comentarios son de este documento):

```python
def guigues_duquenne(fc: FormalContext) -> list:
    ic = ImplicationClosure()
    A = ic(0)                          # ∅: todavía no hay implicaciones
    while A is not None:
        C = fc.closure(A)
        if C != A:
            ic.add(A, C & ~A)          # A → A'' ∖ A
        A = fc.next_closure(A, ic)     # ic es la clausura X ↦ L(X)
    return ic.F
```

**Por qué funciona.** Por la Proposición 3.10, si $\mathcal{L}$ tiene las implicaciones de las pseudo-intensiones lécticamente menores o iguales que $A$, el menor conjunto mayor que $A$ que respeta $\mathcal{L}$ es la siguiente intensión o pseudo-intensión. Eso es justo lo que calcula `next_closure` con la clausura respecto de $\mathcal{L}$, porque NextClosure sirve para cualquier operador de clausura (Teorema 2.15) y $X \mapsto \mathcal{L}(X)$ lo es (Proposición 3.4). Así, el ciclo pasa por todas las intensiones (en las que $C = A$ y no se agrega nada) y por todas las pseudo-intensiones (en las que se agrega su implicación), en orden léctico.

- **El orden de las líneas 6 y 7 importa.** La implicación de $A$ se agrega antes de buscar el siguiente conjunto, porque la Proposición 3.10 pide que $\mathcal{L}$ ya la incluya. Por eso la clausura tiene que ser un objeto que crece mientras el ciclo avanza, y no una función fija.
- **Dependencia con `next_closure`.** `next_closure` reemplaza su argumento `cl` por la clausura del contexto si `cl` se evalúa como falso. Un `ImplicationClosure` siempre se evalúa como verdadero, así que funciona; si algún día se le agrega `__len__`, al empezar sin implicaciones se evaluaría como falso y la base saldría incompleta (ver [`next_closure`](../fca/context.md#next-closure)).

**Complejidad.** El ciclo visita $N + P$ conjuntos, donde $N$ es el número de intensiones y $P$ el de pseudo-intensiones. En cada visita calcula una clausura $A''$, de costo $O(np)$, y `next_closure` calcula a lo sumo $p$ clausuras respecto de $\mathcal{L}$, cada una de costo lineal en el tamaño de $\mathcal{L}$ (Teorema 4.3). El algoritmo pasa por todas las intensiones aunque no den implicaciones, así que cuesta al menos lo mismo que calcular los conceptos. $P$ puede ser exponencial en el tamaño del contexto, y contar las pseudo-intensiones es #P-difícil (Kuznetsov, 2004). Con *Animal Species* (200 objetos, 26 atributos) hay 7387 intensiones y 1408 pseudo-intensiones; el cálculo hace 27 777 clausuras respecto de $\mathcal{L}$ y tarda unos segundos.

<a name="texto"></a>

## `implication_to_str(impl, fc, sep=", ", arrow=" → ")` y `format_implications(L, fc)`

`implication_to_str` escribe una implicación como texto, con los nombres de los atributos en el orden de las columnas.

| Parámetro | Tipo | Descripción |
|---|---|---|
| `impl` | `tuple[int, int]` | La implicación `(A, B)`. |
| `fc` | `FormalContext` | El contexto, de donde salen los nombres. |
| `sep` | `str` | Separador entre nombres. Por defecto, `", "`. |
| `arrow` | `str` | Flecha entre premisa y conclusión. Por defecto, `" → "`. |

**Devuelve** un texto de la forma `{a, b} → {c}`. Un conjunto vacío se escribe `∅`, así que la premisa vacía aparece como `{∅}`: en este formato significa «premisa vacía», no el conjunto que contiene al vacío.

`format_implications(L, fc)` aplica `implication_to_str` a cada implicación de `L`, con el separador y la flecha por defecto, y devuelve la lista de textos. Para usar otros, por ejemplo `" -> "` en un archivo de texto plano, se llama a `implication_to_str` directamente.

**Complejidad:** $O(p)$ por implicación.

<a name="ejemplo"></a>

## Ejemplo

Es la base del contexto de los tumores del Ejemplo 3.13 de los [fundamentos teóricos](../../teoria/teoria.pdf), con el contexto construido como en el [ejemplo de `scaler.py`](../preprocessing/scaler.md#ejemplo):

```python
import pandas as pd
from preprocessing.scaler import discretize, scaling
from fca.context import FormalContext
from implications.guigues_duquenne import (format_implications, guigues_duquenne,
                                           implication_to_str)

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
print(len(base))
# 7
for linea in format_implications(base, fc):
    print(linea)
# {∅} → {radio<=2, textura<=2}
# {radio<=2, textura<=2, diagnostico=M} → {textura<=1}
# {radio<=2, textura<=2, diagnostico=B} → {radio<=1}
# {radio<=2, textura<=0, textura<=2} → {radio<=1, textura<=1, diagnostico=B}
# {radio<=1, radio<=2, textura<=2} → {diagnostico=B}
# {radio<=1, radio<=2, textura<=1, textura<=2, diagnostico=B, diagnostico=M} → {radio<=0, textura<=0}
# {radio<=0, radio<=2, textura<=2} → {radio<=1, diagnostico=B}
print(base[1])
# (164, 16)
print(implication_to_str(base[1], fc, arrow=" -> "))
# {radio<=2, textura<=2, diagnostico=M} -> {textura<=1}
```

La segunda implicación es el par de máscaras `(0b10100100, 0b00010000)`: premisa {`radio<=2`, `textura<=2`, `diagnostico=M`} (bits 2, 5 y 7) y conclusión {`textura<=1`} (bit 4).

De estas siete implicaciones se deduce cualquier otra implicación válida del contexto. Por ejemplo, la clausura de {`diagnostico=M`} respecto de la base es la misma que en el contexto:

```python
from implications.armstrong import attribute_closure

X = fc._to_mask(["diagnostico=M"], fc.att_index)
print(fc._to_names(attribute_closure(X, base), fc.attributes))
# ['radio<=2', 'textura<=1', 'textura<=2', 'diagnostico=M']
print(attribute_closure(X, base) == fc.closure(X))
# True
```

La primera implicación agrega `radio<=2` y `textura<=2`, y con eso se cumple la premisa de la segunda, que agrega `textura<=1`.

<a name="leer"></a>

## Cómo leer la base

Las premisas son pseudo-intensiones, así que suelen ser largas: incluyen todo lo que se deduce de las premisas más pequeñas, como los atributos universales `radio<=2` y `textura<=2`. Y parte de cada conclusión no la dicen los datos sino la escala, como `radio<=0` → `radio<=1`. Las funciones de esta sección separan lo que la base dice sobre los datos.

<a name="reduce-premises"></a>

### `reduce_premises(base, fc)`

Reemplaza cada premisa por una premisa minimal con la misma conclusión (Proposición 3.9 (2)).

| Parámetro | Tipo | Descripción |
|---|---|---|
| `base` | `list[Implication]` | Una lista de implicaciones válidas $P \to C$, normalmente la de `guigues_duquenne(fc)`. |
| `fc` | `FormalContext` | El contexto, para calcular las clausuras. |

**Devuelve** una lista del mismo tamaño y en el mismo orden, con $P^0 \to C$ en lugar de cada $P \to C$: $P^0 \subseteq P$, $C \subseteq (P^0)''$, y no se le puede quitar a $P^0$ ningún atributo sin perder esa propiedad.

```text
PREMISA_REDUCIDA(P, C)                       ▹ C = P'' ∖ P, la conclusión
1  P⁰ ← P
2  para cada atributo m ∈ P, en el orden de las columnas:
3      si C ⊆ (P⁰ ∖ {m})'' entonces P⁰ ← P⁰ ∖ {m}
4  devolver P⁰
```

- **Sigue siendo una base.** Cada $P^0 \to C$ es válida, porque $C \subseteq (P^0)''$. De $P^0 \to C$ se deduce $P \to C$, porque $P^0 \subseteq P$, así que la lista sigue siendo completa, y no puede tener menos implicaciones que la base de Guigues–Duquenne (Teorema 3.8).
- **$P^0$ es minimal** porque la clausura es monótona: si un atributo no se pudo quitar cuando $P^0$ era más grande, tampoco se puede quitar después.
- **No es única.** Otro orden de los atributos puede dar otra premisa minimal. La lista reducida ya no es la base canónica, porque sus premisas no son pseudo-intensiones.

**Complejidad:** una clausura en el contexto por cada atributo de cada premisa, cada una de costo $O(np)$. Con las 338 implicaciones del contexto del cáncer tarda centésimas de segundo.

<a name="blocks-by-variable"></a>

### `blocks_by_variable(attributes)`

Agrupa los atributos según la variable de la que salen, con los nombres que les pone [`scaling`](../preprocessing/scaler.md#scaling): la variable es lo que va antes del primer `<=`, `>=` o `=`. Así, `radius_mean<=12.25` y `radius_mean>=14.78` van al bloque de `radius_mean`, y `diagnosis=M` al de `diagnosis`.

**Devuelve** una lista de listas de nombres, en el orden en que aparece el primer atributo de cada bloque. Si los nombres siguen otra convención, los bloques se pueden escribir a mano.

<a name="background-closure"></a>

### `background_closure(fc, blocks)`

Devuelve la clausura $X \mapsto \mathcal{L}_F(X)$ respecto de las implicaciones de fondo (Definición 3.12), como una función de máscaras en máscaras.

| Parámetro | Tipo | Descripción |
|---|---|---|
| `fc` | `FormalContext` | El contexto escalado. |
| `blocks` | lista de listas de nombres | Los atributos de cada variable, por ejemplo `blocks_by_variable(fc.attributes)`. Los bloques no pueden compartir atributos, y los atributos que no estén en ninguno no tienen implicaciones de fondo. |

Las implicaciones de fondo son las que produce la escala en cualquier conjunto de datos: con la escala ordinal, `radio<=0` → `radio<=1`; con la nominal, que dos valores de una misma variable se excluyen. La función las deduce de los mismos datos: para cada bloque toma las filas distintas del contexto restringido a sus columnas, que son las filas de la escala que aparecen, y cuenta como de fondo las implicaciones válidas en ese contexto pequeño.

```text
CLAUSURA_DE_FONDO(X)
Entrada: máscara X; los bloques b_1, …, b_k, con sus filas distintas F_1, …, F_k
Salida:  L_F(X)

1  W ← X
2  para cada bloque b_i:
3      S ← las filas f ∈ F_i que contienen a X ∩ b_i
4      si S está vacío entonces devolver M       ▹ X ∩ b_i es contradictorio: X → M es de fondo
5      W ← W ∪ (intersección de las filas de S)  ▹ la clausura de X ∩ b_i en el contexto del bloque
6  devolver W
```

- **Basta cerrar bloque por bloque.** Cada implicación de fondo tiene la premisa y la conclusión en un mismo bloque, salvo las contradicciones, que concluyen todos los atributos. Por eso $\mathcal{L}_F(X)$ es la unión de las clausuras de las partes de $X$, o $M$ si alguna parte es contradictoria.
- **Contradicciones.** Si ninguna fila del bloque contiene a $X \cap b_i$, ningún objeto puede tener esos atributos a la vez, por la forma de la escala: `diagnostico=B` y `diagnostico=M` con la escala nominal, o `radius_mean<=12.25` y `radius_mean>=14.78` con la interordinal. La implicación $X \to M$ es entonces de fondo, como $\{(m{=}v), (m{=}w)\} \to N$ en la §3.4.
- **Las filas salen de los datos.** Si algún valor de la escala no aparece en los datos, las implicaciones que se deben a esa ausencia también cuentan como de fondo. Con la discretización por frecuencias iguales aparecen todos los intervalos, así que en este proyecto no pasa.
- **Son válidas en los datos.** Las filas de cada bloque son partes de filas del contexto, así que $\mathcal{L}_F(X) \subseteq X''$ para todo $X$.

Para separar una implicación $P \to C$ de la base, su **parte de fondo** es `C & fondo(P)` y su **parte de los datos**, `C & ~fondo(P)` (Definición 3.12), con `fondo = background_closure(fc, bloques)`. Las dos se calculan con la premisa original $P$, no con la reducida.

**Complejidad:** construir la función recorre una vez el contexto, con $O(nk)$ operaciones para $k$ bloques. Cada llamada cuesta una operación con máscaras por cada fila distinta de cada bloque: con la escala interordinal de 3 intervalos, 3 filas por variable.

## Ejemplo de lectura

Con el contexto y la base del [ejemplo anterior](#ejemplo):

```python
from implications.guigues_duquenne import (background_closure, blocks_by_variable,
                                           reduce_premises)

reducida = reduce_premises(base, fc)
for linea in format_implications(reducida, fc):
    print(linea)
# {∅} → {radio<=2, textura<=2}
# {diagnostico=M} → {textura<=1}
# {diagnostico=B} → {radio<=1}
# {textura<=0} → {radio<=1, textura<=1, diagnostico=B}
# {radio<=1} → {diagnostico=B}
# {diagnostico=B, diagnostico=M} → {radio<=0, textura<=0}
# {radio<=0} → {radio<=1, diagnostico=B}
bloques = blocks_by_variable(fc.attributes)
print(bloques)
# [['radio<=0', 'radio<=1', 'radio<=2'], ['textura<=0', 'textura<=1', 'textura<=2'], ['diagnostico=B', 'diagnostico=M']]
fondo = background_closure(fc, bloques)
print(fc._to_names(fondo(0), fc.attributes))
# ['radio<=2', 'textura<=2']
X = fc._to_mask(["radio<=0"], fc.att_index)
print(fc._to_names(fondo(X), fc.attributes))
# ['radio<=0', 'radio<=1', 'radio<=2', 'textura<=2']
for (P, C), (P0, _) in zip(base, reducida):
    print(implication_to_str((P0, C & ~fondo(P)), fc))
# {∅} → {∅}
# {diagnostico=M} → {textura<=1}
# {diagnostico=B} → {radio<=1}
# {textura<=0} → {radio<=1, diagnostico=B}
# {radio<=1} → {diagnostico=B}
# {diagnostico=B, diagnostico=M} → {∅}
# {radio<=0} → {diagnostico=B}
```

Son las columnas «Premisa reducida» y «Parte de los datos» del Ejemplo 3.13. El último ciclo combina las dos lecturas: la premisa reducida con la parte de los datos de la conclusión, que sigue siendo una implicación válida porque la parte de los datos está contenida en $C \subseteq (P^0)''$. Las implicaciones 1 y 6 son enteramente de fondo: la primera dice que todo radio y toda textura están en su escala, y la sexta, que ningún tumor es benigno y maligno a la vez. La segunda se lee «todo tumor maligno tiene textura menor o igual que 21.37», y la tercera y la quinta juntas, que un tumor es benigno si y solo si su radio es menor o igual que 17.13.

## Casos borde

| Situación | Comportamiento |
|---|---|
| Ningún atributo lo tienen todos los objetos | No hay implicación con premisa vacía |
| Hay atributos que tienen todos los objetos | La primera implicación es `{∅} → {...}`, con esos atributos |
| Todo conjunto de atributos es cerrado, como en el contexto $(S, S, \neq)$ | La base es vacía: no hay implicaciones válidas, salvo las triviales |
| Contexto sin objetos | Si hay atributos, una sola implicación, $\emptyset \to M$: sin objetos, toda implicación es válida |
| Contexto sin atributos | La base es vacía |
| Un atributo que no tiene ningún objeto | Aparece en una premisa cuya conclusión son todos los atributos que no están en ella, porque ningún objeto cumple esa premisa |
| Dos atributos que ningún objeto tiene a la vez, como `diagnostico=B` y `diagnostico=M` | Lo mismo: la implicación 6 del ejemplo tiene los dos en la premisa y concluye todos los atributos que faltan |
| Contexto grande | El número de implicaciones puede ser grande: 1408 con *Animal Species* |
| `reduce_premises` con la premisa vacía | Queda vacía |
| `reduce_premises` con una implicación que no es válida | Queda igual: ningún subconjunto de la premisa tiene la conclusión en su clausura |
| `background_closure` con un atributo que no está en ningún bloque | Ese atributo no tiene implicaciones de fondo |
| `background_closure` con bloques que comparten atributos | `ValueError` |
| `background_closure` con un nombre que no es un atributo del contexto | `KeyError` |
| `background_closure` en un contexto sin objetos | Ningún bloque tiene filas, así que la clausura de fondo de todo conjunto es $M$ |

<a name="pruebas"></a>

## Pruebas

Están en [`tests/test_guigues_duquenne.py`](../../../tests/test_guigues_duquenne.py). Las que usan contextos aleatorios los generan con `matrices_aleatorias`, de hasta 9 objetos y 7 atributos, y comparan con las versiones de fuerza bruta de `tests/utilidades.py`.

| Prueba | Qué comprueba | Teoría |
|---|---|---|
| `test_ejemplo_a_implica_b` | Si todo objeto con a tiene b, pero no al revés, la base es `{a} → {b}` | Teorema 3.6 |
| `test_atributo_universal_da_premisa_vacia` | Si todos los objetos tienen c, la base es `{∅} → {c}` | Proposición 3.9 y Corolario 1.14 |
| `test_premisas_son_las_pseudo_intensiones` | Las premisas son exactamente las pseudo-intensiones calculadas con la definición, y cada conclusión es $A'' \setminus A$, en 300 contextos | Definición 3.5 y Teorema 3.6 |
| `test_base_completa_y_no_redundante` | Con la base se deduce la clausura de todo conjunto, y ninguna implicación se deduce de las demás, en 300 contextos | Proposición 3.4 y Teorema 3.6 |
| `test_premisas_reducidas_y_partes_de_los_datos_del_ejemplo` | Las columnas «Premisa reducida» y «Parte de los datos» del ejemplo de la teoría | Ejemplo 3.13 |
| `test_premisas_reducidas_son_minimales_y_forman_una_base` | Cada premisa reducida está contenida en la original, su clausura contiene la conclusión y no le sobra ningún atributo; la lista reducida sigue siendo una base, en 300 contextos | Proposición 3.9 |
| `test_bloques_por_variable` | Los atributos `<=` y `>=` de una variable van al mismo bloque | §3.4 |
| `test_clausura_de_fondo_por_definicion` | `background_closure` da lo mismo que aplicar hasta el punto fijo las implicaciones de fondo escritas una por una, y nunca sale de la clausura en el contexto, en 300 contextos con bloques al azar | Definición 3.12 |
| `test_bloques_que_comparten_atributos_dan_error` | Dos bloques con un atributo en común dan `ValueError` | Definición 3.12 |
