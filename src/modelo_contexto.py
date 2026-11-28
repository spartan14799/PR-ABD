"""Modelo compartido y código embebible en decodificadores autónomos.

La compresión de caminos conserva los contadores de los prefijos implícitos:
sin bifurcaciones, todos han observado exactamente los mismos bits objetivo.
Al dividir una arista, el nuevo nodo hereda esos contadores ANTES de actualizar.
Inspiración estructural: Andersson y Nilsson (1995),
https://user.it.uu.se/~arneande/ps/suffimpl.pdf (no implementa CTW).
"""


MODELO_SRC = '''class Modelo:
    def __init__(self, b):
        self.b = b
        # Nodo: [etiqueta de arista, profundidad, contadores, hijo 0, hijo 1].
        self.root = ["", 0, 0, None, None]
        self.conf = {}
        self.cb = None
        self.path = []

    def _preparar(self, cb):
        node = self.root
        pos = 0
        path = []
        v = m = 0
        while pos < self.b:
            side = 3 if cb[pos] == "0" else 4
            child = node[side]
            if child is None:
                child = [cb[pos:], self.b, 0, None, None]
                node[side] = child
                path.append(child)
                break
            label = child[0]
            if not cb.startswith(label, pos):
                # El primer bit coincide por la elección del hijo.
                k = 1
                while cb[pos + k] == label[k]:
                    k += 1
                middle = [label[:k], pos + k, child[2], None, None]
                node[side] = middle
                child[0] = label[k:]
                middle[3 if label[k] == "0" else 4] = child
                leaf = [cb[pos + k:], self.b, 0, None, None]
                middle[3 if cb[pos + k] == "0" else 4] = leaf
                path.extend((middle, leaf))
                # El prefijo común ya existía, aunque su nodo era implícito.
                if middle[2]:
                    v, m = middle[2], middle[1]
                break
            path.append(child)
            pos = child[1]
            if child[2]:
                v, m = child[2], pos
            node = child
        self.cb, self.path = cb, path
        return v, m

    def probar(self, cb):
        v, m = self._preparar(cb)
        if not v:
            return 32768, None, 0
        n0 = v & 0xFFFFFFFF
        n1 = v >> 32
        pb = 1 if n1 >= n0 else 0
        mn = n0 if pb else n1
        clave = (m, min(n0 + n1, 5), min(mn, 2))
        st = self.conf.get(clave)
        if st is None:
            st = self.conf[clave] = [0, 0]
        pr = (st[0] * 2 + 1) * 65536 // (st[1] * 2 + 2)
        pr = min(max(pr, 64), 65472)
        p1 = pr if pb else 65536 - pr
        return 65536 - p1, st, pb

    def actualizar(self, cb, bit, st, pb):
        if st is not None:
            st[1] += 1
            if bit == pb:
                st[0] += 1
        # Las reglas exactas pueden saltarse probar(); también deben aprender.
        if cb is not self.cb:
            self._preparar(cb)
        inc = (1 << 32) if bit else 1
        for node in self.path:
            node[2] += inc
'''


REGLAS_SRC = '''def deducido(contexto, reglas, b):
    for m in range(1, b + 1):
        v = reglas.get(contexto[:m])
        if v is not None:
            return v
    return None


class ReglasExactas:
    def __init__(self, reglas, b):
        self.ancho = min(8, b)
        root = [None, None]
        for w, pred in sorted(reglas.items(), key=lambda kv: len(kv[0])):
            if not w or len(w) > b:
                continue
            node = root
            for bit in w[:-1]:
                side = bit == "1"
                if node[side] is None:
                    node[side] = [None, None]
                node = node[side]
                if not isinstance(node, list):
                    break
            else:
                node[w[-1] == "1"] = pred
        # Compresión de niveles: una consulta resuelve los primeros ocho bits.
        self.tabla = {}
        if reglas:
            for i in range(1 << self.ancho):
                prefix = format(i, "0%db" % self.ancho)
                node = root
                for bit in prefix:
                    node = node[bit == "1"]
                    if not isinstance(node, list):
                        break
                self.tabla[prefix] = node

    def deducir(self, cb):
        node = self.tabla.get(cb[:self.ancho])
        pos = self.ancho
        while isinstance(node, list) and pos < len(cb):
            node = node[cb[pos] == "1"]
            pos += 1
        return None if isinstance(node, list) else node
'''

exec(MODELO_SRC)
exec(REGLAS_SRC)
