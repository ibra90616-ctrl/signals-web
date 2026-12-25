#include "game/walker.h"
namespace ig {
struct Walker::Impl { App& A; World& W; BodyId b = EARTH; dvec3 p; };
Walker::Walker(App& a, World& w) : i_(new Impl{a, w, EARTH, {}}) {} Walker::~Walker() = default;
bool Walker::leave(Vessel&, std::string* why) { if (why) *why = "todavia no"; return false; } void Walker::spawn(BodyId, const dvec3&, double, bool) {} void Walker::remove() { on = false; } void Walker::update(double) {} bool Walker::camera(View&, const dquat&) const { return false; } void Walker::draw(Renderer&, const dquat&) {} void Walker::ui() {}
BodyId Walker::body() const { return i_->b; } dvec3 Walker::fixedPos() const { return i_->p; } dvec3 Walker::fixedVel() const { return {}; }
}
