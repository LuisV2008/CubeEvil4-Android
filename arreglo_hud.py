#!/usr/bin/env python3
"""Arregla "mover HUD": no mueve el boton de accion (su texto no se mueve) ni las piezas aparcadas fuera de la pantalla
(los cuadros de colores). Ejecutar dentro de ~/cube-update."""
import sys
from pathlib import Path

rel = 'port/whole/runtime/picture.cpp'
p = Path.cwd() / rel
if not p.exists():
    sys.exit('ERROR: ejecutalo dentro de cube-update')
t = p.read_text(encoding='utf-8', errors='surrogateescape')
old = """    if (root->classNo < IDC_ACT_BUTTON || root->classNo > IDC_COUNT_DOWN) {
        return base;
    }
    memcpy(shifted, base, sizeof(shifted));"""
new = """    // the life gauge, the gauge and the count down; not the action button (its words are not units: they stay), and not
    // the parts the game keeps outside the screen (the colour templates of the life gauge): they would come into view
    if (root->classNo < IDC_LIFE_METER || root->classNo > IDC_COUNT_DOWN) {
        return base;
    }
    const float px = base[0][3] + u->mat[0][3], py = base[1][3] + u->mat[1][3];
    if (py < -250.0f || py > 250.0f || px < -450.0f || px > 450.0f) {
        return base;
    }
    memcpy(shifted, base, sizeof(shifted));"""
if 'the colour templates of the life gauge' in t:
    sys.exit('ERROR: esto ya esta aplicado')
if t.count(old) != 1:
    sys.exit('ERROR: no encuentro el codigo del HUD (aplica apariencia.py primero)')
p.write_text(t.replace(old, new), encoding='utf-8', errors='surrogateescape')
print('LISTO: el HUD ya no mueve el boton de accion ni las piezas fuera de pantalla.')
