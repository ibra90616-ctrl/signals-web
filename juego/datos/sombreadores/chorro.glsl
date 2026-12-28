// El agua de las fuentes. Quien la modelo dejo en uv los metros que hay a lo ancho y los segundos que lleva esa agua en el aire (en la espuma, desde que pego):
// corriendo el dibujo con el reloj todo cae a la velocidad de verdad, y se estira solo a medida que se acelera. Se incluye desde superficie.glsl.
float hilo(vec2 q, vec2 f, float z, vec2 pie) { float k = max(pie.x * f.x, pie.y * f.y); return k > 1.1 ? .5 : mix(ruido(vec3(q * f, z)), .5, smoothstep(.4, 1.1, k)); } // de lejos cada pixel junta muchos hilos: queda el promedio
float hilos(vec2 q, bool esp, vec2 pie) { return esp ? .60 * hilo(q, vec2(14, 9), 3.1, pie) + .40 * hilo(q, vec2(41, 28), 7.7, pie) : .50 * hilo(q, vec2(24, 5), 1.3, pie) + .30 * hilo(q, vec2(67, 13), 5.9, pie) + .20 * hilo(q, vec2(150, 62), 9.4, pie); }
// Sale del cano entera y lisa, y en medio segundo se rompe en hilos y gotas. Devuelve cuanto se inclina la superficie a lo ancho
float chorro(bool esp, inout Sup S) {
    vec2 q = vec2(vUv.x, vUv.y - mod(uT.x, 64.)), pie = vec2(length(vec2(dFdx(vUv.x), dFdy(vUv.x))), length(vec2(dFdx(vUv.y), dFdy(vUv.y))));
    float t = vUv.y, v = hilos(q, esp, pie), rota = esp ? 1. : smoothstep(.06, .60, t), th = esp ? mix(.36, .74, smoothstep(0., 1., t)) : mix(.20, .50, rota), w = mix(.22, .10, rota), cu = smoothstep(th - w, th + w, v) * mix(.58, .96, rota);
    S.alfa = cu > ignT(gl_FragCoord.xy + 3.7) ? 1. : 0.; S.alb = mix(vec3(.40, .48, .50), vec3(.86, .90, .91), esp ? 1. : clamp(rota * .75 + (v - .35) * .9, 0., 1.)); S.rug = esp ? .60 : mix(.16, .44, rota); S.met = 0.;
    float e = max(.0016, pie.x * .7), g = (hilos(q + vec2(e, 0), esp, pie) - hilos(q - vec2(e, 0), esp, pie)) / (2. * e); return clamp(g * (esp ? .012 : .009), -.75, .75);
}
