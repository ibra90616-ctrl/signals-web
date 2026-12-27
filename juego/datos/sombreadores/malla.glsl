// Instancias y materiales compartidos por todas las pasadas de mallas.
struct Inst {
    vec4 m0, m1, m2;    // matriz 3x4 modelo -> relativo a camara
    vec4 p0, p1, p2;    // la del cuadro anterior (relativa a la camara actual)
    vec4 par;           // escala, estirado z, razon de diametro arriba, correccion de normal en conos (0 = no)
    vec4 c1, c2, c3;    // colores de pintura (lineal); w: diseno (-1 = ninguno), v0, escala v
    vec4 ext;           // desgaste 0..1, hollin 0..1, temperatura K, semilla
    vec4 ext2;          // diametro (m), modo de mapeo del diseno (0 cilindro, 1 plano), signo de escala, inflado
};
layout(std430, binding = 0) readonly buffer Insts { Inst inst[]; };
struct Mat { vec4 t, p, e; };  // tinte+capa; rugosidad, metal, escala uv, relieve; emision, aux, marcas, vejez
layout(std430, binding = 1) readonly buffer Mats { Mat mats[]; };
uniform uint uBase;
layout(binding = 0) uniform sampler2DArray tAlb;
layout(binding = 1) uniform sampler2DArray tNrm;
layout(binding = 2) uniform sampler2DArray tOrm;
layout(binding = 3) uniform sampler2DArray tDis;
layout(binding = 4) uniform sampler2D tDesA;
layout(binding = 5) uniform sampler2D tDesB;
layout(binding = 6) uniform sampler2D tCalco;
layout(binding = 57) uniform sampler2DArray tPat;   // patentes: una capa por auto; en el alfa, cuanto sobresale la chapa estampada
