from fca.context import FormalContext, bits
from implications.armstrong import attribute_closure, ImplicationClosure, Implication


def guigues_duquenne(fc: FormalContext) -> list:
    """Base canónica, con conclusiones reducidas y el orden léctico original.

    LinCbO (Janoštík, Konečný y Krajča), algoritmos 8–9:
    https://arxiv.org/abs/2011.04928. Reutiliza contadores, rechaza ramas
    no canónicas y salta de cada pseudo-intento a su cierre contextual.
    Las extensiones se propagan mediante AND; las implicaciones válidas
    no las modifican. La pila explícita evita un límite de recursión.
    """
    full_att = fc.full_att
    if fc.n_obj >= fc.n_att:
        # Si están todos los coátomos M\{m}, cualquier conjunto de atributos
        # es una intersección de filas y ya es cerrado: la base es vacía.
        rows = set(fc.itx)
        if all(full_att ^ (1 << j) in rows for j in range(fc.n_att)):
            return []
        del rows

    ic = ImplicationClosure()
    close = ic._close_extension
    intent_of = fc.intent_from_extent
    ext = fc.ext
    # (candidato, último atributo, atributos nuevos, contadores del padre, extensión)
    stack = [(0, -1, 0, [], fc.full_obj)]
    while stack:
        A, last, added, previous, extent = stack.pop()
        lower = (1 << last) - 1 if last >= 0 else 0
        result = close(A, added, previous, lower)
        if result is None:
            continue
        A, counts = result
        C = intent_of(extent)
        if C != A:
            added = C & ~A
            ic.add(A, added)
            if added & lower:
                continue
            # C es cerrado; solo hay que actualizar los contadores para el salto.
            A, counts = close(C, added, counts, lower)

        candidates = full_att & ~A & ~((1 << (last + 1)) - 1)
        while candidates:
            bit = candidates & -candidates
            candidates ^= bit
            j = bit.bit_length() - 1
            # Apilar de menor a mayor produce el barrido descendente de LinCbO.
            stack.append((A | bit, j, bit, counts, extent & ext[j]))
    return ic.F


def implication_to_str(impl: Implication, fc: FormalContext,
                       sep: str = ", ", arrow: str = " → ") -> str:
    A, B = impl
    prem = sep.join(str(fc.attributes[i]) for i in bits(A)) or "∅"
    conc = sep.join(str(fc.attributes[i]) for i in bits(B)) or "∅"
    return f"{{{prem}}}{arrow}{{{conc}}}"


def format_implications(L: list[Implication], fc: FormalContext) -> list[str]:
    return [implication_to_str(impl, fc) for impl in L]
