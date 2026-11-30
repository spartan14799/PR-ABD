"""Clausura de atributos, dependencias funcionales y claves candidatas.

Las secciones 3.1, 4.1, 4.2 y 4.3 de la teoría explican cada función. La documentación
completa, con pseudocódigo y ejemplos, está en docs/codigo/implications/armstrong.md.
"""
from collections import defaultdict
from typing import Callable, Iterable

import numpy as np
import pandas as pd

from fca.context import bits

Implication = tuple[int, int]


def attribute_closure(X: int, F: list[Implication]) -> int:
    need = [A.bit_count() for A, _ in F]
    by_att = defaultdict(list)
    for k, (A, _) in enumerate(F):
        for j in bits(A):
            by_att[j].append(k)

    W = X
    queue = list(bits(X))

    for k, (A, B) in enumerate(F):
        if A == 0:
            new = B & ~W
            W |= new
            queue.extend(bits(new))

    while queue:
        j = queue.pop()
        for k in by_att[j]:
            need[k] -= 1
            if need[k] == 0:
                new = F[k][1] & ~W
                if new:
                    W |= new
                    queue.extend(bits(new))
    return W


class ImplicationClosure:
    def __init__(self) -> None:
        self.F: list[Implication] = []
        self.size: list[int] = []
        self.by_att: dict[int, list[int]] = defaultdict(list)
        self.empty: int = 0            # unión de las conclusiones con premisa vacía

    def add(self, A: int, B: int) -> None:
        k = len(self.F)
        self.F.append((A, B))
        self.size.append(A.bit_count())
        if A == 0:
            self.empty |= B
        for j in bits(A):
            self.by_att[j].append(k)

    def __call__(self, X: int) -> int:
        F, size, by_att = self.F, self.size, self.by_att

        # Contadores solo para las implicaciones que realmente se tocan
        # (antes se copiaba la lista completa `size` en cada llamada).
        need: dict[int, int] = {}
        get = need.get

        W = X | self.empty
        queue = list(bits(W))
        while queue:
            j = queue.pop()
            for k in by_att.get(j, ()):
                c = get(k, size[k]) - 1
                if c:
                    need[k] = c
                else:
                    new = F[k][1] & ~W
                    if new:
                        W |= new
                        queue.extend(bits(new))
        return W


# ---------------------------------------------------------------------------
# Dependencias funcionales (§4.2): se calculan con el contexto de pares, cuyas
# implicaciones son exactamente las dependencias de la tabla (Teorema 4.6).
# ---------------------------------------------------------------------------

def agree_sets(df: pd.DataFrame) -> list[int]:
    """Conjuntos de acuerdo distintos de los pares de filas de `df` (Definición 4.5).

    El conjunto de acuerdo de dos filas son las columnas en las que coinciden, como
    máscara: el bit j es la columna j de `df`. Se devuelven sin repetidos y ordenados.
    Dos valores faltantes cuentan como iguales. Con menos de dos filas no hay pares.
    """
    n, p = df.shape
    if n < 2:
        return []
    if p == 0:
        return [0]
    # Cada columna se cambia por códigos enteros: dos filas coinciden si tienen el mismo código.
    codigos = np.column_stack([pd.factorize(df.iloc[:, j], use_na_sentinel=False)[0]
                               for j in range(p)])
    vistos = set()
    for i in range(n - 1):
        iguales = codigos[i + 1:] == codigos[i]            # una fila por cada par (i, j) con j > i
        empacados = np.packbits(iguales, axis=1, bitorder="little")
        for fila in np.unique(empacados, axis=0):
            vistos.add(int.from_bytes(fila.tobytes(), "little"))
    return sorted(vistos)


def pair_context(df: pd.DataFrame) -> pd.DataFrame:
    """Contexto de pares de `df` (Definición 4.5), con una fila por conjunto de acuerdo distinto.

    Sus implicaciones válidas son las dependencias funcionales de `df` (Teorema 4.6); las
    filas repetidas de un contexto no cambian sus implicaciones, así que basta una por
    conjunto de acuerdo. Las columnas son las de `df`.
    """
    ag = agree_sets(df)
    p = df.shape[1]
    matriz = np.array([[(a >> j) & 1 for j in range(p)] for a in ag], dtype=bool).reshape(len(ag), p)
    return pd.DataFrame(matriz, columns=df.columns)


# ---------------------------------------------------------------------------
# Claves candidatas (§4.3)
# ---------------------------------------------------------------------------

def maximal_sets(sets: Iterable[int]) -> list[int]:
    """Los conjuntos de la lista que no están contenidos estrictamente en otro de ella."""
    maximales = []
    for s in sorted(set(sets), key=int.bit_count, reverse=True):
        if not any(s & t == s for t in maximales):
            maximales.append(s)
    return sorted(maximales)


def minimal_transversals(edges: Iterable[int]) -> list[int]:
    """Conjuntos minimales que cortan a todos los conjuntos de `edges` (algoritmo de Berge).

    Se agregan los conjuntos uno por uno, del más pequeño al más grande, y se conservan
    los transversales minimales de los ya agregados. Si un conjunto es vacío, nada lo
    corta y la lista es vacía; si no hay conjuntos, el único transversal es el vacío.
    El número de transversales puede crecer exponencialmente.
    """
    transversales = [0]
    for e in sorted(set(edges), key=int.bit_count):
        if e == 0:
            return []
        candidatos = set()
        for t in transversales:
            if t & e:
                candidatos.add(t)                             # t ya corta a e
            else:
                candidatos.update(t | (1 << v) for v in bits(e))
        transversales = []
        for t in sorted(candidatos, key=int.bit_count):       # los más pequeños primero
            if not any(s & t == s for s in transversales):
                transversales.append(t)
    return sorted(transversales, key=lambda t: (t.bit_count(), t))


def candidate_keys(df: pd.DataFrame) -> list[int]:
    """Todas las claves candidatas de la relación `df` (Proposición 4.9 (1)).

    Una clave es un conjunto minimal de columnas que corta a todos los complementos de
    los conjuntos de acuerdo maximales. Si `df` tiene filas repetidas, ningún conjunto
    las distingue y la lista es vacía: hay que quitarlas antes (drop_duplicates).
    """
    R = (1 << df.shape[1]) - 1
    return minimal_transversals(R & ~a for a in maximal_sets(agree_sets(df)))


def candidate_key(closure: Callable[[int], int], n_att: int) -> int:
    """Una clave candidata, quitando columnas mientras el resto sea superclave (Proposición 4.9 (2)).

    `closure` es la clausura de las dependencias, X ↦ X⁺, por ejemplo la del contexto de
    pares: FormalContext(pair_context(df)).closure. La relación no debe tener filas repetidas.
    """
    R = (1 << n_att) - 1
    clave = R
    for a in range(n_att):
        sin_a = clave & ~(1 << a)
        if closure(sin_a) == R:
            clave = sin_a
    return clave


def essential_attributes(closure: Callable[[int], int], n_att: int) -> int:
    """Las columnas que están en todas las claves candidatas (Proposición 4.9 (3)).

    La columna a está en todas las claves si y solo si R ∖ {a} no es superclave, es
    decir, si a no está en la clausura de R ∖ {a}.
    """
    R = (1 << n_att) - 1
    return sum(1 << a for a in range(n_att) if not (closure(R & ~(1 << a)) >> a) & 1)
