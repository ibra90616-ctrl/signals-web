// Ignis — gradacion de color: el ultimo retoque de la imagen, como en el revelado de una pelicula. Los numeros salen del estilo elegido en Opciones, de la hora y del tiempo, y de lo que mueva el jugador; el calculo de cada pixel esta en color.glsl.
#pragma once
#include "core/core.h"

namespace ig {

struct Grado { // con: contraste (0 = igual); sat: saturacion (1 = igual); viv: viveza, que sube solo lo apagado; neg y bla: cuanto se levanta el negro y se baja el blanco; gam: claridad de los medios; mono: blanco y negro; som, med, luz: tinte de cada parte
    float con = 0, sat = 1, viv = 0, neg = 0, bla = 0, gam = 1, mono = 0, grano = 1, vin = 1; vec3 som{0, 0, 0}, med{0, 0, 0}, luz{0, 0, 0};
    static Grado mezcla(const Grado& a, const Grado& b, float t) { Grado o; auto m = [t](float x, float y) { return x + (y - x) * t; }; auto v = [&](const vec3& x, const vec3& y) { return x + (y - x) * t; }; o.con = m(a.con, b.con); o.sat = m(a.sat, b.sat); o.viv = m(a.viv, b.viv); o.neg = m(a.neg, b.neg); o.bla = m(a.bla, b.bla); o.gam = m(a.gam, b.gam); o.mono = m(a.mono, b.mono); o.grano = m(a.grano, b.grano); o.vin = m(a.vin, b.vin); o.som = v(a.som, b.som); o.med = v(a.med, b.med); o.luz = v(a.luz, b.luz); return o; }
};
enum EstiloC { EC_NATURAL, EC_CINE, EC_VIVO, EC_CALIDO, EC_FRIO, EC_SUAVE, EC_RETRO, EC_BYN, EC_NADA, EC_COUNT };
// hora: altura del Sol en grados; nub: cuanto esta nublado (0 a 2, como FrameDesc::clouds); llu: cuanto llueve
inline Grado gradoNatural(double hora, float nub, float llu) {
    Grado dia, oro, azul, noche; dia.con = .10f; dia.sat = 1.03f; dia.viv = .18f; dia.som = {-.005f, .000f, .009f}; dia.luz = {.006f, .003f, -.006f}; oro.con = .13f; oro.sat = 1.05f; oro.viv = .16f; oro.som = {-.012f, .001f, .019f}; oro.med = {.004f, .000f, -.004f}; oro.luz = {.022f, .008f, -.022f};
    azul.con = .10f; azul.sat = 1.02f; azul.viv = .20f; azul.som = {-.010f, -.002f, .020f}; azul.luz = {.014f, .004f, -.010f}; noche.con = .14f; noche.sat = 1.02f; noche.viv = .15f; noche.som = {-.007f, .000f, .015f}; noche.luz = {.013f, .005f, -.013f};
    const float h = (float)hora; Grado g = h > 6 ? Grado::mezcla(oro, dia, (float)smoothstep(6.f, 20.f, h)) : h > -4 ? Grado::mezcla(azul, oro, (float)smoothstep(-4.f, 1.5f, h)) : Grado::mezcla(noche, azul, (float)smoothstep(-11.f, -4.f, h));
    const float ce = clampv((nub - .75f) * 1.4f, 0.f, 1.f), to = clampv(maxv(llu, (nub - 1.3f) * 1.4f), 0.f, 1.f); Grado gris = g; gris.sat = g.sat - .07f; gris.con = g.con + .03f; gris.som = g.som + vec3(-.002f, .001f, .003f); gris.luz = g.luz * .3f + vec3(-.003f, .001f, .004f); g = Grado::mezcla(g, gris, ce); Grado tor = g; tor.sat = g.sat - .07f; tor.con = g.con + .05f; tor.som = g.som + vec3(-.004f, .003f, .004f); return Grado::mezcla(g, tor, to);
}
inline Grado gradoDe(int estilo, double hora, float nub, float llu, bool cielo /* de verdad hay hora y tiempo: en la Tierra, al aire libre */) {
    Grado n = cielo ? gradoNatural(hora, nub, llu) : Grado(); switch (estilo) {
        case EC_CINE: n.con += .17f; n.sat *= .92f; n.som += vec3(-.024f, .004f, .026f); n.med += vec3(.003f, 0, -.004f); n.luz += vec3(.026f, .008f, -.028f); n.neg = .010f; n.grano = 1.8f; n.vin = 1.35f; break;
        case EC_VIVO: n.con += .08f; n.sat *= 1.13f; n.viv += .26f; break;
        case EC_CALIDO: n.som += vec3(.008f, .001f, -.010f); n.med += vec3(.016f, .003f, -.020f); n.luz += vec3(.020f, .007f, -.026f); break;
        case EC_FRIO: n.sat *= .95f; n.som += vec3(-.010f, .001f, .015f); n.med += vec3(-.015f, .000f, .021f); n.luz += vec3(-.018f, .000f, .024f); break;
        case EC_SUAVE: n.con -= .30f; n.sat *= .93f; n.neg = .030f; n.bla = .020f; n.vin = .7f; break;
        case EC_RETRO: n.con += .08f; n.sat *= .86f; n.som += vec3(.013f, -.002f, .012f); n.luz += vec3(.030f, .017f, -.042f); n.neg = .030f; n.bla = .025f; n.grano = 3.2f; n.vin = 1.7f; break;
        case EC_BYN: n.con += .18f; n.mono = 1; n.som = n.med = n.luz = vec3(0.f); n.grano = 2.6f; n.vin = 1.4f; break;
        case EC_NADA: n = Grado(); break;
        default: break; } return n;
}

} // namespace ig
