// Mini marco de pruebas.
#pragma once
#include "core/core.h"
struct Prueba { const char* n; void (*f)(); Prueba* sig; static Prueba*& cab() { static Prueba* c = nullptr; return c; } Prueba(const char* a, void (*b)()) : n(a), f(b), sig(cab()) { cab() = this; } };
extern int gFallos, gChequeos;
#define PRUEBA(id) static void id(); static Prueba reg_##id(#id, id); static void id()
#define CERCA(v, e, tol) do { double _v = (double)(v), _e = (double)(e), _t = (double)(tol); gChequeos++; if (!(std::fabs(_v - _e) <= _t)) { gFallos++; printf("    FALLO %s:%d  %s = %.8g, esperado %.8g +- %.3g\n", __FILE__, __LINE__, #v, _v, _e, _t); } } while (0)
#define SI(c) do { gChequeos++; if (!(c)) { gFallos++; printf("    FALLO %s:%d  %s\n", __FILE__, __LINE__, #c); } } while (0)
#define INFO(...) do { printf("    "); printf(__VA_ARGS__); printf("\n"); } while (0)
