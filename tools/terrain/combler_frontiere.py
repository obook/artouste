#!/usr/bin/env python3
"""Remplit avec la photo aérienne espagnole les zones que l'IGN laisse blanches.

La BD ORTHO s'arrête près de la frontière : au-delà, le service rend du blanc pur
par dalles entières. On y met la PNOA de l'IGN espagnol, teintes calées sur la
photo française voisine. Le masque vient du service et non de l'image, sinon la
neige et le calcaire clair seraient remplacés aussi.

À relancer après chaque fabrication de ortho.jpg ou des tuiles d'une carte
frontalière.

Usage :
    combler_frontiere.py <carte> [--tuiles DOSSIER --sauvegarde DOSSIER]
                         [--sans-ortho]

--tuiles traite le jeu de détail de la carte, ses sous-niveaux compris, et crée
les tuiles que la fabrication a sautées parce qu'elles étaient blanches. Les
tuiles d'origine sont copiées dans le dossier de sauvegarde, puis relues de là :
prendre un dossier neuf après une refabrication.

Auteur : O. Booklage
Date : décembre 2026
Licence : GPL v2
"""
import argparse
import io
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

RACINE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RACINE / "tools"))
from terrain import config
from terrain.tuiles_grille import bbox_bloc, lire_calage

PNOA_URL = "https://www.ign.es/wms-inspire/pnoa-ma"
PNOA_COUCHE = "OI.OrthoimageCoverage"
PNOA_MAX_PX = 4096
PNOA_FINESSE_M = 2.0

MASQUE_M = 6.0         # finesse du masque
DEBORD_M = 600.0       # les tuiles de bord dépassent l'emprise de la carte
TROU_MIN_PX = 500
# ortho.py fond le blanc sur une soixantaine de mètres autour des trous.
LISERE_M = 65.0
FONDU_M = 40.0
ANNEAU_M = 1100.0      # photo française servant à caler les teintes


def requete(url, params):
    adresse = url + "?" + urllib.parse.urlencode(params)
    demande = urllib.request.Request(adresse, headers={"User-Agent": "Mozilla/5.0"})
    for essai in range(4):
        try:
            with urllib.request.urlopen(demande, timeout=60) as rep:
                contenu = rep.read()
            # Une erreur de service arrive en XML, qu'Image.open refuse.
            return Image.open(io.BytesIO(contenu)).convert("RGB")
        except Exception as err:
            derniere = err
            time.sleep(2.0 * (essai + 1))
    raise RuntimeError(f"échec de {url} après plusieurs essais ({derniere})")


def pnoa(bbox, largeur, hauteur):
    """Photo espagnole, en flottants. bbox : lon_lo, lon_hi, lat_lo, lat_hi."""
    assert max(largeur, hauteur) <= PNOA_MAX_PX
    lon_lo, lon_hi, lat_lo, lat_hi = bbox
    image = requete(PNOA_URL, {
        "SERVICE": "WMS", "VERSION": "1.1.1", "REQUEST": "GetMap",
        "LAYERS": PNOA_COUCHE, "STYLES": "", "SRS": "EPSG:4326",
        "BBOX": f"{lon_lo:.9f},{lat_lo:.9f},{lon_hi:.9f},{lat_hi:.9f}",
        "WIDTH": largeur, "HEIGHT": hauteur, "FORMAT": "image/jpeg"})
    return np.asarray(image).astype(np.float32)


def pnoa_reduite(bbox, largeur, hauteur, m_par_pixel):
    """Comme pnoa, mais toujours demandée à PNOA_FINESSE_M au moins : vue de plus
       loin, le service rend une image satellite aux teintes sans rapport."""
    facteur = max(1, int(np.ceil(m_par_pixel / PNOA_FINESSE_M)))
    fine = pnoa(bbox, largeur * facteur, hauteur * facteur)
    return fine.reshape(hauteur, facteur, largeur, facteur, 3).mean(axis=(1, 3))


