#!/usr/bin/env python3
"""HUD estilo Requiem, ajuste 4: la silueta del arma que llevas dentro del anillo (pistola, Requiem y magnums, escopeta, rifle,
metralleta, ballesta, lanzador y cuchillo) y una fuente nueva, mas fina y redondeada, para las balas y la municion. Quita los
numeros de prueba de la vida. Necesita hud_requiem.py aplicado. Ejecutar dentro de ~/cube-update."""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
p = Path('port/whole/runtime/health_bars.cpp')
if not p.exists():
    sys.exit('ERROR: ejecutalo dentro de cube-update')
t = p.read_text(encoding='utf-8', errors='surrogateescape')
FONT = "// The digits are strokes (polylines in a 8 x 12 grid, a few corners cut round), each stroke a thin rotated quad.\n// Every glyph: runs of {points, x, y, x, y ...}, then 0.\nconst s8 kG0[] = {9, 2, 0, 6, 0, 8, 2, 8, 10, 6, 12, 2, 12, 0, 10, 0, 2, 2, 0, 0};\nconst s8 kG1[] = {3, 2, 2, 4, 0, 4, 12, 0};\nconst s8 kG2[] = {7, 0, 2, 2, 0, 6, 0, 8, 2, 8, 4, 0, 12, 8, 12, 0};\nconst s8 kG3[] = {9, 0, 0, 8, 0, 4, 5, 6, 5, 8, 7, 8, 10, 6, 12, 2, 12, 0, 10, 0};\nconst s8 kG4[] = {4, 6, 12, 6, 0, 0, 8, 8, 8, 0};\nconst s8 kG5[] = {9, 8, 0, 0, 0, 0, 5, 6, 5, 8, 7, 8, 10, 6, 12, 2, 12, 0, 10, 0};\nconst s8 kG6[] = {11, 8, 2, 6, 0, 2, 0, 0, 2, 0, 10, 2, 12, 6, 12, 8, 10, 8, 7, 6, 5, 0, 6, 0};\nconst s8 kG7[] = {3, 0, 0, 8, 0, 3, 12, 0};\nconst s8 kG8[] = {9, 2, 0, 6, 0, 8, 2, 8, 4, 6, 6, 2, 6, 0, 4, 0, 2, 2, 0, 9, 2, 6, 6, 6, 8, 8, 8, 10, 6, 12, 2, 12, 0, 10, 0, 8, 2, 6, 0};\nconst s8 kG9[] = {11, 0, 10, 2, 12, 6, 12, 8, 10, 8, 2, 6, 0, 2, 0, 0, 2, 0, 5, 2, 7, 8, 6, 0};\nconst s8* const kGlyph[10] = {kG0, kG1, kG2, kG3, kG4, kG5, kG6, kG7, kG8, kG9};\n\nint glyphSegs(int d)\n{\n    int n = 0;\n    for (const s8* p = kGlyph[d]; *p;) {\n        n += *p - 1;\n        p += 1 + 2 * *p;\n    }\n    return n;\n}\n\nint segs(int n)\n{\n    int total = 0;\n    int count = 0;\n    do {\n        total += glyphSegs(n % 10);\n        n /= 10;\n    } while (n > 0 && ++count < 4);\n    return total;\n}\n\n// four free corners, clockwise\nvoid qpoly(const f32* v, u8 r, u8 g, u8 b, u8 a)\n{\n    for (int i = 0; i < 4; i++) {\n        reqVertex(v[i * 2], v[i * 2 + 1], r, g, b, a);\n    }\n}\n\nvoid stroke(f32 x0, f32 y0, f32 x1, f32 y1, f32 ht)\n{\n    f32 dx = x1 - x0, dy = y1 - y0;\n    const f32 len = sqrtf(dx * dx + dy * dy);\n    if (len < 0.0001f) {\n        dx = 1.0f;\n        dy = 0.0f;\n    } else {\n        dx /= len;\n        dy /= len;\n    }\n    const f32 nx = -dy * ht, ny = dx * ht, ex = dx * ht, ey = dy * ht;\n    const f32 v[8] = {x0 - ex + nx, y0 - ey + ny, x1 + ex + nx, y1 + ey + ny, x1 + ex - nx, y1 + ey - ny, x0 - ex - nx, y0 - ey - ny};\n    qpoly(v, 240, 244, 245, 255);\n}\n\n// the number n at x, y (its top left), digits w wide, hh high, t thick, one every pitch\nvoid reqNumber(f32 x, f32 y, f32 w, f32 hh, f32 t, f32 pitch, int n)\n{\n    int d[4], count = 0;\n    do {\n        d[count++] = n % 10;\n        n /= 10;\n    } while (n > 0 && count < 4);\n    const f32 sx = w / 8.0f, sy = hh / 12.0f, ht = t * 0.5f;\n    for (int i = count - 1; i >= 0; i--) {\n        const f32 x0 = x + (f32) (count - 1 - i) * pitch;\n        for (const s8* p = kGlyph[d[i]]; *p;) {\n            const int np = *p++;\n            for (int k = 0; k + 1 < np; k++) {\n                stroke(x0 + p[k * 2] * sx, y + p[k * 2 + 1] * sy, x0 + p[k * 2 + 2] * sx, y + p[k * 2 + 3] * sy, ht);\n            }\n            p += 2 * np;\n        }\n    }\n}\n\n// The weapon's silhouette inside the ring: polygons (four corners, clockwise) around the ring's centre, muzzle to the right\nstruct Sil {\n    int n;\n    const f32* v;\n};\nconst f32 kSilHand[] = {-9, -4.5f, 9.5f, -4.5f, 9.5f, -1, -9, -1,  -9, -1, 2, -1, 2, 1.2f, -9, 1.2f,\n                        -9, 1.2f, -4.5f, 1.2f, -5.5f, 6, -10.5f, 6,  -4, 1.2f, 2, 1.2f, 2, 2.4f, -4, 2.4f};\nconst f32 kSilRev[] = {-4, -4, 11, -4, 11, -1.6f, -4, -1.6f,  -6, -4.8f, -1, -4.8f, -1, 0.6f, -6, 0.6f,\n                       -6, 0.6f, 1, 0.6f, 1, 1.8f, -6, 1.8f,  -8, -4.5f, -6, -4.5f, -6, -2.5f, -8, -2.5f,\n                       -8, -1.6f, -5, -1.6f, -6, 6, -11, 6,  -1, -1.6f, 10, -1.6f, 10, -0.4f, -1, -0.4f};\nconst f32 kSilShot[] = {-2, -3, 12, -3, 12, -1.6f, -2, -1.6f,  -2, -1.6f, 10, -1.6f, 10, -0.3f, -2, -0.3f,\n                        -8, -3.6f, -2, -3.6f, -2, 0.8f, -8, 0.8f,  3, -0.3f, 8, -0.3f, 8, 1.6f, 3, 1.6f,\n                        -8, -3, -8, 0.8f, -12.5f, 3.2f, -12.5f, -0.8f,  -6, 0.8f, -3.5f, 0.8f, -4.5f, 5, -7, 5};\nconst f32 kSilRifle[] = {0, -2.2f, 12.5f, -2.2f, 12.5f, -1.2f, 0, -1.2f,  -8, -3, 0, -3, 0, 0.6f, -8, 0.6f,\n                         -5, -5.2f, 3, -5.2f, 3, -3.4f, -5, -3.4f,  -8, -2.4f, -12.5f, -0.8f, -12.5f, 3, -8, 0.6f,\n                         -4, 0.6f, -1.5f, 0.6f, -1.5f, 3.8f, -4, 3.8f};\nconst f32 kSilSmg[] = {-8, -3.2f, 7, -3.2f, 7, -0.4f, -8, -0.4f,  7, -2.4f, 12, -2.4f, 12, -1.2f, 7, -1.2f,\n                       -1, -0.4f, 2, -0.4f, 2, 6, -1, 6,  -6, -0.4f, -3.2f, -0.4f, -4, 5, -7, 5,\n                       -8, -2.8f, -12.5f, -2.2f, -12.5f, -0.6f, -8, -0.6f};\nconst f32 kSilBow[] = {8, -6, 9.6f, -6, 9.6f, 6, 8, 6,  -9, -1.2f, 9, -1.2f, 9, 0.4f, -9, 0.4f,\n                       -9, -1.6f, -12.5f, -0.4f, -12.5f, 2, -9, 0.4f};\nconst f32 kSilTube[] = {-10, -3, 10, -3, 10, 1.2f, -10, 1.2f,  -3, 1.2f, 0, 1.2f, -0.8f, 6, -3.8f, 6,  10, -4, 12, -4, 12, 2.2f, 10, 2.2f};\nconst f32 kSilKnife[] = {-1.5f, -1.2f, 12, -1.2f, 8, 2.4f, -1.5f, 2.4f,  -11, -1.6f, -1.5f, -1.6f, -1.5f, 2.6f, -11, 2.6f,\n                         -2.4f, -3.4f, -1, -3.4f, -1, 4.4f, -2.4f, 4.4f};\nconst Sil kSil[9] = {{4, kSilHand}, {6, kSilRev}, {6, kSilShot}, {5, kSilRifle}, {5, kSilSmg},\n                     {3, kSilBow}, {3, kSilTube}, {3, kSilKnife}, {0, nullptr}};\n\nvoid drawSil(const ReqHud* h)\n{\n    if (h->wclass < 0 || h->wclass > 7) {\n        return;\n    }\n    const Sil& s = kSil[h->wclass];\n    for (int i = 0; i < s.n; i++) {\n        f32 v[8];\n        for (int k = 0; k < 4; k++) {\n            v[k * 2] = h->cx + s.v[i * 8 + k * 2];\n            v[k * 2 + 1] = h->cy + s.v[i * 8 + k * 2 + 1];\n        }\n        qpoly(v, 232, 238, 240, 235);\n    }\n}\n\nint silQuads(const ReqHud* h)\n{\n    return h->wclass >= 0 && h->wclass <= 7 ? kSil[h->wclass].n : 0;\n}\n\n"
DRAW = '    int q = (h->ashley >= 0.0f ? 2 : 0) + silQuads(h);\n    if (h->loaded >= 0) {\n        q += segs(h->loaded);\n    }\n    if (h->reserve >= 0) {\n        q += segs(h->reserve);\n    }\n    if (q <= 0) {\n        return;\n    }\n    re4_hud_quads_begin(h->vw, h->vh, q);\n    if (h->ashley >= 0.0f) {\n        const f32 x0 = h->cx - 29.0f, x1 = h->cx + 51.0f, y0 = h->cy + 33.0f, y1 = y0 + 2.4f;\n        quad(x0, y0, x1, y1, 255, 255, 255, 60);\n        const f32 A = h->ashley;\n        const f32 tt = A > 0.5f ? (1.0f - A) / 0.5f : 1.0f;\n        const u8 ar = (u8) (A > 0.5f ? mixf(95, 240, tt) : 235), ag = (u8) (A > 0.5f ? mixf(225, 200, tt) : (A > 0.25f ? 120 : 45)),\n                 ab = (u8) (A > 0.5f ? mixf(90, 50, tt) : 40);\n        quad(x0, y0, x0 + (x1 - x0) * A, y1, ar, ag, ab, 235);\n    }\n    drawSil(h);\n    if (h->loaded >= 0) {\n        reqNumber(h->cx + 32.0f, h->cy - 15.0f, 6.4f, 11.5f, 1.15f, 9.2f, h->loaded);\n    }\n    if (h->reserve >= 0) {\n        reqNumber(h->cx + 32.0f, h->cy + 3.0f, 4.6f, 8.0f, 0.85f, 6.8f, h->reserve);\n    }\n    re4_hud_quads_end();\n}\n\n'
if 'kSilHand' in t:
    sys.exit('ERROR: esto ya esta aplicado')


