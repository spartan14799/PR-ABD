"""Pruebas de la base canónica de Guigues-Duquenne, sus premisas reducidas y su parte de fondo."""
import random

import pandas as pd
import pytest

from fca.context import FormalContext, bits
from implications.guigues_duquenne import (
    background_closure,
    blocks_by_variable,
    format_implications,
    guigues_duquenne,
    reduce_premises,
)
from utilidades import (
    clausura_de_fondo_fuerza_bruta,
    clausura_punto_fijo,
    matrices_aleatorias,
    pseudo_intensiones_fuerza_bruta,
)


def test_ejemplo_a_implica_b():
    # Todo objeto con a tiene b, pero no al revés: la base es {a} → {b}
    I = pd.DataFrame({"a": [1, 0, 0], "b": [1, 1, 0]}, dtype=bool)
    fc = FormalContext(I)
    assert format_implications(guigues_duquenne(fc), fc) == ["{a} → {b}"]


def test_atributo_universal_da_premisa_vacia():
    # Si todos los objetos tienen c, la base es ∅ → {c} (Corolario 1.14)
    I = pd.DataFrame({"a": [1, 0], "c": [1, 1]}, dtype=bool)
    fc = FormalContext(I)
    assert format_implications(guigues_duquenne(fc), fc) == ["{∅} → {c}"]


def test_premisas_son_las_pseudo_intensiones():
    for I in matrices_aleatorias(300, semilla=11):
        fc = FormalContext(I)
        base = guigues_duquenne(fc)
        assert sorted(A for A, _ in base) == sorted(pseudo_intensiones_fuerza_bruta(fc))
        for A, B in base:
            assert B == fc.closure(A) & ~A        # la conclusión es A'' sin A


def test_base_completa_y_no_redundante():
    for I in matrices_aleatorias(300, semilla=12):
        fc = FormalContext(I)
        base = guigues_duquenne(fc)
        # Completa: con la base se deduce la clausura de cualquier conjunto
        for X in range(1 << fc.n_att):
            assert clausura_punto_fijo(X, base) == fc.closure(X)
        # No redundante: ninguna implicación se deduce de las demás
        for k, (A, B) in enumerate(base):
            resto = base[:k] + base[k + 1:]
            assert clausura_punto_fijo(A, resto) & B != B


def contexto_tumores() -> FormalContext:
    # El contexto de los seis tumores de la §1.6, con nombres cortos (Ejemplo 3.13)
    filas = {"g1": [1, 1, 1, 1, 1, 1, 1, 0], "g2": [1, 1, 1, 0, 1, 1, 1, 0],
             "g3": [0, 0, 1, 0, 1, 1, 0, 1], "g4": [1, 1, 1, 0, 0, 1, 1, 0],
             "g5": [0, 0, 1, 0, 1, 1, 0, 1], "g6": [0, 1, 1, 1, 1, 1, 1, 0]}
    columnas = ["r0", "r1", "r2", "t0", "t1", "t2", "dB", "dM"]
    return FormalContext(pd.DataFrame.from_dict(filas, orient="index", columns=columnas).astype(bool))


def test_premisas_reducidas_y_partes_de_los_datos_del_ejemplo():
    # Las columnas «Premisa reducida» y «Parte de los datos» de la tabla del Ejemplo 3.13
    fc = contexto_tumores()
    base = guigues_duquenne(fc)
    assert format_implications(reduce_premises(base, fc), fc) == [
        "{∅} → {r2, t2}", "{dM} → {t1}", "{dB} → {r1}", "{t0} → {r1, t1, dB}",
        "{r1} → {dB}", "{dB, dM} → {r0, t0}", "{r0} → {r1, dB}",
    ]
    fondo = background_closure(fc, [["r0", "r1", "r2"], ["t0", "t1", "t2"], ["dB", "dM"]])
    datos = [(P, C & ~fondo(P)) for P, C in base]
    assert format_implications(datos, fc) == [
        "{∅} → {∅}", "{r2, t2, dM} → {t1}", "{r2, t2, dB} → {r1}", "{r2, t0, t2} → {r1, dB}",
        "{r1, r2, t2} → {dB}", "{r1, r2, t1, t2, dB, dM} → {∅}", "{r0, r2, t2} → {dB}",
    ]


def test_premisas_reducidas_son_minimales_y_forman_una_base():
    for I in matrices_aleatorias(300, semilla=14):
        fc = FormalContext(I)
        base = guigues_duquenne(fc)
        reducida = reduce_premises(base, fc)
        for (P, C), (P0, C0) in zip(base, reducida):
            assert C0 == C and P0 & P == P0                  # misma conclusión, P⁰ ⊆ P
            assert C & ~fc.closure(P0) == 0                   # C ⊆ (P⁰)''
            for j in bits(P0):                                # no sobra ningún atributo
                assert C & ~fc.closure(P0 & ~(1 << j)) != 0
        # Proposición 3.9 (2): la lista reducida sigue siendo una base
        for X in range(1 << fc.n_att):
            assert clausura_punto_fijo(X, reducida) == fc.closure(X)


def test_bloques_por_variable():
    # Con la escala interordinal, los atributos <= y >= de una variable van en el mismo bloque
    nombres = ["radio<=12.25", "radio<=14.76", "radio>=12.27", "radio>=14.78",
               "textura<=17.19", "diagnostico=B", "diagnostico=M"]
    assert blocks_by_variable(nombres) == [
        ["radio<=12.25", "radio<=14.76", "radio>=12.27", "radio>=14.78"],
        ["textura<=17.19"],
        ["diagnostico=B", "diagnostico=M"],
    ]


def test_clausura_de_fondo_por_definicion():
    rng = random.Random(15)
    for I in matrices_aleatorias(300, semilla=16):
        fc = FormalContext(I)
        # Bloques al azar: se reparten los atributos, y algunos quedan sin bloque
        bloques = {}
        for a in fc.attributes:
            k = rng.randrange(4)
            if k:
                bloques.setdefault(k, []).append(a)
        bloques = list(bloques.values())
        fondo = background_closure(fc, bloques)
        implicaciones = clausura_de_fondo_fuerza_bruta(fc, bloques)
        for X in range(1 << fc.n_att):
            assert fondo(X) == clausura_punto_fijo(X, implicaciones)
            assert fondo(X) & ~fc.closure(X) == 0             # las de fondo son válidas en los datos


def test_bloques_que_comparten_atributos_dan_error():
    fc = contexto_tumores()
    with pytest.raises(ValueError):
        background_closure(fc, [["r0", "r1"], ["r1", "r2"]])
