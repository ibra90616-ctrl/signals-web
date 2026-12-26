#!/usr/bin/env python3
"""Extrae materiales PBR (CC0) de MatSynth y los deja listos para el juego.
Uso: extraer.py <indice.json> <salida> [nombre_capa ...]   Genera <capa>_c.jpg (color), _n.jpg (normal), _m.jpg (R rugosidad, G metal, B oclusion)."""
import sys, io, json, os, time
from concurrent.futures import ThreadPoolExecutor
import numpy as np, pyarrow.parquet as pq
from PIL import Image, ImageFile
ImageFile.MAXBLOCK = 1 << 25
import indice_matsynth as M
Image.MAX_IMAGE_PIXELS = None
N = 1024
# capa: (origen, neutro?, contraste)  neutro = gris claro para tenir con cualquier color
CAPAS = {
 "aluminio": ("acg_metal_011", 1), "acero": ("acg_metal_009", 1), "acero_liso": ("acg_metal_032", 1), "galvanizado": ("cgbc_galvanized_steel_001", 1),
 "metal_rayado": ("acg_metal_003", 1), "metal_usado": ("acg_metal_010", 1), "oxidado": ("acg_metal_022", 0), "oxido": ("acg_rust_003", 0), "pintura": ("tc_plastic_008", 1), "pintura_vieja": ("acg_painted_metal_012", 1),
 "plastico": ("acg_plastic_010", 1), "plastico_usado": ("acg_plastic_007", 1), "goma": ("tc_plastic_007", 1), "chapa_diamante": ("acg_diamond_plate_001", 1), "chapa_corrugada": ("acg_corrugated_steel_005", 1),
 "rejilla": ("acg_metal_walkway_001", 0), "panel_solar": ("acg_solar_panel_003", 0), "titanio": ("st_titanium_old_000", 1), "cobre": ("acg_metal_008", 0), "hierro": ("acg_metal_036", 1),
 "carton": ("acg_cardboard_002", 0), "contrachapado": ("th_plywood", 0), "osb": ("acg_chipboard_004", 0), "tablas": ("acg_planks_009", 0), "tablas_viejas": ("acg_planks_006", 0), "cerca": ("acg_planks_002", 0),
 "piso_madera": ("acg_planks_018", 0), "terraza": ("th_wood_floor_deck", 0), "revestimiento": ("acg_planks_010", 1), "ladrillo": ("th_red_brick_003", 0), "bloque": ("acg_bricks_019", 1), "estuco": ("th_white_plaster_002", 1),
 "hormigon": ("acg_concrete_020", 0), "hormigon_pared": ("acg_concrete_006", 0), "hormigon_losas": ("acg_concrete_009", 0), "hormigon_arido": ("acg_concrete_037", 0), "asfalto": ("acg_asphalt_015", 0), "asfalto_viejo": ("th_asphalt_004", 0),
 "tejas": ("tc_rooftop_010", 0), "tejas_rojas": ("tc_rooftop_002", 0), "tela": ("acg_fabric_005", 1), "acolchado": ("acg_fabric_007", 1), "poliestireno": ("th_polystyrene", 1), "corcho": ("acg_cork_002", 0),
 "corteza": ("acg_bark_004", 0), "corteza2": ("th_bark_willow_002", 0), "roca": ("th_rock_boulder_dry", 0), "acantilado": ("th_rock_wall_003", 0), "pasto": ("ms_ground_037__stylized_15_grass", 0), "pasto_seco": ("ms_ground_062_l__aerial_grass_rock", 0),
 "pasto_tierra": ("ms_ground_067__grass_001", 0), "grava": ("th_gravel_stones", 0), "laterita": ("th_red_laterite_soil_stones", 0), "arena": ("acg_asphalt_030", 0), "circuito": ("acg_chip_006", 0),
}
COL = ["basecolor", "normal", "roughness", "metallic", "height"]

def img(b, modo):
    im = Image.open(io.BytesIO(b))
    if im.mode in ("I;16", "I"): a = np.asarray(im).astype(np.float32); im = Image.fromarray((a / max(a.max(), 1) * 255).astype(np.uint8))
    im = im.convert(modo); k = im.width // N
    return np.asarray(im.reduce(k) if k > 1 else im.resize((N, N), Image.LANCZOS)).astype(np.float32) / 255