class Trous:
    """Distance au sans-donnée de l'IGN, en mètres, sur la carte et son débord."""

    def __init__(self, calage):
        self.colonnes = round((calage["largeur_m"] + 2 * DEBORD_M) / MASQUE_M)
        self.rangees = round((calage["hauteur_m"] + 2 * DEBORD_M) / MASQUE_M)
        assert max(self.colonnes, self.rangees) <= config.WMS_MAX_PX
        dlon = (calage["lon_max"] - calage["lon_min"]) * DEBORD_M / calage["largeur_m"]
        dlat = (calage["lat_max"] - calage["lat_min"]) * DEBORD_M / calage["hauteur_m"]
        self.lon_lo, self.lon_hi = calage["lon_min"] - dlon, calage["lon_max"] + dlon
        self.lat_lo, self.lat_hi = calage["lat_min"] - dlat, calage["lat_max"] + dlat
        # En PNG : la compression JPEG salirait le blanc pur.
        image = requete(config.WMS_URL, {
            "SERVICE": "WMS", "VERSION": "1.3.0", "REQUEST": "GetMap",
            "LAYERS": config.WMS_LAYER, "STYLES": "", "CRS": "EPSG:4326",
            "BBOX": f"{self.lat_lo},{self.lon_lo},{self.lat_hi},{self.lon_hi}",
            "WIDTH": self.colonnes, "HEIGHT": self.rangees, "FORMAT": "image/png"})
        blanc = np.asarray(image).min(axis=2) == 255
        # Le bord est répliqué, sinon la fermeture ronge les trous qui le touchent.
        blanc = np.pad(blanc, 8, mode="edge")
        blanc = ndimage.binary_closing(blanc, iterations=3)
        blanc = ndimage.binary_opening(blanc, iterations=3)[8:-8, 8:-8]
        marques, nombre = ndimage.label(blanc)
        tailles = ndimage.sum(blanc, marques, range(1, nombre + 1))
        garde = [i + 1 for i, t in enumerate(tailles) if t >= TROU_MIN_PX]
        if not garde:
            raise SystemExit("aucune zone sans donnée sur cette carte")
        trous = np.isin(marques, garde)
        self.distance = (ndimage.distance_transform_edt(~trous) * MASQUE_M).astype(np.float32)
        print(f"[frontière] {len(garde)} trou(s), {100 * trous.mean():.1f} % de l'emprise")

    def distances(self, bbox, largeur, hauteur):
        """Distance au trou de chaque pixel d'une image couvrant bbox."""
        lon_lo, lon_hi, lat_lo, lat_hi = bbox
        lon = lon_lo + (np.arange(largeur) + 0.5) / largeur * (lon_hi - lon_lo)
        lat = lat_hi - (np.arange(hauteur) + 0.5) / hauteur * (lat_hi - lat_lo)
        x = (lon - self.lon_lo) / (self.lon_hi - self.lon_lo) * self.colonnes - 0.5
        y = (self.lat_hi - lat) / (self.lat_hi - self.lat_lo) * self.rangees - 0.5
        yy, xx = np.meshgrid(y, x, indexing="ij")
        return ndimage.map_coordinates(self.distance, [yy, xx], order=1, mode="nearest")


def part_espagnole(distance):
    return np.clip((LISERE_M + FONDU_M - distance) / FONDU_M, 0.0, 1.0)


