from collections import defaultdict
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

    def _close_extension(
        self, X: int, added: int, previous: list[int], lower: int = 0,
    ) -> tuple[int, list[int]] | None:
        """LinClosure con contadores reutilizados y rechazo canónico temprano.

        ``previous[k]`` cuenta los atributos de F[k].premisa ausentes del
        padre ``X & ~added``. La teoría puede haber crecido desde esa instantánea.
        Se copia el estado para que ramas hermanas no se afecten entre sí.
        ``lower`` contiene los atributos cuya incorporación invalida la rama.
        Basado en LinCbO, algoritmos 5 y 8: https://arxiv.org/abs/2011.04928.
        """
        F, by_att = self.F, self.by_att
        counts = previous.copy()
        parent = X & ~added
        pending = added
        for k in range(len(counts), len(F)):
            A, B = F[k]
            # Inicializar respecto al PADRE: added se procesa más abajo.
            # Contarlo aquí también restaría dos veces los mismos atributos.
            count = (A & ~parent).bit_count()
            counts.append(count)
            if count == 0:
                new = B & ~X
                if new & lower:
                    return None
                X |= new
                pending |= new

        while pending:
            bit = pending & -pending
            pending ^= bit
            for k in by_att.get(bit.bit_length() - 1, ()):
                counts[k] -= 1
                if counts[k] == 0:
                    new = F[k][1] & ~X
                    if new & lower:
                        return None
                    X |= new
                    pending |= new
        return X, counts
