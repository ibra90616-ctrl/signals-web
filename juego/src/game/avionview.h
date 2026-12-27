// Ignis — dibujo de un avion: cuerpo, alerones, flaps, timon, elevador, helice (palas o disco borroso), patas, ruedas, agujas, luces y quien vuela. Si se rompe un ala o la cola, el modelo se corta ahi y el pedazo cae.
#pragma once
#include "game/restos.h"
#include "sim/avion.h"

namespace ig {

class AvionView : NoCopy {
public:
    bool crea(const AvionD& d); bool ok() const { return cu_ != nullptr; } void repara();                                    // crea: falso si falta el modelo
    struct Ver { bool adentro = false, noche = false; const char* quien = nullptr; double t = 0; float dia = 0; /* cuanta luz de dia hay afuera, de 0 a 1: la que entra por los vidrios y llega al tablero */ };
    void paso(double dt, const Avion& a, const std::vector<Golpe>& g, Restos& r); void draw(Renderer& R, const Avion& a, const Ver& v);
    Skin pintura; float brillo_ = 1; double mugre = 0, abre[2] = {0, 0};                                                      // abre: cuanto se quiere abierta cada puerta (0..1): derecha, izquierda
    const dvec3& ojoL() const { return ojo_; } dvec3 ojo(const Avion& a) const { return a.en(ojo_); } dvec3 puerta(const Avion& a, int lado) const;   // donde se para quien sube: 0 derecha, 1 izquierda
    struct Suceso { u8 que; /* 1 parte que se cae, 2 puerta que se abre, 3 puerta que se cierra */ dvec3 p; int k; }; std::vector<Suceso> sucesos;
private:
    enum Pi { FLAP_D, FLAP_I, ALE_D, ALE_I, ELEV, TIMON, NARIZ, PU_D, PU_I, VOL_I, VOL_D, ACEL, HOR, P_N }; enum { A_VEL, A_ALT, A_ALT2, A_VERT, A_RPM, A_RUM, A_N }; enum { L_NAVI, L_NAVD, L_COLA, L_BALIZA, L_DEST, L_ATER, L_N };
    struct Parte { const Mesh* m = nullptr; dvec3 p, ej{0, 0, 1}; double ang = 0; }; Parte pa_[P_N], ag_[A_N], he_[4], bru_; double brA_ = 0, brV_ = 0; bool brYa_ = false; /* la rosa de la brujula flota: llega tarde y se hamaca */ const Mesh *cu_ = nullptr, *lu_[L_N]{}, *ru_[4]{}; int cubo_ = -1, palas_ = -1, trozo_[4] = {-1, -1, -1, -1} /* cuerpo, ala derecha, ala izquierda, cola */; size_t nH_ = 0;
    dvec3 rue_[4], ojo_, naP_, naE_; const AvionD* d_ = nullptr; bool roto_ = false, suelto_[3] = {false, false, false}, ruRota_[4] = {false, false, false, false}; double lP_[3] = {0, 0, 0}, vH_ = 0, dt_ = 0;
    void pon(MeshDraw& d, const Avion& a, int malla, const dvec3& p, const dquat& q, u64 k) const; int bollos(Renderer& R, const Avion& a, const Mesh& m, const dvec3& p, const dquat& q, u8& n) const; void parte(); void corta();
};

} // namespace ig
