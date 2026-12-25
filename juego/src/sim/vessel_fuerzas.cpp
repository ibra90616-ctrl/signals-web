// Fuerzas sobre el vehiculo: control, motores, aire, paracaidas, suelo y agua, cargas internas y calor.
#include "sim/vessel.h"

namespace ig {

static const dvec3 XX(1, 0, 0), YY(0, 1, 0), ZZ(0, 0, 1);
static inline void push(VPart& p, const dvec3& at, const dvec3& F) { p.F += F; p.M += cross(at - p.com, F); }

// ---------- Aire ----------
void bodyAero(const VPart& p, const dvec3& u, const dvec3& wl, const dvec3& arm, double rho, double a, double mu, double Lref, double plume, dvec3& F, dvec3& M) {
    const Geo& g = p.g; double V = length(u), ut = std::hypot(u.x, u.y), Ma = V / a, q = .5 * rho * V * V, c = u.z / V, s = u.z >= 0 ? 1 : -1; F = M = dvec3(0); if (V < 1e-3) return; auto add = [&](const dvec3& f, double z) { F += f; M += cross(dvec3(0, 0, z) - arm, f); };
    dvec3 t = ut > 1e-9 ? dvec3(u.x / ut, u.y / ut, 0) : dvec3(0); double front = 0, rear = 0, zf = s > 0 ? p.L : 0, cb = cdBase(Ma); auto colas = [](double gm) { return gm < 1 ? 1. : gm > 3 ? 0. : (3 - gm) / 2; }; double gam = std::fabs(g.dA) > 1e-9 ? p.L / maxv(1e-6, 2 * std::fabs(p.ph.rb - (g.nose ? 0 : p.ph.rt))) : 9;
    if (s > 0) { if (g.nose) front = cdFore(p.def->shape == Shape::Cyl ? Shape::Ogive : p.def->shape, g.fine, Ma) * g.A; else { front = cdDisc(Ma) * g.Et; if (g.dA > 0) front += cdCone(g.th, Ma) * g.dA; else rear += -g.dA * cb * colas(gam); } if (!g.nobase) rear += g.Eb * cb * (1 - .85 * plume); }
    else { front = cdDisc(Ma) * (g.blunt ? 1.02 : 1) * g.Eb; if (g.dA < 0) front += cdCone(g.th, Ma) * -g.dA; if (g.nose) rear += g.A * cb * colas(g.fine); else { rear += g.Et * cb; if (g.dA > 0) rear += g.dA * cb * (g.blunt ? .35 : colas(gam)); } }
    double fr = g.Sw > 0 ? q * g.Sw * cfSkin(rho * V * Lref / mu, Ma, g.rough / Lref) * std::fabs(c) : 0; add({0, 0, -s * (q * c * c * front)}, zf); add({0, 0, -s * (q * c * c * rear + fr)}, p.L / 2);
    if (ut < 1e-9) return; if (std::fabs(g.dA) > 1e-9 * g.A) { bool ens = s * g.dA > 0; double k = g.blunt && s < 0 ? .12 : ens ? 1 : Ma < 1.1 ? .45 : .6; add(t * (-rho * u.z * ut * g.dA * k), g.zp); }
    if (g.blunt && s < 0) add(t * (-q * PI * p.ph.rb * p.ph.rb * .5 * cpStag(Ma) * .153 * std::fabs(2 * c * ut / V)), 1.2 * p.D);
    double sh = g.blunt && s < 0 ? saturate((ut / V - .35) * 2.5) : 1; for (int i = 0; i < 2; i++) { double z = p.L * (i ? .75 : .25); dvec3 v = u + cross(wl, dvec3(0, 0, z - p.L / 2)); double l = std::hypot(v.x, v.y); if (l < 1e-9) continue; add(dvec3(v.x, v.y, 0) * (-.5 * rho * l * cdCross(l / a, rho * l * p.D / mu) * .78 * g.Ap / 2 * sh), z); }
}
void finAero(const VPart& p, const dvec3& u, double rho, double a, double mu, dvec3& F, double* slope) {
    const Geo& g = p.g; double V = length(u); F = dvec3(0); if (slope) *slope = 0; if (V < 1e-3) return; double M = V / a, q = .5 * rho * V * V;
    if (g.kind == 2) {
        double al = std::atan2(u.y, std::fabs(u.z)) + p.defl * (u.z >= 0 ? 1 : -1), vv = u.y * u.y + u.z * u.z, qn = .5 * rho * vv, k = finCNa(g.AR, g.cs, std::sqrt(vv) / a) * g.Kb, cn = finCN(k, al); if (slope) *slope = qn * g.S * k; dvec3 ny(0, std::cos(p.defl), std::sin(p.defl)); F = ny * (-qn * g.S * cn);
        double cf = cfSkin(rho * V * g.th / mu, M, g.rough / g.th), cd = 2 * g.S * cf * (1 + 2 * g.tc), ft = g.tc * g.th * g.Ap, le = g.le == 0 ? .85 * cpStag(M) : g.le == 1 ? (M < .9 ? std::pow(1 - M * M, -.417) - 1 : 1 - 1.785 * (minv(M, 1.) - .9)) * g.cs * g.cs : 0; double te = g.le == 0 ? cdBase(M) : g.le == 1 ? cdBase(M) * .5 : 0; cd += ft * (maxv(0., le) + te); if (M > 1) cd += 4 * g.tc * g.tc / std::sqrt(maxv(M * M - 1, .3)) * g.S * (g.le == 0 ? 0 : 1); F.z += -(u.z >= 0 ? 1 : -1) * qn * cd; F.x += -.5 * rho * std::fabs(u.x) * u.x * ft * 1.2; return;
    }
    if (g.kind == 3) { double tr = M < .8 ? 1 : M < 1.05 ? mixd(1, .62, (M - .8) / .25) : M < 1.4 ? mixd(.62, .9, (M - 1.05) / .35) : .9, S = g.S * p.dep, k = 3.2 * tr; if (slope) *slope = q * S * k; double al = std::atan2(u.y, std::fabs(u.z)) + p.defl * (u.z >= 0 ? 1 : -1), be = std::atan2(u.x, std::fabs(u.z)); double cd = M < .8 ? .28 : M < 1.1 ? .75 : .5; F = {-q * S * k * .7 * std::sin(clampv(be, -.5, .5)), -q * S * k * std::sin(clampv(al, -.6, .6)), -(u.z >= 0 ? 1 : -1) * q * S * cd * (1 + 1.5 * p.defl * p.defl)}; F.y -= .5 * rho * std::fabs(u.y) * u.y * p.D * p.L * .1; return; }
    if (g.kind == 4) { double fo = p.dep * PI / 2; dvec3 nn(-std::sin(fo), std::cos(fo), 0); double un = dot(u, nn); F = nn * (-.5 * rho * V * un * g.S * (M < 1 ? 1.25 : mixd(1.45, 1.85, smoothstep(1., 5., M)))); if (slope) *slope = q * g.S * 1.6; return; }
}
void Vessel::aero(Env& e, const AirState& A, const dvec3& u, double) {
    bool plu = curThrust > 0; double st = 0, da = 0, Nz = 0, N0 = 0, V = length(u), q = .5 * A.rho * V * V; if (V < .02) return;
    for (size_t i = 0; i < parts.size(); i++) {
        VPart& p = parts[i]; const Geo& g = p.g; if (!g.kind || p.shield || p.popped || (p.is(PT::Chute) && p.dep > .05 && !p.onSide)) continue; dvec3 c = p.at3(g.kind == 1 ? dvec3(0, 0, p.L / 2) : g.cp), ul = rotInv(p.rot, u + cross(w, c - com)), F, M; double sl = 0;
        if (g.kind == 1) { bodyAero(p, ul, rotInv(p.rot, w), rotInv(p.rot, p.com - p.pos), A.rho, A.a, A.mu, len, plu ? 1 : 0, F, M); p.F += p.rot * F; p.M += p.rot * M; sl = 2 * q * g.dA; c = p.at3({0, 0, g.zp}); if (p.half) { p.F = p.F * .7; } }
        else if (g.kind == 5) { double v = length(ul); F = dvec3(ul.x * g.cda.x, ul.y * g.cda.y, ul.z * g.cda.z) * (-.5 * A.rho * v * (v > A.a ? 1.4 : 1)); if ((p.is(PT::Panel) || p.is(PT::Radiator) || p.is(PT::Antenna)) && p.dep > .15 && q > 180 && g.cda.x > 0) { cuts.push_back((int)i); why.push_back("arrancado por el viento"); } push(p, c, p.rot * F); }
        else { finAero(p, ul, A.rho, A.a, A.mu, F, &sl); push(p, c, p.rot * F); }
        st += sl * (com.z - c.z); da += sl * sqr(com.z - c.z); if (g.kind != 1) sl *= .5; Nz += sl * c.z; N0 += sl;
    }
    double It = minv(I.c[0].x, I.c[1].y); wAero = std::sqrt(std::fabs(st) / maxv(1e-12, It)); wAero = maxv(wAero, da / maxv(1e-9, It * V) * .7); cpZ = std::fabs(N0) > 1e-9 ? Nz / N0 : 0;
    // Flameo de aletas: velocidad critica segun NACA TN 4197
    if (A.p > 100 && nStep % 6 == 0) for (size_t i = 0; i < parts.size(); i++) { VPart& p = parts[i]; if (p.g.kind != 2 || p.shield) continue; double la = p.def->xn("punta", .5), AR = p.D * p.D / p.g.S, tc = p.ph.wall / p.L, G = p.ph.mat->E / 3; double Vf = A.a * std::sqrt(G / (1.337 * AR * AR * AR * A.p * (la + 1) / (2 * (AR + 2) * tc * tc * tc))); double k = V / Vf; if (k > 1) { p.hurt += (k - 1) * 3 + .02; if (p.hurt > .3) { cuts.push_back((int)i); why.push_back("aleta arrancada por flameo"); } } }
    (void)e;
}

// ---------- Piloto automatico basico y reparto de mandos ----------
dvec3 Vessel::sasDir(const Env& e, bool& ok) const {
    ok = true; const Body& B = ig::body(body); dvec3 sv = v - cross(e.om, r), vv = fl.alt < (B.atmTop > 0 ? B.atmTop * .30 : 12000) ? sv : v; if (length(vv) < .5) vv = r; dvec3 pr = normalize(vv), nn = normalize(cross(r, v)), ro = normalize(cross(pr, nn)); if (dot(ro, r) < 0) ro = -ro;
    switch (ctl.sas) { case Sas::Prograde: return pr; case Sas::Retrograde: return -pr; case Sas::Normal: return nn; case Sas::AntiNormal: return -nn; case Sas::RadialOut: return ro; case Sas::RadialIn: return -ro; case Sas::Target: ok = hasTarget; return normalize(target - r); case Sas::AntiTarget: ok = hasTarget; return normalize(r - target); case Sas::Node: ok = length2(nodeDir) > .5; return nodeDir; case Sas::Direction: ok = length2(ctl.dir) > .5; return normalize(ctl.dir); default: ok = false; return nose(); }
}
void Vessel::control(Env& e, double h) {
    size_t n = parts.size(); bool can = controllable() && !capt; double V = length(lastU), qd = .5 * fl.rho * V * V; eff.clear(); mctl = dvec3(0); auto E = [&](size_t i, int k, const dvec3& b) { Effector x; x.part = (int)i; x.kind = (u8)k; x.b = b; eff.push_back(x); }; AirState A; if (fl.rho > 1e-9 && qd > 1) A = airAt(body, fl.alt);
    double jet = 0; for (auto& p : parts) if (p.thrust > jet) jet = p.thrust;
    if (can) for (size_t i = 0; i < n; i++) {
        VPart& p = parts[i]; const PartDef& d = *p.def; double lim = p.is(PT::Engine) ? p.e.gimbal : p.is(PT::SolidL) ? p.s.gimbal : 0;
        if (p.thrust > 0 && p.cfg.gimbal && (lim > 0 || p.e.vernier > 0)) { dvec3 pv = p.at3({0, 0, p.L * .8}) - com; double g = lim > 0 ? std::sin(lim) : .13 * std::sin(p.e.vernier); E(i, 0, cross(pv, p.rot * XX) * (p.thrust * g)); E(i, 1, cross(pv, p.rot * YY) * (p.thrust * g)); if (p.e.vernier > 0 || p.e.nc == 2) E(i, 3, p.rot * ZZ * (p.thrust * (p.e.vernier > 0 ? .13 * std::sin(p.e.vernier) : std::sin(lim) * .5) * p.D * .4)); }
        if ((p.k.movil > 0 || p.is(PT::GridFin)) && qd > 1 && !p.shield && (p.k.movil > 0 || p.dep > .5)) { dvec3 c = p.at3(p.g.cp), F; double sl = 0, k = p.defl; p.defl = 0; dvec3 ul = rotInv(p.rot, lastU); finAero(p, ul, fl.rho, maxv(A.a, 1.), maxv(A.mu, 1e-6), F, &sl); p.defl = k; E(i, p.k.movil > 0 ? 2 : 8, cross(c - com, p.rot * dvec3(0, -sl * (ul.z >= 0 ? 1 : -1), 0)) * ((p.k.movil > 0 ? p.k.movil : 20) * DEG)); }
        if (p.is(PT::JetVane) && jet > 0) { dvec3 c = p.at3({0, 0, p.L / 2}) - com; double k = jet * .055 * std::sin(d.xn("ang", 20) * DEG); E(i, 7, cross(c, p.rot * XX) * k); E(i, 7, cross(c, p.rot * YY) * k); E(i, 7, p.rot * ZZ * (k * p.D * .35)); }
        if (p.k.torque > 0 && !p.dead && !p.off && charge > 0) for (int a = 0; a < 3; a++) { dvec3 b(0); b[a] = p.k.torque; Effector x; x.part = (int)i; x.kind = (u8)(4 + a); x.b = b; if (p.hw[a] > p.k.hmax) x.lo = 0; if (p.hw[a] < -p.k.hmax) x.hi = 0; eff.push_back(x); }   // rueda saturada: solo puede descargarse
    }
    dvec3 au(0); for (auto& x : eff) for (int a = 0; a < 3; a++) au[a] += std::fabs(x.b[a]); dvec3 jt(0); if (ctl.rcs && can) { for (auto& t : rcs) { dvec3 m = cross(t.p - com, t.d * t.F); for (int a = 0; a < 3; a++) jt[a] += std::fabs(m[a]) * .5; } au += jt; } authority = au;
    dvec3 Id(I.c[0].x, I.c[1].y, I.c[2].z), T(0); double wn = clampv(5.2 / std::sqrt(maxv(len, .4)), .5, 6.) * clampv(ctl.agil, .3, 3.); bool man = length(ctl.rot) > .02; dvec3 am; for (int a = 0; a < 3; a++) am[a] = maxv(au[a] * .1, au[a] - std::fabs(trim[a])) / Id[a];
    if (can) {
        if (ctl.sas == Sas::Off) T = ctl.rot * au;
        else {
            dvec3 th(0), wd(0); bool ok = true, roll = false; if (ctl.sas == Sas::Hold) { if (man) ctl.att = q; dquat d = q.conj() * ctl.att; if (d.w < 0) d = d * -1.; double l = std::sqrt(d.x * d.x + d.y * d.y + d.z * d.z); if (l > 1e-12) th = dvec3(d.x, d.y, d.z) * (2 * std::atan2(l, d.w) / l); roll = true; }
            else { dvec3 dd = rotInv(q, sasDir(e, ok)); if (!ok) dd = ZZ; dvec3 ax = cross(ZZ, dd); double s = length(ax), an = std::atan2(s, dd.z); th = s > 1e-9 ? ax * (an / s) : dvec3(an > 1 ? PI : 0, 0, 0); if (std::isfinite(ctl.rollTo) && an < .35 && std::fabs(fl.pitch) < 1.5) { th.z = wrapPi(ctl.rollTo - fl.roll); roll = true; } }
            double kd = 1.8 * wn, kp = .5 * wn, mxr = ctl.maxRate > 0 ? ctl.maxRate : 0; dvec3 lat(th.x, th.y, 0); double tl = length(lat); if (tl > 1e-12) { double ama = 1 / std::sqrt(sqr(lat.x / tl / maxv(am.x, 1e-12)) + sqr(lat.y / tl / maxv(am.y, 1e-12))), r0 = minv(minv(kp * tl, std::sqrt(1.1 * ama * tl) * .75), mxr > 0 ? mxr : .8); wd = lat * (r0 / tl); } wd.z = clampv(kp * th.z, -1., 1.) * minv(1., minv(std::sqrt(1.1 * am.z * std::fabs(th.z)) * .75, mxr > 0 ? mxr : 1.5) / maxv(1e-12, std::fabs(kp * th.z)));
            for (int a = 0; a < 3; a++) if (std::fabs(ctl.rot[a]) > .02) wd[a] = ctl.rot[a] * minv(a == 2 ? 1.6 : .8, maxv(.03, std::sqrt(am[a]) * .9)); if (!roll && std::fabs(ctl.rot.z) < .02) wd.z = 0;
            dvec3 al = (wd - w) * kd; al.z *= .7; T = I * al + cross(w, I * w) + trim;   // trim: lo contrario de los momentos ajenos medidos en el paso anterior (aire, empuje corrido)
        }
    }
    // reparto por minimos cuadrados entre lo que haya: cardanes, aletas, ruedas
    dvec3 res = T; if (can) for (int it = 0; it < 3; it++) { dmat3 B = dmat3::zero(); double tr = 0; auto libre = [&](const Effector& x) { return it == 0 || (x.u < x.hi - 1e-3 && x.u > x.lo + 1e-3); }; for (auto& x : eff) if (libre(x)) { for (int a = 0; a < 3; a++) B.c[a] += x.b * x.b[a]; tr += dot(x.b, x.b); } if (tr < 1e-18) break; for (int a = 0; a < 3; a++) B.c[a][a] += tr * 1e-7 + 1e-15; dvec3 l = inverse(B) * res; for (auto& x : eff) if (libre(x)) { double u0 = x.u; x.u = clampv(u0 + dot(x.b, l), x.lo, x.hi); res -= x.b * (x.u - u0); } }
    for (auto& p : parts) { bool eng = p.is(PT::Engine) || p.is(PT::SolidL); if (!eng && !(p.k.movil > 0) && !p.is(PT::GridFin)) continue; p.slow = 0; p.tgt = dvec2(0, 0); }
    for (auto& x : eff) { VPart& p = parts[(size_t)x.part]; if (x.kind == 0 || x.kind == 2 || x.kind == 8) p.tgt.x = x.u; else if (x.kind == 1) p.tgt.y = x.u; else { p.M += x.b * x.u; mctl += x.b * x.u; if (x.kind >= 4 && x.kind <= 6) p.hw[x.kind - 4] -= x.b[x.kind - 4] * x.u * h; } }
    for (auto& p : parts) { bool eng = p.is(PT::Engine) || p.is(PT::SolidL); if (eng) { double lim = p.is(PT::Engine) ? p.e.gimbal : p.s.gimbal, rt = (p.is(PT::Engine) && p.e.F < 5e4 ? .9 : .4) * h; if (lim <= 0) lim = .13 * p.e.vernier; if (lim > 0) { p.gim.x += clampv(p.tgt.x * lim - p.gim.x, -rt, rt); p.gim.y += clampv(p.tgt.y * lim - p.gim.y, -rt, rt); } } else if (p.k.movil > 0 || p.is(PT::GridFin)) { double mx = (p.is(PT::GridFin) ? 20 : p.k.movil) * DEG; p.defl += clampv(p.tgt.x * mx - p.defl, -2.2 * h, 2.2 * h); } }
    for (auto& x : eff) if (x.kind == 2 || x.kind == 8) { VPart& p = parts[(size_t)x.part]; mctl += x.b * (p.defl / ((p.is(PT::GridFin) ? 20 : p.k.movil) * DEG)); }
    // Chorros: minimos cuadrados con cotas en fuerza y momento, arrancando de la solucion del paso anterior
    if (!can || !ctl.rcs || rcs.empty()) { for (auto& t : rcs) t.on = 0; return; } double Lr = maxv(radius * .5, .05), jm = maxv(jt.x, maxv(jt.y, jt.z)); bool tras = length(ctl.trans) > .01; if (!tras && length(res) < .012 * jm) { for (auto& t : rcs) t.on = 0; return; }
    dvec3 fd(0); if (tras) for (int a = 0; a < 3; a++) { double m = 0; for (auto& t : rcs) m += maxv(0., t.d[a] * (ctl.trans[a] >= 0 ? 1 : -1)) * t.F; fd[a] = clampv(ctl.trans[a], -1., 1.) * m; } double wf = tras ? 1 : .12, wt = 1 / Lr; dvec3 rf = fd * wf, rt = res * wt; for (auto& t : rcs) { if (parts[(size_t)t.part].off) { t.on = t.n2 = 0; continue; } t.a = t.d * (t.F * wf); t.b = cross(t.p - com, t.d) * (t.F * wt); t.n2 = dot(t.a, t.a) + dot(t.b, t.b); rf -= t.a * t.on; rt -= t.b * t.on; }
    for (int it = 0; it < 7; it++) for (auto& t : rcs) { if (t.n2 <= 0) continue; double u = clampv(t.on + (dot(t.a, rf) + dot(t.b, rt)) / t.n2 - .012, 0., 1.), du = u - t.on; if (du == 0) continue; t.on = u; rf -= t.a * du; rt -= t.b * du; }
}

// ---------- Motores ----------
void Vessel::engines(Env& e, const AirState& A, double h) {
    double pa = A.p; curThrust = 0; size_t n = parts.size(); auto jet = [&](VPart& p, double F, double cant) { dvec3 dir(std::sin(p.gim.x) - std::sin(cant), std::sin(p.gim.y), 0); dir.z = std::sqrt(maxv(0., 1 - dir.x * dir.x - dir.y * dir.y)); dvec3 at = p.at3({0, 0, p.L * .8}); push(p, at, p.rot * dir * F); if (p.gim.x != 0 || p.gim.y != 0) mctl += cross(at - com, p.rot * dvec3(std::sin(p.gim.x), std::sin(p.gim.y), 0) * F); double l = p.pos.z - com.z; p.M -= dvec3(w.x, w.y, 0) * (p.mdot * l * l); p.thrust = F; curThrust += F * std::fabs((p.rot * dir).z); };
    for (size_t i = 0; i < n; i++) {
        VPart& p = parts[i]; p.thrust = p.mdot = 0; const PartDef& d = *p.def;
        if (p.is(PT::Engine)) {
            const EngineSpec& s = p.e; double c = p.active && !p.dead ? ctl.thr * p.cfg.thr : 0; if (c > .001) c = maxv(c, s.thrMin); else c = 0; int k = (int)i;
            if (p.es == ES::Off && c > 0) {
                if (p.ign <= 0) { p.active = false; emit(e, Ev::StartFail, k, 0, "sin encendidos"); } else if (propLeft(k, s.prop) <= 1e-6) { p.active = false; emit(e, Ev::StartFail, k, 0, "sin propelente"); }
                else { p.ign--; p.tOn = 0; if (e.failures && settle < .2 && s.F > 3000 && !fl.ground) { p.active = false; emit(e, Ev::StartFail, k, 0, "propelente sin asentar"); } else { p.es = ES::Start; emit(e, Ev::Ignite, k, s.de); } }
            }
            if (p.es == ES::Start || p.es == ES::Run) { p.tOn += h; if (c <= 0) { p.es = ES::Stop; emit(e, Ev::Cutoff, k, s.de); } else { double tau = p.es == ES::Start ? s.spool / 3 : s.spool * .12 + .01; p.thr += (c - p.thr) * (1 - std::exp(-h / tau)); if (p.es == ES::Start && p.thr > .97 * c) p.es = ES::Run; } }
            if (p.es == ES::Stop) { p.thr *= std::exp(-h / (s.spool * .10 + .01)); if (p.thr < .01) { p.thr = 0; p.es = ES::Off; } } if (p.es == ES::Dead) p.thr = 0; if (p.thr <= 0) continue;
            double got = drawProp(k, s.prop, p.thr * s.mdot() * h); if (s.kw > 0) { double kwh = s.kw * p.thr * h / 3600; if (charge < kwh) got = 0; charge = maxv(0., charge - kwh); } p.mdot = p.thr * s.mdot() * got; if (got < .98 && p.es != ES::Stop) { p.es = ES::Stop; p.active = false; emit(e, Ev::Flameout, k, s.de); }
            double Fv = p.thr * s.F * got, loss = pa * s.areaEff(); if (pa > 50 && !s.spike) { double pe = s.pe() * p.thr; if (pe > 0 && pe < .28 * pa) { loss = minv(loss, Fv * .45); if (e.failures && s.vac) { p.hurt += h / 4; if (p.hurt > 1) { p.es = ES::Dead; p.dead = true; emit(e, Ev::EngineDamage, k, s.de, "tobera rota: el chorro se despego de la pared"); } } } } jet(p, maxv(0., Fv - loss), 0);
        } else if (p.tb >= 0 && !p.dead && (p.is(PT::SolidS) || p.is(PT::SolidL) || p.is(PT::Escape))) {
            double t = p.tb; p.tb += h; const SolidSpec& s = p.s; if (t < s.tb) { double Fv = solidThrust(s, p.tb), k = s.isp > 0 && s.ispSl > 0 ? 1 - s.ispSl / s.isp : s.vac ? .9 : 0; p.mdot = Fv / maxv(1., s.isp * 9.80665); p.fu = s.prop * (1 - solidBurned(s, p.tb)); double F = maxv(0., Fv - k * s.It / s.tb * minv(1., pa / 101325)); jet(p, p.is(PT::Escape) ? F * std::cos(s.cant) : F, p.is(PT::Escape) ? 0 : s.cant); if (p.tb >= s.tb) { p.fu = 0; p.active = false; emit(e, Ev::Cutoff, (int)i, s.de); } }
            else if (p.is(PT::Escape)) { if (ctl.abort && p.parent >= 0 && !p.sep && p.tb > s.tb + 1) { p.sep = true; for (auto& c : parts) if (c.is(PT::Chute)) c.armed = true; } }   // aborto: gastada la torre, se va sola y quedan armados los paracaidas
            else if (s.eject > 0 && !p.armed) { double dl = p.cfg.delay >= 0 ? p.cfg.delay : s.delay; if (dl >= 0 && p.tb >= s.tb + dl) { p.armed = true; emit(e, Ev::Eject, (int)i, p.D); int sig = 0; if (dl < .3) for (auto& c : parts) if (c.is(PT::SolidS) && c.tb < 0 && !c.dead && c.stage > p.stage && (!sig || c.stage < sig)) sig = c.stage; if (sig) activate(sig, e); else for (auto& c : parts) if (c.is(PT::Chute)) c.want = 1; } }
        } else if (p.is(PT::Hybrid) && p.tb >= 0 && p.fu > 0 && !p.dead) { p.tb += h; const SolidSpec& s = p.s; double u = p.fu / s.prop, k = minv(1., p.tb / .25) * (.86 + .28 * u) * (u < .06 ? u / .06 * .8 + .2 : 1), Fv = s.Fmax * k; p.mdot = Fv / (s.isp * 9.80665); p.fu = maxv(0., p.fu - p.mdot * h); jet(p, Fv * (1 - (1 - s.ispSl / s.isp) * minv(1., pa / 101325)), 0); if (p.fu <= 0) { p.active = false; emit(e, Ev::Cutoff, (int)i, s.de); } }
        (void)d;
    }
    for (auto& t : rcs) if (t.on > 0) { VPart& p = parts[(size_t)t.part]; double F = t.F * t.on, got = drawProp(t.part, t.prop, F / (t.isp * 9.80665) * h); if (got < .5) { t.on = 0; continue; } dvec3 f = t.d * (F * got * (1 - .5 * minv(1., pa / 101325))); push(p, t.p, f); mctl += cross(t.p - com, f); }
}
void Vessel::waterStep(Env& e, double pa, double h) {
    VPart& nz = parts[(size_t)ws.nozzle]; const double rho = 998, g = 1.35, Ra = 287; double T0 = 291;
    if (ws.mair <= 0) { // se carga al soltar: agua y aire a presion
        double bar = 0, frac = 0; for (int b : ws.bottles) { bar = maxv(bar, parts[(size_t)b].cfg.bar); frac += parts[(size_t)b].cfg.water * parts[(size_t)b].ph.vol; } ws.mw = minv(.95 * ws.V, frac) * rho; ws.P = maxv(pa, 5e4) + bar * 1e5; ws.T = T0; ws.mair = ws.P * (ws.V - ws.mw / rho) / (Ra * T0); double left = ws.mw; for (int b : ws.bottles) { double m = minv(left, parts[(size_t)b].ph.fu.cap); parts[(size_t)b].fu = m; left -= m; }
        for (int b : ws.bottles) { double lim = parts[(size_t)b].def->xn("pmax") * (1.02 + .10 * hash01(hash3(parts[(size_t)b].uid, (i32)id, 7))); if (bar > lim) { crushed.push_back(b); emit(e, Ev::Burst, b, .12, "la botella no aguanto la presion"); ws.on = false; ws.mw = 0; return; } } }
    int N = maxv(1, (int)std::ceil(h / 2.5e-4)); double dt = h / N, imp = 0, mw0 = ws.mw, tubo = ws.tube; for (int k = 0; k < N; k++) {
        double Va = ws.V - ws.mw / rho; if (rail && railS < tubo && ws.P > pa) { imp += (ws.P - pa) * ws.A * dt; double dV = ws.A * railV * dt; ws.P *= std::pow(Va / (Va + dV), g); continue; }
        if (ws.mw > 1e-5) { double hw = ws.mw / rho / maxv(1e-4, PI / 4 * .0075), Pn = ws.P + rho * maxv(0., aFelt.z) * minv(hw, .35); if (Pn <= pa) { ws.mw = maxv(0., ws.mw - .4 * dt); continue; } double ve = std::sqrt(2 * (Pn - pa) / rho), md = ws.cd * rho * ws.A * ve; md = minv(md, ws.mw / dt); imp += md * ve * dt; ws.mw -= md * dt; double V1 = ws.V - ws.mw / rho; ws.P *= std::pow(Va / V1, g); ws.T *= std::pow(Va / V1, g - 1); }
        else if (ws.P > pa * 1.005) { double pr = pa / ws.P, gg = 1.4, cr = std::pow(2 / (gg + 1), gg / (gg - 1)), md, ve, pe; if (pr < cr) { md = ws.cd * ws.A * ws.P * std::sqrt(gg / (Ra * ws.T)) * std::pow(2 / (gg + 1), (gg + 1) / (2 * (gg - 1))); ve = std::sqrt(2 * gg / (gg + 1) * Ra * ws.T); pe = ws.P * cr; } else { double Te = ws.T * std::pow(pr, (gg - 1) / gg); ve = std::sqrt(maxv(0., 2 * 1005 * (ws.T - Te))); md = ws.cd * ws.A * pa / (Ra * Te) * ve; pe = pa; } md = minv(md, ws.mair * .5 / dt); imp += (md * ve + (pe - pa) * ws.A) * dt; double m1 = ws.mair - md * dt, f = m1 / ws.mair; ws.mair = m1; ws.P *= std::pow(f, 1.4); ws.T *= std::pow(f, .4); }
        else { ws.P = pa; ws.on = false; emit(e, Ev::Cutoff, ws.nozzle, .03); break; } }
    double F = imp / h; nz.mdot = (mw0 - ws.mw) / h; nz.thrust = F; curThrust += F; push(nz, nz.at3({0, 0, nz.L}), nz.rot * ZZ * F); double left = ws.mw; for (int b : ws.bottles) { double m = minv(left, parts[(size_t)b].ph.fu.cap); parts[(size_t)b].fu = m; left -= m; }
}

// ---------- Paracaidas ----------
void Vessel::chutes(Env& e, const AirState& A, const dvec3& u, double h) {
    for (size_t i = 0; i < parts.size(); i++) {
        VPart& p = parts[i]; if (!p.is(PT::Chute) || p.dead) continue; const PartDef& d = *p.def; double k = p.D / d.d[2], area = d.xn("area") * k * k, D0 = std::sqrt(4 * area / PI), qm = d.xn("qmax", 1e4); dvec3 at = p.at3((d.hasCanopy ? d.canopy * k : dvec3(0, 0, p.L)) + dvec3(0, 0, p.boca)), ul = u + cross(w, at - com); double V = length(ul), q = .5 * A.rho * V * V, M = V / A.a;
        if (p.armed && p.want < .5) { p.hold += h; bool des = fl.vs < 0, go = p.cfg.deployAlt > 0 ? des && fl.agl < p.cfg.deployAlt : p.cfg.delay >= 0 ? p.hold >= p.cfg.delay : des || fl.ground; if (go) p.want = 1; }
        if (p.want < .5) continue; if (p.dep <= 0) { p.dep = .02; p.hold = 0; p.cdir = -normalize(this->q * ul); emit(e, Ev::Chute, (int)i, D0); for (auto& c : parts) if (c.is(PT::Nose) && c.def->level <= 2 && c.parent >= 0) c.popped = true; }
        p.hold += h; if (nTouch && length(v - cross(e.om, r)) < 2.5) { p.dep = maxv(0.021, p.dep - h * .5); continue; } bool rizo = d.level >= 3 && d.xn("piloto") <= 0; double top = p.torn ? .22 : rizo && (q > qm * .30 && p.hold < 9) ? .34 : 1; if (V > .5) p.dep = p.dep < top ? minv(top, p.dep + h * V / (7.5 * D0)) : p.torn ? maxv(top, p.dep - h * 6) : p.dep;
        if (!p.torn && p.dep > .3 && (q > qm * 1.7 || M > d.xn("machmax", 9))) { p.torn = true; emit(e, Ev::ChuteTorn, (int)i, D0, "se rasgo: iba demasiado rapido"); }
        double F = q * area * d.xn("cd", .8) * p.dep * p.dep; F = minv(F, .45 * mass * V / h); dvec3 want = V > .05 ? -(this->q * ul) / V : p.cdir; p.cdir = normalize(p.cdir + (want - p.cdir) * minv(1., h * maxv(V, 2.) / (1.1 * D0))); push(p, at, rotInv(this->q, p.cdir) * F);
    }
}

// ---------- Suelo, estructuras y agua ----------
void Vessel::contacts(Env& e, double h) {
    int prev = nTouch; nTouch = 0; fl.water = false; if (touch.empty()) return; const Body& B = ig::body(body); double R = length(r); dvec3 pf = rotInv(e.rot, r), dir = pf / R; double near = R - B.radius - groundR - radius; bool caja = false; if (e.boxes) for (auto& b : *e.boxes) if (length(b.c - pf) < radius + length(b.h) + 2) { caja = true; break; }
    static thread_local std::vector<const Obstacle*> cerca; cerca.clear(); if (e.rocks) for (auto& o : *e.rocks) if (length(o.c - pf) < radius + maxv(o.half.x, maxv(o.half.y, o.half.z)) * 1.5 + 1) cerca.push_back(&o);
    if (near > 6 + maxv(0., -fl.vs) * .1 && !caja && cerca.empty()) { if (prev) for (auto& c : touch) c.on = false; return; }
    const Terrain& T = Terrain::get(); if (gcT < 0 || std::fabs(e.t - gcT) > .2 || gcT > e.t || length2(gcD - dir) * B.radius * B.radius > .04) { gc = T.ground(body, dir); gcT = e.t; gcD = dir; } const Ground g0 = gc; bool flat = T.flatMask(body, dir) > .999; groundN = g0.n; double g = B.g0(), wc = clampv(.32 / h, 30., 85.);
    dquat qf = e.rot.conj() * q; dvec3 vf = rotInv(e.rot, v - cross(e.om, r)), wf = qf * (w - rotInv(q, e.om));
    if (g0.water) { // flotacion y arrastre en el agua, pieza por pieza
        const double rw = body == EARTH ? 1025 : 1000; for (size_t i = 0; i < parts.size(); i++) { VPart& p = parts[i]; if (p.shield) continue; dvec3 c = p.ph.lateral ? p.at3({p.ph.depth * .5, 0, 0}) : p.at3({0, 0, p.L / 2}), d = qf * (c - com); double al = length(pf + d) - B.radius - g0.h; dvec3 az = qf * (p.rot * ZZ); double cz = std::fabs(dot(az, dir)), hs = maxv(.02, p.ph.lateral ? p.L * .4 : cz * p.L * .5 + std::sqrt(maxv(0., 1 - cz * cz)) * p.D * .5), sub = clampv(.5 - al / (2 * hs), 0., 1.); if (sub <= 0) { if (al > hs + .3) p.wet = false; continue; } nTouch++; fl.water = true; dvec3 vp = vf + cross(wf, d); double sp = length(vp); if (!p.wet) { p.wet = true; if (sp > 1) emit(e, Ev::Splash, (int)i, p.D, ""); double tol = p.def->imp * 1.9; if (-dot(vp, dir) > tol) { crushed.push_back((int)i); continue; } }
            double vol = p.ph.lateral ? p.D * p.L * p.ph.depth * .25 : p.is(PT::Engine) ? p.m / 4000 : p.g.Ap > 0 ? PI / 4 * p.g.Ap * p.D * .93 : PI / 4 * p.D * p.D * p.L * .7; dvec3 Fb = dir * (rw * g * vol * sub); double Ar = p.ph.lateral ? p.D * p.L : maxv(p.D * p.L, PI / 4 * p.D * p.D), kd = minv(.5 * rw * sp * Ar * .9 * sub + rw * vol * .6 * sub, .35 * maxv(p.m, mass / (double)parts.size() * .3) / h); push(p, c, rotInv(qf, Fb - vp * kd)); }
    }
    // rodados: hacia donde avanza el vehiculo (la nariz si esta acostada; si no, el eje X), derecha, batalla y giro maximo para no volcar
    dvec3 adel, dere; double batalla = 0, giro = .5; bool rueda = false, frena = false; for (auto& c : touch) if (c.kind == 2) { if (!rueda) { rueda = true; const VPart& p = parts[(size_t)c.part]; dvec3 z = qf * ZZ; adel = !p.is(PT::Rover) && std::fabs(dot(z, dir)) < .7 ? z : qf * ((p.is(PT::Rover) ? p.rot : parts[0].rot) * XX); adel = normalize(adel - dir * dot(adel, dir)); dere = cross(adel, dir); } double x0 = dot(qf * (parts[(size_t)c.part].at3(c.lp) - com), adel); batalla = maxv(batalla, 2 * std::fabs(x0)); }
    const double sag = .05; double nw = 0; for (auto& c : touch) nw += c.kind == 2;   // hundimiento de la suspension en reposo
    if (rueda) { double sp = length(vf); giro = minv(.52, std::atan(batalla * .5 * g * .3 / maxv(.05, sp * sp))); frena = sp < .12 && std::fabs(ctl.drive) <= .02; }   // quieta y sin mando: freno de estacionamiento
    // dos pasadas: primero que puntos tocan, despues las fuerzas repartidas entre todos
    struct Hit { Contact* c; dvec3 x, D, P, nn; double pen, mu, str, kl; }; static thread_local std::vector<Hit> hits; hits.clear();
    for (auto& c : touch) {
        VPart& p = parts[(size_t)c.part]; if (p.popped) continue; dvec3 lp = c.lp; double str = 0, kl = 0; if (c.kind == 1) { const PartDef& d = *p.def; double k = p.D / d.d[2], an = d.xn("abre", 0) * DEG * (1 - p.dep); dvec3 f = d.legF; if (d.xn("extiende") > 0) f.z += d.xn("extiende") * (1 - p.dep) * .8; else f = dquat::axisAngle(YY, -an) * f; lp = (d.legP + f) * k; str = d.xn("carrera", .3) * k; kl = d.xn("carga", 1000) * 9.81 * k * k / (str * .7); if (p.dep < .3) kl = 0; }
        dvec3 x = p.at3(lp); if (c.kind == 2) { dvec3 dn = rotInv(qf, -dir), aw = p.rot * (p.is(PT::Rover) ? YY : XX); dn = dn - aw * dot(dn, aw); double l = length(dn); if (l > .05) x += dn * ((p.def->wheelR * p.D / p.def->d[2] + sag) / l); }   // la banda de rodadura, no el cubo
        dvec3 d = x - com, D = qf * d, P = pf + D; double pen = -1e9; dvec3 nn = dir; double mu = .62;
        if (!g0.water) { double Rp = length(P), ap = Rp - B.radius; if (flat) { pen = g0.h - ap; nn = P / Rp; } else { double est = dot(P - dir * (B.radius + g0.h), g0.n), lat = length(D - dir * dot(D, dir)); if (est < 1.2 + .3 * lat) { pen = T.height(body, P / Rp) - ap; nn = lat < 2 ? g0.n : T.ground(body, P / Rp).n; } } if (body != EARTH && body != VENUS) mu = .75; }
        if (caja) for (auto& b : *e.boxes) { dvec3 q0 = tmul(b.B, P - b.c); double px = b.h.x - std::fabs(q0.x), py = b.h.y - std::fabs(q0.y), pz = b.h.z - std::fabs(q0.z); if (px <= 0 || py <= 0 || pz <= 0) continue; int a = pz <= px && pz <= py ? 2 : px < py ? 0 : 1; if (pz < 1.2 && q0.z > 0) a = 2; double pp = a == 2 ? pz : a == 0 ? px : py; if (pen <= 0 || pp > pen) { pen = pp; nn = b.B.c[a] * (q0[a] >= 0 ? 1. : -1.); mu = b.mu; } }
        for (auto* o : cerca) { dvec3 n; const double g1 = obstacleGap(*o, P, n); if (g1 >= 0 || (pen > 0 && -g1 <= pen)) continue; const double u = dot(n, dir); if (u < 0) n = normalize(n - dir * u); pen = -g1; nn = n; mu = o->trunk ? .5 : .7; }
        if (pen <= 0) { c.on = false; c.press = maxv(0., c.press - h * .8); continue; } nTouch++; hits.push_back({&c, x, D, P, nn, pen, mu, str, kl});
    }
    // troncos: finos al lado de un cohete, pasarian entre los puntos de contacto; se compara el eje de cada pieza con el del arbol
    bool palos = false; for (auto* o : cerca) palos |= o->trunk;
    if (palos) for (size_t i = 0; i < parts.size(); i++) { VPart& p = parts[i]; if (p.shield || p.popped || p.is(PT::Chute)) continue; double lejos = -1e9; for (auto* o : cerca) { if (!o->trunk) continue; const dvec3 up = o->q * ZZ, a0 = o->c - up * o->half.z, a1 = o->c + up * o->half.z; const double rt = (o->half.x + o->half.y) * .5; const bool lat = p.ph.lateral; const double rp = lat ? p.ph.depth * .4 : p.D * .5; const dvec3 b0 = pf + qf * ((lat ? p.at3({p.ph.depth * .5, 0, p.L * .2}) : p.at3({0, 0, minv(rp, p.L * .5)})) - com), b1 = pf + qf * ((lat ? p.at3({p.ph.depth * .5, 0, p.L * .8}) : p.at3({0, 0, maxv(p.L - rp, p.L * .5)})) - com); double s, t; const dvec3 u = a1 - a0, w1 = b1 - b0, d0 = a0 - b0; const double A = dot(u, u), Bb = dot(u, w1), C = maxv(1e-9, dot(w1, w1)), D1 = dot(u, d0), E1 = dot(w1, d0), den = A * C - Bb * Bb; s = den > 1e-9 * A * C ? clampv((Bb * E1 - C * D1) / den, 0., 1.) : .5; t = clampv((Bb * s + E1) / C, 0., 1.); s = clampv((Bb * t - D1) / A, 0., 1.);
            const dvec3 qa = a0 + u * s, qb = b0 + w1 * t; dvec3 n = qb - qa; const double l = length(n), pen = rt + rp - l; lejos = maxv(lejos, pen); if (pen <= 0 || l < 1e-6) continue; n = n / l; nTouch++; const dvec3 D = qb - n * rp - pf, vp = vf + cross(wf, D); const double vn = dot(vp, n), vi = -vn; if (!p.palo) { p.palo = true; if (vi > .25) emit(e, Ev::Touch, (int)i, vi); if (vi > p.def->imp * std::pow(clampv(p.dry / maxv(p.m, 1e-9), .02, 1.), .12)) { crushed.push_back((int)i); break; } }
            const dvec3 x = com + rotInv(qf, D), nv = rotInv(qf, n), rx = cross(x - com, nv); const double me = 1 / (1 / mass + dot(rx, Iinv * rx)), N = clampv(me * wc * wc * minv(pen, .3) - 1.1 * me * wc * vn, 0., me * 60 * wc); dvec3 vt = vp - n * vn; const double st = length(vt), fr = minv(.5 * N, .3 * me * st / h); push(p, x, rotInv(qf, n * N - (st > 1e-6 ? vt * (fr / st) : dvec3(0)))); } if (lejos < -.3) p.palo = false; }
    const int nh = (int)hits.size(); const double na = maxv(1., nh * .5);
    for (auto& t : hits) {
        Contact& c = *t.c; VPart& p = parts[(size_t)c.part]; const dvec3 x = t.x, d = x - com, D = t.D, P = t.P, nn = t.nn; const double pen = t.pen, mu = t.mu, str = t.str, kl = t.kl; dvec3 vp = vf + cross(wf, D); double vn = dot(vp, nn);
        if (!c.on) { c.on = true; c.anchor = P; double vi = -vn; if (vi > .25) emit(e, Ev::Touch, c.part, vi); double f = std::pow(clampv(p.dry / maxv(p.m, 1e-9), .02, 1.), .12), tol = p.def->imp * f; if (c.kind == 1 && p.dep > .8) tol = maxv(tol, std::sqrt(2 * str * 9.81 * 4)); if (c.kind == 3 && p.dep > .8) tol = p.def->xn("absorbe", 20); if (vi > tol) { crushed.push_back(c.part); continue; } }
        dvec3 nv = rotInv(qf, nn), rx = cross(d, nv); double me = 1 / (1 / mass + dot(rx, Iinv * rx)), k = me * wc * wc / na, cd = 2 * .55 * std::sqrt(k * me / na); if (c.kind == 1 && kl > 0) { c.press = pen; if (pen > str * 1.05) { k = kl + me * wc * wc * .3; if (pen > str * 1.6) { cuts.push_back(c.part); why.push_back("pata vencida"); } } else k = minv(kl, k * 2); cd = 1.3 * std::sqrt(k * me); cd = minv(cd, .5 * me / h); } else if (c.kind == 2) { double ks = mass * g / (nw * sag), lim = 2.2 * sag; cd = .9 * std::sqrt(ks * mass / nw); k = pen < lim ? ks : (ks * lim + k * (pen - lim)) / pen; c.press = pen; } else if (c.kind == 3 && p.dep > .5) { k *= .06; cd = .6 * std::sqrt(k * me); }
        double N = maxv(0., k * pen - cd * vn); N = minv(N, me * 60 * wc); dvec3 s = P - c.anchor; s = s - nn * dot(s, nn); dvec3 vt = vp - nn * vn; dvec3 e1 = anyPerp(nv), r1 = cross(d, e1), r2 = cross(d, cross(nv, e1)); double mt = 1 / (1 / mass + maxv(dot(r1, Iinv * r1), dot(r2, Iinv * r2))), kt = (c.kind == 1 && kl > 0 ? .5 : .75) * mt * wc * wc / na, ct = minv(1.1 * std::sqrt(kt * mt / na), .4 * mt / h);   // mt: masa que se siente al empujar de costado en ese punto; en un cohete alto es varias veces menor
        if (c.kind == 2 && !frena) { // rueda: motor a lo largo del rodado, sin deslizar de costado; cada una apunta segun el centro del giro
            double x0 = dot(D, adel), y0 = dot(D, dere), Rt = std::fabs(ctl.steer) > .02 ? batalla * .5 / std::tan(clampv(ctl.steer, -1., 1.) * giro) : 1e9; dvec3 fw = normalize(adel * (Rt - y0) + dere * x0) * (Rt > 0 ? 1. : -1.); fw = normalize(fw - nn * dot(fw, nn)); dvec3 ax = cross(fw, nn); double vf2 = dot(vt, fw), sl = dot(vt, ax), mm = mass / maxv(1, nh);
            const bool fre = ctl.brakes || (p.is(PT::RoverWheel) && p.want > .5); double Fd = fre ? -vf2 * mm * 4 : std::fabs(ctl.drive) > .02 && charge > 0 ? clampv((ctl.drive * p.k.vmax - vf2) * mm * 2.5, -mm * 2.2, mm * 2.2) : -vf2 * mm * .4 - (vf2 > 0 ? 1 : -1) * .03 * N; double pw = p.k.kw * 1000 / maxv(.25, std::fabs(vf2)); if (!fre && Fd * vf2 > 0) Fd = clampv(Fd, -pw, pw); double Fs = -sl * mm * minv(30., .4 / h), fm = std::hypot(Fd, Fs), mx = mu * N; if (fm > mx) { Fd *= mx / fm; Fs *= mx / fm; }
            c.spin += vf2 / maxv(.05, p.def->wheelR * p.D / p.def->d[2]) * h; c.anchor = P; push(p, x, rotInv(qf, nn * N + fw * Fd + ax * Fs)); continue; }
        dvec3 Ft = s * -kt - vt * ct; double fm = length(Ft), mx = mu * N; if (fm > mx) { Ft = fm > 0 ? Ft * (mx / fm) : Ft; c.anchor = P + Ft / maxv(kt, 1e-9); } push(p, x, rotInv(qf, nn * N + Ft));
    }
}

// ---------- Cargas internas ----------
void Vessel::loads(Env& e, double h) {
    size_t n = parts.size(); static thread_local std::vector<dvec3> S, K; S.assign(n, dvec3(0)); K.assign(n, dvec3(0)); double km = minv(1., h / .045); (void)e;
    for (size_t i = n; i-- > 0;) {
        VPart& p = parts[i]; dvec3 d = p.com - com, a = aFelt + cross(alp, d) + cross(w, cross(w, d)), f = p.F - a * p.m; S[i] += f; K[i] += cross(p.com, f) + p.M; if (p.parent < 0) continue;
        dvec3 J = -S[i], Mj = -(K[i] - cross(p.Jp, S[i])); double N = dot(J, p.Jn), sh = length(J - p.Jn * N), mb = length(Mj - p.Jn * dot(Mj, p.Jn)), to = std::fabs(dot(Mj, p.Jn)); double ax = N > 0 ? N / p.Ja : -N / p.Jt; if (N > 0 && !p.jside) { const VPart& U = parts[(size_t)p.Ju]; double liq = U.is(PT::Tank) ? U.ox + U.fu : 0; ax = maxv(N / p.JaL, (N - liq * clampv(dot(aFelt, U.rot * ZZ), 0., N / maxv(1e-9, liq))) / p.JaU); }   // el liquido apoya en la tapa de abajo: no carga la pared del tanque
        double x = ax + (p.jside ? mb / p.Jm * .8 + sh / (p.Ja * .9) : mb / p.Jm + sh / (p.Ja * .8)) + to / (p.Jm * 1.6);
        double tk = p.def->Tmax, hot = clampv((tk * 1.15 - p.T) / (tk * .5), .08, 1.); p.load += (x / hot - p.load) * km; if (p.load > 1 && !p.sep) { cuts.push_back((int)i); why.push_back(p.jside ? "se arranco del costado" : N > 0 ? (mb / p.Jm > N / p.Ja ? "se quebro por flexion" : "se aplasto por la carga") : "se arranco por traccion"); p.load = 0; }
        S[(size_t)p.parent] += S[i]; K[(size_t)p.parent] += K[i];
    }
}

// ---------- Calor ----------
void Vessel::heatStep(Env& e, const AirState& A, const dvec3& u, double h) {
    double V = length(u), M = A.a > 0 ? V / A.a : 0, cp = A.R < 240 ? 900 : 1005, kS = A.R < 240 ? 1.9027e-4 : 1.7415e-4, rec = A.T + .89 * V * V / (2 * cp), St = A.rho > 1e-12 && V > 1 ? .575 * cfSkin(A.rho * V * maxv(len, .3) / maxv(A.mu, 1e-7), M, 1e-9) : 0, Tair = A.rho > 1e-7 ? A.T : 250; bool hot = A.rho > 1e-9 && V > 200, tail = u.z < 0; double sa = V > 1 ? std::hypot(u.x, u.y) / V : 0; bool wake = false; if (hot && tail) { double z = 1e9; for (auto& p : parts) if (p.g.blunt && p.pos.z < z) { z = p.pos.z; wake = true; } }
    for (size_t i = 0; i < parts.size(); i++) {
        VPart& p = parts[i]; if (p.shield && std::fabs(p.T - Tair) < 1) continue; const Geo& g = p.g; const PartPhys& ph = p.ph; double P = 0, Sr = maxv(1e-4, ph.wet), T = p.T, hw = saturate((rec - T) / maxv(1., rec - 300)), C = maxv(ph.cap + (p.is(PT::Tank) ? 200 : p.def->m <= 0 || p.is(PT::Engine) || p.is(PT::Panel) || p.is(PT::Fin) ? 0 : p.ph.lateral ? 320 : 130) * (p.is(PT::Tank) ? p.ox + p.fu : p.dry), 1.);   // el liquido y el equipo de adentro tambien absorben
        if (hot && !p.shield && g.kind) {
            double st = St * A.rho * V * cp * (rec - T); if (g.kind == 1) { double Af = tail ? g.Eb : g.nose ? g.A : g.Et; P += heatStag(kS, A.rho, tail && !g.blunt ? maxv(p.D * .5, .05) : g.rn, V) * hw * Af * (g.nose && !tail ? .30 : .60); double cr = heatStag(kS, A.rho, p.D * .5, V * sa) * hw * .32; double wk = wake && !p.is(PT::Shield) ? .05 + saturate((sa - .35) * 2) : 1; P += (g.Sw > 0 ? g.Sw : ph.wet) * (maxv(0., st) * (1 - .4 * sa) + cr) * wk; }
            else if (g.kind == 2 || g.kind == 3) P += heatStag(kS, A.rho, maxv(g.rn, .004), V) * hw * (g.kind == 2 ? maxv(2 * g.rn, .004) * p.D : g.S * .18) + 2 * g.S * maxv(0., st) * .8; else { double Af = (std::fabs(u.x) * g.cda.x + std::fabs(u.y) * g.cda.y + std::fabs(u.z) * g.cda.z) / maxv(V, 1.); if (g.kind == 4) Af = g.S * (sa + .06); P += heatStag(kS, A.rho, maxv(g.rn, .02), V) * hw * Af * .55 * (wake ? .12 + sa : 1); }
        } else if (A.rho > 1e-7) P += (6 + 2.2e-3 * A.rho * V * cp) * Sr * (A.T - T);
        double em = p.def->Tmax > 1400 ? .85 : ph.mat ? maxv(.3, ph.mat->eps) : .6, G = em * 5.670374e-8 * Sr * (p.ph.lateral ? .6 : 1); double T4 = T * T * T * T, E4 = std::pow(Tair, 4.); P -= G * (T4 - E4); if (p.thrust > 0 && p.is(PT::Engine)) P += G * (std::pow(p.e.vac ? 1250. : 520., 4.) * p.thr);
        if (p.abl > 0) { double area = p.ph.lateral ? p.D * p.L : PI / 4 * p.D * p.D; C = area * 14e3; G = .85 * 5.67e-8 * area; double q0 = P; if (T > 1500) { double a = maxv(0., q0) * h * .72; double dm = minv(p.abl, a / 2.7e7); p.abl -= dm; P -= dm * 2.7e7 / h; p.burn = 1; } else p.burn = 0; if (p.abl <= 0) p.abl = 0; }
        else if (p.is(PT::Shield) && p.def->x["clase"].str() == "losetas") C = Sr * 9e3; p.T = clampv(T + h * P / (C + h * 4 * G * T * T * T + (A.rho > 1e-7 && !hot ? h * (6 + 2.2e-3 * A.rho * V * cp) * Sr : hot ? h * St * A.rho * V * cp * Sr : 0)), 3., 6000.);
        double lim = p.def->Tmax * (p.is(PT::Shield) && p.abl > 0 ? 1.3 : 1), piel = 0; if (hot && tail && !p.shield && p.is(PT::Capsule) && g.blunt && g.Eb > .5 * PI * ph.rb * ph.rb) piel = std::pow(heatStag(kS, A.rho, g.rn, V) / (.85 * 5.67e-8), .25); if (piel > 1050) { p.hurt += h * (piel / 1050 - 1) * .14; if (p.hurt > 1) { emit(e, Ev::Melt, (int)i, p.D, "se quemo"); crushed.push_back((int)i); p.hurt = 0; } } else if (p.T > lim) { p.hurt += h * (p.T / lim - 1) * 5 + h * .15; if (p.hurt > 1) { emit(e, Ev::Melt, (int)i, p.D, "se quemo"); crushed.push_back((int)i); p.hurt = 0; } } else if (p.hurt > 0 && !p.is(PT::Engine) && !p.is(PT::Fin)) p.hurt = maxv(0., p.hurt - h * .1);   // piel: temperatura de equilibrio de la base desnuda de una capsula sin escudo; se perfora mucho antes de que se caliente el resto
    }
}

// ---------- Piezas que se mueven, sensores y energia ----------
void Vessel::deploys(Env& e, double h) {
    double use = 0, gen = 0; bool can = controllable(); const u8 ahora = (u8)((ctl.gear ? 1 : 0) | (ctl.brakes ? 2 : 0) | (ctl.panels ? 4 : 0) | (ctl.lights ? 8 : 0)), giro = ahora ^ mandos; mandos = ahora;   // las perillas generales mandan cuando cambian; despues cada pieza se puede mover sola
    auto perilla = [&](VPart& p, u8 b) { if (giro & b) p.want = ahora & b ? 1 : 0; };
    for (size_t i = 0; i < parts.size(); i++) {
        VPart& p = parts[i]; const PartDef& d = *p.def; double sp = .3; bool calla = false; switch (d.type) {
        case PT::Leg: perilla(p, 1); sp = d.level >= 4 ? .4 : .55; break; case PT::GridFin: if (giro & 3) p.want = ahora & 3 ? 1 : 0; sp = .5; break; case PT::AirBrake: perilla(p, 2); sp = 1.5; break; case PT::Panel: case PT::Radiator: perilla(p, 4); sp = .12; break; case PT::Antenna: perilla(p, 4); sp = .2; break; case PT::Airbag: sp = 1.2; break; case PT::Flap: sp = 0; break; case PT::Light: perilla(p, 8); sp = 12; calla = true; break; case PT::RoverWheel: sp = 0; break; case PT::Struct: sp = d.xn("brazo") > 0 ? .04 : 0; break;
        case PT::Shield: if (p.want > .5 && p.dep < 1 && d.x["clase"].str() == "inflable") sp = .1; break; case PT::Habitat: sp = d.xn("infla") > 0 ? .02 : 0; break;
        case PT::Satellite: sp = .05; if (p.want < .5 && !p.armed && p.parent < 0 && !p.dead && fl.press < 20 && (p.hold += h) > 5) { p.armed = true; p.want = 1; } if (e.solar > 0) gen += p.k.w * p.dep * e.solar / 1361; break;   // suelto en el espacio, abre los paneles solo
        case PT::Chute: continue;
        case PT::Timer: if (t0 >= 0 && !p.armed && e.t - t0 >= (p.cfg.delay >= 0 ? p.cfg.delay : 4)) { p.armed = true; for (auto& c : parts) if (c.is(PT::Chute) && c.want < .5 && !c.dead) c.want = 1; emit(e, Ev::Info, (int)i, 0, "temporizador"); } break;
        case PT::Sensor: if (d.xn("dispara") > 0 && t0 >= 0 && e.t - t0 > 1) { for (auto& c : parts) if (c.is(PT::Chute) && c.want < .5 && !c.dead) { bool main = c.cfg.deployAlt > 0; if (!main && fl.vs < -.5) c.want = 1; if (main && fl.vs < 0 && fl.agl < c.cfg.deployAlt) c.want = 1; } } break; default: break; }
        if (sp > 0 && p.dep != p.want) { double a = p.dep; p.dep = p.want > p.dep ? minv(p.want, p.dep + sp * h) : maxv(p.want, p.dep - sp * h); if (!calla && (a == 0 || p.dep == p.want)) emit(e, Ev::Deploy, (int)i, p.D); }
        const double kw = p.k.w; if (d.type == PT::Command || d.type == PT::Sensor || d.type == PT::Wheel) use += p.off ? 0 : kw * (d.type == PT::Wheel ? .3 : 1); else if (d.type == PT::Capsule || d.type == PT::Module) use += .15 * d.xn("trip"); else if (d.type == PT::RoverWheel || d.type == PT::Rover) use += (d.type == PT::Rover ? kw : 0) + p.k.kw * maxv(1., (double)d.wheels.size()) * std::fabs(ctl.drive) * (nTouch ? .6 : 0); else if (d.type == PT::Light) use += kw * p.dep; else if (d.type == PT::Generator && !p.off) gen += p.k.kgkwh > 0 ? (charge < .98 * chargeMax || use > gen ? kw * drawProp((int)i, propId(d.x["prop"].str()), p.k.kgkwh * kw * h / 3600) : 0) : kw;
        if (d.type == PT::Panel && e.solar > 0 && length2(e.sun) > .5) { dvec3 s = rotInv(q, e.sun); double A = p.k.wide * (p.k.abre ? p.dep : 1), c = p.k.abre ? std::sqrt(maxv(0., 1 - sqr(dot(s, p.rot * XX)))) : maxv(0., dot(s, p.rot * XX)); gen += p.k.efi * A * .85 * e.solar * c / 1000; }
    }
    if (can) use += ctl.lights ? .1 : 0; double kwh = charge + (gen - use) * h / 3600; if (rest) plant(e, h, kwh); charge = clampv(kwh, 0., chargeMax);
}
// Planta de combustible: con hielo perforado (y el CO2 del aire, si hay) llena los tanques conectados. Marte y la Tierra dan metano y oxigeno; Luna y Mercurio, hidrogeno y oxigeno.
void Vessel::plant(Env& e, double h, double& kwh) {
    double hielo = 0, kw = 0; for (auto& p : parts) if (p.is(PT::Drill) && p.dep > .95 && !p.off) { double k = p.L / p.def->l[2]; hielo += p.def->xn("kgdia") * k / 86400; kw += p.def->xn("kw") * k; } if (hielo <= 0 || body == VENUS) return; bool hizo = false;
    for (size_t i = 0; i < parts.size(); i++) { VPart& p = parts[i]; if (!p.is(PT::Isru) || p.want < .5 || p.off) continue; double k = sqr(p.D / p.def->d[2]); int pr = body == MARS || body == EARTH ? P_CH4LOX : P_LH2LOX; double ren = pr == P_CH4LOX ? 2.2 : 1, sale = minv(p.def->xn("kgdia") * k / 86400, hielo * ren), P = kw + p.def->xn("kw") * k * sale / maxv(1e-12, p.def->xn("kgdia") * k / 86400), dt = h; if (P * h / 3600 > kwh) dt = maxv(0., kwh) * 3600 / maxv(1e-9, P); if (dt <= 0 || sale <= 0) continue;
        double m = sale * dt, of = propInfo(pr).of, wo = of / (1 + of), puso = 0; for (auto& T : parts) { if (!T.is(PT::Tank) || T.ph.propId != pr || m <= 1e-12) continue; double a = minv(m * wo, T.ph.ox.cap - T.ox), b = minv(m * (1 - wo), T.ph.fu.cap - T.fu), f = clampv(minv(a / (m * wo), b / (m * (1 - wo))), 0., 1.); T.ox += m * wo * f; T.fu += m * (1 - wo) * f; puso += m * f; m *= 1 - f; } if (puso > 0) { kwh -= P * dt / 3600 * puso / (sale * dt); p.slow = 1; hizo = true; } else p.slow = 0; }
    if (hizo) massProps(false); (void)e;
}

} // namespace ig