def caler_teintes(ortho, calage, trous):
    """Gain et décalage par canal, communs à l'ortho et à toutes les tuiles : un
       calage par tuile ferait apparaître leur damier."""
    hauteur, largeur = ortho.shape[:2]
    m_par_pixel = calage["hauteur_m"] / hauteur
    dlon = (calage["lon_max"] - calage["lon_min"]) / largeur
    dlat = (calage["lat_max"] - calage["lat_min"]) / hauteur
    pas = 1000
    blocs = []
    for y0 in range(0, hauteur, pas):
        for x0 in range(0, largeur, pas):
            y1, x1 = min(hauteur, y0 + pas), min(largeur, x0 + pas)
            bbox = (calage["lon_min"] + x0 * dlon, calage["lon_min"] + x1 * dlon,
                    calage["lat_max"] - y1 * dlat, calage["lat_max"] - y0 * dlat)
            distance = trous.distances(bbox, x1 - x0, y1 - y0)
            if distance.min() < ANNEAU_M:
                blocs.append((slice(y0, y1), slice(x0, x1), bbox, distance))
    with ThreadPoolExecutor(3) as pool:
        photos = list(pool.map(lambda b: pnoa_reduite(b[2], b[3].shape[1], b[3].shape[0],
                                                      m_par_pixel), blocs))

    es, fr = [], []
    for (sy, sx, _, distance), photo in zip(blocs, photos):
        anneau = ((distance > LISERE_M + FONDU_M) & (distance < ANNEAU_M)
                  & ~vide_espagnol(photo))
        es.append(photo[anneau])
        fr.append(ortho[sy, sx][anneau].astype(np.float32))
    es, fr = np.concatenate(es), np.concatenate(fr)
    # Un gain par canal teinterait les ombres : un seul, tiré de la luminance.
    gain = float(np.clip(fr.mean(axis=1).std() / es.mean(axis=1).std(), 0.7, 1.4))
    decalage = fr.mean(axis=0) - gain * es.mean(axis=0)
    print(f"[frontière] teintes : gain {gain:.2f}, décalages "
          + " ".join(f"{d:+.0f}" for d in decalage))
    return (gain, decalage), blocs, photos


def vide_espagnol(photo):
    """La PNOA est blanche à son tour loin de la frontière, côté français."""
    blanc = ndimage.binary_opening(photo.min(axis=2) >= 250, iterations=3)
    return ndimage.binary_dilation(blanc, iterations=8) if blanc.any() else blanc


def composer(francaise, espagnole, distance, teintes):
    part = part_espagnole(distance)
    # Dans le trou même, le blanc ne peut être que de la neige : on le garde.
    part[vide_espagnol(espagnole) & (distance > 0)] = 0
    part = part[..., None]
    calee = np.clip(espagnole * teintes[0] + teintes[1], 0, 255)
    return np.rint(francaise * (1 - part) + calee * part).astype(np.uint8)


def traiter_ortho(chemin, ortho, blocs, photos, teintes):
    sortie = ortho.copy()
    for (sy, sx, _, distance), photo in zip(blocs, photos):
        sortie[sy, sx] = composer(ortho[sy, sx].astype(np.float32), photo, distance, teintes)
    Image.fromarray(sortie).save(chemin, quality=config.ORTHO_JPEG_QUALITY)
    print(f"[frontière] {chemin} écrit")


def lire_tuile(chemin):
    """Les anciens DDS d'orthotuiles ont un en-tête de 144 octets au lieu de 148 :
       on le complète, sans quoi Pillow lit les blocs décalés."""
    octets = chemin.read_bytes()
    assert octets[84:88] == b"DX10", chemin
    # Les blocs BC7 font 16 octets : le reste de la division trahit l'en-tête.
    if (len(octets) - 144) % 16 == 0:
        octets = octets[:144] + b"\0" * 4 + octets[144:]
    assert (len(octets) - 148) % 16 == 0, chemin
    image = Image.open(io.BytesIO(octets))
    return np.asarray(image.convert("RGB")).astype(np.float32)


def lire_index(dossier):
    champs = [l.split() for l in (dossier / "index.txt").read_text(encoding="utf-8").splitlines()]
    return {c[0]: float(c[1]) for c in champs if len(c) == 2 and c[0] != "#"}


def traiter_suite(suite, dossier, sauvegarde, carte, calage, trous, teintes, tuile_m, px, outil):
    """Refait des tuiles voisines d'une même rangée, en une requête."""
    rangee, col0, nombre = suite
    bbox = bbox_bloc(calage, tuile_m, col0, rangee, nombre, 1)
    distance = trous.distances(bbox, nombre * px, px)
    # Une tuile absente est tout entière dans un trou : son fond ne sert pas.
    # On lit la copie d'origine : repartir d'une tuile déjà mélangée durcirait le fondu.
    chemins = [sauvegarde / str(rangee) / f"{c}.dds" for c in range(col0, col0 + nombre)]
    francaise = np.hstack([lire_tuile(f) if f.exists() else np.zeros((px, px, 3), np.float32)
                           for f in chemins])
    bande = composer(francaise, pnoa(bbox, nombre * px, px), distance, teintes)
    with tempfile.TemporaryDirectory() as tmp:
        source = Path(tmp) / "bande.png"
        Image.fromarray(bande).save(source, compress_level=1)
        subprocess.run([outil, carte, dossier, "--source", source, "--tuile-px", str(px),
                        "--bloc", str(col0), str(rangee)], check=True,
                       stdout=subprocess.DEVNULL)


