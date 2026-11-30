"""Funciones auxiliares para las pruebas.

Incluye un generador de contextos aleatorios y versiones de fuerza bruta de los
algoritmos, que son lentas pero obviamente correctas y sirven de referencia.
"""
import random

import numpy as np
import pandas as pd


def matrices_aleatorias(cantidad: int, semilla: int, max_obj: int = 9, max_att: int = 7):
    """Genera matrices de incidencia aleatorias, siempre las mismas para una semilla.

    Pueden tener 0 objetos o 0 atributos, para probar también los casos borde.
    """
    rng = random.Random(semilla)
    for _ in range(cantidad):
        n = rng.randint(0, max_obj)
        m = rng.randint(0, max_att)
        p = rng.choice([0.2, 0.5, 0.8])
        datos = np.array(
            [[rng.random() < p for _ in range(m)] for _ in range(n)], dtype=bool
        ).reshape(n, m)
        yield pd.DataFrame(
            datos,
            index=[f"g{i}" for i in range(n)],
            columns=[f"m{j}" for j in range(m)],
        )


def intensiones_fuerza_bruta(fc) -> set[int]:
    """Todas las intensiones: la clausura B'' de cada subconjunto B de atributos."""
    return {fc.closure(B) for B in range(1 << fc.n_att)}


def todas_las_intensiones(fc) -> list[int]:
    """Intensiones en el orden en que las produce NextClosure."""
    resultado, A = [], fc.closure(0)
    while A is not None:
        resultado.append(A)
        A = fc.next_closure(A)
    return resultado


def es_lecticamente_menor(A: int, B: int) -> bool:
    """A < B en orden léctico: el atributo de menor índice en que difieren está en B."""
    diferencia = A ^ B
    if diferencia == 0:
        return False
    menor = diferencia & -diferencia
    return bool(B & menor)


def cobertura_fuerza_bruta(extensiones: list[int]) -> set[tuple[int, int]]:
    """Pares (i, j) tales que la extensión j está justo debajo de la i en el retículo."""
    pares = set()
    for i, a in enumerate(extensiones):
        for j, b in enumerate(extensiones):
            if b == a or b & a != b:
                continue                                   # b no está contenida en a
            entre = any(c not in (a, b) and b & c == b and c & a == c for c in extensiones)
            if not entre:
                pares.add((i, j))
    return pares


def pseudo_intensiones_fuerza_bruta(fc) -> list[int]:
    """Pseudo-intensiones según la definición: P no es cerrado y contiene la
    clausura de toda pseudo-intensión Q contenida estrictamente en P."""
    pseudo = []
    for P in sorted(range(1 << fc.n_att), key=int.bit_count):
        if fc.closure(P) == P:
            continue
        if all(fc.closure(Q) & ~P == 0 for Q in pseudo if Q & P == Q and Q != P):
            pseudo.append(P)
    return pseudo


def clausura_punto_fijo(X: int, implicaciones) -> int:
    """Clausura de X: aplica las implicaciones (A, B) hasta que nada cambie."""
    W = X
    cambio = True
    while cambio:
        cambio = False
        for A, B in implicaciones:
            if A & W == A and B & ~W:
                W |= B
                cambio = True
    return W


def relaciones_aleatorias(cantidad: int, semilla: int, max_filas: int = 8,
                          max_columnas: int = 5, max_valores: int = 3):
    """Genera tablas aleatorias de valores enteros, siempre las mismas para una semilla.

    Pueden tener 0 o 1 filas y filas repetidas, para probar también los casos borde.
    """
    rng = random.Random(semilla)
    for _ in range(cantidad):
        n = rng.randint(0, max_filas)
        p = rng.randint(1, max_columnas)
        valores = rng.randint(1, max_valores)
        yield pd.DataFrame(
            [[rng.randrange(valores) for _ in range(p)] for _ in range(n)],
            columns=[f"c{j}" for j in range(p)],
            dtype=int,
        )


def acuerdos_fuerza_bruta(df) -> set[int]:
    """Conjunto de acuerdo de cada par de filas: las columnas en que coinciden."""
    filas = df.to_numpy().tolist()
    p = df.shape[1]
    return {
        sum(1 << c for c in range(p) if filas[i][c] == filas[j][c])
        for i in range(len(filas)) for j in range(i + 1, len(filas))
    }


def cumple_dependencia(df, X: int, Y: int) -> bool:
    """La dependencia X → Y según la definición: dos filas que coinciden en X coinciden en Y."""
    return all(a & X != X or a & Y == Y for a in acuerdos_fuerza_bruta(df))


def claves_fuerza_bruta(df) -> list[int]:
    """Claves candidatas según la definición: superclaves minimales.

    X es superclave si ningún par de filas coincide en todas las columnas de X.
    """
    acuerdos = acuerdos_fuerza_bruta(df)
    superclaves = [X for X in range(1 << df.shape[1])
                   if not any(a & X == X for a in acuerdos)]
    return sorted(X for X in superclaves
                  if not any(Y != X and Y & X == Y for Y in superclaves))


def transversales_fuerza_bruta(aristas: list[int], n: int) -> list[int]:
    """Subconjuntos minimales de {0, ..., n-1} que cortan a todas las aristas."""
    cortan = [T for T in range(1 << n) if all(T & e for e in aristas)]
    return sorted(T for T in cortan if not any(S != T and S & T == S for S in cortan))


def clausura_de_fondo_fuerza_bruta(fc, bloques) -> list[tuple[int, int]]:
    """Implicaciones de fondo escritas una por una (Definición 3.12).

    Para cada bloque y cada subconjunto S de sus atributos: S → (intersección de las
    filas del bloque que contienen a S), o S → M si ninguna fila lo contiene.
    """
    implicaciones = []
    for bloque in bloques:
        indices = [fc.att_index[a] for a in bloque]
        filas = {sum(1 << j for j in indices if (fc.itx[g] >> j) & 1) for g in range(fc.n_obj)}
        for k in range(1 << len(indices)):
            S = sum(1 << j for t, j in enumerate(indices) if (k >> t) & 1)
            contienen = [f for f in filas if f & S == S]
            if not contienen:
                implicaciones.append((S, fc.full_att))
            else:
                interseccion = fc.full_att
                for f in contienen:
                    interseccion &= f
                implicaciones.append((S, interseccion))
    return implicaciones
