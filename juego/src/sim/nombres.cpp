// Nombres de calles y lugares en letras nuestras. El mapa los trae como estan en el cartel de la esquina: en japones, arabe, ruso... Si el mapa tambien trae el nombre en castellano o en ingles se usa ese;
// si no, lo que se escribe letra por letra (ruso, griego, coreano, silabas japonesas) se pasa a letras latinas; el chino y el arabe no se pueden sin un diccionario: queda vacio y no se muestra.
#include "sim/mundo.h"
#include "core/core.h"

namespace ig {

int idiomaMapa = 0;
using SV = std::string_view;
static u32 letra(SV s, size_t& i) { u8 c = (u8)s[i++]; if (c < 0x80) return c; int n = c >= 0xf0 ? 3 : c >= 0xe0 ? 2 : 1; u32 v = c & (0x3f >> n); while (n-- && i < s.size()) v = v << 6 | ((u8)s[i++] & 0x3f); return v; }
static void pone(std::string& o, u32 c) { if (c < 0x80) o += (char)c; else if (c < 0x800) { o += (char)(0xc0 | c >> 6); o += (char)(0x80 | (c & 63)); } else { o += (char)(0xe0 | c >> 12); o += (char)(0x80 | (c >> 6 & 63)); o += (char)(0x80 | (c & 63)); } }
static bool nuestra(u32 c) { return c < 0x250 || (c >= 0x300 && c < 0x370) || (c >= 0x1e00 && c < 0x1f00) || (c >= 0x2010 && c < 0x2040) || c == 0x20ac || c == 0x2116; }
bool seLee(SV s) { for (size_t i = 0; i < s.size();) if (!nuestra(letra(s, i))) return false; return true; }

static const char* rusa(u32 c) { // cirilico: 0x430..0x45f en minusculas, mas las letras del ucraniano, el kazajo y el serbio
    static const char* M[] = {"a", "b", "v", "g", "d", "e", "zh", "z", "i", "y", "k", "l", "m", "n", "o", "p", "r", "s", "t", "u", "f", "kh", "ts", "ch", "sh", "shch", "", "y", "", "e", "yu", "ya", "e", "yo", "dj", "g", "ye", "dz", "i", "yi", "j", "lj", "nj", "c", "k", "i", "u", "dz"};
    if (c >= 0x430 && c < 0x460) return M[c - 0x430]; switch (c) { case 0x491: case 0x493: return "g"; case 0x49b: return "q"; case 0x4a3: return "ng"; case 0x4e9: return "o"; case 0x4af: case 0x4b1: return "u"; case 0x4bb: return "h"; case 0x4d9: return "a"; } return nullptr;
}
static u32 baja(u32 c) { if (c >= 0x410 && c < 0x430) return c + 32; if (c >= 0x400 && c < 0x410) return c + 80; if (c >= 0x490 && c < 0x500) return c == 0x4c0 ? 0x4c0 : c | 1; if (c >= 0x391 && c < 0x3ac) return c + 32; switch (c) { case 0x386: return 0x3ac; case 0x388: return 0x3ad; case 0x389: return 0x3ae; case 0x38a: return 0x3af; case 0x38c: return 0x3cc; case 0x38e: return 0x3cd; case 0x38f: return 0x3ce; } return c; }
static const char* griega(u32 c) { static const char* M[] = {"a", "e", "i", "i", "y", "a", "v", "g", "d", "e", "z", "i", "th", "i", "k", "l", "m", "n", "x", "o", "p", "r", "s", "s", "t", "y", "f", "ch", "ps", "o", "i", "y", "o", "y", "o"}; return c >= 0x3ac && c < 0x3cf ? M[c - 0x3ac] : c == 0x390 ? "i" : nullptr; }
static const char* kana(u32 c) {
    static const char* M[] = {"a", "a", "i", "i", "u", "u", "e", "e", "o", "o", "ka", "ga", "ki", "gi", "ku", "gu", "ke", "ge", "ko", "go", "sa", "za", "shi", "ji", "su", "zu", "se", "ze", "so", "zo", "ta", "da", "chi", "ji", "", "tsu", "zu", "te", "de", "to", "do", "na", "ni", "nu", "ne", "no", "ha", "ba", "pa", "hi", "bi", "pi", "fu", "bu", "pu", "he", "be", "pe", "ho", "bo", "po", "ma", "mi", "mu", "me", "mo", "ya", "ya", "yu", "yu", "yo", "yo", "ra", "ri", "ru", "re", "ro", "wa", "wa", "i", "e", "o", "n", "vu", "ka", "ke"};
    if (c >= 0x30a1 && c < 0x30f7) c -= 0x60; return c >= 0x3041 && c < 0x3097 ? M[c - 0x3041] : nullptr;
}

std::string aLatino(SV s) {
    static const char* LI[] = {"g", "kk", "n", "d", "tt", "r", "m", "b", "pp", "s", "ss", "", "j", "jj", "ch", "k", "t", "p", "h"}; static const char* VO[] = {"a", "ae", "ya", "yae", "eo", "e", "yeo", "ye", "o", "wa", "wae", "oe", "yo", "u", "wo", "we", "wi", "yu", "eu", "ui", "i"}; static const char* FI[] = {"", "k", "k", "k", "n", "n", "n", "t", "l", "k", "m", "l", "l", "l", "p", "l", "m", "p", "p", "t", "t", "ng", "t", "t", "k", "t", "p", "t"};
    std::string o; bool alta = true, dobla = false; u32 ant = 0; auto suma = [&](const char* q, bool may) { if (dobla && *q && *q != 'a' && *q != 'i' && *q != 'u' && *q != 'e' && *q != 'o') o += *q == 'c' ? 't' : *q; dobla = false; size_t k = o.size(); o += q; if (may && k < o.size()) o[k] = (char)std::toupper((u8)o[k]); };
    for (size_t i = 0; i < s.size();) {
        u32 c = letra(s, i); if (c >= 0xff01 && c <= 0xff5e) c -= 0xfee0; else if (c == 0x3000) c = ' '; else if (c == 0x30fb || c == 0xb7) c = ' '; const u32 m = baja(c); const char* q = nullptr;
        if (nuestra(c)) { if (c >= 0x300 && c < 0x370) continue; pone(o, c); alta = !(std::isalpha((int)minv(c, 127u)) || c > 127) && !(c >= '0' && c <= '9'); ant = 0; continue; }
        if (c == 0x30fc) continue; /* la raya que alarga la vocal */ if (c == 0x3063 || c == 0x30c3) { dobla = true; continue; }
        if ((q = rusa(m))) suma(q, alta && m != c); else if ((q = griega(m))) { if ((m == 0x3c5 || m == 0x3cd) && ant == 0x3bf) q = "u"; suma(q, alta && m != c); }
        else if (c >= 0xac00 && c < 0xd7a4) { const u32 k = c - 0xac00; std::string t = std::string(LI[k / 588]) + VO[k % 588 / 28] + FI[k % 28]; suma(t.c_str(), alta); }
        else if ((q = kana(c))) { const u32 h = c >= 0x30a1 ? c - 0x60 : c; if ((h == 0x3083 || h == 0x3085 || h == 0x3087) && o.size() > 1 && o.back() == 'i') { o.pop_back(); const char p = o.back(); o += p == 'h' || p == 'j' ? q + 1 : q; } else suma(q, alta); }
        else return ""; ant = m; alta = false;
    }
    return o;
}

static std::string valor(SV js, size_t p) { std::string o; for (; p < js.size() && js[p] != '"'; p++) { if (js[p] == '\\' && p + 1 < js.size()) { p++; if (js[p] == 'u') { p += 4; continue; } } o += js[p]; } return o; }
std::string nombreLegible(SV primero, SV js) { // js: {"primary":"...","common":{"en":"...","ja-Latn":"..."},...}
    if (seLee(primero)) return std::string(primero);
    size_t a = js.find("\"common\":{"); if (a != SV::npos) { a += 10; size_t e = a; bool com = false; for (; e < js.size(); e++) { if (js[e] == '\\') { e++; continue; } if (js[e] == '"') com = !com; else if (js[e] == '}' && !com) break; } const SV c = js.substr(a, e - a);
        for (const char* k : {idiomaMapa ? "\"en\":\"" : "\"es\":\"", "\"en\":\"", "-Latn\":\"", "\"fr\":\"", "\"de\":\"", "\"es\":\""}) if (const size_t p = c.find(k); p != SV::npos) { std::string v = valor(c, p + std::strlen(k)); if (!v.empty() && seLee(v)) return v; } }
    return aLatino(primero);
}

} // namespace ig
