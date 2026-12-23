"""
test_fetch_bridges.py
Largeur d'un pont lue dans son emprise, axe finissant sur un sommet du contour.

Usage : tools/.venv/bin/python tools/test_fetch_bridges.py

Auteur : O. Booklage
Date : décembre 2026
Licence : GPL v2
"""

import numpy as np

import fetch_bridges as F

# Pont de la Concorde, simplifié : 160 m sur 36, un sommet au milieu de chaque
# bout, là où arrive l'axe.
EMPRISE = np.array([[0, -18], [160, -18], [160, 0], [160, 18], [0, 18], [0, 0], [0, -18]], float)
SANS_VOISIN = (np.zeros((0, 2)), np.zeros((0, 2)))


def test_axe_sur_un_sommet():
    for axe in ([[0, 0], [80, 0]], [[80, 0], [160, 0]]):
        demis = F.demi_largeurs(np.array(axe, float), 2.0, [EMPRISE], SANS_VOISIN)
        assert np.allclose(demis, 18.0), demis


def test_hors_emprise():
    assert F.bord_d_emprise(np.array([80.0, 30.0]), np.array([0.0, 1.0]), [EMPRISE]) is None


def test_metro_au_dessus_d_une_piste():
    """La piste sans altitude garde le niveau de la rue, le métro le sien."""
    a, b = (2.3740, 48.8376), (2.3757, 48.8385)
    metro = {"rail": True, "points": [(*a, 42.0), (*b, 42.0)]}
    piste = {"rail": False, "points": [(*a, None), (*b, None)]}
    altitudes = F.recaler([metro, piste], [(42.0, 42.0), (35.0, 35.0)])
    assert np.allclose(altitudes, [[42.0, 42.0], [35.0, 35.0]]), altitudes


def test_viaduc_coupe_en_hauteur():
    """Un bout à 8 m du sol garde son altitude ; à 1 m, ou enfoui, il le rejoint."""
    points = [(2.2885, 48.8548, 44.0), (2.2900, 48.8540, 44.0)]
    viaduc = {"rail": True, "points": points}
    assert np.allclose(F.recaler([viaduc], [(36.0, 36.0)]), [[44.0, 44.0]])
    assert np.allclose(F.recaler([viaduc], [(43.0, 43.0)]), [[43.0, 43.0]])
    assert np.allclose(F.recaler([viaduc], [(52.0, 52.0)]), [[52.0, 52.0]])


def test_creux_de_rail():
    points = F.combler_les_creux([(2.2885, 48.8548, 44.0), (2.2875, 48.8558, 35.8), (2.2865, 48.8568, 42.0)])
    assert abs(points[1][2] - 43.0) < 0.1, points


if __name__ == "__main__":
    test_viaduc_coupe_en_hauteur()
    test_creux_de_rail()
    test_axe_sur_un_sommet()
    test_metro_au_dessus_d_une_piste()
    test_hors_emprise()
    print("ok")
