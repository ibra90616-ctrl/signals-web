// Guardado del universo: todo el estado que evoluciona, con ida y vuelta exacta (bit a bit). Lo que se deduce de las piezas se vuelve a calcular.
#include "sim/world.h"

namespace ig {

// Una sola funcion 'campos' por estructura sirve para escribir y para leer. Los valores nulos no se escriben.
struct Escribe {
    Json j = Json::object(); static constexpr bool lee = false;
    static Json num(double v) { if (std::isnan(v)) return Json("nan"); if (std::isinf(v)) return Json(v > 0 ? "inf" : "-inf"); if (v == 0 && std::signbit(v)) return Json("-0"); return Json(v); }
    void operator()(const char* k, const double& v) { if (v != 0 || std::signbit(v)) j.set(k, num(v)); }
    void operator()(const char* k, const float& v) { (*this)(k, (double)v); }
    template <class T> requires std::is_integral_v<T> void operator()(const char* k, const T& v) { if (v) j.set(k, Json((double)v)); }
    template <class T> requires std::is_enum_v<T> void operator()(const char* k, const T& v) { if ((int)v) j.set(k, Json((int)v)); }
    void operator()(const char* k, const std::string& v) { if (!v.empty()) j.set(k, Json(v)); }
    void operator()(const char* k, const dvec2& v) { if (v.x != 0 || v.y != 0) { Json a = Json::array(); a.push(num(v.x)); a.push(num(v.y)); j.set(k, a); } }
    void operator()(const char* k, const dvec3& v) { if (v.x != 0 || v.y != 0 || v.z != 0 || std::signbit(v.x) || std::signbit(v.y) || std::signbit(v.z)) { Json a = Json::array(); a.push(num(v.x)); a.push(num(v.y)); a.push(num(v.z)); j.set(k, a); } }
    void operator()(const char* k, const dquat& v) { if (v.x != 0 || v.y != 0 || v.z != 0 || v.w != 1) { Json a = Json::array(); a.push(num(v.x)); a.push(num(v.y)); a.push(num(v.z)); a.push(num(v.w)); j.set(k, a); } }
};
struct Lee {
    const Json& j; static constexpr bool lee = true;
    static double num(const Json& x) { if (x.type() == Json::Str) { const std::string& s = x.str(); return s == "nan" ? (double)NAN : s == "inf" ? HUGE_VAL : s == "-inf" ? -HUGE_VAL : s == "-0" ? -0. : 0.; } return x.num(); }
    void operator()(const char* k, double& v) { v = num(j[k]); }
    void operator()(const char* k, float& v) { v = (float)num(j[k]); }
    template <class T> requires std::is_integral_v<T> void operator()(const char* k, T& v) { v = (T)(i64)j[k].num(); }
    template <class T> requires std::is_enum_v<T> void operator()(const char* k, T& v) { v = (T)j[k].i(); }
    void operator()(const char* k, std::string& v) { v = j[k].str(); }
    void operator()(const char* k, dvec2& v) { const Json& a = j[k]; v = a.isNull() ? dvec2(0, 0) : dvec2(num(a[(size_t)0]), num(a[1])); }
    void operator()(const char* k, dvec3& v) { const Json& a = j[k]; v = a.isNull() ? dvec3(0) : dvec3(num(a[(size_t)0]), num(a[1]), num(a[2])); }
    void operator()(const char* k, dquat& v) { const Json& a = j[k]; v = a.isNull() ? dquat() : dquat(num(a[(size_t)0]), num(a[1]), num(a[2]), num(a[3])); }
};
static void put(const Escribe& e, Json& a) { a.push(e.j); }

template <class A> static void campos(A& a, Paint& p) { a("d", p.design); a("c0", p.c[0]); a("c1", p.c[1]); a("c2", p.c[2]); a("v", p.wear); a("h", p.soot); }
template <class A> static void campos(A& a, PartCfg& c) { a("prop", c.prop); a("lleno", c.fill); a("pres", c.press); a("pared", c.wall); a("emp", c.thr); a("cardan", c.gimbal); a("agua", c.water); a("bar", c.bar); a("abre", c.deployAlt); a("ret", c.delay); a("fza", c.force); a("masa", c.mass); a("cruza", c.crossfeed); a("inv", c.inv); a("pinta", c.paint); a("pc", c.pc); a("eps", c.eps); a("ciclo", c.cycle); a("nc", c.nc); a("trip", c.crew); a("ang", c.angle); }
template <class A> static void campos(A& a, Attach& t) { a("k", t.kind); a("pn", t.pn); a("cn", t.cn); a("z", t.z); a("az", t.az); a("tw", t.twist); a("fr", t.frac); a("off", t.off); a("gi", t.turn); }
template <class A> static void campos(A& a, Controls& c) { a("rot", c.rot); a("tra", c.trans); a("gas", c.thr); a("rcs", c.rcs); a("patas", c.gear); a("frenos", c.brakes); a("luces", c.lights); a("pan", c.panels); a("sas", c.sas); a("dir", c.dir); a("att", c.att); a("rol", c.rollTo); a("lado", c.side); a("ab", c.abort); a("mr", c.maxRate); a("mar", c.drive); a("vol", c.steer); a("agil", c.agil); a("giro", c.giro); }
template <class A> static void campos(A& a, Flight& f) { a("alt", f.alt); a("agl", f.agl); a("v", f.speed); a("vs", f.vs); a("hs", f.hs); a("vo", f.ospeed); a("ma", f.mach); a("q", f.q); a("aoa", f.aoa); a("g", f.gload); a("gx", f.gmax); a("qx", f.qmax); a("vx", f.vmax); a("ax", f.altmax); a("tx", f.tmax); a("twr", f.twr); a("F", f.thrust); a("rho", f.rho); a("p", f.press); a("T", f.heat); a("sue", f.ground); a("agu", f.water); a("lat", f.lat); a("lon", f.lon); a("pit", f.pitch); a("hea", f.heading); a("rol", f.roll); a("up", f.up); a("met", f.met); }
template <class A> static void campos(A& a, VPart& p) {
    a("u", p.uid); a("p", p.parent); a("e", p.stage); a("s", p.sym); a("gr", p.groups); a("pos", p.pos); a("rot", p.rot); a("D", p.D); a("L", p.L); a("D2", p.D2); a("dest", p.target); a("dp", p.tpos); a("seco", p.dry); a("ox", p.ox); a("fu", p.fu); a("T", p.T); a("abl", p.abl); a("abl0", p.abl0); a("dan", p.hurt); a("car", p.load); a("hol", p.soot); a("que", p.burn); a("act", p.active); a("muerta", p.dead); a("med", p.half); a("sal", p.popped); a("mid", p.halfId); a("slow", p.slow);
    a("es", p.es); a("thr", p.thr); a("ign", p.ign); a("tb", p.tb); a("F", p.thrust); a("md", p.mdot); a("ton", p.tOn); a("gim", p.gim); a("sep", p.sep); a("dep", p.dep); a("want", p.want); a("hold", p.hold); a("cdir", p.cdir); a("arm", p.armed); a("rota", p.torn); a("defl", p.defl); a("hw", p.hw); a("tgt", p.tgt); a("flip", p.flip); a("off", p.off); a("stby", p.stby); a("esp", p.mirror);
}
template <class A> static void campos(A& a, Vessel& v) {
    a("id", v.id); a("nombre", v.name); a("cuerpo", v.body); a("r", v.r); a("v", v.v); a("q", v.q); a("w", v.w); a("etapa", v.stage); a("etapas", v.stages); a("basura", v.debris); a("piso", v.been); a("t0", v.t0); a("costea", v.coast); a("sujeta", v.held); a("suelta", v.release); a("guia", v.rail); a("quieta", v.rest); a("rieles", v.onRails); a("pinP", v.pinP); a("railD", v.railD); a("pinQ", v.pinQ); a("railL", v.railL); a("railS", v.railS); a("railV", v.railV);
    a("kwh", v.charge); a("obj", v.target); a("hayObj", v.hasTarget); a("nodo", v.nodeDir); a("Fc", v.curThrust); a("acc", v.acc); a("alp", v.alp); a("lastU", v.lastU); a("trim", v.trim); a("aire", v.airD); a("mctl", v.mctl); a("wAero", v.wAero); a("asentado", v.settle); a("tRest", v.tRest); a("minGap", v.minGap); a("nStep", v.nStep); a("loadK", v.loadK); a("aFelt", v.aFelt); a("aInst", v.aInst); a("cpZ", v.cpZ); a("aut", v.authority); a("groundR", v.groundR); a("groundT", v.groundT); a("groundN", v.groundN); a("sleepT", v.sleepT); a("flatT", v.flatT); a("nTouch", v.nTouch); a("thrW", v.thrW); a("mandos", v.mandos); a("capt", v.capt); a("radio", v.radius); a("com", v.com); a("planA", v.plan.alt); a("planI", v.plan.inc); a("planR", v.plan.reserve);
    a("gcH", v.gc.h); a("gcN", v.gc.n); a("gcW", v.gc.water); a("gcB", v.gc.bottom); a("gcT", v.gcT); a("gcD", v.gcD);
}
template <class A> static void campos(A& a, WaterSys& w) { a("on", w.on); a("mw", w.mw); a("mair", w.mair); a("P", w.P); a("T", w.T); a("tubo", w.tube); }
template <class A> static void campos(A& a, Contact& c) { a("on", c.on); a("x", c.anchor); a("p", c.press); a("s", c.spin); }
template <class A> static void campos(A& a, Liga& l) { a("a", l.a); a("b", l.b); a("na", l.na); a("nb", l.nb); a("ia", l.ia); a("ib", l.ib); a("ta", l.ta); a("tb", l.tb); a("ra", l.ra); a("rb", l.rb); }
template <class T> static Json jde(const T& t) { Escribe e; campos(e, const_cast<T&>(t)); return e.j; }
template <class T> static void deJ(const Json& j, T& t) { Lee l{j}; campos(l, t); }
static Json enteros(const std::vector<int>& v) { Json a = Json::array(); for (int k : v) a.push(k); return a; }

Json World::save() const {
    Json j = Json::object(); j.set("version", 1); { Escribe e; e("t", t); e("viento", wx.wind); e("rumbo", wx.dir); e("foco", focus); e("fallas", failures); e("warp", warp); e("sig", next_); e("resto", acc_); e("cajasEn", boxBody); j.set("mundo", e.j); }
    Json V = Json::array(); for (auto& vp : vessels) {
        const Vessel& v = *vp; if (v.parts.empty()) continue; Json o = jde(v); o.set("ctl", jde(v.ctl)); o.set("fl", jde(v.fl)); if (v.ws.nozzle >= 0) o.set("agua", jde(v.ws)); Json P = Json::array(); for (auto& p : v.parts) { Json q = jde(p); q.set("id", p.def->id); q.set("a", jde(p.at)); q.set("c", jde(p.cfg)); q.set("t", jde(p.paint)); P.push(q); } o.set("piezas", P);
        Json C = Json::array(); bool toca = false; for (auto& c : v.touch) { Json q = jde(c); toca = toca || q.size(); C.push(q); } if (toca) o.set("contactos", C); Json R = Json::array(); bool hay = false; for (auto& r : v.rcs) { R.push(Escribe::num(r.on)); hay = hay || r.on != 0; } if (hay) o.set("chorros", R); if (!v.ligas.empty()) { Json L = Json::array(); for (auto& l : v.ligas) L.push(jde(l)); o.set("ligas", L); }
        if (!v.cuts.empty()) { o.set("cortes", enteros(v.cuts)); Json w = Json::array(); for (auto& s : v.why) w.push(s); o.set("por", w); } if (!v.booms.empty()) o.set("estallan", enteros(v.booms)); if (!v.crushed.empty()) o.set("aplastadas", enteros(v.crushed)); V.push(o); }
    j.set("naves", V);
    Json G = Json::array(); for (auto& g : props) { Escribe e; e("D", g.D); e("L", g.L); e("D2", g.D2); e("pos", g.pos); e("rot", g.rot); e("cuerpo", g.body); e.j.set("id", g.def->id); e.j.set("t", jde(g.paint)); put(e, G); } j.set("equipo", G); if (!planos.empty()) { Json N = Json::array(); for (auto& k : planos) { Escribe e; e("b", k.b); e("la", k.lat); e("lo", k.lon); e("r1", k.r1); e("r2", k.r2); e("h", k.h); put(e, N); } j.set("planos", N); }
    Json B = Json::array(); for (auto& b : boxes) { Escribe e; e("c", b.c); e("x", b.B.c[0]); e("y", b.B.c[1]); e("z", b.B.c[2]); e("h", b.h); e("mu", b.mu); put(e, B); } j.set("cajas", B);
    Json K = Json::array(); for (auto& k : towers) { Escribe e; e("id", k.id); e("cuerpo", k.body); e("o", k.o); e("x", k.B.c[0]); e("y", k.B.c[1]); e("z", k.B.c[2]); e("p0", k.piv[0]); e("p1", k.piv[1]); e("g0", k.yaw0[0]); e("g1", k.yaw0[1]); e("piso", k.floor); e("a0", k.arm[0]); e("a1", k.arm[1]); e("v0", k.av[0]); e("v1", k.av[1]); e("cierra", k.close); e("nave", k.who); put(e, K); } if (K.size()) j.set("torres", K);
    Json X = Json::array(); for (auto& b : pend_) { Escribe e; e("b", b.b); e("p", b.p); e("tnt", b.tnt); e("src", b.src); e("at", b.at); put(e, X); } j.set("ondas", X); Json S = Json::array(); for (auto& s : soft_) { Escribe e; e("a", s.a); e("b", s.b); e("ua", s.ua); e("ub", s.ub); e("t0", s.t0); put(e, S); } j.set("capturas", S);
    auto mapa = [](const std::unordered_map<u64, double>& m) { std::vector<std::pair<u64, double>> o(m.begin(), m.end()); std::sort(o.begin(), o.end()); Json a = Json::array(); for (auto& k : o) { Json q = Json::array(); q.push((double)(u32)(k.first >> 32)); q.push((double)(u32)k.first); q.push(Escribe::num(k.second)); a.push(q); } return a; }; j.set("aparte", mapa(apart_)); j.set("sinCaptura", mapa(nocap_)); return j;
}

bool World::load(const Json& j, std::string* err) {
    auto mal = [&](const std::string& s) { if (err) *err = s; return false; }; if (!j.isObj() || !j["naves"].isArr()) return mal("no es una partida"); if (j["version"].i() > 1) return mal("la partida es de una versión más nueva"); const Catalog& C = Catalog::get(); std::vector<std::unique_ptr<Vessel>> V; std::vector<GroundProp> G;
    for (const Json& o : j["naves"].arr()) {
        auto vp = std::make_unique<Vessel>(); Vessel& v = *vp; const size_t n = o["piezas"].size(); if (!n) continue; for (const Json& q : o["piezas"].arr()) {
            VPart p; p.def = C.find(q["id"].str()); if (!p.def) return mal("falta la pieza " + q["id"].str()); deJ(q, p); deJ(q["a"], p.at); deJ(q["c"], p.cfg); deJ(q["t"], p.paint); if (p.parent >= (int)n || !(p.D > 0) || !(p.L > 0)) return mal("pieza dañada: " + p.def->id); p.ph = partPhys(*p.def, p.D, p.L, p.D2, p.cfg); if (p.half) p.ph.com = {(p.halfId ? -.55 : .55) * p.D / 2, 0, p.L * .42}; p.specs(); v.parts.push_back(std::move(p)); }
        if (v.parts[0].parent >= 0) return mal("árbol de piezas dañado"); for (size_t i = 1; i < n; i++) if (v.parts[i].parent < 0 || v.parts[i].parent >= (int)i) return mal("árbol de piezas dañado");
        deJ(o, v); const bool quieta = v.rest; const double tr = v.tRest, kwh = v.charge, radio = v.radius; const dvec3 com = v.com; if (!std::isfinite(length2(v.r)) || !std::isfinite(length2(v.v)) || v.body < 0 || v.body >= BODY_COUNT) return mal("posición dañada"); deJ(o["ctl"], v.ctl); deJ(o["fl"], v.fl); v.rebuild(); v.massProps(false); v.com = com; v.rest = quieta; v.tRest = tr; v.charge = kwh; v.radius = radio; if (!o["agua"].isNull()) deJ(o["agua"], v.ws);
        const Json &c = o["contactos"], &r = o["chorros"]; if (c.size() == v.touch.size()) for (size_t i = 0; i < c.size(); i++) deJ(c[i], v.touch[i]); if (r.size() == v.rcs.size()) for (size_t i = 0; i < r.size(); i++) v.rcs[i].on = Lee::num(r[i]); for (const Json& l : o["ligas"].arr()) { Liga x; deJ(l, x); v.ligas.push_back(x); }
        auto lista = [&](const char* k, std::vector<int>& d) { for (const Json& x : o[k].arr()) if (x.i() >= 0 && x.i() < (int)n) d.push_back(x.i()); }; lista("cortes", v.cuts); lista("estallan", v.booms); lista("aplastadas", v.crushed); for (const Json& x : o["por"].arr()) v.why.push_back(x.str()); V.push_back(std::move(vp)); }
    for (const Json& o : j["equipo"].arr()) { GroundProp g; g.def = C.find(o["id"].str()); if (!g.def) continue; Lee l{o}; l("D", g.D); l("L", g.L); l("D2", g.D2); l("pos", g.pos); l("rot", g.rot); l("cuerpo", g.body); deJ(o["t"], g.paint); G.push_back(g); }
    clear(); vessels = std::move(V); props = std::move(G); { Lee l{j["mundo"]}; l("t", t); l("viento", wx.wind); l("rumbo", wx.dir); l("foco", focus); l("fallas", failures); l("warp", warp); l("sig", next_); l("resto", acc_); l("cajasEn", boxBody); } if (!(warp >= 1)) warp = 1; for (auto& v : vessels) next_ = maxv(next_, v->id + 1); paused = false;
    planos.clear(); for (const Json& o : j["planos"].arr()) { Plano k; Lee l{o}; l("b", k.b); l("la", k.lat); l("lo", k.lon); l("r1", k.r1); l("r2", k.r2); l("h", k.h); if (k.b >= 0 && k.b < BODY_COUNT && k.r1 > 0 && k.r2 > k.r1 && std::isfinite(k.h)) planos.push_back(k); } suelos();
    for (const Json& o : j["cajas"].arr()) { Collider b; Lee l{o}; l("c", b.c); l("x", b.B.c[0]); l("y", b.B.c[1]); l("z", b.B.c[2]); l("h", b.h); l("mu", b.mu); boxes.push_back(b); } if (j["torres"].isArr()) towers.clear(); for (const Json& o : j["torres"].arr()) { CatchTower k; Lee l{o}; l("id", k.id); l("cuerpo", k.body); l("o", k.o); l("x", k.B.c[0]); l("y", k.B.c[1]); l("z", k.B.c[2]); l("p0", k.piv[0]); l("p1", k.piv[1]); l("g0", k.yaw0[0]); l("g1", k.yaw0[1]); l("piso", k.floor); l("a0", k.arm[0]); l("a1", k.arm[1]); l("v0", k.av[0]); l("v1", k.av[1]); l("cierra", k.close); l("nave", k.who); towers.push_back(k); } for (const Json& o : j["ondas"].arr()) { Blast b; Lee l{o}; l("b", b.b); l("p", b.p); l("tnt", b.tnt); l("src", b.src); l("at", b.at); pend_.push_back(b); } for (const Json& o : j["capturas"].arr()) { Soft s; Lee l{o}; l("a", s.a); l("b", s.b); l("ua", s.ua); l("ub", s.ub); l("t0", s.t0); soft_.push_back(s); }
    auto mapa = [](const Json& a, std::unordered_map<u64, double>& m) { for (const Json& q : a.arr()) m[((u64)(u32)q[(size_t)0].num() << 32) | (u32)q[1].num()] = Lee::num(q[2]); }; mapa(j["aparte"], apart_); mapa(j["sinCaptura"], nocap_); return true;
}

} // namespace ig
