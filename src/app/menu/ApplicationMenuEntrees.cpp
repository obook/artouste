/*
 * ApplicationMenuEntrees.cpp
 * Lecture des entrées du menu (voir ApplicationMenuEntrees.hpp).
 *
 * Auteur : O. Booklage
 * Date : août 2026
 * Licence : GPL v2
 */

#include "app/menu/ApplicationMenuEntrees.hpp"

#include "input/Keyboard.hpp"

#include <GLFW/glfw3.h>

#include <cmath>

namespace artouste::app {

EntreesMenu lireManetteMenu() {
    EntreesMenu e;
    /* Première manette reconnue, quel que soit son slot : un périphérique
       virtuel peut occuper le slot 0 et reléguer la vraie manette plus loin. */
    int jid = -1;
    for (int j = GLFW_JOYSTICK_1; j <= GLFW_JOYSTICK_LAST; ++j) {
        if (glfwJoystickIsGamepad(j) == GLFW_TRUE) {
            jid = j;
            break;
        }
    }
    GLFWgamepadstate gp;
    if (jid < 0 || glfwGetGamepadState(jid, &gp) != GLFW_TRUE) {
        return e;
    }
    const auto  appuye = [&](int bouton) { return gp.buttons[bouton] == GLFW_PRESS; };
    e.haut    = appuye(GLFW_GAMEPAD_BUTTON_DPAD_UP);
    e.bas     = appuye(GLFW_GAMEPAD_BUTTON_DPAD_DOWN);
    e.gauche  = appuye(GLFW_GAMEPAD_BUTTON_DPAD_LEFT);
    e.droite  = appuye(GLFW_GAMEPAD_BUTTON_DPAD_RIGHT);
    /* Les deux joysticks se valent. Seul l'axe dominant compte : en diagonale, on
       changerait de ligne et de valeur à la fois. */
    const auto joystick = [&](int axeX, int axeY) {
        const float x = gp.axes[axeX];
        const float y = gp.axes[axeY];
        if (std::fabs(y) >= std::fabs(x)) {
            e.haut = e.haut || y < -0.5f;
            e.bas  = e.bas || y > 0.5f;
        } else {
            e.gauche = e.gauche || x < -0.5f;
            e.droite = e.droite || x > 0.5f;
        }
    };
    joystick(GLFW_GAMEPAD_AXIS_LEFT_X, GLFW_GAMEPAD_AXIS_LEFT_Y);
    joystick(GLFW_GAMEPAD_AXIS_RIGHT_X, GLFW_GAMEPAD_AXIS_RIGHT_Y);
    e.valider = appuye(GLFW_GAMEPAD_BUTTON_A);
    e.turbine = appuye(GLFW_GAMEPAD_BUTTON_X);
    e.demo    = appuye(GLFW_GAMEPAD_BUTTON_Y);
    e.quitter = appuye(GLFW_GAMEPAD_BUTTON_B);
    return e;
}

EntreesMenu lireEntreesMenu(GLFWwindow* fenetre) {
    const auto touche = [&](int code) { return glfwGetKey(fenetre, code) == GLFW_PRESS; };

    EntreesMenu e = lireManetteMenu();
    e.haut    = e.haut || touche(GLFW_KEY_UP);
    e.bas     = e.bas || touche(GLFW_KEY_DOWN);
    e.gauche  = e.gauche || touche(GLFW_KEY_LEFT);
    e.droite  = e.droite || touche(GLFW_KEY_RIGHT);
    e.valider = e.valider || touche(GLFW_KEY_ENTER) || touche(GLFW_KEY_KP_ENTER);
    e.turbine = e.turbine || touche(GLFW_KEY_SPACE);
    /* Lettre résolue par la disposition réelle : le raccourci suit la lettre
       imprimée sur la touche. */
    e.demo    = e.demo || touche(input::toucheImprimant('d'));
    e.quitter = e.quitter || touche(GLFW_KEY_ESCAPE);
    return e;
}

EntreesMenu rearmerEntreesMenu(GLFWwindow* fenetre) {
    glfwPollEvents();
    return lireEntreesMenu(fenetre);
}

} /* namespace artouste::app */
