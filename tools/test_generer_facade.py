"""
test_generer_facade.py
Vérifie que le moteur et le générateur décrivent le même atlas de façades :
nombre de colonnes, fenêtres allumées la nuit et numéros cités par les cartes.

  tools/.venv/bin/python tools/test_generer_facade.py

Auteur : O. Booklage
Licence : GPL v2
"""

import re
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE / "tools"))
sys.path.insert(0, str(RACINE / "tools" / "facade"))
from PIL import Image

import generer_facade as g
from terrain import config
from terrain.meta import read_meta


def test_moteur_et_generateur_d_accord():
    entete = (RACINE / "src/render/buildings/BuildingsGeometrie.hpp").read_text(encoding="utf-8")
    assert int(re.search(r"FACADES_MAISON\s*=\s*(\d+)", entete)[1]) == len(g.MAISONS)
    assert int(re.search(r"FACADES_IMMEUBLE\s*=\s*(\d+)", entete)[1]) == len(g.IMMEUBLES)

    shader = (RACINE / "assets/shaders/building.frag").read_text(encoding="utf-8")
    assert float(re.search(r"ATLAS_CASES\s*=\s*vec2\(([\d.]+)", shader)[1]) == len(g.VARIANTES)
    table = re.search(r"FENETRES\[\d+\] = vec3\[\d+\]\((.*?)\);", shader, re.S)[1]
    lues = [tuple(map(float, t)) for t in re.findall(r"vec3\(([\d.]+), ([\d.]+), ([\d.]+)\)", table)]
    attendues = [(round(l / 2, 3), round(h / 2, 3), c) for l, h, c in (v.fenetre for v in g.VARIANTES)]
    assert lues == attendues


def test_atlas_livre_a_jour():
    with Image.open(RACINE / "assets/textures/facade.png") as atlas:
        assert atlas.size == (g.WIDTH * len(g.VARIANTES), g.HEIGHT * len(g.RANGEES))


def test_cartes():
    assert set(config.FACADES_PAR_ZONE) == set(config.ZONES)
    for zone, numeros in config.FACADES_PAR_ZONE.items():
        assert all(1 <= n <= len(g.VARIANTES) for n in numeros)
        livre = read_meta(RACINE / "assets/terrain" / zone / "terrain.txt")
        assert livre["facades"] == " ".join(map(str, numeros)), zone


if __name__ == "__main__":
    for nom, essai in list(globals().items()):
        if nom.startswith("test_"):
            essai()
            print(f"{nom} : ok")