def traiter_tuiles(dossier, sauvegarde, carte, calage, trous, teintes, outil, creer):
    """creer : écrire aussi les tuiles absentes, que l'outil saute quand elles
       sont blanches. À éviter sur un sous-niveau, lacunaire par construction."""
    index = lire_index(dossier)
    px = int(index["tuile_px"])
    tuile_m = px * index["m_par_pixel"]
    suites = []
    nouvelles = 0
    for rangee in range(int(index["rangees"])):
        for col in range(int(index["colonnes"])):
            existe = (dossier / str(rangee) / f"{col}.dds").exists()
            if not existe and not creer:
                continue
            # Échantillonnage grossier : le fondu est bien plus large que 1/16 de tuile.
            distance = trous.distances(bbox_bloc(calage, tuile_m, col, rangee, 1, 1), 16, 16)
            part = part_espagnole(distance)
            if part.max() == 0:
                continue
            if not existe and part.min() < 1:
                print(f"[frontière] tuile {rangee}/{col} absente mais en partie française, laissée")
                continue
            nouvelles += not existe
            derniere = suites[-1] if suites else None
            if (derniere and derniere[0] == rangee and derniere[1] + derniere[2] == col
                    and (derniere[2] + 1) * px <= PNOA_MAX_PX):
                derniere[2] += 1
            else:
                suites.append([rangee, col, 1])
    total = sum(s[2] for s in suites)
    print(f"[frontière] {dossier} : {total} tuiles dont {nouvelles} nouvelles, "
          f"{len(suites)} requêtes", flush=True)

    for rangee, col0, nombre in suites:
        for col in range(col0, col0 + nombre):
            origine = dossier / str(rangee) / f"{col}.dds"
            copie = sauvegarde / str(rangee) / f"{col}.dds"
            # Une copie déjà présente est l'originale : ne jamais la remplacer.
            if origine.exists() and not copie.exists():
                copie.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(origine, copie)

    with ThreadPoolExecutor(3) as pool:
        taches = [pool.submit(traiter_suite, s, dossier, sauvegarde, carte, calage, trous, teintes,
                              tuile_m, px, outil) for s in suites]
        for i, tache in enumerate(taches, 1):
            tache.result()
            if i % 10 == 0 or i == len(taches):
                print(f"[frontière]   {i}/{len(taches)}", flush=True)


def main():
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("carte")
    p.add_argument("--tuiles", type=Path)
    p.add_argument("--sauvegarde", type=Path)
    p.add_argument("--sans-ortho", action="store_true")
    args = p.parse_args()
    if args.tuiles and not args.sauvegarde:
        p.error("--tuiles demande --sauvegarde")

    carte = Path(config.TERRAIN_ROOT) / args.carte
    calage = lire_calage(carte / "terrain.txt")
    ortho = np.asarray(Image.open(carte / "ortho.jpg").convert("RGB"))
    trous = Trous(calage)
    teintes, blocs, photos = caler_teintes(ortho, calage, trous)
    if not args.sans_ortho:
        traiter_ortho(carte / "ortho.jpg", ortho, blocs, photos, teintes)
    if args.tuiles:
        outil = RACINE / "build/bin/orthotuiles"
        for index in sorted(args.tuiles.rglob("index.txt")):
            dossier = index.parent
            traiter_tuiles(dossier, args.sauvegarde / dossier.relative_to(args.tuiles),
                           carte, calage, trous, teintes, outil, creer=dossier == args.tuiles)


if __name__ == "__main__":
    main()
