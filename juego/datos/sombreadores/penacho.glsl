struct Pen { vec4 p, d, q, c1, c2, r, s; }; // salida+radio; direccion+largo; radio max, presion rel. (pe/pa), nitidez de diamantes, semilla; color nucleo+brillo; color borde+opacidad; (velocidad visual, hollin, exponente, modo); (vapor que dispersa luz, cuanto arranca antes de la salida en radios, apertura del chorro, 0)
layout(std430, binding = 2) readonly buffer Pens { Pen pen[]; };
