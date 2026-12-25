/*
 * nom_gpu_tests.cpp
 * Marque de la carte graphique affichée dans le HUD.
 *
 * Auteur : O. Booklage
 * Date : décembre 2026
 * Licence : GPL v2
 */

#include "app/CartesGraphiques.hpp"

#include <catch2/catch_test_macros.hpp>

#include <string>

using artouste::app::nomCourtGpu;

TEST_CASE("La marque de la carte graphique est reconnue", "[gpu]") {
    /* Une Quadro ne porte pas sa marque dans son nom. */
    CHECK(std::string(nomCourtGpu("Quadro P2000/PCIe/SSE2", "NVIDIA Corporation")) == "NVIDIA");
    CHECK(std::string(nomCourtGpu("NVIDIA GeForce RTX 3060/PCIe/SSE2", "NVIDIA Corporation")) == "NVIDIA");
    CHECK(std::string(nomCourtGpu("Mesa Intel(R) UHD Graphics 620", "Intel")) == "INTEL");
    CHECK(std::string(nomCourtGpu("AMD Radeon RX 580", "ATI Technologies Inc.")) == "AMD");
    CHECK(std::string(nomCourtGpu("llvmpipe (LLVM 17, 256 bits)", "Mesa")) == "LOGICIEL");
    CHECK(std::string(nomCourtGpu("Carte inconnue", nullptr)) == "AUTRE");
    CHECK(std::string(nomCourtGpu(nullptr, nullptr)) == "?");
}
