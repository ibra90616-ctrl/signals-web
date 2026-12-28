// Las piramides y los templos de los mayas, los mexicas y los demas pueblos de Mesoamerica. En el mapa son un contorno con nombre
// ("Estructura B 1-1", "Templo de los Guerreros", "Juego de pelota"); aca se levantan como lo que son: basamentos escalonados de
// talud y tablero, con sus escalinatas entre alfardas y, arriba, el templo o los muros que quedan de el.
#include "sim/mundo_dentro.h"
#include "sim/body.h"
#include <algorithm>
#include <cmath>
#include <cstring>

namespace ig {
namespace {
// Las que se conocen de cerca: alto hasta la plataforma de arriba, cuerpos, para donde mira la escalera principal (grados desde el norte), si la hay en los cuatro lados y que tiene arriba
struct Famosa { double la, lo, radio; RuinaM r; };
const std::vector<Famosa>& famosas() {
    static const std::vector<Famosa> L = {
        {13.979500, -89.674181, 22, {21.5f, 7, 287.8f, false, 1, 2.4f, 0, .44f, .30f, 0xb6b1a4, 3 /* hormigon */, 0x9f9b8f, 0}},      // Tazumal, la grande: el cemento gris con que la cubrieron al restaurarla
        {13.979478, -89.674651, 14, {7.2f, 4, 287.0f, false, 0, 0, 0, .52f, .46f, 0x9b8d78, 6, 0x8f8674, 0}},                          // Tazumal, la chica (B1-2): piedra y tierra, de talud y tablero
        {20.682990, -88.568642, 25, {24.0f, 9, 24.0f, true, 2, 6.0f, 0, .355f, .165f, 0xccc5b4, 6, 0xb9b2a1, 1}},                      // El Castillo de Chichen Itza: nueve cuerpos y cuatro escaleras
        {17.222050, -89.623060, 20, {30.0f, 9, 285.0f, false, 3, 6.4f, 10.6f, .30f, .26f, 0x99917f, 6, 0x857f6e, 0}},                  // Tikal I, el Gran Jaguar
        {17.222210, -89.624150, 20, {22.0f, 3, 105.0f, false, 3, 6.0f, 10.0f, .36f, .28f, 0x9d9584, 6, 0x857f6e, 0}},                  // Tikal II, las Mascaras
        {17.219810, -89.623700, 24, {40.0f, 7, 10.0f, false, 3, 5.5f, 11.5f, .28f, .30f, 0xa89f8c, 6, 0x918a78, 0}},                   // Tikal V
        {19.692620, -98.844350, 70, {62.0f, 4, 285.5f, false, 0, 0, 0, .170f, .075f, 0x978b77, 6, 0x8a806d, 0, false, 1.20f}},         // Teotihuacan, la Piramide del Sol: cuatro cuerpos muy echados
        {19.699250, -98.844040, 60, {43.0f, 4, 195.5f, false, 0, 0, 0, .200f, .130f, 0x9b907d, 6, 0x8d8471, 0, false, 0.95f}},         // y la de la Luna, que mira al sur por la calzada
    };
    return L;
}
// minusculas y sin tildes, para comparar nombres
std::string llano(std::string_view s) { std::string o; for (size_t i = 0; i < s.size(); i++) { const u8 c = (u8)s[i]; if (c == 0xC3 && i + 1 < s.size()) { const u8 d = (u8)s[++i] | 0x20; o += d == 0xa1 ? 'a' : d == 0xa9 ? 'e' : d == 0xad ? 'i' : d == 0xb3 ? 'o' : d == 0xba ? 'u' : d == 0xb1 ? 'n' : '?'; } else o += (char)std::tolower(c); } return o; }
bool empieza(const std::string& s, const char* p) { return s.compare(0, std::strlen(p), p) == 0; }
}

u8 ruinaDe(std::string_view nombre) { // 0 nada; 1 puede ser un templo, si tiene otra ruina cerca; 2 seguro que si; 3 plataforma baja (si tiene otra cerca); 4 juego de pelota; 5 palacio o casas (idem)
    if (nombre.size() < 5) return 0; const std::string s = llano(nombre); auto cifra = [&](size_t i) { for (; i < s.size(); i++) if (s[i] >= '0' && s[i] <= '9') return true; return false; };
    if (empieza(s, "juego de pelota") || empieza(s, "ball court") || empieza(s, "ballcourt") || empieza(s, "cancha de pelota")) return 4;
    if (empieza(s, "piramide ") || empieza(s, "gran piramide") || empieza(s, "pyramid of") || empieza(s, "gran basamento") || s.find("tzompantli") != std::string::npos) return 2;
    if ((empieza(s, "estructura ") && (cifra(11) || s.size() <= 13)) || (empieza(s, "structure ") && (cifra(10) || s.size() <= 12)) || empieza(s, "estructura maya")) return 2;
    if (empieza(s, "plataforma") || empieza(s, "platform") || empieza(s, "altar") || empieza(s, "adoratorio") || empieza(s, "tumba") || empieza(s, "gran plataforma")) return 3;
    if (empieza(s, "templo") || empieza(s, "temple") || empieza(s, "palacio de")) for (const char* q : {"serpiente", "serpent", "quetzal", "kukul", "guerreros", "warriors", "jaguar", "mascaras", "inscripciones", "inscriptions", "siete munecas", "jeroglific", "templo mayor", "chac mool", "tlaloc", "atlantes", "tlahuizcalpan"}) if (s.find(q) != std::string::npos) return 2; // nombres que no lleva ninguna iglesia
    for (const char* p : {"templo", "temple", "el castillo", "el caracol", "observatorio", "el osario"}) if (empieza(s, p)) return 1;
    for (const char* p : {"edificio", "palacio", "conjunto", "acropolis", "gran acropolis", "casa de l", "grupo ", "el mercado", "las viviendas", "building ", "complejo", "palace", "cuadrangulo", "el palacio"}) if (empieza(s, p)) return 5;
    return 0;
}
const RuinaM* ruinaFamosa(const dvec2& m) { for (auto& f : famosas()) { static const double R = body(EARTH).radius; const dvec2 q = merc::of(geoDir(f.la * DEG, f.lo * DEG)); const double k = merc::metros(q.y, R); if (std::hypot(m.x - q.x, m.y - q.y) * k < f.radio) return &f.r; } return nullptr; }

// En medio de un sitio arqueologico: a menos de 700 m de una ruina segura y sin calles de autos al lado (en un pueblo toda casa tiene una cerca)
bool Armador::enSitio(const vec2& w, float r) const {
    if (ruis_.empty() || !P.todo) return false; bool cerca = false; for (auto& q : ruis_) cerca |= length(q.xy() - w) < 700 + q.z; if (!cerca) return false; const float U = (float)T.S / 4096, mx = 42 + r;
    for (int k = 0; k < 9; k++) if (P.c[k]) { const float X0 = (float)(k % 3 - 1) * 4096 * U, Y0 = (float)(1 - k / 3) * 4096 * U + 4096 * U; for (auto& v : P.c[k]->vias) { if (v.via > V_SERVICIO || v.flags & VF_TUNEL) continue; vec2 a; for (size_t i = 0; i < v.p.size(); i++) { const vec2 b(X0 + (float)v.p[i].x * U, Y0 - (float)v.p[i].y * U); if (i && minv(a.x, b.x) < w.x + mx && maxv(a.x, b.x) > w.x - mx && minv(a.y, b.y) < w.y + mx && maxv(a.y, b.y) > w.y - mx) { const vec2 u = b - a; const float z = clampv(dot(w - a, u) / maxv(dot(u, u), 1e-6f), 0.f, 1.f); if (length(w - a - u * z) < (v.via == V_SERVICIO ? 14 : 40) + r) return false; } a = b; } } } // con las calles tal como vienen: asi las dos teselas de un borde dicen lo mismo
    return true;
}
// Levanta una: rectangulo de medio lado a x b (ex a lo largo), con el cimiento en z0 y el piso en z1. Las caras quedan en O.gr (lo que se ve de lejos) y O.ch (peldanos y detalles)
void Armador::ruina(Molde& O, const RuinaM& r, const vec2& oc, const vec2& ex, float a, float b, float z0, float z1, int lado, u32 h, u32 eP, u32 eN) const {
    const vec2 ey(-ex.y, ex.x); const bool lejos = !P.todo; auto al = [&](int k) { return (float)(hash3((int)h, k, 91, 5) & 0xffffff) / 16777216.f; }; const float H = r.alto; const int n = maxv(1, (int)r.cuerpos); const float mete = minv(a, b) * (1 - r.arriba), hb = H / (float)n; O.e = eP;
    auto P3 = [&](float x, float y, float z) { return O.en(oc + ex * x + ey * y, z); };
    auto anillo = [&](std::vector<CaraM>& o, float a0, float b0, float za, float a1, float b1, float zb, u8 tipo) { const float sx[4] = {-1, 1, 1, -1}, sy[4] = {-1, -1, 1, 1}; for (int k = 0; k < 4; k++) { const int j = (k + 1) & 3; O.cara(o, P3(sx[k] * a0, sy[k] * b0, za), P3(sx[j] * a0, sy[j] * b0, za), P3(sx[j] * a1, sy[j] * b1, zb), P3(sx[k] * a1, sy[k] * b1, zb), tipo, 0, k & 1 ? 2 * b0 : 2 * a0); } };
    // Los cuerpos: abajo el talud, arriba el tablero que sobresale un poco, y el descanso hasta el cuerpo que sigue
    const bool echada = r.echado > .5f, tab = hb > 1.15f && !echada; const float t = minv(r.echado * hb, (echada ? .84f : .42f) * mete / (float)n), s = tab ? minv(.07f + .035f * hb, t * .8f) : 0.f; float ta = a, tb = b; if (z1 - z0 > .02f) anillo(O.gr, a, b, z0, a, b, z1, K_PARED);
    for (int i = 0; i < n; i++) { const float A = a - mete * (float)i / (float)n, B = b - mete * (float)i / (float)n, za = z1 + hb * (float)i, zb = za + hb, zt = tab ? za + .66f * hb : zb, A1 = a - mete * (float)(i + 1) / (float)n, B1 = b - mete * (float)(i + 1) / (float)n;
        anillo(O.gr, A, B, za, A - t, B - t, zt, K_PARED); if (tab) { if (!lejos) anillo(O.ch, A - t, B - t, zt, A - t + s, B - t + s, zt, K_PARED); anillo(O.gr, A - t + s, B - t + s, zt, A - t + s, B - t + s, zb, K_PARED); } ta = A - t + s; tb = B - t + s; if (i + 1 < n) anillo(O.gr, ta, tb, zb, A1, B1, zb, K_TECHO); }
    O.cara(O.gr, P3(-ta, -tb, z1 + H), P3(ta, -tb, z1 + H), P3(ta, tb, z1 + H), P3(-ta, tb, z1 + H), K_TECHO);
    // Un lado: N hacia afuera, D a lo largo; Q(distancia al centro, corrimiento, altura)
    struct Lado { vec2 N, D; float dn, dt, L; }; auto de = [&](int k) { const vec2 N = k == 0 ? ey * -1.f : k == 1 ? ex : k == 2 ? ey : ex * -1.f; const bool x = k & 1; return Lado{N, vec2(-N.y, N.x), x ? a : b, x ? ta : tb, x ? b : a}; };
    const float zp = z1 + H;
    if (r.ancho > 0) for (int k = 0; k < 4; k++) { if (k != lado && !r.cuatro) continue; const Lado l = de(k); auto Q = [&](float d, float x, float z) { return O.en(oc + l.N * d + l.D * x, z); }; const float w = clampv(r.ancho * l.L, .9f, 8.f), sal = clampv(.15f * H, .3f, 3.2f), d1 = l.dt; const vec2 pie = oc + l.N * (l.dn + sal + .4f); const float zs = clampv((float)altura(pie.x, pie.y) + .05f, maxv(z0, z1 - 5.f), z1) /* el pie llega hasta el suelo de ese lado, aunque baje */, Hs = zp - zs, d0 = d1 + (l.dn + sal - d1) * Hs / H, run = d0 - d1; const int m = clampv((int)std::lround(Hs / .29f), 2, 120); const float hs = Hs / (float)m, up = hs + .20f, g = clampv(.17f * w, .28f, .95f);
        O.cara(O.gr, Q(d0, -w, zs - .05f), Q(d0, w, zs - .05f), Q(d1, w, zp - .05f), Q(d1, -w, zp - .05f), K_FALDON, 0, 2 * w); if (!lejos) for (int i = 0; i < m; i++) { const float za = zs + hs * (float)i, zb = za + hs, da = d0 - run * (float)i / (float)m, db = d0 - run * (float)(i + 1) / (float)m; const float zm = za + .62f * hs; O.e = eN + 1; O.cara(O.ch, Q(da, -w, za - .02f), Q(da, w, za - .02f), Q(da, w, zm), Q(da, -w, zm), K_PARED, 0, 2 * w); O.e = eP; O.cara(O.ch, Q(da, -w, zm), Q(da, w, zm), Q(da, w, zb), Q(da, -w, zb), K_PARED, 0, 2 * w); O.cara(O.ch, Q(da, -w, zb), Q(da, w, zb), Q(db, w, zb), Q(db, -w, zb), K_TECHO); } /* la contrahuella, oscura abajo y gastada en el filo: asi se cuentan los peldanos desde lejos */
        const float df = d0 + .3f; for (int q = -1; q <= 1; q += 2) { const float x0 = (float)q * w, x1 = (float)q * (w + g), xa = minv(x0, x1), xb = maxv(x0, x1); O.cara(O.gr, Q(df, xa, zs + up), Q(df, xb, zs + up), Q(d1, xb, zp + up), Q(d1, xa, zp + up), K_PARED, 0, g); O.cara(O.gr, Q(df, xa, z0), Q(df, xb, z0), Q(df, xb, zs + up), Q(df, xa, zs + up), K_PARED, 0, g); O.cara(O.gr, Q(d1, xb, zp - .05f), Q(d1, xa, zp - .05f), Q(d1, xa, zp + up), Q(d1, xb, zp + up), K_PARED, 0, g);
            for (int v = 0; v < 2; v++) { const float x = v ? x0 : x1; const bool der = (q > 0) != (v == 1); if (der) O.cara(O.gr, Q(df, x, z0), Q(d1, x, z0), Q(d1, x, zp + up), Q(df, x, zs + up), K_PARED, 0, run); else O.cara(O.gr, Q(d1, x, z0), Q(df, x, z0), Q(df, x, zs + up), Q(d1, x, zp + up), K_PARED, 0, run); }
            if (r.serpientes && k == lado && !lejos) { const vec2 c = oc + l.N * (df + .75f) + l.D * ((xa + xb) * .5f); O.caja(O.ch, c, l.N, .85f, g * .62f, z0, zs + .95f, K_PARED); O.caja(O.ch, c + l.N * .55f, l.N, .75f, g * .50f, zs + .30f, zs + .62f, K_PARED); O.caja(O.ch, c - l.N * .1f, l.N, .5f, g * .5f, zs + .95f, zs + 1.25f, K_PARED); } } } // las cabezas de serpiente al pie de la escalera del norte
    if (r.templo == 1) { // los muros que quedan: bajos y desparejos, con el paso al frente y un par de pilares
        const float A = ta * .74f, B = tb * .74f, e = .42f; for (int k = 0; k < 4; k++) { const vec2 N = de(k).N, D = de(k).D; const float dn = k & 1 ? A : B, L = k & 1 ? B : A; const int m = 4; for (int i = 0; i < m; i++) { if (k == lado && (i == 1 || i == 2)) continue; const float x0 = -L + 2 * L * (float)i / m, x1 = -L + 2 * L * (float)(i + 1) / m, hh = r.altoT * (.55f + .45f * al(k * 7 + i)); O.caja(O.gr, oc + N * (dn - e) + D * ((x0 + x1) * .5f), D, (x1 - x0) * .5f, e, zp - .1f, zp + hh, K_PARED); } if (k == lado) for (int i = -1; i <= 1; i += 2) O.caja(O.ch, oc + N * (dn - .4f) + D * ((float)i * L * .22f), D, .42f, .42f, zp - .1f, zp + r.altoT * (.7f + .3f * al(40 + i)), K_PARED); }
    } else if (r.templo == 4) { // un palacio o un conjunto de casas: los cuartos con los muros a media altura y sus pasos
        const float A = maxv(ta - .5f, .5f), B = maxv(tb - .5f, .5f), e = .36f; const int nx = clampv((int)std::lround(2 * A / 7.5f), 1, 12), ny = clampv((int)std::lround(2 * B / 7.5f), 1, 12); for (int v = 0; v < 2; v++) { const vec2 D = v ? ey : ex, N = v ? ex : ey; const float L = v ? B : A, M = v ? A : B; const int na = v ? ny : nx, nb = v ? nx : ny; for (int j = 0; j <= nb; j++) for (int i = 0; i < na; i++) { const int k = 3000 * v + j * 40 + i; const bool borde = j == 0 || j == nb; if (al(k) < (borde ? .12f : .30f) || (!borde && lejos)) continue; const float y = -M + 2 * M * (float)j / (float)nb, x0 = -L + 2 * L * (float)i / (float)na, x1 = x0 + 2 * L / (float)na, hh = r.altoT * (.35f + .65f * al(k + 700)); auto& o = borde ? O.gr : O.ch; if (al(k + 900) < .5f && x1 - x0 > 3.4f) { const float q = (x1 - x0 - 1.5f) * .25f; O.caja(o, oc + N * y + D * (x0 + q), D, q, e, zp - .05f, zp + hh, K_PARED); O.caja(o, oc + N * y + D * (x1 - q), D, q, e, zp - .05f, zp + hh * (.7f + .3f * al(k + 1100)), K_PARED); } else O.caja(o, oc + N * y + D * ((x0 + x1) * .5f), D, (x1 - x0) * .5f, e, zp - .05f, zp + hh, K_PARED); } }
    } else if (r.templo >= 2) { // el templo: vanos con la sombra adentro, molduras, techo plano y, en Tikal, la cresteria
        const float at = r.altoT, hd = at * .56f; const Lado F = de(lado); const float A = ta * (r.templo == 3 ? .80f : .72f), B = tb * (r.templo == 3 ? .80f : .72f), e = .85f, zd = zp + hd, zc = zp + at;
        for (int k = 0; k < 4; k++) { const Lado l = de(k); const float dn = k & 1 ? A : B, L = k & 1 ? B : A; auto Q = [&](float d, float x, float z) { return O.en(oc + l.N * d + l.D * x, z); }; std::vector<vec2> v; const bool puerta = k == lado || r.cuatro; if (puerta) { const float w = clampv(L * .17f, .55f, 1.05f); if (k == lado && L > 3.6f) for (int i = -1; i <= 1; i++) v.push_back({(float)i * L * .46f - w, (float)i * L * .46f + w}); else v.push_back({-w, w}); }
            float x = -L; for (size_t i = 0; i <= v.size(); i++) { const float x1 = i < v.size() ? v[i].x : L; O.cara(O.gr, Q(dn, x, zp - .05f), Q(dn, x1, zp - .05f), Q(dn, x1, zd), Q(dn, x, zd), K_PARED, 0, x1 - x); if (i < v.size()) x = v[i].y; }
            for (auto& q : v) { const float u0 = q.x, u1 = q.y, di = dn - e; O.cara(O.ch, Q(dn, u0, zp), Q(di, u0, zp), Q(di, u0, zd), Q(dn, u0, zd), K_PARED, 0, e); O.cara(O.ch, Q(di, u1, zp), Q(dn, u1, zp), Q(dn, u1, zd), Q(di, u1, zd), K_PARED, 0, e); O.cara(O.ch, Q(di, u0, zd), Q(di, u1, zd), Q(dn, u1, zd), Q(dn, u0, zd), K_PARED, 0, u1 - u0); O.e = eN; O.cara(O.gr, Q(di, u0, zp), Q(di, u1, zp), Q(di, u1, zd), Q(di, u0, zd), K_PARED, 0, u1 - u0); O.e = eP; } }
        anillo(O.gr, A, B, zd, A, B, zc, K_PARED); auto moldura = [&](float za, float zb, float sa) { anillo(O.gr, A + sa, B + sa, za, A + sa, B + sa, zb, K_PARED); if (!lejos) { anillo(O.ch, A, B, za, A + sa, B + sa, za, K_PARED); anillo(O.ch, A + sa, B + sa, zb, A, B, zb, K_TECHO); } }; moldura(zd + .1f, zd + .1f + at * .075f, .20f); moldura(zc - at * .085f, zc + .02f, .24f); O.cara(O.gr, P3(-A, -B, zc), P3(A, -B, zc), P3(A, B, zc), P3(-A, B, zc), K_TECHO);
        if (r.templo == 3 && r.cresta > 0) { const bool x = lado & 1; const float dn = x ? A : B, L = x ? B : A; const vec2 c = oc - F.N * (dn * .36f); for (int i = 0; i < 3; i++) { const float f = (float)i / 3.f, w = L * lerp(.92f, .62f, f), g = maxv(.55f, dn * lerp(.40f, .26f, f)), za = zc + r.cresta * f, zb = zc + r.cresta * (f + 1 / 3.f); O.caja(O.gr, c, F.D, w, g, za, zb, K_PARED); if (!lejos) { O.caja(O.ch, c, F.D, w + .16f, g + .16f, zb - .45f, zb - .12f, K_PARED); O.e = eN; const int m = 3 - i; for (int q = 0; q <= m; q++) { const float xx = w * (m ? -.66f + 1.32f * (float)q / (float)m : 0.f), y0 = za + r.cresta * .07f, y1 = za + r.cresta * .19f, dd = g + .02f; auto Q = [&](float d, float X, float z) { return O.en(c + F.N * d + F.D * X, z); }; O.cara(O.ch, Q(dd, xx - .22f, y0), Q(dd, xx + .22f, y0), Q(dd, xx + .22f, y1), Q(dd, xx - .22f, y1), K_PARED, 0, .44f); } O.e = eP; } } } }
}
// Las que no se conocen: el tamano sale del contorno, y el frente mira hacia las otras ruinas de alrededor
RuinaM Armador::ruinaComun(u8 cual, float alto, float a, float b, u32 h) const {
    auto al = [&](int k) { return (float)(hash3((int)h, k, 91, 6) & 0xffffff) / 16777216.f; }; const float l = 2 * std::sqrt(a * b), m = 2 * minv(a, b); RuinaM r; static const u32 PI_[5] = {0xa59d8b, 0x99907d, 0xaea692, 0x918979, 0xa0947c}; r.color = PI_[(int)(al(1) * 4.99f)]; r.pared = 6; r.piso = al(2) < .45f ? 0x6f7a48 : 0x8f8a7b; r.pasto = al(2) < .45f; r.templo = 0; r.cuatro = false; r.frente = NAN;
    if (cual == 3) { r.alto = clampv(.11f * l, .7f, 2.4f); r.cuerpos = 1; r.arriba = clampv(1 - .8f * r.alto / maxv(m * .5f, .1f), .3f, .92f); r.ancho = .34f; r.cuatro = al(3) < .6f; }
    else if (cual == 4) { r.alto = clampv(.34f * m, 1.6f, 4.2f); r.cuerpos = 1; r.arriba = .45f; r.ancho = 0; }
    else if (cual == 5) { r.alto = clampv(.032f * l, .7f, 2.6f); r.cuerpos = 1; r.arriba = clampv(1 - (.3f + .3f * r.alto) / maxv(m * .5f, .1f), .5f, .97f); r.ancho = .16f; r.templo = 4; r.altoT = 1.2f + 1.5f * al(6); }
    else { r.alto = cual == 2 && l > 60 ? clampv(.30f * l, 6.f, 60.f) : clampv(.25f * l * (.8f + .5f * al(4)), 1.f, 15.f); r.cuerpos = (u8)clampv((int)std::lround(r.alto / 2.5f), 1, 9); r.arriba = clampv(1 - .66f * r.alto / maxv(m * .5f, .1f), .30f, .90f); r.ancho = lerp(.26f, .40f, al(5)); if (r.alto > 3 && m * r.arriba > 5) r.templo = 1, r.altoT = 1.2f + 1.3f * al(6); }
    if (alto > 1 && cual != 5) { if (alto > 28 && alto > .8f * l) { r.alto = alto * .64f; r.templo = 3; r.altoT = alto * .14f; r.cresta = alto * .22f; r.cuerpos = (u8)clampv((int)std::lround(r.alto / 3.6f), 3, 10); r.arriba = .30f; } else { r.alto = maxv(1.f, alto - (r.templo ? r.altoT : 0.f)); r.cuerpos = (u8)clampv((int)std::lround(r.alto / 2.6f), 1, 10); r.arriba = clampv(1 - .66f * r.alto / maxv(m * .5f, .1f), .28f, .9f); } }
    return r;
}

} // namespace ig
