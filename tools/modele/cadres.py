"""
cadres.py
Aplatit les tubes ronds autour des portes en deux cadres côte à côte, comme sur
les photos : celui de la porte et celui de la cabine. Appelé par
recaler_cellule.py.

Auteur : O. Booklage
Date : décembre 2026
Licence : GPL v2
"""

import numpy as np

from peau import Peau

# Demi-largeur et décalage vers l'extérieur de la porte (m).
CADRE_PORTE = (0.030, -0.026)
CADRE_CABINE = (0.026, 0.002)  # mord sur l'autre : pas de fente dans les courbes
BARRE = (0.022, 0.0)
# Le cadre prend la vitre en sandwich : il en dépasse de ceci de chaque côté (m).
DEPASSEMENT = 0.005
CENTRE_PORTE = np.array([-3.55, -0.25])
# Endroit propre de l'atlas, à la teinte moyenne des tubes sur les quatre livrées.
# La texture des tubes, salie et minuscule, ferait des taches sur les cadres.
TEINTE_UV = "0.418100 0.788500"

# Points d'un même anneau plus proches que ceci ; les anneaux sont plus écartés.
PAS_ANNEAU = 0.007
# Plus grand que 1 : la section ronde devient un rectangle à coins arrondis.
EQUARRISSAGE = 1.35


def groupes(n, aretes):
    """Donne le même numéro aux sommets reliés entre eux."""
    numeros = np.arange(n)
    while True:
        avant = numeros.copy()
        plus_petit = np.minimum(numeros[aretes[:, 0]], numeros[aretes[:, 1]])
        np.minimum.at(numeros, aretes[:, 0], plus_petit)
        np.minimum.at(numeros, aretes[:, 1], plus_petit)
        if (numeros == avant).all():
            return numeros


def lire(lignes, nom):
    """Première ligne de sommets d'un objet, ses sommets et ses arêtes."""
    i = lignes.index(f'name "{nom}"')
    while not lignes[i].startswith("numvert"):
        assert not lignes[i].startswith("loc"), nom
        i += 1
    debut, nombre = i + 1, int(lignes[i].split()[1])
    points = np.array([l.split()[:3] for l in lignes[debut:debut + nombre]], float)
    aretes = []
    i = debut + nombre
    while not lignes[i].startswith("kids"):
        if lignes[i].startswith("refs"):
            n = int(lignes[i].split()[1])
            coins = [int(l.split()[0]) for l in lignes[i + 1:i + 1 + n]]
            aretes += zip(coins, coins[1:] + coins[:1])
            i += n
        i += 1
    return debut, points, np.array(aretes)


def normale(vitre, centre):
    """Normale extérieure de la vitre près d'un point."""
    somme = np.zeros(3)
    for a, b, c in vitre.triangles:
        n = np.cross(b - a, c - a)
        n *= np.sign(n[2]) * vitre.cote
        distance = np.linalg.norm((a + b + c) / 3 - centre)
        somme += n / (distance + 0.02) ** 3
    return somme / np.linalg.norm(somme)


def profondeurs(vitre, centre, cote, dehors, demi, decalage):
    """Bas et haut du cadre selon 'dehors', pour couvrir la vitre sur sa largeur."""
    hauteurs = [0.0]
    for s in np.linspace(decalage - demi, decalage + demi, 7):
        point = centre + s * cote
        if vitre.couvre(point[0], point[1]):
            hauteurs.append((vitre.trouver(point[0], point[1])[0] - centre) @ dehors)
    # Au-delà de 2 cm, ce n'est plus la même vitre.
    hauteurs = [h for h in hauteurs if abs(h) < 0.02]
    return min(hauteurs) - DEPASSEMENT, max(hauteurs) + DEPASSEMENT


