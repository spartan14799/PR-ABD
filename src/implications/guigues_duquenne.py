"""Base de Guigues-Duquenne, premisas reducidas e implicaciones de fondo.

Las secciones 3.2 a 3.4 de la teoría explican cada función. La documentación completa,
con pseudocódigo y ejemplos, está en docs/codigo/implications/guigues_duquenne.md.
"""
import re
from typing import Callable, Hashable, Iterable

from fca.context import FormalContext, bits
from implications.armstrong import attribute_closure, ImplicationClosure, Implication


def guigues_duquenne(fc: FormalContext) -> list:
    ic = ImplicationClosure()
    A = ic(0)
    while A is not None:
        C = fc.closure(A)
        if C != A:
            ic.add(A, C & ~A)
        A = fc.next_closure(A, ic)
    return ic.F


def implication_to_str(impl: Implication, fc: FormalContext,
                       sep: str = ", ", arrow: str = " → ") -> str:
    A, B = impl
    prem = sep.join(str(fc.attributes[i]) for i in bits(A)) or "∅"
    conc = sep.join(str(fc.attributes[i]) for i in bits(B)) or "∅"
    return f"{{{prem}}}{arrow}{{{conc}}}"


def format_implications(L: list[Implication], fc: FormalContext) -> list[str]:
    return [implication_to_str(impl, fc) for impl in L]


# ---------------------------------------------------------------------------
# Lectura de la base (§3.2 y §3.4)
# ---------------------------------------------------------------------------

def reduce_premises(base: list[Implication], fc: FormalContext) -> list[Implication]:
    """Cambia cada premisa por una premisa minimal con la misma conclusión (Proposición 3.9 (2)).

    Para cada P → C de la base, quita los atributos de P uno por uno, en el orden de las
    columnas, mientras C siga contenida en la clausura de lo que queda. Ningún atributo
    del resultado P⁰ se puede quitar, y la lista sigue siendo una base del mismo tamaño
    mínimo, pero ya no es la canónica: otro orden puede dar otra premisa minimal.
    """
    reducida = []
    for P, C in base:
        P0 = P
        for j in bits(P):
            Q = P0 & ~(1 << j)
            if C & ~fc.closure(Q) == 0:        # C ⊆ Q'': el atributo j sobra
                P0 = Q
        reducida.append((P0, C))
    return reducida


def blocks_by_variable(attributes: Iterable[Hashable]) -> list[list[Hashable]]:
    """Agrupa los atributos escalados según la variable de la que salen.

    Usa los nombres que pone preprocessing.scaler.scaling: la variable es lo que va antes
    del primer "<=", ">=" o "=" ("radius_mean<=12.25" y "radius_mean>=14.78" son de
    radius_mean; "diagnosis=M", de diagnosis). Los bloques quedan en el orden en que
    aparece su primer atributo.
    """
    bloques: dict[str, list[Hashable]] = {}
    for a in attributes:
        variable = re.split("<=|>=|=", str(a), maxsplit=1)[0]
        bloques.setdefault(variable, []).append(a)
    return list(bloques.values())


def background_closure(fc: FormalContext,
                       blocks: Iterable[Iterable[Hashable]]) -> Callable[[int], int]:
    """Clausura X ↦ L_F(X) de las implicaciones de fondo (Definición 3.12).

    Cada bloque es la lista de atributos que la escala produce para una misma variable,
    por ejemplo los que da blocks_by_variable. Las implicaciones de fondo de un bloque son
    las válidas en el contexto que forman sus filas distintas: la parte de X en el bloque
    se cierra con la intersección de las filas que la contienen. Si ninguna fila la
    contiene, ningún valor de la variable cumple a la vez esas condiciones (como
    diagnosis=B y diagnosis=M) y la clausura es M. Los atributos que no están en ningún
    bloque no tienen implicaciones de fondo.

    Las filas de cada bloque se toman de los datos. Si algún valor de la escala no aparece
    en ellos, las implicaciones que se deben a esa ausencia también cuentan como de fondo;
    con la discretización por frecuencias iguales aparecen todos los intervalos.
    """
    mascaras, usados = [], 0
    for b in blocks:
        m = fc._to_mask(b, fc.att_index)
        if m & usados:
            raise ValueError("Los bloques no pueden compartir atributos")
        usados |= m
        mascaras.append(m)
    filas = [sorted({fc.itx[g] & m for g in range(fc.n_obj)}) for m in mascaras]

    def closure(X: int) -> int:
        W = X
        for m, filas_m in zip(mascaras, filas):
            Xm = X & m
            cierre, alguna = m, False
            for f in filas_m:
                if f & Xm == Xm:               # la fila tiene todos los atributos de X en el bloque
                    cierre &= f
                    alguna = True
            if not alguna:
                return fc.full_att             # contradicción dentro del bloque: X → M
            W |= cierre
        return W

    return closure
