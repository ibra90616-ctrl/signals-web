// Ignis — cuerpo rigido, goma y chapa: lo comun de autos y aviones.
#include "sim/vehiculo.h"

namespace ig {

void Rigido::paso(double h) {
    v += F * (h / m); const dvec3 L(I.x * w.x, I.y * w.y, I.z * w.z), g = cross(w, L); w += dvec3((M.x - g.x) / I.x, (M.y - g.y) / I.y, (M.z - g.z) / I.z) * h; p += v * h;
    const double a = length(w) * h; if (a > 1e-12) q = normalize(q * dquat::axisAngle(w * (h / a), a)); F = M = dvec3(0);
}

// ---------- La goma ----------
static double curva(double ro, double fin) { return ro <= 1 ? ro * (2.2 - ro * (1.4 - .2 * ro)) : 1 - (1 - fin) * (1 - 1 / (1 + sqr((ro - 1) / 2.2))); }   // sube hasta 1 en el deslizamiento de mas agarre; despues cae hasta fin
dvec2 goma(const GomaP& P, GomaE& e, const PisoV& s, double Fz, double vx, double vr, double vy, double h) {
    if (Fz <= 1) { e.ux *= .9; e.uy *= .9; e.uso = e.pat = 0; return {0, 0}; }
    const double V = maxv(std::fabs(vx), std::fabs(vr)), kx = P.kx * (1 + 2.2 * s.blando), ky = P.ky * (1 + 1.6 * s.blando), x0 = e.ux, y0 = e.uy, qu = 1 - smoothstep(.4, 3., V);
    e.ux = (e.ux + (vr - vx) * h) / (1 + V * h / P.sx); e.uy = (e.uy - vy * h) / (1 + V * h / P.sy);
    double rx = e.ux / (P.sx * kx), ry = e.uy / (P.sy * ky), ro = std::hypot(rx, ry); const double tope = 1.02 + 6 * smoothstep(.8, 6., V); if (ro > tope) { const double f = tope / ro; e.ux *= f; e.uy *= f; rx *= f; ry *= f; ro = tope; }   // casi parado la goma no se estira mas de lo que aguanta: si no, al frenar del todo el auto rebotaria para atras
    const double mu = s.mu * (1 - P.carga * clampv(Fz / P.Fz0 - 1, -.6, 2.5)), fin = mixd(1 - .20 * (P.cae - 1) / .45, .99, minv(1., s.blando * 1.6)), g = mu * Fz * (ro > 1e-9 ? curva(ro, fin) / ro : 2.2); double fx = g * P.mux * rx, fy = g * P.muy * ry;
    if (qu > 0) { const double me = Fz / 9.81, cx = std::sqrt(2.2 * mu * Fz / (P.sx * kx) * me), cy = std::sqrt(2.2 * mu * Fz / (P.sy * ky) * me); fx += qu * (vr == 0 ? cx : minv(cx, 1200.)) * (e.ux - x0) / h; fy += qu * cy * (e.uy - y0) / h; const double f = std::hypot(fx, fy), m = mu * Fz; if (f > m) { fx *= m / f; fy *= m / f; } }   // parado: la goma tambien amortigua
    e.uso = ro; e.pat = std::hypot(vr - vx, vy); return {fx, fy};
}
ContactoR apoya(const Entorno& w, const dvec3& c, const dvec3& ade, const dvec3& eje, double r) { // la rueda es un disco: se busca donde el suelo entra mas, asi sube los cordones y las piedras rodando
    ContactoR o; dvec2 f(ade.x, ade.y); const double l = length(f); if (l < .05) return o; f = f / l; static const double D[5] = {-.82, -.42, 0, .42, .82}; double pe[5]; int k = 2;
    for (int i = 0; i < 5; i++) { pe[i] = w.alto(c.x + f.x * D[i] * r, c.y + f.y * D[i] * r, c.z) - (c.z - r * std::sqrt(1 - D[i] * D[i])); if (pe[i] > pe[k]) k = i; } if (pe[k] <= 0) return o; double d = D[k], pm = pe[k];
    if (k > 0 && k < 4) { const double a = D[k] - D[k - 1], b = D[k + 1] - D[k], s0 = (pe[k] - pe[k - 1]) / a, s1 = (pe[k + 1] - pe[k]) / b, c2 = (s1 - s0) / (a + b); if (c2 < -1e-9) { const double t = clampv(-(s0 + c2 * a) / (2 * c2), -a, b); pm = pe[k] + (s0 + c2 * a) * t + c2 * t * t; d += t; if (pm < pe[k]) pm = pe[k], d = D[k]; } }
    const double z = c.z - r * std::sqrt(maxv(0., 1 - d * d)) + pm; o.p = {c.x + f.x * d * r, c.y + f.y * d * r, z}; dvec3 n = normalize(dvec3(c.x - o.p.x, c.y - o.p.y, maxv(c.z - z, .3 * r))); /* con la suspension muy hundida el centro queda debajo del piso: igual empuja para arriba */ dvec2 e(eje.x, eje.y); const double le = length(e); if (le > .1) { e = e * (.09 / le); const double s = (w.alto(o.p.x + e.x, o.p.y + e.y, c.z) - w.alto(o.p.x - e.x, o.p.y - e.y, c.z)) / .18; n = normalize(n - dvec3(e.x, e.y, 0) * (clampv(s, -1.2, 1.2) / .09)); }
    o.toca = true; o.n = n; o.pen = pm * maxv(.3, n.z); return o;
}

// ---------- La chapa ----------
void Casco::auto_(double a0, double a1, double an, double al, double de, double ca, double t0, double t1, double at) {
    pt.clear(); ab.clear(); y0 = a0; y1 = a1; largo = a1 - a0; ancho = an; z0 = de; z1 = al; const double a = an * .5; auto pon = [&](dvec3 c, dvec3 n, double w, double max, double A, double B, u8 zo) { PuntoC p; p.c = c; p.n = normalize(n); p.ancho = w; p.max = max; p.A = A; p.B = B; p.zona = zo; pt.push_back(p); };
    const double zp = minv(.46, ca * .6), zc = ca * .88; for (int i = -4; i <= 4; i++) { const double u = i / 4., x = u * .90 * a, cu = .10 * u * u * u * u + .03 * u * u; const dvec3 nf(-u * u * u * .55, -1, 0), nt(-u * u * u * .55, 1, 0); const double w = .90 * a / 4; pon({x, a1 - cu, zp}, nf, w, 1.00, 34e3, 470e3, 0); pon({x, a1 - cu - .16, zc}, nf, w, .95, 12e3, 210e3, 0); pon({x, a0 + cu, zp + .04}, nt, w, .85, 30e3, 380e3, 1); pon({x, a0 + cu + .08, zc}, nt, w, .80, 12e3, 200e3, 1); }   // adelante y atras: paragolpe y borde del capo
    const int n = maxv(4, (int)std::lround((largo - .8) / .30)); for (int i = 0; i <= n; i++) { const double y = a0 + .4 + (largo - .8) * i / n; for (int s = -1; s <= 1; s += 2) { pon({s * a, y, .48}, {-(double)s, 0, 0}, .28, .42, 16e3, 420e3, s < 0 ? 2 : 3); if (y > t0 - .35 && y < t1 + .9) pon({s * a * .97, y, ca * .97}, {-(double)s, 0, 0}, .28, .40, 10e3, 260e3, s < 0 ? 2 : 3); } }   // costados: zocalo y puertas
    for (int s = -1; s <= 1; s += 2) { for (double y : {a1 - .55, a1 * .30, 0., a0 * .30, a0 + .55}) pon({s * a * .72, y, de}, {0, 0, 1}, .12, .10, 260e3, 900e3, 4); /* abajo */ for (double y : {t0, (t0 + t1) * .5, t1}) pon({s * at * .5, y, al - .03}, {-(double)s * .25, 0, -1}, .20, .35, 26e3, 260e3, 5); /* techo */ pon({s * a * .74, a1 - .35, ca - .04}, {0, .2, -1}, .2, .25, 14e3, 200e3, 0); pon({s * a * .74, a0 + .30, ca - .02}, {0, -.2, -1}, .2, .25, 14e3, 200e3, 1); }
    pon({0, a1 - .25, de + .04}, {0, 0, 1}, .12, .15, 120e3, 500e3, 4); pon({0, a0 + .25, de + .06}, {0, 0, 1}, .12, .15, 120e3, 500e3, 4);
}
void Casco::abolla(const dvec3& p, const dvec3& d) { // d: todo lo que se corrio ese punto. Los puntos vecinos comparten una abolladura, que se queda con el mas hundido
    const double e = length(d); if (e < .004) return; Abolla* j = nullptr; double mj = .34; for (auto& a : ab) { const double r = length(a.p - p); if (r < mj) mj = r, j = &a; }
    if (!j) { if (ab.size() >= 16) { size_t x = 0, y = 1; double m = 1e9; for (size_t i = 0; i < ab.size(); i++) for (size_t k = i + 1; k < ab.size(); k++) { const double r = length(ab[i].p - ab[k].p); if (r < m) m = r, x = i, y = k; } Abolla &a = ab[x], &b = ab[y]; const double la = length(a.d), lb = length(b.d), s = maxv(la + lb, 1e-9); a.p = (a.p * la + b.p * lb) / s; a.d = la > lb ? a.d : b.d; a.r = minv(1.3, maxv(a.r, b.r) + m * .5); ab.erase(ab.begin() + (long)y); } ab.push_back({p, dvec3(0), .25}); j = &ab.back(); }
    const double t = length(j->d); if (e > t) { if (t <= 0) j->p = p; else j->p = lerp(j->p, p, minv(.5, (e - t) / e)); j->d = d * minv(1., .9 / e); } j->r = clampv(.26 + 1.15 * length(j->d), .26, 1.2);
}
dvec3 Casco::corre(const dvec3& p) const { dvec3 s; double sw = 0; for (auto& a : ab) { const double q = length2(p - a.p) / (a.r * a.r); if (q >= 1) continue; const double w = (1 - q) * (1 - q); sw += w; s += a.d * w; } return s / maxv(1., sw); }

// ---------- Choques ----------
static void anota(std::vector<Golpe>& g, const dvec3& p, const dvec3& n, double v, double J, u8 que, u64 id) { for (auto& o : g) if (o.que == que && o.id == id) { o.J += J; if (v > o.v) o.v = v, o.p = p, o.n = n; return; } if (g.size() < 48) g.push_back({p, n, v, J, que, id, false, dvec3(0)}); }
double choca(Rigido& b, Casco& c, Entorno& w, const dvec3& cg, double h, std::vector<Golpe>& g, double& roce) {
    double tot = 0; const double R = .5 * std::hypot(c.largo, c.ancho) + .8, abajo = b.p.z - R, arriba = b.p.z + R; const dmat3 Q = toMat3(b.q);
    struct Cerca { const CasaV* c; }; static thread_local std::vector<const CasaV*> ca; static thread_local std::vector<MuroV*> mu; static thread_local std::vector<PaloV*> pa; static thread_local std::vector<BultoV*> bu; ca.clear(); mu.clear(); pa.clear(); bu.clear();
    for (auto& k : w.casas) if (b.p.x > k.caja.x - R && b.p.y > k.caja.y - R && b.p.x < k.caja.z + R && b.p.y < k.caja.w + R && abajo < k.z1 && arriba > k.z0) ca.push_back(&k);
    for (auto& k : w.muros) { if (k.roto || abajo > k.z1 || arriba < k.z0) continue; const dvec2 d = k.b - k.a, q(b.p.x - k.a.x, b.p.y - k.a.y); const double t = clampv(dot(q, d) / maxv(dot(d, d), 1e-9), 0., 1.); if (length(q - d * t) < R + k.medio) mu.push_back(&k); }
    for (auto& k : w.palos) if (!k.roto && std::hypot(k.p.x - b.p.x, k.p.y - b.p.y) < R + k.r && abajo < k.z1 && arriba > k.z0) pa.push_back(&k);
    for (auto& k : w.bultos) { if (k.masa > 0) k.c += k.v * h, k.yaw += k.wz * h; if (length(k.c - b.p) < R + length(k.h)) bu.push_back(&k); }
    const double suelo = w.altoC(b.p.x, b.p.y, b.p.z + .5);
    for (auto& k : c.pt) {
        k.llega -= k.llega * minv(1., h * 2.5); const double ra = k.ancho * .5; const dvec3 l = k.c + k.d + k.n * ra - cg, P = b.p + Q * l, dentro = Q * k.n; dvec3 V = b.v + Q * cross(b.w, l);
        auto toca = [&](const dvec3& n, double pen, double mu_, double tope, const dvec3& vo, double mo, bool chapa) -> double { // n: hacia el auto
            const dvec3 u = V - vo; const double vn = dot(u, n); double me = b.masa(l, n); if (mo > 0) me = 1 / (1 / me + 1 / mo); const double med = mo > 0 ? .5 : 1, Fy = k.ancho * (k.A + k.B * minv(k.hunde, .36)), kc = Fy / .022 * med; k.llega = maxv(k.llega, -vn); const double libre = minv(2.6, .35 + .09 * k.llega); /* la chapa casi no rebota, y si algo aparecio encima sale despacio */ if (vn >= libre) return 0; double F = kc * pen - .7 * std::sqrt(kc * me) * vn; if (vn > 0) F *= .16; if (F <= 0) return 0; const bool queda = k.hunde < k.max;
            if (F > Fy && queda && chapa && vn < -.3 && k.llega > 1.2) { const double dc = clampv((pen - Fy / kc) * med, 0., minv(k.max - k.hunde, -vn * h * med)); if (dc > 0) { const dvec3 nb = tmul(Q, n); k.hunde += dc; k.d += nb * dc; if (k.zona != 4) c.abolla(k.c, k.d); } } if (queda) F = minv(F, Fy); F = minv(F, me / h * (maxv(0., -vn) * 1.1 + (libre - maxv(0., vn)) * .25)); if (tope > 0) F = minv(F, tope);
            const dvec3 t = u - n * vn; const double lt = length(t), Ft = lt > 1e-4 ? minv(mu_ * F, me * lt / h * .4) : 0; b.impulso(l, (n * F - (lt > 1e-4 ? t * (Ft / lt) : dvec3(0))) * h); V = b.v + Q * cross(b.w, l); /* cada punto ve lo que ya hicieron los demas: asi muchos juntos no empujan de mas */ roce = maxv(roce, Ft * lt); tot += F; return F; };
        if (P.z - ra < suelo + 1.2) { const double hs = w.altoC(P.x, P.y, P.z + .35), pen = hs - (P.z - ra); if (pen > 0) { const double vn = V.z, F = toca({0, 0, 1}, minv(pen, .4), .42, 0, dvec3(0), 0, k.zona != 4); if (F > 0 && vn < -.4) anota(g, w.m.fijo(P), w.m.E.c[2], -vn, F * h, CQ_PISO, 0); } }
        const dvec2 p2(P.x, P.y);
        for (const CasaV* e : ca) {
            if (P.z > e->z1 || P.z < e->z0 - .5 || P.x < e->caja.x - ra || P.y < e->caja.y - ra || P.x > e->caja.z + ra || P.y > e->caja.w + ra) continue; const dvec2* q = &w.pts[e->ini]; bool in = false; double m = 1e9; dvec2 ce, no; for (u32 i = 0, j = e->n - 1; i < e->n; j = i++) { if ((q[i].y > P.y) != (q[j].y > P.y) && P.x < (q[j].x - q[i].x) * (P.y - q[i].y) / (q[j].y - q[i].y) + q[i].x) in = !in; const dvec2 d = q[i] - q[j]; const double t = clampv(dot(p2 - q[j], d) / maxv(dot(d, d), 1e-9), 0., 1.), r = length(p2 - q[j] - d * t); if (r < m) { m = r; ce = q[j] + d * t; no = normalize(dvec2(d.y, -d.x)); } }
            if (!in && m >= ra) continue; const dvec2 u = in || m < 1e-6 ? no : (p2 - ce) / m; const double pen = in ? ra + m : ra - m; const dvec3 n(u.x, u.y, 0); const double vn = dot(V, n), F = toca(n, pen, .45, 0, dvec3(0), 0, true); if (F > 0) anota(g, w.m.fijo(dvec3(ce.x, ce.y, P.z)), w.m.E * n, maxv(0., -vn), F * h, CQ_CASA, (u64)(e - w.casas.data()));
        }
        for (MuroV* e : mu) {
            if (e->roto || P.z > e->z1 + ra || P.z < e->z0 - .5) continue; if (e->fuerza <= 0 && e->aguanta > 0) e->fuerza = e->aguanta / .35; const dvec2 d = e->b - e->a; const double L = length(d); if (L < .02) continue; const dvec2 t = d / L; dvec2 n(-t.y, t.x); if (dot(dvec2(b.p.x, b.p.y) - e->a, n) < 0) n = -n; const double s = dot(p2 - e->a, n), x = dot(p2 - e->a, t), pen = e->medio + ra - s; if (pen <= 0 || s < -.9 || x < -ra * .5 || x > L + ra * .5) continue;
            const dvec3 n3(n.x, n.y, 0); const double vn = dot(V, n3), F = toca(n3, minv(pen, .6), e->que == CQ_CERCO ? .3 : .45, e->fuerza, dvec3(0), 0, e->aguanta <= 0 || e->aguanta > 3e4); if (F <= 0) continue; anota(g, w.m.fijo(P), w.m.E * n3, maxv(0., -vn), F * h, e->que, e->id);
            if (e->aguanta > 0 && vn < 0) { e->aguanta -= F * -vn * h; if (e->aguanta <= 0) { e->roto = true; for (auto& o : g) if (o.que == e->que && o.id == e->id) { o.rompio = true; o.vb = w.m.E * (V * .6); } } }
        }
        for (PaloV* e : pa) {
            if (e->roto || P.z > e->z1 + ra || P.z < e->z0 - .3) continue; if (e->fuerza <= 0 && e->aguanta > 0) e->fuerza = e->aguanta / .18; const dvec2 d = p2 - e->p; const double r = length(d); if (r > e->r + ra + .9) continue; dvec2 de(dentro.x, dentro.y); const double ld = length(de); dvec2 n; double pen; if (ld > .3 && dot(d, de) < 0 && std::fabs(d.x * de.y - d.y * de.x) / ld < e->r + ra) n = de / ld, pen = e->r + ra - dot(d, n); /* ya paso para el otro lado del punto: se lo empuja igual hacia adentro */ else { if (r >= e->r + ra) continue; n = r > 1e-6 ? d / r : dvec2(1, 0); pen = e->r + ra - r; } if (pen > 1.1) continue;
            const dvec3 n3(n.x, n.y, 0); const double vn = dot(V, n3), F = toca(n3, pen, .4, e->fuerza, dvec3(0), 0, e->aguanta <= 0 || e->aguanta > 2e3); if (F <= 0) continue; anota(g, w.m.fijo(P), w.m.E * n3, maxv(0., -vn), F * h, e->que, e->id);
            if (e->aguanta > 0 && vn < 0) { e->aguanta -= F * -vn * h; if (e->aguanta <= 0) { e->roto = true; for (auto& o : g) if (o.que == e->que && o.id == e->id) { o.rompio = true; o.vb = w.m.E * (V * minv(.95, 1.25 * b.m / (b.m + e->masa))); } b.impulso(l, V * (-e->masa * .5 * minv(1., .25 * b.m / maxv(e->masa, 1.)))); } }
        }
        for (BultoV* e : bu) {
            if (P.z > e->c.z + e->h.z + ra || P.z < e->c.z - e->h.z - ra) continue; const double s = std::sin(e->yaw), co = std::cos(e->yaw); const dvec2 r(P.x - e->c.x, P.y - e->c.y), q(r.x * co + r.y * s, -r.x * s + r.y * co); const double dx = std::fabs(q.x) - e->h.x, dy = std::fabs(q.y) - e->h.y; if (dx >= ra || dy >= ra) continue; dvec2 n; double pen;
            if (dx > 0 && dy > 0) { const double m = std::hypot(dx, dy); if (m >= ra) continue; n = dvec2(q.x > 0 ? dx : -dx, q.y > 0 ? dy : -dy) / m; pen = ra - m; } else if (dx > dy) n = {q.x > 0 ? 1. : -1., 0}, pen = ra - dx; else n = {0, q.y > 0 ? 1. : -1.}, pen = ra - dy;
            const double dz = e->c.z + e->h.z - (P.z - ra); if (dz < pen && dz < .25 && e->masa <= 0) { const double F = toca({0, 0, 1}, dz, .5, 0, dvec3(0), 0, false); (void)F; continue; } /* encima de una caja */ if (pen > 1.3) continue;
            const dvec3 n3(n.x * co - n.y * s, n.x * s + n.y * co, 0), vo = e->v + dvec3(-e->wz * r.y, e->wz * r.x, 0); const double vn = dot(V - vo, n3), F = toca(n3, minv(pen, .6), .4, 0, vo, e->masa, true); if (F <= 0) continue; anota(g, w.m.fijo(P), w.m.E * n3, maxv(0., -vn), F * h, e->que, e->id);
            if (e->masa > 0) { const dvec3 j = n3 * (-F * h); e->J += j; e->Jz += r.x * j.y - r.y * j.x; e->v += j / e->masa; const double Iz = e->masa * (e->h.x * e->h.x + e->h.y * e->h.y) / 3; e->wz += (r.x * j.y - r.y * j.x) / Iz; if (-vn > e->fuerte) e->fuerte = -vn, e->en = P; }
        }
    }
    return tot;
}
bool Entorno::tapado(const dvec3& p, double ma) const {
    for (auto& e : casas) { if (p.z > e.z1 + ma || p.x < e.caja.x - ma || p.y < e.caja.y - ma || p.x > e.caja.z + ma || p.y > e.caja.w + ma) continue; const dvec2* q = &pts[e.ini]; bool in = false; double m = 1e9; for (u32 i = 0, j = e.n - 1; i < e.n; j = i++) { if ((q[i].y > p.y) != (q[j].y > p.y) && p.x < (q[j].x - q[i].x) * (p.y - q[i].y) / (q[j].y - q[i].y) + q[i].x) in = !in; const dvec2 d = q[i] - q[j], u(p.x - q[j].x, p.y - q[j].y); m = minv(m, length(u - d * clampv(dot(u, d) / maxv(dot(d, d), 1e-9), 0., 1.))); } if (in || m < ma) return true; }
    for (auto& e : muros) { if (e.roto || p.z > e.z1 + ma || e.que == CQ_REJA || e.que == CQ_CERCO) continue; const dvec2 d = e.b - e.a, u(p.x - e.a.x, p.y - e.a.y); if (length(u - d * clampv(dot(u, d) / maxv(dot(d, d), 1e-9), 0., 1.)) < ma + e.medio) return true; }
    for (auto& e : bultos) { if (e.masa > 0) continue; const double s = std::sin(e.yaw), c = std::cos(e.yaw); const dvec3 r = p - e.c; if (std::fabs(r.x * c + r.y * s) < e.h.x + ma && std::fabs(-r.x * s + r.y * c) < e.h.y + ma && std::fabs(r.z) < e.h.z + ma) return true; } return false;
}

} // namespace ig
