#include "game/map.h"
namespace ig {
struct MapView::Impl { App& A; World& W; Autopilot& ap; Nav& nav; };
MapView::MapView(App& a, World& w, Autopilot& ap, Nav& n) : i_(new Impl{a, w, ap, n}) {} MapView::~MapView() = default;
void MapView::open() {} void MapView::close() {} void MapView::update(double) {} void MapView::frame(FrameDesc&) {} void MapView::ui() {} bool MapView::back() { return false; }
}
