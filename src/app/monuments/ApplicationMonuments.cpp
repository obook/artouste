/*
 * ApplicationMonuments.cpp
 * Monuments 3D des cartes : modèles ponctuels posés à une coordonnée WGS84,
 * déclarés par carte dans monuments.txt et rangés sous
 * assets/models/monuments/<jeu>/. Ce fichier tient les deux bouts, le
 * chargement (loadMonuments, appelé par loadTerrain) et le dessin
 * (renderMonuments, appelé par renderFrame).
 *
 * Rien ici ne connaît Paris. Le mécanisme est celui de landmarks.txt et
 * hapi.txt : une carte pose ce qu'elle déclare, et la tour Eiffel n'est qu'une
 * ligne de données parmi d'autres. C'est ce qui permettra aux phares de
 * Capbreton de passer par le même chemin sans une ligne de code de plus.
 *
 * La lecture du fichier de déclaration vit avec les autres fichiers de la carte
 * (Terrain::loadMonuments, dans TerrainSetup.cpp) ; l'exclusion des emprises
 * BD TOPO sous un monument vit avec les bâtiments (BuildingsMesh.cpp).
 *
 * Auteur : O. Booklage
 * Date : juillet 2026
 * Licence : GPL v2
 */

#include "app/AppConstants.hpp"
#include "app/Application.hpp"

#include "render/Model.hpp"
#include "render/ModelLoader.hpp"
#include "render/OmbreRelief.hpp"
#include "render/Shader.hpp"
#include "render/Terrain.hpp"
#include "util/Math.hpp"

#include <glad/glad.h>

#include <algorithm>
#include <cmath>
#include <cstdio>
#include <filesystem>
#include <memory>
#include <utility>

