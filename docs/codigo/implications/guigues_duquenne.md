# `guigues_duquenne.py` — Base canónica de Guigues–Duquenne

> **Archivo:** [`src/implications/guigues_duquenne.py`](../../../src/implications/guigues_duquenne.py) · **Fase:** 3 — Implicaciones · **Teoría:** §3.1 a §3.4 de los [fundamentos teóricos](../../teoria/teoria.pdf)

## Propósito

Un contexto tiene muchísimas implicaciones válidas, la mayoría redundantes. Este módulo calcula la base de Guigues–Duquenne: la lista más corta de implicaciones de la que se deducen todas las demás (Teoremas 3.6 y 3.8). También escribe las implicaciones como texto, con los nombres de los atributos.

El cálculo combina los otros dos módulos de la fase: recorre los conjuntos con el [`next_closure`](../fca/context.md#next-closure) de `context.py`, pero con la clausura respecto de las implicaciones que lleva encontradas, que calcula [`ImplicationClosure`](armstrong.md#implicationclosure) de `armstrong.py`.

## Contenido del módulo

| Nombre | Firma | Descripción |
|---|---|---|
| [`guigues_duquenne`](#guigues-duquenne) | `(fc: FormalContext) -> list[Implication]` | La base, con las premisas en orden léctico |
| [`implication_to_str`](#texto) | `(impl, fc, sep=", ", arrow=" → ") -> str` | Una implicación como texto |
| [`format_implications`](#texto) | `(L, fc) -> list[str]` | Una lista de implicaciones como texto |

Una implicación es un par `(A, B)` de máscaras de atributos, como en [`armstrong.py`](armstrong.md#representacion): `A` es la premisa y `B` la conclusión. Los ejemplos importan los módulos desde `src/`, igual que los de los [demás documentos](../fca/context.md#contenido-del-módulo); las pruebas se describen [al final](#pruebas).

## Qué es la base

- Una implicación $X \to Y$ es **válida** si todo objeto que tiene los atributos de $X$ tiene también los de $Y$ (Definición 3.1). Equivale a $Y \subseteq X''$ (Proposición 3.2), así que se comprueba con una clausura: `(Y & ~fc.closure(X)) == 0`. Es una regla de asociación de confianza 1: un solo objeto que no la cumpla la invalida.
- Una **base** es una lista de implicaciones válidas de la que se deducen todas las válidas (Definición 3.3). Deducir es calcular una clausura: $\mathcal{L} \models X \to Y$ si y solo si $Y \subseteq \mathcal{L}(X)$ (Proposición 3.4), que es lo que calcula [`armstrong.py`](armstrong.md).
- Una **pseudo-intensión** es un conjunto $P$ que no es cerrado, $P \neq P''$, y que contiene la clausura de toda pseudo-intensión estrictamente contenida en él (Definición 3.5).
- La **base de Guigues–Duquenne** tiene una implicación $P \to P'' \setminus P$ por cada pseudo-intensión $P$. Es una base sin implicaciones redundantes (Teorema 3.6), y ninguna base tiene menos implicaciones (Teorema 3.8).
- El conjunto vacío es una pseudo-intensión si y solo si hay atributos que tienen todos los objetos, y entonces la base empieza con $\emptyset \to G'$ (Proposición 3.9). Con la escala ordinal y sin valores faltantes, el atributo `col<=máx` de cada variable es de este tipo (Corolario 1.14), así que en este proyecto la base casi siempre empieza así.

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

## Cómo leer la base

Las premisas son pseudo-intensiones, así que suelen ser largas: incluyen todo lo que se deduce de las premisas más pequeñas, como los atributos universales `radio<=2` y `textura<=2`. La teoría da dos formas de hacerlas más legibles, que el módulo todavía no implementa y que conviene agregar para el notebook 03:

1. **Premisas reducidas** (Proposición 3.9). Cada premisa $P$ se puede reemplazar por un $P^0 \subseteq P$ cuya clausura contenga la conclusión, y la lista sigue siendo una base del mismo tamaño. Un $P^0$ minimal se obtiene quitando atributos uno por uno:

   ```text
   PREMISA_REDUCIDA(P, C)                       ▹ C = P'' ∖ P, la conclusión
   1  P⁰ ← P
   2  para cada atributo m ∈ P, en orden:
   3      si C ⊆ (P⁰ ∖ {m})'' entonces P⁰ ← P⁰ ∖ {m}
   4  devolver P⁰
   ```

   Con los tumores da la columna «Premisa reducida» del Ejemplo 3.13: $\emptyset$, {`diagnostico=M`}, {`diagnostico=B`}, {`textura<=0`}, {`radio<=1`}, {`diagnostico=B`, `diagnostico=M`} y {`radio<=0`}. Así, la segunda implicación se lee «todo tumor maligno tiene textura menor o igual que 21.37».

2. **Implicaciones de fondo** (Definición 3.12). Las escalas producen implicaciones que valen en cualquier conjunto de datos, como `radio<=0` → `radio<=1`. La parte de una conclusión que se deduce de ellas no dice nada sobre los datos y se puede separar. Calcularla requiere saber de qué variable y de qué escala sale cada atributo, información que hoy está solo en los nombres de las columnas. En el ejemplo, las implicaciones 1 y 6 son enteramente de fondo.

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

<a name="pruebas"></a>

## Pruebas

Están en [`tests/test_guigues_duquenne.py`](../../../tests/test_guigues_duquenne.py). Las que usan contextos aleatorios los generan con `matrices_aleatorias`, de hasta 9 objetos y 7 atributos, y comparan con las versiones de fuerza bruta de `tests/utilidades.py`.

| Prueba | Qué comprueba | Teoría |
|---|---|---|
| `test_ejemplo_a_implica_b` | Si todo objeto con a tiene b, pero no al revés, la base es `{a} → {b}` | Teorema 3.6 |
| `test_atributo_universal_da_premisa_vacia` | Si todos los objetos tienen c, la base es `{∅} → {c}` | Proposición 3.9 y Corolario 1.14 |
| `test_premisas_son_las_pseudo_intensiones` | Las premisas son exactamente las pseudo-intensiones calculadas con la definición, y cada conclusión es $A'' \setminus A$, en 300 contextos | Definición 3.5 y Teorema 3.6 |
| `test_base_completa_y_no_redundante` | Con la base se deduce la clausura de todo conjunto, y ninguna implicación se deduce de las demás, en 300 contextos | Proposición 3.4 y Teorema 3.6 |