def procesar(capa, d, neutro, sal):
    c = img(d["basecolor"], "RGB"); n = img(d["normal"], "RGB") * 2 - 1; r = img(d["roughness"], "L"); m = img(d["metallic"], "L"); h = img(d["height"], "L")
    dy = np.roll(h, 1, 0) - np.roll(h, -1, 0); co = float((dy * n[..., 1]).mean())          # dy>0: sube hacia abajo de la imagen
    dx = np.roll(h, 1, 1) - np.roll(h, -1, 1); cx = float((dx * n[..., 0]).mean())
    # OpenGL: superficie que sube hacia ARRIBA de la imagen (h[y-1] > h[y+1], dy>0) tiene normal hacia abajo (y<0)
    if co > 0 and abs(co) > 1e-6: n[..., 1] *= -1; print(f"  {capa}: verde invertido (DirectX -> OpenGL)", flush=True)
    if cx < 0 and abs(cx) > 1e-6: print(f"  {capa}: ojo, eje X raro {cx:.2e}", flush=True)
    n /= np.maximum(np.linalg.norm(n, axis=2, keepdims=True), 1e-4)
    if neutro:
        l = (c @ np.array([.3, .6, .1], np.float32)); g = np.where(l <= .04045, l / 12.92, ((l + .055) / 1.055) ** 2.4); g = g / max(np.percentile(g, 60), 1e-3) * .80; g = np.clip(g, 0, 1); g = np.where(g <= .0031308, g * 12.92, 1.055 * g ** (1 / 2.4) - .055); c = np.repeat(g[..., None], 3, 2)
    # oclusion aproximada desde la altura (cavidades)
    from scipy import ndimage as ndi
    b = ndi.gaussian_filter(h, 6, mode="wrap"); ao = np.clip(1 - np.maximum(b - h, 0) * 2.2, .35, 1)
    if capa == "rejilla":   # el hueco lleva el color del alambre de al lado: si no, de lejos el tejido se promedia con lo oscuro del agujero y sale negro
        ao = (h > .25).astype(np.float32); c = rellenar(c, ao)
    S = lambda a, s, q: Image.fromarray(np.rint(np.clip(a, 0, 1) * 255).astype(np.uint8)).save(f"{sal}/{capa}_{s}.jpg", quality=q, subsampling=0 if s != "c" else 2, optimize=True)
    S(c, "c", 88); S(n * .5 + .5, "n", 86); S(np.stack([r, m, ao], 2), "m", 82)
    print(f"{capa:16s} rug {r.mean():.2f} metal {m.mean():.2f} color {c.mean((0,1)).round(2)}", flush=True)

def rellenar(c, a):
    from scipy import ndimage as ndi
    w = ndi.grey_erosion(a, size=(3, 3), mode="wrap"); B = lambda x: ndi.gaussian_filter(x, 14, mode="wrap"); k = B(w) + 1e-4; return np.where(a[..., None] > .5, c, np.stack([B(c[..., i] * w) / k for i in range(3)], -1)).astype(np.float32)

def main(idx, sal, *pedidos):
    ix = {x["name"]: x for x in json.load(open(idx)) if (x["lic"] or "").strip().upper() == "CC0"}; os.makedirs(sal, exist_ok=True); tareas = {}
    for k in (pedidos or CAPAS):
        o, neu = CAPAS[k]
        if o not in ix: print("FALTA", k, o); continue
        if os.path.exists(f"{sal}/{k}_m.jpg") and not pedidos: continue
        tareas.setdefault(ix[o]["f"], []).append((k, ix[o]["r"], neu))
    def uno(f):
        t = time.time()
        try:
            p = pq.ParquetFile(M.Remoto(M.U + f)); D = {}
            for col in COL:
                a = p.read_row_group(0, columns=[col], use_threads=False).column(0)
                for k, r, _ in tareas[f]: D.setdefault(k, {})[col] = a[r].as_py()["bytes"]
                del a
            for k, r, neu in tareas[f]: procesar(k, D[k], neu, sal)
        except Exception as e: print("fallo", f, [k for k, _, _ in tareas[f]], repr(e)[:200], flush=True)
        print(f"  {f} {time.time()-t:.0f}s", flush=True)
    with ThreadPoolExecutor(int(os.environ.get("HILOS", "3"))) as ex: list(ex.map(uno, tareas))
main(*sys.argv[1:])
