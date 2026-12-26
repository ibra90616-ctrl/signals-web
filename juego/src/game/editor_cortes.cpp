// Ignis — taller, cortar: un aro en cada lugar donde el cohete se puede separar. Un clic pone el separador justo o lo saca; lo que se va se corre y se pinta para que se vea antes de volar.
#include "game/editor.h"

namespace ig {
using facil::Corte;

const std::vector<Corte>& Editor::cuts() {
    if (cutV_ != ver_) { cutV_ = ver_; cuts_ = facil::cortes(c); cutLack_ = 0; for (auto& k : cuts_) cutLack_ += k.falta; cutH_ = -1; } return cuts_;
}
void Editor::cutMode(bool on) {
    if (on == cutOn_) return; if (holding) cancel(); painting = false; prevOn_ = false; cutOn_ = on; cutH_ = -1; A.sound(on ? Snd::UiOpen : Snd::UiBack); if (on) fit();
}
// Que dice la tecla en esa etapa: "suelta los 2 boosters y enciende 1 motor".
const std::vector<std::array<std::string, 2>>& Editor::words() {
    if (wordV_ != ver_) { wordV_ = ver_; words_.clear(); if (!c.parts.empty()) { const Vessel v = Vessel::fromCraft(c); for (int s = 1; s <= v.stages; s++) words_.push_back(stageWords(v, s)); } } return words_;
}
std::string Editor::word(int s) { const auto& w = words(); return s >= 1 && s <= (int)w.size() ? T(w[(size_t)s - 1][0].c_str(), w[(size_t)s - 1][1].c_str()) : std::string(); }

void Editor::cutDo(int i) {
    const auto& ks = cuts(); if (i < 0 || i >= (int)ks.size()) return; const Corte k = ks[(size_t)i]; const bool saca = k.puesto; const int s = sel;
    if (!easyDo(0, saca ? 1 : 2, [&](Craft& q) { return facil::corta(q, k, have()); })) return; if (saca) { sel = c.index(s) >= 0 ? s : 0; A.sound(Snd::PartDelete); }
}
void Editor::cutAll() {
    easyDo(0, 2, [&](Craft& k) { const int n = facil::cortaFaltan(k, have()); facil::Hecho h; h.ok = n > 0; h.es = n > 1 ? strf("Puse los %d separadores que faltaban", n) : n ? "Puse el separador que faltaba" : "No pude poner el separador que falta."; h.en = n > 1 ? strf("Added the %d missing separators", n) : n ? "Added the missing separator" : "I couldn't add the missing separator."; return h; });
}
// En "Todas las piezas": al encastrar algo que deja dos etapas pegadas, el separador aparece solo. Se puede apagar, y Ctrl+Z lo saca.
void Editor::cutAuto(const std::vector<Corte>& antes) {
    if (!A.set.autoSep || easy()) return; auto era = [&](const Corte& k) { for (auto& a : antes) if (a.falta && !a.abajo.empty() && !k.abajo.empty() && a.abajo[0] == k.abajo[0] && a.arriba[0] == k.arriba[0]) return true; return false; }; int n = 0;
    for (int g = 0; g < 6; g++) { bool hizo = false; const std::vector<Corte> ks = cuts(); for (auto& k : ks) if (k.falta && !era(k)) { const int s = sel; if (!easyDo(0, 0, [&](Craft& q) { return facil::corta(q, k, have()); })) continue; sel = c.index(s) >= 0 ? s : sel; n++; hizo = true; break; } if (!hizo) break; }
    if (n) A.toast(n > 1 ? strf(T("Puse %d separadores solos (Ctrl+Z los saca)", "Added %d separators for you (Ctrl+Z removes them)"), n) : std::string(T("Puse el separador solo (Ctrl+Z lo saca)", "Added the separator for you (Ctrl+Z removes it)")), "scissors", th::ok, 4);
}
// Lo que se va con el corte apuntado se corre un poco hacia donde sale.
void Editor::cutStep(double dt) {
    std::unordered_map<int, dvec3> q; const auto& ks = cuts(); if (cutOn_ && cutH_ >= 0 && cutH_ < (int)ks.size()) { const Corte& k = ks[(size_t)cutH_]; dvec3 lo, hi; c.bounds(lo, hi); double R = 0; for (auto& p : c.parts) for (auto& x : k.cae) if (p.uid == x.first) R = maxv(R, p.D / 2); const double d = clampv(.06 * (hi.z - lo.z), .35 * R, 1.8 * R); for (auto& x : k.cae) q[x.first] = x.second * d; }
    const double a = 1 - std::exp(-dt * 10); for (auto& x : q) { auto& d = cutD_[x.first]; d = d + (x.second - d) * a; } for (auto it = cutD_.begin(); it != cutD_.end();) { if (!q.count(it->first)) { it->second = it->second * (1 - a); if (length(it->second) < 1e-4) { it = cutD_.erase(it); continue; } } ++it; }
}

// ---------- Aros y carteles ----------
static double lejos(vec2 p, vec2 a, vec2 b) { const vec2 d = b - a; const float l = dot(d, d), t = l > 0 ? clampv(dot(p - a, d) / l, 0.f, 1.f) : 0.f; return length(p - (a + d * t)); }
void Editor::cutOverlay() {
    Ui& u = Ui::get(); const auto& ks = cuts(); if (prevOn_) return; const bool libre = !u.wantMouse && !u.popupOpen() && !setts && !lib && !launch && !lab; const int n = (int)ks.size(), antes = cutH_; const double pul = .5 + .5 * std::sin(A.clock * 4.2);
    struct Trazo { std::vector<vec2> p; bool frente; }; struct Dib { std::vector<Trazo> t; vec2 a{-1e9f, 0}; bool hay = false; }; std::vector<Dib> ds2((size_t)n); int best = -1; double bd = 15;
    for (int i = 0; i < n; i++) { auto& d = ds2[(size_t)i]; for (auto& m : ks[(size_t)i].marcas) {
        if (m.L > 0) { const dvec3 e = m.eje * (m.L / 2); Trazo t; t.frente = true; vec2 a, b; if (!project(O + m.p - e, a) || !project(O + m.p + e, b)) continue; t.p = {a, b}; const vec2 h = (a + b) * .5f; if (h.x > d.a.x) d.a = h; d.hay = true; if (const double q = lejos(u.mouse, a, b); q < bd) bd = q, best = i; d.t.push_back(t); continue; }
        const dvec3 x = anyPerp(m.eje), y = cross(m.eje, x); const double R = m.R * 1.03; const int K = 56; Trazo t; vec2 pa; bool ha = false; for (int k = 0; k <= K; k++) {
            const double f = TAU * k / K; const dvec3 r = x * std::cos(f) + y * std::sin(f), w = O + m.p + r * R; vec2 s; const bool ok = project(w, s), fr = dot(r, view.pos - w) > 0; if (ok && s.x > d.a.x) d.a = s, d.hay = true; if (ok && ha) { const double q = lejos(u.mouse, pa, s) + (fr ? 0 : 3); if (q < bd) bd = q, best = i; }
            if (!ok) { if (t.p.size() > 1) d.t.push_back(t); t.p.clear(); } else { if (t.p.empty()) t.frente = fr; t.p.push_back(s); if (fr != t.frente) { if (t.p.size() > 1) d.t.push_back(t); t.p = {s}; t.frente = fr; } } pa = s; ha = ok; }
        if (t.p.size() > 1) d.t.push_back(t); } }
    // carteles al costado, ordenados por altura y sin pisarse
    dvec3 lo, hi; c.bounds(lo, hi); float rx = -1e9f; for (int k = 0; k < 8; k++) { vec2 s; if (project(O + dvec3(k & 1 ? hi.x : lo.x, k & 2 ? hi.y : lo.y, k & 4 ? hi.z : lo.z), s)) rx = maxv(rx, s.x); }
    struct Cartel { int i; float y, w; std::string s; }; std::vector<Cartel> cs; const float H = 32, SEP = 38, y0 = TOPH + GAP * 2 + 52, y1 = u.H - BOTH - GAP * 3 - 58 - H, xr = u.W - RW - GAP * 2 - 10; float wm = 0;
    for (int i = 0; i < n; i++) { const Corte& k = ks[(size_t)i]; if (!ds2[(size_t)i].hay || (!k.puesto && !k.falta && i != antes)) continue; Cartel q; q.i = i; q.y = ds2[(size_t)i].a.y - H / 2; q.s = T(k.es.c_str(), k.en.c_str()); if (k.falta) q.s += T(": falta separador", ": separator missing"); q.w = u.width(q.s, 16, Fnt::S) + 34 + 18; wm = maxv(wm, q.w); cs.push_back(q); }
    std::stable_sort(cs.begin(), cs.end(), [](const Cartel& a, const Cartel& b) { return a.y < b.y; }); for (size_t k = 0; k < cs.size(); k++) cs[k].y = maxv(cs[k].y, k ? cs[k - 1].y + SEP : y0); for (size_t k = cs.size(); k-- > 0;) cs[k].y = minv(cs[k].y, k + 1 < cs.size() ? cs[k + 1].y - SEP : y1); const float xl = clampv(rx + 46, GAP * 2 + LW + 10.f, xr - wm);
    if (libre) for (auto& q : cs) if (Rect{xl, q.y, q.w, H}.in(u.mouse)) best = q.i; if (!libre) best = -1; if (best != antes) { cutH_ = best; if (best >= 0) A.sound(Snd::UiHover, .5f); }
    auto color = [&](const Corte& k) { return k.falta ? th::bad : k.fijo ? rgb(0xd8b48c) : k.puesto ? th::acc : rgb(0xffffff); };
    for (int i = 0; i < n; i++) { const Corte& k = ks[(size_t)i]; const bool h = i == cutH_; const vec4 q = color(k); const float g = h ? 5.f : k.falta ? 3.f + 2.f * (float)pul : k.fijo ? 2.f : k.puesto ? 3.2f : 1.7f, al = h ? 1.f : k.falta ? .75f + .25f * (float)pul : k.puesto ? .92f : .6f;
        for (auto& t : ds2[(size_t)i].t) { const bool raya = !k.puesto && !k.falta && !h; const float a2 = t.frente ? al : al * .28f; if (t.frente && !raya) u.line(t.p, rgb(0x0c0f12, .55f * al), g + 3.f); if (!raya) u.line(t.p, fade(q, a2), t.frente ? g : g * .6f); else if (t.p.size() == 2) { const vec2 a = t.p[0], b = t.p[1], d = b - a; const float L = maxv(1.f, length(d)); const int m = maxv(1, (int)(L / 14)); for (int s = 0; s < m; s++) u.line(a + d * ((s + .15f) / m), a + d * ((s + .7f) / m), fade(q, a2), g); } else for (size_t s = 0; s + 1 < t.p.size(); s += 2) u.line(t.p[s], t.p[s + 1], fade(q, a2), g); } }
    for (auto& q : cs) { const Corte& k = ks[(size_t)q.i]; const bool h = q.i == cutH_; const vec4 col = color(k); const Rect r{xl, q.y, q.w, H}; const vec2 a = ds2[(size_t)q.i].a, b{xl, q.y + H / 2}; u.line({a, {minv(b.x - 14, maxv(a.x + 8, b.x - 30)), b.y}, b}, fade(col, h ? .95f : .5f), h ? 2.f : 1.3f); u.rect(r, h ? rgb(0x2b333c, .96f) : rgb(0x12161b, .88f), 6); u.border(r, fade(col, h ? 1.f : .6f), 6, h ? 2.f : 1.f);
        const Rect ic{r.x + 6, r.y + 5, 22, 22}; if (k.puesto && k.etapa > 0) { u.rect(ic, fade(col, .95f), 5); u.textIn(ic, std::to_string(k.etapa), 15, rgb(0x14100c), Fnt::CB, Al::C); } else u.icon(ic, k.falta ? "triangle-alert" : "scissors", col); u.textIn({r.x + 36, r.y, r.w - 40, r.h}, q.s, 16, h ? th::txt : lerp(th::dim, th::txt, .7f), Fnt::S); }
    if (libre && cutH_ >= 0 && u.in->mpressed[1]) cutDo(cutH_);
}

// ---------- Boton del taller y barra de la herramienta ----------
void Editor::cutBar() {
    if (A.set.build == 0 || c.parts.empty() || holding || lib || launch || lab) return; Ui& u = Ui::get(); const auto& ks = cuts(); if (ks.empty() && !cutOn_) return;
    { const std::string s = T("Separadores", "Separators"); const float w = 186; const Rect b{u.W - RW - GAP * 2 - w, GAP * 2 + TOPH, w, 42}; u.block(b); u.rect(b, rgb(0x14181d, .9f), 6); if (u.button(b, s, Btn::Normal, "scissors", cutOn_, true, 17)) cutMode(!cutOn_); u.tip(b, T("Elegí en qué lugares se separa el cohete (K)", "Choose where the rocket separates (K)")); if (cutLack_ > 0) { const vec2 p{b.x + 3, b.y + 4}; u.circle(p, 12, th::bad); u.textIn({p.x - 12, p.y - 12, 24, 24}, std::to_string(cutLack_), 14, rgb(0x1a0705), Fnt::CB, Al::C); } }
    if (!cutOn_) return; Rect r{GAP * 2 + LW, u.H - GAP * 2 - BOTH - 58, u.W - LW - RW - GAP * 4, 58}; u.panel(r); Rect q = r.pad(12, 9); if (u.button(q.right(92, 10), T("Listo", "Done"), cutLack_ ? Btn::Normal : Btn::Main, "check", false, true, 16)) { cutMode(false); return; }
    if (cutLack_ > 0) { const std::string s = cutLack_ > 1 ? strf(T("Poner los %d que faltan", "Add the %d missing"), cutLack_) : T("Poner el que falta", "Add the missing one"); if (u.button(q.right(u.width(s, 16, Fnt::S) + 62, 12), s, Btn::Main, "sparkles", false, true, 16)) { cutAll(); return; } }
    else if (!ks.empty()) { const std::string s = T("No falta ninguno", "None missing"); const Rect k = q.right(u.width(s, 15, Fnt::M) + 34, 12); u.icon({k.x, k.y + 10, 20, 20}, "circle-check", th::ok); u.textIn({k.x + 28, k.y, k.w, k.h}, s, 15, th::ok, Fnt::M); }
    std::string s; if (cutH_ >= 0 && cutH_ < (int)ks.size()) { const Corte& k = ks[(size_t)cutH_]; const std::string nm = T(k.es.c_str(), k.en.c_str()), w = word(k.etapa); const std::string et = k.etapa > 0 ? strf(T("Etapa %d", "Stage %d"), k.etapa) + (w.empty() ? "" : ": " + w) + ". " : ""; s = k.fijo ? et + T("Ya trae su propio mecanismo: no necesita separador.", "It has its own mechanism: no separator needed.") : k.puesto ? et + T("Clic para sacar el separador.", "Click to remove the separator.") : k.falta ? nm + T(": está pegado y así no se suelta. Clic para poner el separador.", ": it's glued and won't release. Click to add the separator.") : std::string(T("Clic para cortar acá: lo pintado se va a separar.", "Click to cut here: the painted part will separate.")); }
    else s = ks.empty() ? T("Todavía no hay dónde cortar: poné primero motores y tanques.", "Nowhere to cut yet: add engines and tanks first.") : T("Tocá un aro para poner o sacar el separador. Lo que se corre y se pinta es lo que se va.", "Click a ring to add or remove the separator. Whatever moves and lights up is what leaves.");
    const float hh = u.wrap(q, s, 16, th::txt, Fnt::M, 1.2f, false); u.wrap({q.x, q.y + maxv(0.f, (q.h - hh) / 2), q.w, q.h}, s, 16, th::txt, Fnt::M, 1.2f);
}
// Entrada a la herramienta desde las listas de piezas.
void Editor::cutRow(Rect b) {
    Ui& u = Ui::get(); const bool hay = !cuts().empty(), h = hay && u.hover(b); u.rect(b, cutOn_ ? rgb(0x45280f) : h ? th::over : th::box, 7); u.border(b, hay ? (h || cutOn_ ? th::acc : fade(th::acc, .55f)) : th::line, 7); u.icon({b.x + 14, b.y + b.h / 2 - 15, 30, 30}, "scissors", hay ? th::acc : th::faint); u.textIn({b.x + 58, b.y + 8, b.w - 66, 24}, T("Cortar acá", "Cut here"), 18, hay ? th::txt : th::faint, Fnt::S);
    u.wrap({b.x + 58, b.y + 33, b.w - 66, 40}, hay ? T("Tocá un aro del cohete y se pone solo el separador justo.", "Click a ring on the rocket and the right separator goes in by itself.") : T("Primero armá las etapas: después elegís dónde se separan.", "Build the stages first, then choose where they separate."), 13.5f, hay ? th::dim : th::faint, Fnt::R, 1.22f); if (hay && u.click(b)) cutMode(!cutOn_);
}

} // namespace ig
