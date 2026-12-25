// Ignis — textos y datos de las piezas para mostrar en pantalla.
#pragma once
#include "gfx/ui.h"
#include "sim/parts.h"
namespace ig {
struct TypeInfo { const char *icon, *es, *en, *des, *den; };
const TypeInfo& typeInfo(PT t); const char* cycleName(Cycle c); std::string moneyStr(double c); std::string sizeStr(double m); std::string kwStr(double kw);
using Rows = std::vector<std::pair<std::string, std::string>>;
void partRows(const PartDef& d, double D, double L, double D2, const PartCfg& c, Rows& r);
}
