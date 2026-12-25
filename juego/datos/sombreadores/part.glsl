struct Par { vec4 p, c, e, v; }; // pos+tamano; color+alfa; emision+giro; velocidad(estirado)+tipo.semilla
layout(std430, binding = 4) readonly buffer Pars { Par par[]; };
