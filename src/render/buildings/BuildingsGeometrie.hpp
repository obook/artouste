/*
 * BuildingsGeometrie.hpp
 * Extrusion d'une emprise en un volume simple : murs verticaux et toit (deux
 * pans ou plat),
 * et extrusion d'un axe d'ouvrage d'art en tablier.
 *
 * Auteur : O. Booklage
 * Date : août 2026
 * Licence : GPL v2
 */

#pragma once

#include "render/Mesh.hpp"
#include "util/Math.hpp"

#include <cstddef>
#include <cstdint>
#include <vector>

namespace artouste::render {

/* Un bâtiment : un mur par côté de l'emprise, de base à base + hauteur
   (la gouttière), puis le toit. Une emprise de maison proche d'un rectangle
   reçoit deux pans dont le faîtage suit le grand axe, à hauteurToit au-dessus
   de la gouttière (pente bornée, plus raide pour l'ardoise) ; les murs montent
   jusque sous les pans, pignons compris. Sinon (immeuble, forme tordue), ou si
   hauteurToit est presque nulle, le toit est plat. Une hauteurToit négative veut dire inconnue.
   Une emprise trouée (cour, arène) arrive en un seul anneau, ses trous reliés
   au contour par un pont (voir tools/fetch_buildings.py) : le toit s'arrête au
   bord de la cour.
   facade est la colonne de l'atlas de façades (FACADES_MAISON premières
   colonnes pour les maisons, les suivantes pour les immeubles, voir
   tools/facade/generer_facade.py) ; les murs sont habillés d'un nombre entier
   d'étages. Un immeuble à toit plat reçoit un édicule et des climatiseurs sur
   sa terrasse. Un blockhaus a un toit plat et des murs nus : sans fenêtre, il
   reste éteint la nuit.
   Les sommets et les indices sont ajoutés aux tampons donnés. Renvoie
   l'altitude du point le plus haut (faîtage, toit plat ou édicule). */
float extruderBatiment(std::vector<Vertex>&       verts,
                       std::vector<unsigned int>& idx,
                       const std::vector<float>&  px,
                       const std::vector<float>&  pz,
                       float                      base,
                       float                      hauteur,
                       float                      hauteurToit,
                       bool                       ardoise,
                       int                        facade,
                       const vec3&                mur,
                       const vec3&                toit,
                       bool                       blockhaus = false);

/* Colonnes de l'atlas de façades : les maisons d'abord, puis les immeubles.
   MÊMES longueurs que MAISONS et IMMEUBLES dans tools/facade/generer_facade.py
   (vérifié par tools/test_generer_facade.py). */
inline constexpr int FACADES_MAISON   = 11;
inline constexpr int FACADES_IMMEUBLE = 7;
/* Les colonnes à colombages et en bois. */
inline constexpr int FACADE_COLOMBAGE = 3;
inline constexpr int FACADE_BARDAGE   = 5;

/* Colonnes de l'atlas permises sur une carte, jamais vides. */
struct Facades {
    std::vector<int> maisons;
    std::vector<int> maisonsSansBois; /* ni bois ni colombages */
    std::vector<int> immeubles;

    /* Colonne d'un bâtiment de cette hauteur de gouttière (bois : voir boisPermis). */
    [[nodiscard]] int tirer(float hauteur, bool bois, std::uint32_t tirage) const;
};

/* Bois et colombages : maisons de deux niveaux au plus, et petites si le toit
   est plat. */
[[nodiscard]] bool boisPermis(const std::vector<float>& px,
                              const std::vector<float>& pz,
                              float                     hauteur,
                              float                     hauteurToit);

/* Trie les numéros de la clé facades de terrain.txt (comptés à partir de 1, hors
   bornes ignorés). Une catégorie absente reçoit des façades ordinaires. */
[[nodiscard]] Facades choisirFacades(const std::vector<int>& numeros);

/* À partir de cette hauteur de gouttière (5 étages environ), c'est un immeuble
   à toit-terrasse : ses antennes et machineries font croire à la BD TOPO à un
   toit en pente, et sa façade est celle d'un immeuble. */
inline constexpr float HAUTEUR_IMMEUBLE_M = 15.0f;

/* Épaisseur donnée au tablier d'un ouvrage d'art, en mètres. La BD TOPO donne
   l'altitude de la CHAUSSÉE ; le dessous est posé à cette distance en dessous,
   faute de mesure du gabarit réel. */
inline constexpr float EPAISSEUR_TABLIER_M = 1.2f;

/* Drapage de l'orthophoto de la carte : de quoi calculer l'UV d'un point du
   monde exactement comme le fait le maillage du terrain (TerrainMaillage.cpp).
   La chaussée d'un tablier s'en sert pour porter la photo du pont lui-même,
   au lieu d'un gris uni. */
struct CalageOrtho {
    float coinX   = 0.0f; /* coin nord-ouest de l'emprise, en monde */
    float coinZ   = 0.0f;
    float tailleX = 1.0f; /* emprise au sol */
    float tailleZ = 1.0f;

    [[nodiscard]] vec2 uv(float x, float z) const {
        return vec2{(x - coinX) / tailleX, 1.0f - (z - coinZ) / tailleZ};
    }
};

/* Un ouvrage d'art : un ruban plat suivant l'axe (px, py, pz) point par point,
   avec dessus, dessous et deux flancs. Il s'étend de demiGauche à gauche de
   l'axe et de demiDroite à droite, dans le sens de parcours : l'axe d'une voie
   n'est pas toujours au milieu de son pont (trottoir d'un seul côté, chaussée
   voisine qui borne la largeur). Les altitudes py
   viennent de la BD TOPO et non du relief : c'est tout l'intérêt, le modèle de
   terrain ne connaît pas les ponts.

   La géométrie sort en DEUX flots, parce qu'ils ne se dessinent pas pareil :

   - beton  : dessous et flancs, à draper de rien du tout, dessinés avec les
              bâtiments (couleur unie) ;
   - chaussee : la face du dessus, dessinée avec le TERRAIN, qui lui pose
              l'orthophoto et les tuiles de détail par coordonnées monde. Le
              tablier montre alors la photo du pont, à la finesse du sol
              d'à-côté, au lieu d'un aplat gris.

   Les sommets et les indices sont ajoutés aux tampons donnés. */
void extruderTablier(std::vector<Vertex>&       vertsBeton,
                     std::vector<unsigned int>& idxBeton,
                     std::vector<Vertex>&       vertsChaussee,
                     std::vector<unsigned int>& idxChaussee,
                     const std::vector<float>&  px,
                     const std::vector<float>&  py,
                     const std::vector<float>&  pz,
                     float                      demiGauche,
                     float                      demiDroite,
                     const vec3&                couleur,
                     const CalageOrtho&         ortho);

/* Tabliers dont le terrain efface la photo au sol, au plus. MÊME valeur que
   TABLIERS_MAX dans terrain.frag. */
inline constexpr std::size_t TABLIERS_EFFACES_MAX = 64;

/* Un segment de l'axe d'un tablier, en plan (x, z monde), et les
   demi-largeurs de photo à effacer dessous, à gauche et à droite de a vers b. */
struct SegmentTablier {
    vec2  a;
    vec2  b;
    float gauche;
    float droite;
};

/* Segments à moins de rayon mètres de (x, z), bord du tablier compris, du plus
   proche au plus loin, TABLIERS_EFFACES_MAX au plus. */
[[nodiscard]] std::vector<SegmentTablier>
segmentsProches(const std::vector<SegmentTablier>& segments, float x, float z, float rayon);

} /* namespace artouste::render */
