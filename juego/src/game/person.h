// Ignis — personas articuladas: esqueleto simple de piezas rigidas (modelos de Blender) y poses calculadas al vuelo.
#pragma once
#include "gfx/render.h"

namespace ig {

// Angulos en radianes. i = 0 izquierda, 1 derecha. Positivo = hacia adelante (+Y de la persona); en rodilla, hacia atras. ab: hacia afuera.
struct PersonPose {
    double lean = 0, side = 0, twist = 0, headYaw = 0, headPitch = 0, hip[2]{}, hipAb[2]{}, knee[2]{}, ankle[2]{}, arm[2]{}, armAb[2]{.09, .09}, elbow[2]{.18, .18}, wrist[2]{}, rise = NAN; bool puno[2]{false, false}; dquat mano[2];   // puno: la mano va cerrada (malla <modelo>__puno_i/_d) y girada como dice mano, en los ejes de la persona (ver agarra). rise: altura de la cadera; NAN = apoyar el pie mas bajo
    static PersonPose mix(const PersonPose& a, const PersonPose& b, double k);
};
PersonPose poseStand(double t);                                                     // quieto, respirando
PersonPose poseTalk(double t, double k, u32 seed);                                  // hablando: k = cuanto gesticula (0 callado .. 1 en plena frase)
PersonPose poseWalk(double phase, double speed, double g, bool suit);               // phase: 0..1 = dos pasos
PersonPose poseJump(double vz);
PersonPose poseFloat(double t, const dvec3& push);                                  // sin peso; push: hacia donde empuja la mochila
PersonPose poseSit();
double stepLength(double speed, double g);
dvec3 personHip(const char* model);                                                 // de la cadera (el origen de la persona sentada, con rise = 0) a los ojos, derecha
void manosEn(const char* model, PersonPose& s, const dvec3 en[2], const bool va[2]);   // dobla los brazos para que las manos (0 izquierda, 1 derecha) lleguen a esos puntos. En los ejes de la persona, desde la cadera (para poses con rise = 0)
void agarra(const char* model, PersonPose& s, const dvec3 en[2], const dvec3 al[2], const bool va[2]);   // lo mismo, pero cerrando la mano sobre un aro o un palo: en = por donde pasa su eje, al = hacia donde apunta el pulgar a lo largo de el
double personHeight(const char* model);                                             // altura de los ojos sobre el piso (0 si falta el modelo)
bool drawPerson(Renderer& R, const char* model, const dvec3& feet, const dquat& q, const PersonPose& s, u64 key, bool head = true, float wear = .35f, double size = 1);   // ejes de la persona: +Y adelante, +X derecha, +Z arriba
bool personMeshes(std::vector<MeshDraw>& out, const char* model, const dvec3& feet, const dquat& q, const PersonPose& s, u64 key, bool head = true, float wear = .35f, double size = 1);

} // namespace ig
