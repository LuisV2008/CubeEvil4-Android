#!/usr/bin/env python3
"""HUD estilo Requiem, ajuste 2: anillo y barra de Ashley en verde (luego amarillo y rojo) y, de forma temporal, la vida real
y la maxima en numeros pequenos bajo el anillo para ver por que no baja. Ejecutar dentro de ~/cube-update."""
import re, sys
from pathlib import Path
sys.dont_write_bytecode = True
p = Path('port/whole/runtime/health_bars.cpp')
if not p.exists():
    sys.exit('ERROR: ejecutalo dentro de cube-update')
t = p.read_text(encoding='utf-8', errors='surrogateescape')
if 'dbgLife' in t:
    sys.exit('ERROR: ya aplicado')

def rep(old, new):
    global t
    if t.count(old) != 1:
        sys.exit('ERROR: no encuentro: ' + old[:70] + ' (hud_requiem.py aplicado?)')
    t = t.replace(old, new)

# 1. colores del anillo: verde -> amarillo -> rojo
rep("r = (u8) mixf(70, 240, t), g = (u8) mixf(235, 200, t), b = (u8) mixf(215, 50, t);",
    "r = (u8) mixf(95, 240, t), g = (u8) mixf(225, 200, t), b = (u8) mixf(90, 50, t);")
# 2. barra de Ashley
a = t.index('        quad(x0, y0, x1, y1, 255, 255, 255, 60);\n')
b = t.index('    }\n', a)
t = t[:a] + ('        quad(x0, y0, x1, y1, 255, 255, 255, 60);\n'
             '        const f32 A = h->ashley;\n'
             '        const f32 tt = A > 0.5f ? (1.0f - A) / 0.5f : 1.0f;\n'
             '        const u8 ar = (u8) (A > 0.5f ? mixf(95, 240, tt) : 235), ag = (u8) (A > 0.5f ? mixf(225, 200, tt) : (A > 0.25f ? 120 : 45)),\n'
             '                 ab = (u8) (A > 0.5f ? mixf(90, 50, tt) : 40);\n'
             '        quad(x0, y0, x0 + (x1 - x0) * A, y1, ar, ag, ab, 235);\n') + t[b:]
# 3. numeros de prueba
rep("    unsigned frame;\n};", "    unsigned frame;\n    int dbgLife, dbgMax;\n};")
rep("    int q = h->ashley >= 0.0f ? 2 : 0;\n", "    int q = (h->ashley >= 0.0f ? 2 : 0) + segs(h->dbgLife < 0 ? 0 : h->dbgLife) + segs(h->dbgMax < 0 ? 0 : h->dbgMax);\n")
rep("    if (h->loaded >= 0) {\n        reqNumber(h->cx + 32.0f, h->cy - 14.0f",
    "    reqNumber(h->cx - 30.0f, h->cy + 38.0f, 3.0f, 5.0f, 0.9f, 4.2f, h->dbgLife < 0 ? 0 : h->dbgLife);\n"
    "    reqNumber(h->cx + 6.0f, h->cy + 38.0f, 3.0f, 5.0f, 0.9f, 4.2f, h->dbgMax < 0 ? 0 : h->dbgMax);\n"
    "    if (h->loaded >= 0) {\n        reqNumber(h->cx + 32.0f, h->cy - 14.0f")
rep("    h->life = pG->pl_life_max > 0 ?", "    h->dbgLife = (int) (s16) pG->pl_life;\n    h->dbgMax = (int) (s16) pG->pl_life_max;\n    h->life = pG->pl_life_max > 0 ?")
p.write_text(t, encoding='utf-8', errors='surrogateescape')
print('LISTO')
