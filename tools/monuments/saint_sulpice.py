#!/usr/bin/env python3
"""Construit l'église Saint-Sulpice aux cotes du LiDAR HD de l'IGN.

La branche paris posait ici un corps d'église générique, trop court. Ce script fait
la nef, le transept et le chevet ; la façade et ses deux tours viennent du modèle
du Luxembourg, qui les contenait. Les dimensions sont celles du relevé LiDAR, à un
mètre près ; les textures sont dessinées ici.

Repère : x le long de la nef vers l'est, z vers le sud, y en hauteur, origine à la
croisée des axes du relevé. Cap de pose -7,6 degrés.

Usage, avant asseoir_ac.py :
    saint_sulpice.py sortie.ac      (écrit aussi saint_sulpice.png à côté)

Auteur : O. Booklage
Date : décembre 2026
Licence : GPL v2
"""
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

PIERRE, OMBRE, CLAIR = (190, 178, 157), (142, 131, 112), (210, 199, 178)
VERRE, NOIR = (62, 66, 74), (44, 41, 38)
ATLAS = 512

# Portions de l'atlas : x, y, largeur, hauteur en pixels, à 10 pixels par mètre.
ZONES = {
    'transept': (0, 0, 200, 370), 'travee': (210, 0, 84, 190), 'haute': (304, 0, 84, 130),
    'pierre': (0, 380, 128, 128), 'ardoise': (138, 380, 128, 128), 'zinc': (276, 380, 128, 128),
}


def dessiner(chemin):
    alea = np.random.default_rng(1)
    im = Image.new('RGB', (ATLAS, ATLAS), PIERRE)
    d = ImageDraw.Draw(im)

    def colonne(x, y0, y1, l):
        d.rectangle([x - l / 2, y0, x + l / 2, y1], fill=CLAIR)
        d.rectangle([x + l / 6, y0, x + l / 2, y1], fill=OMBRE)
        d.rectangle([x - l * .7, y0, x + l * .7, y0 + 6], fill=CLAIR)
        d.rectangle([x - l * .7, y1 - 6, x + l * .7, y1], fill=CLAIR)

    def corniche(x, y, l, e=8):
        d.rectangle([x, y, x + l, y + e], fill=CLAIR)
        d.rectangle([x, y + e, x + l, y + e + 3], fill=OMBRE)

    def arc(x, y0, y1, l, fond):
        d.rectangle([x - l / 2 - 3, y0 + l / 2, x + l / 2 + 3, y1], fill=CLAIR)
        d.ellipse([x - l / 2 - 3, y0 - 3, x + l / 2 + 3, y0 + l + 3], fill=CLAIR)
        d.rectangle([x - l / 2, y0 + l / 2, x + l / 2, y1], fill=fond)
        d.ellipse([x - l / 2, y0, x + l / 2, y0 + l], fill=fond)

    x, y, l, h = ZONES['transept']
    corniche(x, y + 4, l, 10)
    corniche(x, y + 175, l, 12)
    arc(x + l / 2, y + 45, y + 165, 60, VERRE)
    arc(x + l / 2, y + 225, y + 370, 46, NOIR)
    for e in (-85, -60, 60, 85):
        colonne(x + l / 2 + e, y + 20, y + 173, 12)
        colonne(x + l / 2 + e, y + 192, y + 370, 14)

    x, y, l, h = ZONES['travee']
    corniche(x, y, l)
    arc(x + l / 2, y + 45, y + 125, 34, VERRE)
    d.rectangle([x, y, x + 8, y + h], fill=CLAIR)
    d.rectangle([x + 8, y, x + 11, y + h], fill=OMBRE)

    x, y, l, h = ZONES['haute']
    corniche(x, y, l)
    arc(x + l / 2, y + 28, y + 115, 40, VERRE)
    d.rectangle([x, y, x + 10, y + h], fill=CLAIR)
    d.rectangle([x + 10, y, x + 13, y + h], fill=OMBRE)

    for nom, base, rayures in (('pierre', PIERRE, 0), ('ardoise', (92, 98, 110), 8),
                               ('zinc', (168, 156, 146), 10)):
        x, y, l, h = ZONES[nom]
        d.rectangle([x, y, x + l, y + h], fill=base)
        if rayures:
            for k in range(0, l, rayures):
                d.line([x + k, y, x + k, y + h], fill=tuple(int(c * .88) for c in base))

    a = np.asarray(im.filter(ImageFilter.GaussianBlur(.6)), float)
    grain = np.asarray(Image.fromarray(np.uint8(alea.integers(0, 255, (128, 128))))
                       .resize((ATLAS, ATLAS), Image.BICUBIC), float) - 127
    Image.fromarray(np.uint8(np.clip(a + grain[..., None] * .09, 0, 255))).save(chemin, optimize=True)


