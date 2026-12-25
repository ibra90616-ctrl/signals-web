// Provisional: definiciones debiles hasta que el mundo sepa guardarse solo.
#include "sim/world.h"
#include "sim/autopilot.h"
namespace ig {
__attribute__((weak)) Json World::save() const { return Json::object(); }
__attribute__((weak)) bool World::load(const Json&, std::string*) { return false; }
}
