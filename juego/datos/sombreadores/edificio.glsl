// Edificios y puentes del mundo real: caras de cuatro puntas de 32 bytes que arma sim/mundo_edificios.cpp. En la misma lista van los datos de cada edificio (DatoEd).
layout(std430, binding = 0) readonly buffer Caras { uvec4 cara[]; };
