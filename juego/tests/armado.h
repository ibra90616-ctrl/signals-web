// Armado facil y cortes: lo que comparten sus pruebas (piezas por nombre, cuentas, y todo lo que un cohete bien armado cumple siempre).
#pragma once
#include "prueba.h"
#include "naves.h"
#include "sim/facil.h"
#include "sim/autopilot.h"
#include "sim/world.h"
#include <map>
using namespace ig;
namespace fa = ig::facil;

namespace {
[[maybe_unused]] const PartDef& D(const char* id) { static bool ya = Catalog::get().load(); (void)ya; const PartDef* d = Catalog::get().find(id); if (!d) { printf("    no existe %s\n", id); gFallos++; return Catalog::get().parts[0]; } return *d; }
[[maybe_unused]] bool ver() { static bool v = getenv("VER") != nullptr; return v; }
[[maybe_unused]] bool motor(const CraftPart& p) { return p.def->type == PT::Engine || p.def->type == PT::SolidS; }
[[maybe_unused]] void lista(const Craft& c) { for (auto& p : c.parts) printf("      %3d %-26s p%-3d k%d pn%d cn%d  D%.2f L%.2f D2 %.2f  z %.2f..%.2f xy %.2f %.2f  e%d s%d\n", p.uid, p.def->id.c_str(), p.parent >= 0 ? c.parts[(size_t)p.parent].uid : -1, (int)p.at.kind, p.at.pn, p.at.cn, p.D, p.L, p.D2, p.pos.z, (p.pos + p.rot * dvec3(0, 0, p.L)).z, p.pos.x, p.pos.y, p.stage, p.sym); }
[[maybe_unused]] int cuenta(const Craft& c, const char* id) { int n = 0; for (auto& p : c.parts) n += p.def->id == id; return n; }
[[maybe_unused]] int etapa(const Craft& c, const char* id) { for (auto& p : c.parts) if (p.def->id == id) return p.stage; return -1; }
// Todo lo que un cohete bien armado cumple siempre. Devuelve lo que esta mal, o vacio.
[[maybe_unused]] std::string mal(const Craft& c0) {
    Craft c = c0; c.layout(); std::string e; int raices = 0; std::map<int, int> u; for (auto& p : c.parts) { raices += p.parent < 0; if (u[p.uid]++) e += "uid repetido; "; if (p.parent >= (int)c.parts.size()) e += "padre que no existe; "; if (!(p.D > 0) || !(p.L > 0) || !std::isfinite(p.pos.z)) e += p.def->id + " sin medida; "; if (p.D > p.def->d[1] * 1.001 || p.D < p.def->d[0] * .999) e += p.def->id + strf(" D %.3f fuera de rango; ", p.D); if (p.def->type != PT::Strut && (p.L > p.def->l[1] * 1.001 || p.L < p.def->l[0] * .999)) e += p.def->id + strf(" L %.3f fuera de rango; ", p.L); if (p.def->type == PT::Strut && p.target < 0) e += "puntal suelto; "; }
    if (!c.parts.empty() && raices != 1) e += strf("%d raices; ", raices); auto caja = [&](const CraftPart& p) { double a = p.pos.z, b = (p.pos + p.rot * dvec3(0, 0, p.L)).z; return std::pair<double, double>(minv(a, b), maxv(a, b)); };
    for (size_t i = 0; i < c.parts.size(); i++) for (size_t k = i + 1; k < c.parts.size(); k++) { // cilindros que se pisan: motores entre si, boosters con el nucleo y entre si
        auto &a = c.parts[i], &b = c.parts[k]; auto grande = [&](const CraftPart& p) { return motor(p) || p.def->type == PT::Tank || (p.def->type == PT::SolidL && p.L > 1); }; if (!grande(a) || !grande(b)) continue; if (a.ph.lateral || b.ph.lateral || a.def->type == PT::Tube || b.def->type == PT::Tube) continue; auto A = caja(a), B = caja(b); if (A.second - .02 < B.first || B.second - .02 < A.first) continue; const double d = std::hypot(a.pos.x - b.pos.x, a.pos.y - b.pos.y), r = maxv(a.ph.rb, a.ph.rt) + maxv(b.ph.rb, b.ph.rt); const bool chico = a.def->rad == 2 || b.def->rad == 2 || a.at.kind == AK::Surface || b.at.kind == AK::Surface; if (chico) continue; if (d < r * .97) e += strf("%s y %s se pisan (%.2f < %.2f); ", a.def->id.c_str(), b.def->id.c_str(), d, r); }
    for (size_t i = 0; i < c.parts.size(); i++) if (c.parts[i].def->type == PT::Interstage) { auto I = caja(c.parts[i]); for (auto& p : c.parts) if (p.def->type == PT::Engine && p.at.kind == AK::Stack) { auto M = caja(p); if (M.second > I.first + .01 && M.second < I.second + maxv(1., p.L * .5) + 3 && std::hypot(p.pos.x, p.pos.y) < c.parts[i].D / 2 && M.second > I.second - .01 && M.first < I.first - .01) e += strf("%s asoma por debajo de la interetapa (%.2f < %.2f); ", p.def->id.c_str(), M.first, I.first); } }
    if (c.parts.empty()) return e; Craft r; std::string err; Json jj; Json::parse(c.save().dump(), jj); if (!r.load(jj, &err)) e += "no se puede leer lo guardado: " + err + "; "; else if (r.parts.size() != c.parts.size()) e += "al guardar se pierden piezas; "; else { r.layout(); for (auto& p : c.parts) { const int k = r.index(p.uid); if (k < 0 || length(r.parts[(size_t)k].pos - p.pos) > 1e-3) { e += "al guardar se mueve " + p.def->id + "; "; break; } } } return e;
}
[[maybe_unused]] void sano(const Craft& c, const std::string& que) { gChequeos++; const std::string e = mal(c); if (!e.empty()) { gFallos++; printf("    FALLO %s: %s\n", que.c_str(), e.substr(0, 700).c_str()); if (ver()) lista(c); } }
[[maybe_unused]] Craft base(double D0 = 3.7, double L0 = 20) { Craft c; c.parts.clear(); fa::pone(c, D("tanque_alli")); c.parts[0].D = D0; c.parts[0].L = L0; c.layout(); return c; }
}
