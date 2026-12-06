#!/usr/bin/env python3
"""Arreglo: la retícula dinámica y la mirilla Requiem no se activaban porque la app (JNI) recortaba la mira a 0..3 y
mandaba el rayo. Ahora deja pasar hasta 5. Ejecutar dentro de ~/cube-update."""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
p = Path('port/android-decomp/app/src/main/cpp/core_mode.cpp')
if not p.exists():
    sys.exit('ERROR: ejecutalo dentro de cube-update')
t = p.read_text(encoding='utf-8', errors='surrogateescape')
old = '(sight <= 3 ? sight : 0) << 4;'
if t.count(old) != 1:
    sys.exit('ERROR: no encuentro la linea (ya aplicado, o la app cambio)')
p.write_text(t.replace(old, '(sight <= 5 ? sight : 0) << 4;'), encoding='utf-8', errors='surrogateescape')
print('LISTO: la mira dinamica y la Requiem ya llegan al juego.')
