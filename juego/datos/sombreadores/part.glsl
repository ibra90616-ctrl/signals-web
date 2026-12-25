struct Par { vec4 p, c, e, v, x; }; // pos+tamano; color+alfa; emision+giro; velocidad(estirado)+tipo.semilla; paso de sol y de cielo dentro de la nube
layout(std430, binding = 4) readonly buffer Pars { Par par[]; };
