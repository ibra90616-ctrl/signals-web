struct Pen { vec4 p, d, q, c1, c2, r; }; // salida+radio; direccion+largo; radio max, presion rel. (pe/pa), nitidez de diamantes, semilla; color nucleo+brillo; color borde+opacidad; (velocidad visual, hollin, exponente, plano)
layout(std430, binding = 2) readonly buffer Pens { Pen pen[]; };