class Modele:
    def __init__(self):
        self.points, self.faces = [], []

    def face(self, pts, uv, dehors):
        """Face plane ; dehors est un vecteur vers l'extérieur."""
        p = np.array(pts, float)
        n = sum(np.cross(p[k], p[(k + 1) % len(p)]) for k in range(len(p)))
        k = len(self.points)
        self.points += [tuple(q) for q in p]
        refs = [(k + i, *t) for i, t in enumerate(uv)]
        self.faces.append(refs if np.dot(n, dehors) > 0 else refs[::-1])

    @staticmethod
    def uv(zone, a, b):
        """a et b de 0 à 1 dans la zone, b vers le haut ; un pixel de garde."""
        x, y, l, h = ZONES[zone]
        return ((x + 1 + a * (l - 2)) / ATLAS, 1 - (y + 1 + (1 - b) * (h - 2)) / ATLAS)

    def mur(self, p, q, y0, y1, zone, dehors, travee=None, a0=0.0, a1=1.0):
        """Mur vertical de p à q, découpé en travées qui répètent la texture."""
        p, q = np.array(p, float), np.array(q, float)
        n = max(1, round(np.hypot(*(q - p)) / travee)) if travee else 1
        for k in range(n):
            r, s = p + (q - p) * k / n, p + (q - p) * (k + 1) / n
            self.face([(r[0], y0, r[1]), (s[0], y0, s[1]), (s[0], y1, s[1]), (r[0], y1, r[1])],
                      [self.uv(zone, a0, 0), self.uv(zone, a1, 0), self.uv(zone, a1, 1),
                       self.uv(zone, a0, 1)], (dehors[0], 0, dehors[1]))

    def toit(self, pts, zone):
        """Pan de toit : 12,8 m de texture, repliée dans sa zone par découpe simple."""
        p = np.array(pts, float)
        bas, etendue = p.min(0), np.maximum(np.ptp(p, 0), 1e-6)
        self.face(p, [self.uv(zone, (q[0] - bas[0]) / etendue[0], (q[2] - bas[2]) / etendue[2])
                      for q in p], (0, 1, 0))

    def boite(self, x0, x1, z0, z1, y0, y1, zone, couvert, travee=None, y1b=None):
        """Boîte ; y1b, facultatif, est la hauteur du bord z1 (toit en pente)."""
        h1 = y1 if y1b is None else y1b
        self.mur((x0, z0), (x1, z0), y0, y1, zone, (0, -1), travee)
        self.mur((x0, z1), (x1, z1), y0, h1, zone, (0, 1), travee)
        for x, s in ((x0, -1), (x1, 1)):
            self.face([(x, y0, z0), (x, y0, z1), (x, h1, z1), (x, y1, z0)],
                      [self.uv('pierre', *c) for c in ((0, 0), (1, 0), (1, 1), (0, 1))], (s, 0, 0))
        self.toit([(x0, y1, z0), (x1, y1, z0), (x1, h1, z1), (x0, h1, z1)], couvert)

    def tambour(self, cx, cz, r, y0, y1, zone, a0=0.0, a1=2 * math.pi, n=16, tours=1):
        for k in range(n):
            t0, t1 = a0 + (a1 - a0) * k / n, a0 + (a1 - a0) * (k + 1) / n
            m = (t0 + t1) / 2
            f = (k * tours / n) % 1
            self.mur((cx + r * math.cos(t0), cz + r * math.sin(t0)),
                     (cx + r * math.cos(t1), cz + r * math.sin(t1)), y0, y1, zone,
                     (math.cos(m), math.sin(m)), None, f, f + tours / n)

    def couronne(self, cx, cz, r0, r1, y0, y1, zone, a0, a1, n):
        """Toit en anneau, de r0 à la hauteur y0 jusqu'à r1 à la hauteur y1."""
        for k in range(n):
            t0, t1 = a0 + (a1 - a0) * k / n, a0 + (a1 - a0) * (k + 1) / n
            q = [(cx + r * math.cos(t), y, cz + r * math.sin(t))
                 for r, y, t in ((r0, y0, t0), (r1, y1, t0), (r1, y1, t1), (r0, y0, t1))]
            if r0 < .01:
                q = q[:3]
            self.toit(q, zone)

    def ecrire(self, chemin, texture):
        t = ['AC3Db', 'MATERIAL "blanc" rgb 1 1 1  amb 1 1 1  emis 0 0 0  spec 0 0 0  shi 0  trans 0',
             'OBJECT world', 'kids 1', 'OBJECT poly', 'name "saint_sulpice"', 'texture "%s"' % texture,
             'numvert %d' % len(self.points)]
        t += ['%.3f %.3f %.3f' % p for p in self.points] + ['numsurf %d' % len(self.faces)]
        for f in self.faces:
            t += ['SURF 0x20', 'mat 0', 'refs %d' % len(f)] + ['%d %.5f %.5f' % r for r in f]
        chemin.write_text('\n'.join(t + ['kids 0', '']))


