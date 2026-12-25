struct Par { vec4 p, c, e, v, x, a; }; // pos+tamano; color+alfa; emision+giro; velocidad (chispa, gota) o luz local (humo)+tipo.semilla; paso de sol y de cielo dentro de la nube, difusion, 0; semieje de la capsula + calor (fuego), radio interior (mancha) o suavidad (humo: 0 bochas, 1 niebla)
layout(std430, binding = 4) readonly buffer Pars { Par par[]; };