def cut(text, start, end, new, what, keep_end=True):
    a = text.find(start)
    b = text.find(end, a + 1) if a >= 0 else -1
    if a < 0 or b < 0 or text.count(start) != 1:
        sys.exit('ERROR: no encuentro ' + what + ' (hud_requiem.py aplicado?)')
    return text[:a] + new + (text[b:] if keep_end else text[b + len(end):])


# 1. fuente nueva y siluetas (en lugar del 7 segmentos)
t = cut(t, '// seven segments a b c d e f g (bits 0..6) of the digits 0..9', 'void drawReq(void* data)', FONT, 'los digitos')
# 2. dibujo de numeros y silueta
t = cut(t, '    int q = (h->ashley >= 0.0f ? 2 : 0)', '}  // namespace', DRAW, 'el dibujo de los numeros')
# 3. la clase del arma
old = '    int dbgLife, dbgMax;\n};'
if t.count(old) != 1:
    sys.exit('ERROR: no encuentro ReqHud')
t = t.replace(old, '    int dbgLife, dbgMax;\n    int wclass;  // the weapon\'s silhouette: 0 handgun, 1 Requiem and magnums, 2 shotgun, 3 rifle, 4 SMG, 5 bowgun, 6 other, 7 knife, -1 none\n};')
old = '    h->frame = pG->Frame_cnt;\n    AddOtDirect(0x13, h, (void (*)()) drawReq'
if t.count(old) != 1:
    sys.exit('ERROR: no encuentro el final de reqHudFrame')
