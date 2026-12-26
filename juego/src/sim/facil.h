// Ignis — armado facil: pone cada pieza donde va (placa de motores, separadores, interetapas, simetria, etapas) sin que haya que saber de encastres.
// Lo usan el taller y las pruebas; no dibuja nada. Las piezas se nombran por uid porque los indices cambian al agregar y sacar.
#pragma once
#include "sim/stats.h"

namespace ig::facil {

enum class Que : u8 { Punta, Cabina, Tanque, Motor, Booster, Aleta, Pata, Tela, Separador, Carga, Mando, Otra };
Que que(const PartDef& d);

struct Hecho { bool ok = false; int uid = 0, n = 1; std::string es, en; };              // uid: pieza que queda elegida; n: cuantas quedaron; es/en: que se hizo, o por que no se pudo
using Hay = std::function<bool(const PartDef&)>;                                       // que piezas se pueden usar (en la historia no estan todas); vacio = todas

// Agrega la pieza en el lugar que le toca. n: cuantas (0 = las que convengan). pin: pintura para lo nuevo.
Hecho pone(Craft& c, const PartDef& d, int n = 0, const Paint* pin = nullptr, const Hay& hay = {});
// Boosters de combustible liquido: punta, tanque y motores como los del cohete del medio.
Hecho boosters(Craft& c, int n = 0, const Paint* pin = nullptr);

// Piezas que van de a varias: motores de una placa, boosters, aletas, patas, chorros...
bool contable(const Craft& c, int uid); int cuantos(const Craft& c, int uid); std::vector<int> grupo(const Craft& c, int uid);   // grupo: uids de todo lo que cuenta como esa misma cosa
Hecho cambia(Craft& c, int uid, int n);                                                // lo mismo, pero n
Hecho saca(Craft& c, int uid);                                                         // saca la pieza (o el grupo) y vuelve a juntar lo que queda
Hecho mide(Craft& c, int uid, double D, double L);                                     // cambia el tamano y acomoda lo que toca: placa, separadores, boosters...
int entran(const Craft& c, int uid);                                                   // cuantos boosters de ese tamano entran alrededor

// Que le falta para volar, en orden de importancia, cada cosa con su arreglo.
struct Falta { int cod = 0; bool grave = false; std::string es, en, accion, accion_en; };
enum Cod { F_Tanque = 1, F_Motor, F_Vacio, F_Combustible, F_Empuje, F_Mando, F_Punta, F_Aletas, F_Tela, F_Escudo, F_Suelta, F_Bateria, F_Chorros, F_Etapa, F_Sobra, F_Carga, F_Corte };   // F_Etapa y F_Carga son sugerencias: las decide el jugador
std::vector<Falta> falta(const Craft& c, const CraftStats& s, const Hay& hay = {});
Hecho arregla(Craft& c, int cod, const Hay& hay = {});
int completa(Craft& c, const Hay& hay = {});                                           // arregla todo lo que puede; devuelve cuantas cosas hizo. No agrega etapas: eso lo decide quien arma
double empuje(const Craft& c);                                                         // empuje/peso al despegar; 0 si no tiene motores

// ---------- Por donde se parte el cohete (cortes.cpp) ----------
// Un lugar donde el cohete se separa, o donde se podria separar. Quien arma elige el lugar: la pieza justa, su medida y su orden salen solos.
struct Corte {
    enum Clase : u8 { Etapa, Booster, Tanques, Carga, Cabina, Cofia, Torre, Reparto, Libre } clase = Libre;   // Reparto: caja que larga sus satelites; Libre: una union cualquiera de la columna
    struct Marca { dvec3 p, eje; double R = 0, L = 0; };                               // aro de radio R, o linea de largo L a lo largo del cohete (boosters); en ejes del cohete
    std::vector<int> sep, arriba, abajo; std::vector<Marca> marcas;                    // uid de los separadores que ya estan y de la pieza de cada lado de la union; uno por copia simetrica
    bool puesto = false, fijo = false, falta = false;                                  // fijo: se suelta solo (cofia, torre de escape); falta: esta pegado y tendria que soltarse
    std::vector<std::pair<int, dvec3>> cae; int etapa = 0, n = 1; std::string es, en;   // cae: lo que se va (uid) y para que lado; es/en: que es lo que se va
};
std::vector<Corte> cortes(const Craft& c);                                             // de abajo hacia arriba
Hecho corta(Craft& c, const Corte& k, const Hay& hay = {});                            // lo pone si no estaba; si estaba, lo saca. Deja las etapas en un orden que sirve aunque se ordenen a mano
int cortaFaltan(Craft& c, const Hay& hay = {});                                        // pone todos los que faltan; devuelve cuantos
Hecho otroSep(Craft& c, int uid, const PartDef& d); /* cambia la clase de un separador y de sus copias sin mover nada mas */ std::vector<const PartDef*> separadoresComo(const CraftPart& p, const Hay& hay = {}); /* los que entran en ese lugar */ const PartDef* separadorPara(Corte::Clase k, double D, const Hay& hay = {});           // que pieza se usa en ese lugar

// Un cohete entero a partir de pocas elecciones.
struct Receta { int punta = 0, etapas = 2, motores = 9, familia = 0, boosters = 0; bool solidos = true; double porte = 1; };   // punta: 0 satelite con cofia, 1 capsula, 2 sonda con nariz; familia: que motores usa; porte: 1 = tanques justos para despegar bien
struct Familia { const char *es, *en; const char *abajo, *arriba, *arriba2; double F; int max; }; const std::vector<Familia>& familias();
Craft arma(const Receta& r);

struct Pide { double masa = 0, ayuda = 0; const PartDef* puesto = nullptr; int n = 0; };     // lo que hay que levantar sin contar los motores de abajo (kg), lo que ya empujan los boosters (N) y el motor puesto si anda bien
Pide pide(const Craft& c);
int hacen(const Pide& q, const PartDef& d);
int hacen(const Craft& c, const PartDef& d);                                           // cuantos de este motor hacen falta para despegar bien; 0: no sirve desde el suelo; -1: ni con 37
int actual(const Craft& c, Que q);                                                     // uid de lo que hay ahora de esa clase en su lugar (motores de la etapa de abajo, boosters, aletas...), o 0
int nivel(const Craft& c);                                                             // clase de cohete: 0 agua, 1 modelismo, 2 alta potencia, 3 o mas grande
double carga(const Craft& c);                                                          // kg que lleva arriba: satelite, lastre o capsula
std::vector<int> pila(const Craft& c);                                                 // la columna del medio, de abajo hacia arriba (indices)
double placaMin(int n, double dE);                                                     // diametro minimo de una placa para n motores de diametro dE

} // namespace ig::facil
