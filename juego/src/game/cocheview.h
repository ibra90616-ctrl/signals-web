// Ignis — dibujo de un auto: cuerpo, puertas, capot, paragolpes, vidrios, ruedas, volante, agujas, luces y quien maneja. Lo que se golpea se abolla, cuelga y se cae.
#pragma once
#include "game/restos.h"
#include "sim/coche.h"

namespace ig {

class CocheView : NoCopy {
public:
    bool crea(const CocheD& d); bool ok() const { return cu_ != nullptr; } void repara();                         // crea: falso si falta el modelo
    struct Ver { bool adentro = false, noche = false; const char* quien = nullptr /* modelo de quien maneja */; double t = 0; bool acomp = false; float dia = 0; /* claridad de afuera, de 0 a 1 */ const dvec3* casa = nullptr; /* de donde es el auto: decide como es la patente */ };
    void paso(double dt, const Coche& c, const std::vector<Golpe>& g, Restos& r); void draw(Renderer& R, const Coche& c, const Ver& v);
    Skin pintura; float brillo_ = 1; double mugre = 0; double abre[5] = {0, 0, 0, 0, 0};                                           // abre: cuanto se quiere abierta cada puerta (0..1): adelante derecha, izquierda, atras derecha, izquierda; baul
    dvec3 ojo(const Coche& c) const { return c.en(ojo_); } const dvec3& ojoL() const { return ojo_; } dvec3 puerta(const Coche& c, int lado) const;   // donde se para quien sube: lado 0 derecha, 1 izquierda
    double abierta(int k) const { return pa_[k].ang; } bool rota(int k) const { return pa_[k].est == 2; }
    enum Pi { P_DD, P_DI, P_TD, P_TI, P_CAPO, P_BAUL, P_PARA_D, P_PARA_T, P_ESP_D, P_ESP_I, P_PARAB, P_LUNETA, P_N };
    struct Suceso { u8 que; /* 0 vidrio roto, 1 parte que se cae, 2 puerta que se abre, 3 puerta que se cierra */ dvec3 p; int k; }; std::vector<Suceso> sucesos; bool giroPrendido(const Coche& c) const { return (c.baliza || c.guino) && std::fmod(tG_, .74) < .40; }   // lo que paso en este cuadro, para el sonido y los pedacitos
private:
    struct Parte { const Mesh* m = nullptr; dvec3 p; dquat q; double ang = 0, va = 0; u8 est = 0 /* 0 sana, 1 colgando, 2 se cayo */; float raja = 0; vec3 raC; }; Parte pa_[P_N];
    const Mesh *cu_ = nullptr, *ru_[2]{} /* adelante, atras */, *pi_[2]{}, *al_[2]{} /* aletas moviles */, *vo_ = nullptr, *ag_ = nullptr, *agC_ = nullptr, *pt_ = nullptr /* pantalla con numeros */, *ci_[14]{} /* 0 a 9, R, N, D, guion */, *lu_[6]{}; dvec3 rue_[4], faro_[2], tras_[2], esc_, ojo_, voP_, agP_[2], alP_[2]; dquat voQ_, agQ_[2], alQ_[2], ptQ_; dvec3 ptP_; double velV_ = 0, tVel_ = 0, dt_ = 0; double voR_ = .178; bool hayV_ = false, hayA_[2]{false, false}, rota_[4]{false, false, false, false}; double giraV_ = 0, tG_ = 0, luz_[6]{}; const CocheD* d_ = nullptr; dvec3 vAnt_;
    struct Chapa { int en = -2; /* la parte que la lleva; -1 el cuerpo, -2 no tiene */ dvec3 p; dquat q; float k = 1; }; Chapa ch_[2]; /* patente: adelante y atras */ void chapas(Renderer& R, const Coche& c, const Ver& v, int parte, const dvec3& p, const dquat& q) const;
    void pon(MeshDraw& d, const Coche& c, const Mesh* m, const dvec3& p, const dquat& q, u64 k) const; int bollos(Renderer& R, const Coche& c, const Mesh& m, const dvec3& p, const dquat& q, u8& n) const; void suelta(int k, const Coche& c, Restos& r, const dvec3& dv);
};

} // namespace ig