namespace artouste::app {

std::filesystem::file_time_type
Application::dateMonuments(const std::filesystem::path& dossierCarte) const {
    std::error_code ec;
    const auto date = std::filesystem::last_write_time(dossierCarte / "monuments.txt", ec);
    return ec ? std::filesystem::file_time_type{} : date;
}

void Application::loadMonuments() {
    m_monuments.clear();
    if (!m_terrain) {
        return;
    }
    /* Date du fichier au moment du chargement : le retour au menu la comparera
       pour savoir s'il faut recharger la carte (voir applyMenuSession). */
    m_monumentsDate = dateMonuments(m_assetsDir / "terrain" / m_terrainName);

    const std::filesystem::path dir = m_assetsDir / "models" / "monuments";
    const float halfW = m_terrain->halfWidth();
    const float halfH = m_terrain->halfHeight();
    const float origX = m_terrain->originX();
    const float origZ = m_terrain->originZ();

    for (const render::Monument& mon : m_terrain->monuments()) {
        if (mon.file == "-") {
            continue; /* ligne de dégagement seul, voir BuildingsEmprise.cpp */
        }
        const std::filesystem::path file = dir / mon.file;
        if (!std::filesystem::exists(file)) {
            std::fprintf(stderr,
                         "[scène] monument \"%s\" : %s introuvable, ignoré.\n",
                         mon.name.c_str(),
                         file.string().c_str());
            continue;
        }

        /* Monument hors de l'emprise de la carte (bornes recadrées) : on ne le
           charge pas plutôt que de le laisser flotter au-delà du bord du relief. */
        float x = 0.0f, z = 0.0f;
        m_terrain->worldAt(mon.lon, mon.lat, x, z);
        if (std::fabs(x - origX) > halfW || std::fabs(z - origZ) > halfH) {
            std::printf("[scène] monument \"%s\" hors de l'emprise de la carte, ignoré.\n",
                        mon.name.c_str());
            continue;
        }

        render::Model model = render::ModelLoader::load(file, {}, {});
        if (model.empty()) {
            continue; /* ModelLoader a déjà dit pourquoi sur la sortie d'erreur */
        }

        /* Vu d'en bas (y = 0) : le pad posé sur un monument ne doit pas lui servir
           de sol, sans quoi la Grande Arche se pose sur son propre toit. */
        const float y = mon.onGround ? m_terrain->heightUnder(x, z, 0.0f) : mon.altitudeM;

        /* Recalage du modèle sur son propre repère, avant toute pose.

           En plan, on le recentre sur sa boîte englobante : les auteurs de scène
           ne posent pas tous l'origine au milieu de leur géométrie, celle de la
           tour Eiffel y est (à 16 cm près), celle du Sacré-Coeur en est à 70 m.
           Sans ce recalage, la coordonnée du fichier ne voudrait rien dire de
           commun d'un monument à l'autre, et il faudrait retrouver le décalage
           de chacun à la main. Recentré, lon/lat désigne toujours le milieu du
           monument, c'est-à-dire ce que donne l'emprise BD TOPO qui sert à le
           mesurer.

           En altitude, on ramène le POINT LE PLUS BAS à zéro, et non l'origine.
           Là encore les auteurs ne s'accordent pas : cinq de nos six modèles ont
           leur socle à quelques centimètres de zéro, celui de Notre-Dame est à
           +7,13 m et la cathédrale flottait d'autant. L'altitude du fichier
           (ou le relief sous le monument, mot-clé "sol") désigne donc où poser
           la BASE, ce qui est la seule lecture qui ait un sens. */
        vec3 mn{1e30f, 1e30f, 1e30f};
        vec3 mx{-1e30f, -1e30f, -1e30f};
        for (const vec3& p : model.positions()) {
            mn = glm::min(mn, p);
            mx = glm::max(mx, p);
        }
        const vec3 centre{0.5f * (mn.x + mx.x), mn.y, 0.5f * (mn.z + mx.z)};
        if (std::fabs(mn.y) > 1.0f) {
            std::printf("[scène] monument \"%s\" : socle du modèle à %+.2f m, ramené au sol.\n",
                        mon.name.c_str(),
                        static_cast<double>(mn.y));
        }

        /* Pose du modèle. Le cap est un cap boussole (0 = nord, 90 = est), donc
           une rotation dans le sens des aiguilles vue de dessus. Dans ce repère
           (X est, Y haut, Z sud), une rotation positive autour de Y amène X vers
           le nord, c'est-à-dire dans le sens inverse : on prend donc l'opposé du
           cap. Cap 0 laisse le modèle tel que son auteur l'a orienté. */
        MonumentInstance inst;
        inst.transform = glm::translate(mat4(1.0f), vec3{x, y, z}) *
                         glm::rotate(mat4(1.0f), glm::radians(-mon.headingDeg),
                                     vec3{0.0f, 1.0f, 0.0f}) *
                         glm::scale(mat4(1.0f), vec3{mon.scaleH, mon.scaleV, mon.scaleH}) *
                         glm::translate(mat4(1.0f), -centre);
        inst.model = std::make_unique<render::Model>(std::move(model));
        inst.name  = mon.name;
        /* Seules les pièces tirées du LiDAR sont en .glb, voir tools/lidar/gltf.py. */
        inst.piece    = file.extension() == ".glb";
        inst.nuit     = mon.nuit;
        inst.basY     = mn.y;
        inst.hauteurY = std::max(mx.y - mn.y, 1.0f);
        /* La tour Eiffel a son propre éclairage : reconnue à son modèle, sans
           colonne de plus dans monuments.txt. Le phare est juste au-dessus de la plateforme du sommet,
           à 243,5 m dans le repère du modèle. */
        inst.tourEiffel = mon.file.find("TourEiffel") != std::string::npos;
        inst.phare      = vec3(inst.transform * vec4{centre.x, 243.5f, centre.z, 1.0f});
        inst.feux       = mon.feux;
        if (inst.tourEiffel) {
            inst.ampoules = semerAmpoules(*inst.model);
        }
        std::printf("[scène] monument \"%s\" posé (%.5f %.5f, %.1f m, cap %.0f, "
                    "échelle h x%.3f v x%.3f).\n",
                    mon.name.c_str(),
                    static_cast<double>(mon.lon),
                    static_cast<double>(mon.lat),
                    static_cast<double>(y),
                    static_cast<double>(mon.headingDeg),
                    static_cast<double>(mon.scaleH),
                    static_cast<double>(mon.scaleV));
        m_monuments.push_back(std::move(inst));
    }
}

void Application::renderMonuments(const RenderContext& ctx, float timeSeconds) {
    /*
     * Dessinés après les bâtiments extrudés, dont ils ont fait dégager l'emprise au
     * moment de bâtir le maillage. Test alpha et écriture de profondeur (voir
     * monument.frag) : pas de mélange, donc l'ordre entre monuments n'a pas
     * d'importance.
     */
    if (m_monuments.empty() || !m_monumentShader) {
        return;
    }

    m_monumentShader->use();
    m_monumentShader->setMat4("u_view", ctx.view);
    m_monumentShader->setMat4("u_proj", ctx.proj);
    m_monumentShader->setVec3("u_lightDir", ctx.lightDir);
    if (m_ombreRelief) {
        m_ombreRelief->regler(*m_monumentShader, m_renderOrigin);
    }
    m_monumentShader->setVec3("u_spotPos", m_projecteurPos);
    m_monumentShader->setVec3("u_spotDir", m_projecteurDir);
    m_monumentShader->setFloat("u_spotOn", m_projecteurOn);
    m_monumentShader->setFloat("u_isDay", ctx.isDay);
    m_monumentShader->setFloat("u_neige", m_neige);
    m_monumentShader->setVec3("u_camPos", ctx.camPosRel);
    m_monumentShader->setVec3("u_fogColor", ctx.fogColor);
    m_monumentShader->setFloat("u_fogStart", m_fogStart);
    m_monumentShader->setFloat("u_fogEnd", m_fogEnd);
    m_monumentShader->setInt("u_texture", 0);
    m_monumentShader->setFloat("u_partAllumees", ctx.partFenetresAllumees);
    /* Seuil du test alpha : la moitié. Les textures des monuments FlightGear sont
       franches (18 % de pixels tout à fait transparents pour la tour Eiffel, 75 %
       tout à fait opaques) ; un seuil médian tranche donc dans la frange
       intermédiaire, sans ronger le treillis ni laisser de halo. */
    m_monumentShader->setFloat("u_alphaCutoff", 0.5f);

    /* Aucun réglage d'élimination des faces arrière ici. Le moteur n'y touche
       nulle part et la laisse donc éteinte, valeur par défaut d'OpenGL : tout
       est dessiné des deux côtés, ce qui convient aux monuments (les poutrelles
       de la tour Eiffel sont des panneaux plats dont on doit voir les deux
       faces) comme au reste. Une version antérieure la rallumait après la
       boucle et la laissait allumée pour le reste de l'image : les instruments
       de la planche de bord devenaient transparents, leurs faces arrière étant
       éliminées. */
    /* Décalage de profondeur vers l'avant. Un monument modelé d'après le terrain
       réel (l'observatoire du Pic du Midi, tiré du LiDAR) pose son sol à quelques
       décimètres seulement au-dessus du relief, sur toute son emprise. De près
       cette marge suffit ; de loin non, car la précision du tampon de profondeur
       se dégrade avec le carré de la distance : elle vaut déjà environ 1 m à
       3 km et 3 m à 5 km. Les deux surfaces deviennent alors indiscernables et
       clignotent l'une sur l'autre à chaque image.

       Le décalage se compte en unités du tampon, pas en mètres : il suit donc la
       distance et tranche à toute portée, là où relever le modèle ne réglerait
       le cas que d'une distance donnée. Quelques unités suffisent, et ne
       déplacent rien de visible au premier plan (un millimètre à dix mètres).
       On l'éteint aussitôt après : une version antérieure de cette fonction
       laissait traîner un état OpenGL, et c'est la planche de bord qui en avait
       souffert. */
    glEnable(GL_POLYGON_OFFSET_FILL);
    glPolygonOffset(-1.0f, -4.0f);
    for (const MonumentInstance& mon : m_monuments) {
        /* La matrice de pose est en coordonnées monde absolues ; ctx.toRel porte le
           recalage d'origine de l'image (rendu relatif à la caméra). */
        m_monumentShader->setMat4("u_model", ctx.toRel * mon.transform);
        const float dore = mon.tourEiffel ? nuitTourEiffel(ctx.lightDir) : 0.0f;
        m_monumentShader->setFloat("u_dore", dore);
        m_monumentShader->setFloat("u_treillis", mon.tourEiffel ? 1.0f : 0.0f);
        m_monumentShader->setFloat("u_piece", mon.piece ? 1.0f : 0.0f);
        using Nuit       = render::Monument::Nuit;
        const float nuit = mon.tourEiffel ? 0.0f : nuitLampadaires(ctx.lightDir);
        const bool eclaire = mon.nuit == Nuit::Dore || mon.nuit == Nuit::Blanc;
        m_monumentShader->setFloat("u_projecteurs", eclaire ? nuit : 0.0f);
        m_monumentShader->setVec3("u_projecteursTeinte", mon.nuit == Nuit::Blanc
                                                             ? vec3{0.56f, 0.46f, 0.33f} /* chaud et doux, à côté des rues au sodium */
                                                             : vec3{1.0f, 0.70f, 0.34f});
        m_monumentShader->setFloat("u_fenetres", mon.nuit == Nuit::Fenetres ? nuit : 0.0f);
        m_monumentShader->setFloat("u_basY", mon.basY);
        m_monumentShader->setFloat("u_hauteurY", mon.hauteurY);
        /* Optique tournante, dessinée dans le vitrage de la lanterne. */
        const auto phare = std::find_if(mon.feux.begin(), mon.feux.end(),
                                        [](const render::FeuMarin& f) { return f.panneaux > 0; });
        m_monumentShader->setInt("u_optiquePanneaux", phare != mon.feux.end() && nuit > 0.0f ? phare->panneaux : 0);
        if (phare != mon.feux.end()) {
            const float y   = mon.basY + phare->hauteurM;
            const vec3  axe = vec3(ctx.toRel * mon.transform * vec4{0.0f, y, 0.0f, 1.0f});
            m_monumentShader->setVec3("u_optiqueAxe", axe);
            m_monumentShader->setFloat("u_optiqueY", y);
            m_monumentShader->setFloat("u_optiqueAngle", phare->angle(timeSeconds));
            m_monumentShader->setVec3("u_optiqueCouleur", phare->couleur * nuit);
            m_monumentShader->setFloat("u_optiqueEclat", phare->eclat(timeSeconds, ctx.camPosRel - axe));
        }
        mon.model->draw(*m_monumentShader, render::Pass::All);
    }
    glPolygonOffset(0.0f, 0.0f);
    glDisable(GL_POLYGON_OFFSET_FILL);
}

} /* namespace artouste::app */
