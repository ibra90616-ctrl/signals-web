// Ignis — puentes famosos: a que altura va el tablero (el mapa no lo dice) y los cables que lo cuelgan. Lista: datos/mundo/puentes.json.
#include "core/core.h"
#include "sim/body.h"
#include "sim/mundo.h"
#include "sim/mundo_dentro.h"

namespace ig {

const std::vector<PuenteM>& puentesM() {
    static const std::vector<PuenteM> L = [] {
        std::vector<PuenteM> o; std::string tx, err; Json j; if (!fs::readText(fs::data("mundo/puentes.json"), tx) || !Json::parse(tx, j, &err)) { LOGI("puentes: no se pudo leer la lista (%s)", err.c_str()); return o; }
        auto nudos = [](const Json& l, std::vector<PuenteM::Nudo>& v) { for (auto& q : l.arr()) { PuenteM::Nudo n; n.m = merc::of(geoDir(q[(size_t)0].num() * DEG, q[1].num() * DEG)); n.z = (float)q[2].num(); n.f = q.size() > 3 ? (float)q[3].num() : 0.f; v.push_back(n); } };
        for (auto& e : j.arr()) {
            PuenteM p; p.es = e["es"].str(); p.en = e["en"].str(p.es); nudos(e["eje"], p.eje); nudos(e["cable"], p.cable); p.ancho = (float)e["ancho"].num(15); p.lado = (float)e["lado"].num(0); p.d = (float)e["grueso"].num(.6); p.paso = (float)e["paso"].num(15); p.viga = (float)e["viga"].num(0); p.color = (u32)std::strtoul(e["color"].str("8a8f94").c_str(), nullptr, 16); p.sinPilas = !e["pilas"].b(false); p.medio = (float)e["medio"].num(0); p.sinAltos = e["sinaltos"].b(false); p.pintado = e["pintado"].b(p.viga > 0 || p.lado > 0);
            if (p.eje.size() < 2) continue; p.a = dvec2(9.); p.b = dvec2(-9.); for (auto* v : {&p.eje, &p.cable}) for (auto& n : *v) { p.a.x = minv(p.a.x, n.m.x); p.a.y = minv(p.a.y, n.m.y); p.b.x = maxv(p.b.x, n.m.x); p.b.y = maxv(p.b.y, n.m.y); } o.push_back(std::move(p)); }
        return o; }();
    return L;
}

// Los que tocan esta tesela, en sus metros
void Armador::buscaColgantes() {
    colg_.clear(); const double m = 900; for (auto& p : puentesM()) {
        const dvec2 a = T.local(p.a), b = T.local(p.b); if (maxv(a.x, b.x) < -m || minv(a.x, b.x) > T.S + m || maxv(a.y, b.y) < -m || minv(a.y, b.y) > T.S + m) continue;
        Colg c; c.p = &p; double s = 0; for (size_t i = 0; i < p.eje.size(); i++) { const dvec2 q = T.local(p.eje[i].m); if (i) s += std::hypot(q.x - c.eje.back().x, q.y - c.eje.back().y); c.eje.push_back(dvec3(q.x, q.y, p.eje[i].z)); c.s.push_back(s); } for (auto& n : p.cable) { const dvec2 q = T.local(n.m); c.cable.push_back(dvec3(q.x, q.y, n.z)); } colg_.push_back(std::move(c)); }
}
double Armador::Colg::alto(double x) const { // curva suave entre los puntos dados, sin pasarse
    size_t i = 1; while (i + 1 < s.size() && x > s[i]) i++; const size_t n = s.size(); const double h = s[i] - s[i - 1], t = clampv((x - s[i - 1]) / h, 0., 1.); auto pe = [&](size_t k) { return (eje[k].z - eje[k - 1].z) / (s[k] - s[k - 1]); }; auto m = [&](size_t k) { if (k == 0) return pe(1); if (k + 1 == n) return pe(n - 1); const double a = pe(k), b = pe(k + 1); return a * b <= 0 ? 0. : 2 * a * b / (a + b); };
    const double t2 = t * t, t3 = t2 * t; return (2 * t3 - 3 * t2 + 1) * eje[i - 1].z + (t3 - 2 * t2 + t) * h * m(i - 1) + (3 * t2 - 2 * t3) * eje[i].z + (t3 - t2) * h * m(i);
}
// A que altura va el tablero en p; devuelve cuanto manda (0: aca no hay ninguno; en las puntas se va soltando)
float Armador::tableroDe(const vec2& p, float& z, const PuenteM** cual) const {
    for (auto& c : colg_) { double md = 1e9, ms = 0; for (size_t i = 1; i < c.eje.size(); i++) { const dvec2 a(c.eje[i - 1].x, c.eje[i - 1].y), d(c.eje[i].x - a.x, c.eje[i].y - a.y), w(p.x - a.x, p.y - a.y); const double l2 = d.x * d.x + d.y * d.y, t = (w.x * d.x + w.y * d.y) / l2; if ((t < 0 && i == 1) || (t > 1 && i + 1 == c.eje.size())) continue; const double u = clampv(t, 0., 1.), e = std::hypot(w.x - d.x * u, w.y - d.y * u); if (e < md) { md = e; ms = c.s[i - 1] + u * (c.s[i] - c.s[i - 1]); } }
        if (md > c.p->ancho) continue; z = (float)c.alto(ms); if (cual) *cual = c.p; return (float)smoothstep(0., 45., minv(ms, c.s.back() - ms)); }
    return 0;
}
// Un edificio del mapa que en realidad es la torre o la pila de un puente: esta en el agua, debajo de un tablero, o en el camino de uno de los famosos
bool Armador::deUnPuente(const vec2& c) {
    float z = 0; if (!colg_.empty() && tableroDe(c, z) > 0) return true; if (!P.todo || !sobreAgua(c)) return false;
    for (auto& a : T.ar) if ((a.flags & VF_PUENTE) && (deAuto(a.via) || a.via == V_TREN || a.via == V_TRANVIA)) for (u32 k = 1; k < a.n; k++) { const vec2 A = T.pts[a.ini + k - 1].xy(), D = T.pts[a.ini + k].xy() - A, w = c - A; const float f = clampv(dot(w, D) / maxv(dot(D, D), 1e-6f), 0.f, 1.f); if (length2(w - D * f) < sqr(a.hw + 14)) return true; }
    return false;
}
// Los cables: uno de cada lado, del anclaje a la punta de cada torre, y las pendolas que bajan al tablero. Cada tesela dibuja lo que le cae adentro
void Armador::colgantes() {
    const float S = (float)T.S; for (auto& c : colg_) {
        const PuenteM& p = *c.p; if (c.cable.size() < 2 || p.lado <= 0) continue; Lote l; Molde O; O.m = S * .5f; DatoEd D{}; D.color = p.color | 5u << 24; D.color2 = p.color | 31u << 24 /* acero pintado */; D.uso = 18u | 1u << 16; D.semilla = 0x5a11; D.pisos = 1; D.alto = 3; D.piso = 0; D_.de.push_back(D); O.e = (u32)D_.de.size() - 1; auto dentro = [&](const vec3& q) { return q.x >= 0 && q.y >= 0 && q.x < S && q.y < S; };
        auto barra = [&](std::vector<CaraM>& o, const vec3& a, const vec3& b, float r, int n, float ry = 0) { /* prisma de n lados entre dos puntos; con cuatro, medio ancho r y medio alto ry */ const vec3 t = normalize(b - a), x = normalize(std::fabs(t.z) > .98f ? vec3(-c.u.y, c.u.x, 0.f) : cross(t, vec3(0, 0, 1))), y = cross(t, x); const float me = n > 4 ? PIf / (float)n : 0.f; /* la normal se dobla: queda redondo */ auto q = [&](const vec3& e, int k) { const float g = (float)TAU * ((float)k + .5f) / (float)n; const vec3 w = n == 4 ? e + x * ((k == 0 || k == 3) ? r : -r) + y * (k < 2 ? ry : -ry) : e + (x * std::cos(g) + y * std::sin(g)) * r; return vec3(w.x - O.m, w.y - O.m, w.z); }; for (int k = 0; k < n; k++) { const int j = k + 1 == n ? 0 : k + 1; O.cara(o, q(a, k), q(a, j), q(b, j), q(b, k), K_PILA, 0, 1, -me, me); } };
        auto grupo = [&](float tam, size_t desde) { if (l.gr.size() > desde) l.g.push_back({tam, {(u32)desde, (u32)(l.gr.size() - desde)}}); }; { const dvec3 d = c.eje.back() - c.eje[0]; c.u = normalize(vec3((float)d.x, (float)d.y, 0)); }
        for (size_t i = 1; i < c.cable.size(); i++) { const dvec3 A = c.cable[i - 1], B = c.cable[i]; const double L = std::hypot(B.x - A.x, B.y - A.y), f = p.cable[i - 1].f; const vec2 t((float)((B.x - A.x) / L), (float)((B.y - A.y) / L)), nn(-t.y, t.x); auto en = [&](double x, float sg) { const double u = x / L; return vec3((float)(A.x + (B.x - A.x) * u) + nn.x * sg * p.lado, (float)(A.y + (B.y - A.y) * u) + nn.y * sg * p.lado, (float)(A.z + (B.z - A.z) * u - 4 * f * u * (1 - u))); };
            const int n = maxv(2, (int)std::ceil(L / (P.todo ? 9. : 24.))); for (float sg : {-1.f, 1.f}) {
                const size_t d0 = l.gr.size(); for (int k = 0; k < n; k++) { const vec3 a = en(L * k / n, sg), b = en(L * (k + 1) / n, sg); if (dentro((a + b) * .5f)) barra(l.gr, a, b, p.d * .5f, P.todo ? 8 : 4, p.d * .5f); } grupo(1000, d0);
                if (!P.todo) continue; const size_t d1 = l.gr.size(); const int m = (int)std::floor(L / p.paso + .5); for (int k = 1; k < m; k++) { const double x = L * k / m; const vec3 a = en(x, sg); float z = 0; if (!dentro(a) || tableroDe(vec2(a.x, a.y) - nn * (sg * minv(p.lado, p.ancho * .9f)), z) <= 0) continue; if (a.z - z < 1.4f) continue; barra(l.gr, vec3(a.x, a.y, z - .2f), vec3(a.x, a.y, a.z - p.d * .4f), .05f, 4, .13f); } grupo(19, d1); }; }
        // viga de rigidez: cordones, montantes y diagonales debajo del tablero, de punta a punta de los cables
        if (p.viga > 0 && P.todo) { const dvec3 A = c.cable[0], B = c.cable.back(); const double L = std::hypot(B.x - A.x, B.y - A.y); const vec2 t((float)((B.x - A.x) / L), (float)((B.y - A.y) / L)), nn(-t.y, t.x); const int n = maxv(4, (int)std::lround(L / 7.62)); const float g = .28f; for (float sg : {-1.f, 1.f}) { const size_t d0 = l.gr.size(); auto en = [&](int k, bool abajo) { const vec2 q((float)(A.x + (B.x - A.x) * k / n), (float)(A.y + (B.y - A.y) * k / n)); float z = 0; tableroDe(q, z); return vec3(q.x + nn.x * sg * p.lado, q.y + nn.y * sg * p.lado, z - .55f - (abajo ? p.viga : 0.f)); };
                for (int k = 0; k < n; k++) { const vec3 a = en(k, false), b = en(k + 1, false), d = en(k, true), e = en(k + 1, true); if (!dentro((a + b) * .5f)) continue; barra(l.gr, a, b, g, 4, g); barra(l.gr, d, e, g, 4, g); barra(l.gr, d, a, g * .6f, 4, g * .6f); if (k & 1) barra(l.gr, a, e, g * .6f, 4, g * .6f); else barra(l.gr, d, b, g * .6f, 4, g * .6f); } grupo(30, d0); }
            { const size_t d0 = l.gr.size(); auto en = [&](double x, float sg, float baja) { const double u = x / L; const vec2 q((float)(A.x + (B.x - A.x) * u), (float)(A.y + (B.y - A.y) * u)); float z = 0; tableroDe(q, z); return vec3(q.x + nn.x * sg * p.lado, q.y + nn.y * sg * p.lado, z - .55f - baja); }; for (int k = 0; k <= n; k++) { /* las traviesas que sostienen la calle y el arriostrado de abajo */ const vec3 a = en(L * k / n, -1, .75f), b = en(L * k / n, 1, .75f); if (!dentro((a + b) * .5f)) continue; barra(l.gr, a, b, .16f, 4, .75f); if (k < n) { const bool q = k & 1; barra(l.gr, en(L * k / n, q ? -1.f : 1.f, p.viga), en(L * (k + 1) / n, q ? 1.f : -1.f, p.viga), .15f, 4, .15f); if (!q) barra(l.gr, en(L * k / n, -1, p.viga), en(L * k / n, 1, p.viga), .18f, 4, .18f); } } grupo(29, d0); } }
        bloque(l); }
}

} // namespace ig