def aplatir(points, aretes, choisis, vitre, dimensions, part=lambda centre: 1.0):
    """Aplatit les tubes formés par les sommets 'choisis'. 'part' dose l'effet."""
    demi, decalage = dimensions
    p = points[choisis]
    ecarts = np.linalg.norm(p[:, None] - p[None], axis=2)
    anneau = np.full(len(points), -1)
    anneau[choisis] = choisis[groupes(len(p), np.argwhere(ecarts < PAS_ANNEAU))]
    centres = {a: points[anneau == a].mean(0) for a in np.unique(anneau[choisis])}
    voisins = {a: set() for a in centres}
    for a, b in zip(anneau[aretes[:, 0]], anneau[aretes[:, 1]]):
        if a >= 0 and b >= 0 and a != b:
            voisins[a].add(b)
            voisins[b].add(a)

    resultat = points.copy()
    for a, centre in centres.items():
        # Direction du tube : d'un voisin à l'autre, sinon vers le seul voisin.
        directions = [centres[v] - centre for v in voisins[a]]
        directions = [d / np.linalg.norm(d) for d in directions]
        axe = directions[0]
        if len(directions) > 1:
            axe = axe - min(directions, key=lambda d: d @ directions[0])
        axe /= np.linalg.norm(axe)
        dehors = normale(vitre, centre)
        dehors -= (dehors @ axe) * axe
        dehors /= np.linalg.norm(dehors)
        cote = np.cross(axe, dehors)
        cote *= np.sign(cote[:2] @ (centre[:2] - CENTRE_PORTE)) or 1.0

        ici = anneau == a
        ecart = points[ici] - centre
        rayon = np.linalg.norm(ecart, axis=1).max()
        u = np.clip(EQUARRISSAGE * ecart @ cote / rayon, -1, 1)[:, None]
        v = np.clip(EQUARRISSAGE * ecart @ dehors / rayon, -1, 1)[:, None]
        bas, haut = profondeurs(vitre, centre, cote, dehors, demi, decalage)
        plat = (centre + (decalage + demi * u) * cote
                + ((haut + bas) / 2 + (haut - bas) / 2 * v) * dehors)
        dose = part(centre)
        resultat[ici] = (1 - dose) * points[ici] + dose * plat
    return resultat


def part_cabine(centre):
    """Cadre de cabine : autour du vitrage seulement, la tôle garde son tube."""
    avant = np.clip((-4.05 - centre[0]) / 0.05, 0, 1) * np.clip((centre[1] + 0.86) / 0.08, 0, 1)
    arceau = np.clip((centre[1] + 0.12) / 0.10, 0, 1)
    return max(avant, arceau)


def unir_teinte(lignes, depuis, change):
    """Donne une teinte unie aux faces dont tous les sommets ont changé."""
    i = depuis
    while not lignes[i].startswith("kids"):
        if lignes[i].startswith("refs"):
            n = int(lignes[i].split()[1])
            coins = [l.split()[0] for l in lignes[i + 1:i + 1 + n]]
            if all(change[int(c)] for c in coins):
                lignes[i + 1:i + 1 + n] = [f"{c} {TEINTE_UV}" for c in coins]
            i += n
        i += 1


def aplatir_cadres(lignes):
    """Remplace dans le texte du .ac les sommets des cadres de porte."""
    texte = "\n".join(lignes)
    for lettre, cote in (("D", -1), ("G", 1)):
        vitre = Peau(texte, "vitreporte" + lettre, cote)
        verriere = Peau(texte, "verriere", cote)
        verriere.triangles = [t for t in verriere.triangles if t[:, 2].mean() * cote > 0]
        for nom in ("porte" + lettre, "tourvitre"):
            debut, points, aretes = lire(lignes, nom)
            ile = groupes(len(points), np.concatenate([aretes, doublons(points)]))
            nouveau = points
            for numero in np.unique(ile):
                choisis = np.where(ile == numero)[0]
                p = points[choisis]
                if nom == "tourvitre":
                    # Le tube de cabine qui fait le tour de la porte, de ce côté.
                    if (p[:, 2] * cote).min() < 0.5 or np.ptp(p[:, 0]) < 1.2:
                        continue
                    nouveau = aplatir(nouveau, aretes, choisis, verriere, CADRE_CABINE,
                                      part_cabine)
                elif np.ptp(p[:, 1]) < 0.1:
                    nouveau = aplatir(nouveau, aretes, choisis, vitre, BARRE)
                else:
                    nouveau = aplatir(nouveau, aretes, choisis, vitre, CADRE_PORTE)
            assert not np.array_equal(nouveau, points), f"aucun cadre dans {nom}"
            for k, (x, y, z) in enumerate(nouveau):
                lignes[debut + k] = f"{x:.6f} {y:.6f} {z:.6f}"
            change = np.linalg.norm(nouveau - points, axis=1) > 1e-6
            unir_teinte(lignes, debut + len(points), change)


def doublons(points):
    """Paires de sommets au même endroit."""
    _, rang = np.unique(points.round(4), axis=0, return_inverse=True)
    rang = rang.ravel()
    premier = np.full(rang.max() + 1, -1)
    premier[rang[::-1]] = np.arange(len(points))[::-1]
    return np.stack([np.arange(len(points)), premier[rang]], 1)
