"""Pruebas de las dependencias funcionales y las claves candidatas (§4.2 y §4.3 de la teoría)."""
import random

import pandas as pd

from fca.context import FormalContext
from implications.armstrong import (
    agree_sets,
    candidate_key,
    candidate_keys,
    essential_attributes,
    maximal_sets,
    minimal_transversals,
    pair_context,
)
from implications.guigues_duquenne import format_implications, guigues_duquenne
from utilidades import (
    acuerdos_fuerza_bruta,
    claves_fuerza_bruta,
    cumple_dependencia,
    relaciones_aleatorias,
    transversales_fuerza_bruta,
)

r, t, d = 1, 2, 4   # un bit por columna de la relación del ejemplo


def relacion_ejemplo() -> pd.DataFrame:
    # La tabla discretizada de la §1.6 sin la fila repetida g5 (Ejemplo 4.7)
    return pd.DataFrame(
        {"r": [0, 0, 2, 0, 1], "t": [0, 1, 1, 2, 0], "d": ["B", "B", "M", "B", "B"]},
        index=["g1", "g2", "g3", "g4", "g6"],
    )


def test_ejemplo_de_la_teoria():
    df = relacion_ejemplo()
    # Conjuntos de acuerdo: ∅, {t}, {d}, {r, d} y {t, d}
    assert agree_sets(df) == [0, t, d, r | d, t | d]
    # La base del contexto de pares es radio → diagnóstico
    fc = FormalContext(pair_context(df))
    assert format_implications(guigues_duquenne(fc), fc) == ["{r} → {d}"]
    # La única clave es {radio, textura} (Ejemplo 4.10)
    assert candidate_keys(df) == [r | t]
    assert candidate_key(fc.closure, 3) == r | t
    assert essential_attributes(fc.closure, 3) == r | t


def test_filas_repetidas_no_tienen_clave():
    # Con g5 de vuelta, g3 y g5 coinciden en todo y ningún conjunto de columnas los distingue
    df = pd.concat([relacion_ejemplo(), pd.DataFrame({"r": [2], "t": [1], "d": ["M"]}, index=["g5"])])
    assert candidate_keys(df) == []
    assert candidate_keys(df.drop_duplicates()) == [r | t]


def test_conjuntos_de_acuerdo_por_definicion():
    for df in relaciones_aleatorias(300, semilla=21):
        assert agree_sets(df) == sorted(acuerdos_fuerza_bruta(df))
    # Con más de 8 columnas, cada máscara ocupa más de un byte al empaquetarla
    for df in relaciones_aleatorias(100, semilla=25, max_filas=6, max_columnas=12):
        assert agree_sets(df) == sorted(acuerdos_fuerza_bruta(df))


def test_dependencias_son_implicaciones_del_contexto_de_pares():
    # Teorema 4.6: X → a se cumple en la tabla si y solo si a está en la clausura de X en K_r
    for df in relaciones_aleatorias(200, semilla=22):
        fc = FormalContext(pair_context(df))
        p = df.shape[1]
        for X in range(1 << p):
            cierre = fc.closure(X)
            for a in range(p):
                assert cumple_dependencia(df, X, 1 << a) == bool((cierre >> a) & 1)


def test_claves_por_definicion():
    for df in relaciones_aleatorias(300, semilla=23):
        df = df.drop_duplicates()
        claves = claves_fuerza_bruta(df)
        assert sorted(candidate_keys(df)) == claves
        # Una clave con las clausuras (Proposición 4.9 (2)) y los atributos de todas (4.9 (3))
        fc = FormalContext(pair_context(df))
        p = df.shape[1]
        assert candidate_key(fc.closure, p) in claves
        en_todas = (1 << p) - 1
        for K in claves:
            en_todas &= K
        assert essential_attributes(fc.closure, p) == en_todas


def test_relacion_con_exponencialmente_muchas_claves():
    # A_i y B_i son copias, así que cada clave elige una de las dos en cada i: 2^3 claves
    filas = [[(v >> i) & 1 for i in range(3) for _ in range(2)] for v in range(8)]
    df = pd.DataFrame(filas, columns=["A1", "B1", "A2", "B2", "A3", "B3"])
    claves = candidate_keys(df)
    assert len(claves) == 8
    assert all(K.bit_count() == 3 for K in claves)
    assert essential_attributes(FormalContext(pair_context(df)).closure, 6) == 0


def test_transversales_minimales_por_definicion():
    assert minimal_transversals([]) == [0]               # sin aristas, el vacío las corta a todas
    assert minimal_transversals([0b011, 0]) == []        # nada corta una arista vacía
    rng = random.Random(24)
    for _ in range(300):
        n = rng.randint(1, 6)
        aristas = [rng.getrandbits(n) | (1 << rng.randrange(n)) for _ in range(rng.randint(0, 6))]
        assert sorted(minimal_transversals(aristas)) == transversales_fuerza_bruta(aristas, n)


def test_conjuntos_maximales():
    assert maximal_sets([0b001, 0b011, 0b100, 0b011, 0]) == [0b011, 0b100]
    assert maximal_sets([]) == []