def construire():
    m = Modele()
    est, demi = -math.pi / 2, math.pi / 2

    # Nef et choeur : murs hauts à 32 m, faîte à 41.
    for s in (-1, 1):
        m.mur((-45, 9 * s), (-4, 9 * s), 18, 32, 'haute', (0, s), 8.3)
        m.mur((14, 9 * s), (31, 9 * s), 18, 32, 'haute', (0, s), 8.3)
        m.toit([(-45, 32, 9.4 * s), (31, 32, 9.4 * s), (31, 41, 0), (-45, 41, 0)], 'ardoise')
    m.tambour(31, 0, 9, 18, 32, 'haute', est, demi, 8, tours=8)
    m.couronne(31, 0, 0, 9.4, 41, 32, 'ardoise', est, demi, 8)

    # Transept et ses deux façades.
    for s in (-1, 1):
        for x, c in ((-4, -1), (14, 1)):
            m.mur((x, 9 * s), (x, 22 * s), 18, 32, 'haute', (c, 0), 6.5)
            m.toit([(x + .4 * c, 32, 0), (x + .4 * c, 32, 22 * s), (5, 41, 22 * s), (5, 41, 0)],
                   'ardoise')
        m.boite(-5, 15, min(22 * s, 30 * s), max(22 * s, 30 * s), 0, 36.5, 'pierre', 'pierre')
        m.mur((-5, 30.05 * s), (15, 30.05 * s), 0, 36.5, 'transept', (0, s))
        for x, c in ((-5, -1), (15, 1)):
            m.toit([(x, 36.5, 22 * s), (x, 36.5, 30 * s), (5, 39.5, 30 * s), (5, 39.5, 22 * s)], 'zinc')
        m.face([(-5, 36.5, 30 * s), (15, 36.5, 30 * s), (5, 39.5, 30 * s)],
               [m.uv('pierre', *c) for c in ((0, 0), (1, 0), (.5, 1))], (0, 0, s))
        m.face([(-4.4, 32, 21.9 * s), (14.4, 32, 21.9 * s), (5, 41, 21.9 * s)],
               [m.uv('pierre', *c) for c in ((0, 0), (1, 0), (.5, 1))], (0, 0, s))

    # Bas-côtés, chapelles, contreforts et annexes du transept.
    for s in (-1, 1):
        for x0, x1 in ((-45, -4), (14, 31)):
            m.mur((x0, 17 * s), (x1, 17 * s), 13, 18, 'pierre', (0, s))
            m.toit([(x0, 20, 9 * s), (x1, 20, 9 * s), (x1, 18, 17 * s), (x0, 18, 17 * s)], 'zinc')
            m.mur((x0, 25 * s), (x1, 25 * s), 0, 12.5, 'travee', (0, s), 8.3)
            m.toit([(x0, 14, 17 * s), (x1, 14, 17 * s), (x1, 12.5, 25 * s), (x0, 12.5, 25 * s)], 'zinc')
        for x in (-37, -29, -21, 30):
            z0, z1, h0, h1 = 9 * s, 25 * s, 23, 15
            for c in (-1, 1):
                m.face([(x + .6 * c, 12, z0), (x + .6 * c, 12, z1), (x + .6 * c, h1, z1),
                        (x + .6 * c, h0, z0)],
                       [m.uv('pierre', *t) for t in ((0, 0), (1, 0), (1, 1), (0, 1))], (c, 0, 0))
            m.toit([(x - .6, h0, z0), (x + .6, h0, z0), (x + .6, h1, z1), (x - .6, h1, z1)], 'pierre')
        for x0, x1, h in ((-13, -5, 21), (15, 23.5, 20)):
            m.boite(x0, x1, min(16 * s, 28.5 * s), max(16 * s, 28.5 * s), 0, h, 'travee', 'zinc')
            for x, c in ((x0, -1), (x1, 1)):
                m.mur((x + .05 * c, 16 * s), (x + .05 * c, 28.5 * s), 0, h, 'travee', (c, 0))

    # Déambulatoire, chapelles rayonnantes et chapelle de la Vierge.
    m.tambour(31, 0, 17, 13, 18, 'pierre', est, demi, 12)
    m.couronne(31, 0, 9, 17, 20, 18, 'zinc', est, demi, 12)
    m.tambour(31, 0, 24.5, 0, 12.5, 'travee', est, demi, 9, tours=9)
    m.couronne(31, 0, 17, 24.5, 14, 12.5, 'zinc', est, demi, 9)
    m.boite(46, 54, -7, 7, 0, 20, 'pierre', 'zinc')
    m.tambour(54, 0, 8.3, 0, 24, 'travee', n=16, tours=8)
    for k in range(4):
        a, b = math.pi / 2 * k / 4, math.pi / 2 * (k + 1) / 4
        m.couronne(54, 0, 8.6 * math.cos(b) if k < 3 else 0, 8.6 * math.cos(a),
                   24 + 7.3 * math.sin(b), 24 + 7.3 * math.sin(a), 'ardoise', 0, 2 * math.pi, 16)
    return m


def main():
    sortie = Path(sys.argv[1])
    dessiner(sortie.with_name('saint_sulpice.png'))
    m = construire()
    m.ecrire(sortie, 'saint_sulpice.png')
    p = np.array(m.points)
    c = (p.min(0) + p.max(0)) / 2
    print('%d surfaces, centre x %.2f z %.2f, hauteur %.1f m' % (len(m.faces), c[0], c[2], p[:, 1].max()))


if __name__ == '__main__':
    main()
