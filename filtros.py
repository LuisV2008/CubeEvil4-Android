#!/usr/bin/env python3
"""Amplia el ajuste "Color" de villageNight4 con 5 filtros nuevos: Sepia, Blanco y negro, Frio, Vision nocturna y Vivido
(los dos de antes siguen: Pelicula calida y Survival horror). Funciona en OpenGL y en Vulkan (mismo shader).
Ejecutar dentro de ~/cube-update."""
import re, sys
from pathlib import Path

ROOT = Path.cwd()
APP = 'port/android-decomp/app/src/main/'
CPP = APP + 'cpp/'
JAVA = APP + 'java/com/ast/re4decomp/'


def fail(msg):
    sys.exit('ERROR: ' + msg + '\nNo se cambio ningun archivo.')


def read(rel):
    p = ROOT / rel
    if not p.exists():
        fail('no existe ' + rel + ' (ejecutalo dentro de cube-update)')
    return p.read_text(encoding='utf-8', errors='surrogateescape')


def rep(text, old, new, where, count=1):
    n = text.count(old)
    if n != count:
        fail('%s: esperaba %d coincidencia(s) y hay %d de: %s' % (where, count, n, old[:70]))
    return text.replace(old, new)


out = {}

# ---- shader (OpenGL y Vulkan lo comparten) ----
rel = CPP + 'gx_fixed_shaders.h'
t = read(rel)
if 'float vig(float a)' in t:
    fail('esto ya esta aplicado')
t = rep(t, '    "vec3 scurve(vec3 c, float a) { return c + a * (c * c * (3.0 - 2.0 * c) - c); }\\n"\n',
        '    "vec3 scurve(vec3 c, float a) { return c + a * (c * c * (3.0 - 2.0 * c) - c); }\\n"\n'
        '    "float vig(float a) { return 1.0 - a * smoothstep(0.30, 0.90, length((vUv - 0.5) * vec2(1.5, 1.0))); }\\n"\n', rel + ' (vig)')
t = rep(t, '    "  } else {\\n"\n    "    g = vec3(l) + (c - vec3(l)) * 0.40;\\n"\n',
        '    "  } else if (mode == 2) {\\n"\n    "    g = vec3(l) + (c - vec3(l)) * 0.40;\\n"\n', rel + ' (modo 2)')
t = rep(t, '    "  }\\n"\n    "  o = vec4(mix(c, g, strength), t.a);\\n"\n',
        '    "  } else if (mode == 3) {\\n"\n'
        '    "    g = clamp(scurve(clamp(vec3(l) * vec3(1.10, 0.80, 0.50), 0.0, 1.0), 0.2), 0.0, 1.0);\\n"\n'
        '    "  } else if (mode == 4) {\\n"\n'
        '    "    g = clamp(scurve(vec3(l), 0.5), 0.0, 1.0) * vig(0.45);\\n"\n'
        '    "  } else if (mode == 5) {\\n"\n'
        '    "    g = vec3(l) + (c - vec3(l)) * 0.70;\\n"\n'
        '    "    g *= mix(vec3(0.82, 0.96, 1.18), vec3(1.0, 1.0, 1.02), clamp(l * 1.5, 0.0, 1.0));\\n"\n'
        '    "    g = clamp(scurve(clamp(g, 0.0, 1.0), 0.3), 0.0, 1.0);\\n"\n'
        '    "  } else if (mode == 6) {\\n"\n'
        '    "    g = vec3(0.12, 1.0, 0.28) * clamp(pow(l, 0.7) * 1.35, 0.0, 1.0) * vig(0.8);\\n"\n'
        '    "  } else if (mode == 7) {\\n"\n'
        '    "    g = vec3(l) + (c - vec3(l)) * 1.45;\\n"\n'
        '    "    g = clamp(scurve(clamp(g, 0.0, 1.0), 0.2), 0.0, 1.0);\\n"\n'
        '    "  } else {\\n"\n    "    g = c;\\n"\n'
        '    "  }\\n"\n    "  o = vec4(mix(c, g, strength), t.a);\\n"\n', rel + ' (fin)')
