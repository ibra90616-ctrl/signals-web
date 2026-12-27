#include "gfx/fotoview.h"

namespace ig {

void FotoView::poll(bool wait) {
    Satelite& S = Satelite::get(); bool hay = false; for (int k = 0; k < Satelite::NIV; k++) { if (S.foto(k)) hay = true; else v_[k].capa = -1, v_[k].ver = 0; } if (!hay) { su_.k = -1; return; } const int N = FotoSat::N;
    if (!t_.id) { t_.createArray(N, N, Satelite::NIV + 1, GL_SRGB8_ALPHA8, Texture::mips(N)); t_.filter(GL_LINEAR_MIPMAP_LINEAR, GL_LINEAR); t_.wrap(GL_CLAMP_TO_EDGE); t_.aniso(gSoftGL ? 1 : 8); }
    for (int vuelta = 0; vuelta < 200; vuelta++) {
        if (su_.k >= 0 && S.foto(su_.k) != su_.f) su_.k = -1;   // mientras se subia llego otra mas nueva
        if (su_.k < 0) { for (int k : {2, 0, 1}) if (const FotoSat* f = S.foto(k); f && f->ver != v_[k].ver) { su_.k = k; su_.f = f; su_.fila = 0; su_.capa = 0; for (int i = 0; i < Satelite::NIV; i++) if (v_[i].capa == su_.capa) su_.capa++, i = -1; break; } if (su_.k < 0) return; }
        const FotoSat& f = *su_.f; if (su_.fila < N) { const int n = minv(wait ? N : 256, N - su_.fila); glTextureSubImage3D(t_.id, 0, 0, su_.fila, su_.capa, N, n, 1, GL_RGBA, GL_UNSIGNED_BYTE, &f.px[(size_t)su_.fila * N * 4]); su_.fila += n; }
        else { if (f.mip.empty()) glGenerateTextureMipmap(t_.id); else { int w = N / 2; for (size_t m = 0; m < f.mip.size() && w > 0; m++, w /= 2) glTextureSubImage3D(t_.id, (GLint)m + 1, 0, 0, su_.capa, w, w, 1, GL_RGBA, GL_UNSIGNED_BYTE, f.mip[m].data()); std::vector<std::vector<u8>>().swap(f.mip); }
            Ven& v = v_[su_.k]; v.ver = f.ver; v.capa = su_.capa; v.enu = f.enu; v.c = f.c; v.se = f.se; v.co = f.co; v.kx = f.kx; v.ky = f.ky; su_.k = -1; }
        if (!wait) return;
    }
}
void FotoView::bind(Shader& s, const dvec3& cam) const {
    vec4 u[Satelite::NIV * 5]; int n = 0; for (int k = Satelite::NIV - 1; k >= 0; k--) { const Ven& v = v_[k]; if (v.capa < 0 || !t_.id) continue; const dvec3 e[3] = {v.enu.c[0], v.enu.c[1], v.c}; for (int i = 0; i < 3; i++) u[n * 5 + i] = vec4(vec3(e[i]), (float)dot(cam, e[i])); u[n * 5 + 3] = {(float)v.se, (float)v.co, (float)v.kx, (float)v.ky}; u[n * 5 + 4] = {(float)v.capa, (float)k, 0, 0}; n++; }
    s.set("uNSat", n); if (n) { s.set("uSat", u, n * 5); t_.bind(52); }
}
void FotoView::destroy() { t_.destroy(); for (auto& v : v_) v = {}; su_.k = -1; }

} // namespace ig