CLS = """    {
        // the weapon's class by its ammo: the same ammo as the handgun, the magnum, the shotgun, the rifle, the TMP
        const int wpn = (itemType((ITEM_ID) wid) == 1 && im->weapon()) ? (int) im->weapon()->id : wid;
        int cls = -1;
        if (wpn >= 0 && wpn <= 0xFE) {
            const int bl = (int) WeaponId2BulletId((ITEM_ID) wpn, 0);
            if (wpn == 0x37 || bl == (int) WeaponId2BulletId((ITEM_ID) 0x29, 0)) {
                cls = 1;
            } else if (bl == (int) WeaponId2BulletId((ITEM_ID) 0x23, 0)) {
                cls = 0;
            } else if (bl == (int) WeaponId2BulletId((ITEM_ID) 0x2C, 0)) {
                cls = 2;
            } else if (bl == (int) WeaponId2BulletId((ITEM_ID) 0x2E, 0)) {
                cls = 3;
            } else if (wpn == 0x34 || bl == (int) WeaponId2BulletId((ITEM_ID) 0x30, 0)) {
                cls = 4;
            } else if (wpn == 0x36) {
                cls = 5;
            } else if (ammo) {
                cls = 6;
            } else if (itemType((ITEM_ID) wpn) == 1 || wpn == 0x00) {
                cls = 7;
            }
        }
        h->wclass = cls;
    }
"""
t = t.replace(old, CLS + old)
# 4. fuera los numeros de prueba
for a in ('    h->dbgLife = (int) (s16) pG->pl_life;\n', '    h->dbgMax = (int) (s16) pG->pl_life_max;\n'):
    t = t.replace(a, '')
p.write_text(t, encoding='utf-8', errors='surrogateescape')
print('LISTO: silueta del arma y fuente nueva en el HUD Requiem.')