out[rel] = t

# ---- limites del modo ----
rel = CPP + 'gx_core.cpp'
out[rel] = rep(read(rel), 'this->colourMode = mode < 0 || mode > 2 ? 0 : mode;',
               'this->colourMode = mode < 0 || mode > 7 ? 0 : mode;', rel)

rel = CPP + 'core_mode.cpp'
t = read(rel)
t = rep(t, 'const int m = mode < 0 || mode > 2 ? 0 : mode, l = level >= 2 ? 2 : 1;',
        'const int m = mode < 0 || mode > 7 ? 0 : mode, l = level >= 2 ? 2 : 1;', rel)
t = rep(t, 'LOG("colour: %s, %s", m == 1 ? "warm film" : m == 2 ? "survival horror" : "off", l == 2 ? "strong" : "light");',
        'LOG("colour: mode %d, %s", m, l == 2 ? "strong" : "light");', rel + ' (log)')
out[rel] = t

# ---- menu ----
rel = JAVA + 'CoreMenu.java'
t = read(rel)
t = rep(t, 'return Math.max(0, Math.min(2, g.getInt(COLOUR_MODE, 0)));', 'return Math.max(0, Math.min(7, g.getInt(COLOUR_MODE, 0)));', rel)
t = rep(t, 'final int[] colourLabels = {R.string.ingame_off, R.string.ingame_colour_warm, R.string.ingame_colour_horror};',
        'final int[] colourLabels = {R.string.ingame_off, R.string.ingame_colour_warm, R.string.ingame_colour_horror,\n'
        '        R.string.ingame_colour_sepia, R.string.ingame_colour_noir, R.string.ingame_colour_cold,\n'
        '        R.string.ingame_colour_night, R.string.ingame_colour_vivid};', rel + ' (etiquetas)')
out[rel] = t

# ---- textos ----
NEW = {
    'values': ('Sepia', 'Black and white', 'Cold blue', 'Night vision', 'Vivid',
               'Warm film brings out the browns and golds; Survival horror pales the colours and hardens the contrast; Sepia, Black and white (with a dark edge), Cold blue (night, like RE2), Night vision (green, with a dark edge) and Vivid change the whole look. Strength sets how much.'),
    'values-es': ('Sepia', 'Blanco y negro', 'Azul frío', 'Visión nocturna', 'Vívido',
                  'Película cálida realza los marrones y dorados; Survival horror apaga los colores y endurece el contraste; Sepia, Blanco y negro (con borde oscuro), Azul frío (noche, como RE2), Visión nocturna (verde, con borde oscuro) y Vívido cambian todo el aspecto. Intensidad indica cuánto.'),
}
for folder, (sepia, noir, cold, night, vivid, helptext) in NEW.items():
    r = APP + 'res/%s/strings_ingame.xml' % folder
    t = read(r)
    lines = t.split('\n')
    idx = [i for i, l in enumerate(lines) if 'name="ingame_colour_help"' in l]
    if len(idx) != 1:
        fail(r + ': no encuentro ingame_colour_help')
    add = ['    <string name="ingame_colour_sepia">%s</string>' % sepia,
           '    <string name="ingame_colour_noir">%s</string>' % noir,
           '    <string name="ingame_colour_cold">%s</string>' % cold,
           '    <string name="ingame_colour_night">%s</string>' % night,
           '    <string name="ingame_colour_vivid">%s</string>' % vivid]
    lines[idx[0]] = '    <string name="ingame_colour_help">%s</string>' % helptext
    lines[idx[0] + 1:idx[0] + 1] = add
    out[r] = '\n'.join(lines)

for rel, text in out.items():
    (ROOT / rel).write_text(text, encoding='utf-8', errors='surrogateescape')
print('LISTO: filtros anadidos (Sepia, Blanco y negro, Azul frio, Vision nocturna, Vivido).')
