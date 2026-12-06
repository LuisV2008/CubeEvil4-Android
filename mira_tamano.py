#!/usr/bin/env python3
"""Ajustes de la mirilla (Requiem y dinamica): tamano y grosor, de 40 % a 400 %, en Apariencia > Mirilla.
Necesita mira_requiem.py y randomizador.py ya aplicados. Ejecutar dentro de ~/cube-update."""
import re, sys
from pathlib import Path

ROOT = Path.cwd()
sys.dont_write_bytecode = True
APP = 'port/android-decomp/app/src/main/'
JAVA = APP + 'java/com/ast/re4decomp/'
RT = 'port/whole/runtime/'


def fail(msg):
    sys.exit('ERROR: ' + msg + '\nNo se cambio ningun archivo.')


def read(rel):
    p = ROOT / rel
    if not p.exists():
        fail('no existe ' + rel + ' (ejecutalo dentro de cube-update)')
    return p.read_text(encoding='utf-8', errors='surrogateescape')


def rep(text, old, new, where):
    n = text.count(old)
    if n != 1:
        fail('%s: esperaba 1 coincidencia y hay %d de: %s' % (where, n, old[:80]))
    return text.replace(old, new)


def sub(text, pattern, repl, count, where):
    new, n = re.subn(pattern, repl, text, flags=re.M)
    if n != count:
        fail('%s: esperaba %d coincidencia(s) de %r y hay %d' % (where, count, pattern, n))
    return new


def after(text, piece, add, where):
    lines = text.split('\n')
    hits = [i for i, l in enumerate(lines) if piece in l]
    if len(hits) != 1:
        fail('%s: esperaba 1 linea con %r y hay %d' % (where, piece, len(hits)))
    lines[hits[0] + 1:hits[0] + 1] = add.split('\n')
    return '\n'.join(lines)


def before(text, piece, add, where):
    lines = text.split('\n')
    hits = [i for i, l in enumerate(lines) if piece in l]
    if len(hits) != 1:
        fail('%s: esperaba 1 linea con %r y hay %d' % (where, piece, len(hits)))
    lines[hits[0]:hits[0]] = add.split('\n')
    return '\n'.join(lines)


out = {}

# ---------------- dibujo (laser_colour.cpp) ----------------
rel = RT + 'laser_colour.cpp'
t = read(rel)
if 'gSightSize' in t:
    fail('esto ya esta aplicado')
if 'kReq' not in t:
    fail('falta mira_requiem.py (aplicalo primero)')
t = rep(t, 'void re4_core_set_laser_rgb(int rgb)',
        '// "Crosshair size": the Requiem and the dynamic crosshair\'s size and thickness in percent (villageNight4)\n'
        'volatile int gSightSize = 100, gSightThick = 100;\n\n'
        'void re4_core_set_sight_size(int size, int thick)\n{\n'
        '    gSightSize = size < 40 ? 40 : (size > 400 ? 400 : size);\n'
        '    gSightThick = thick < 40 ? 40 : (thick > 400 ? 400 : thick);\n}\n\n'
        'void re4_core_set_laser_rgb(int rgb)', rel + ' (setter)')
t = rep(t, '    int kind;    // the Requiem crosshair', '    f32 sc, th;  // size and thickness (1 = as drawn)\n    int kind;    // the Requiem crosshair', rel + ' (struct)')
t = rep(t, '    c->kind = c->req ? reqKind() : 0;\n', '    c->kind = c->req ? reqKind() : 0;\n    c->sc = (f32) gSightSize / 100.0f;\n    c->th = (f32) gSightThick / 100.0f;\n', rel + ' (fill)')
t = rep(t, 'const f32 edge = 0.55f, g = c->gap;', 'const f32 edge = 0.55f * c->th, g = c->gap;', rel + ' (edge)')
t = rep(t, 'const f32 d = 2.6f + g * 0.8f, sq = 0.55f;', 'const f32 d = (2.6f + g * 0.8f) * c->sc, sq = 0.55f * c->th;', rel + ' (diag)')
t = rep(t, 'const f32 px = c->x + sx * (d + i * 1.3f), py = c->y + sy * (d + i * 1.3f);',
        'const f32 px = c->x + sx * (d + i * 1.3f * c->sc), py = c->y + sy * (d + i * 1.3f * c->sc);', rel + ' (diag 2)')
t = rep(t, 'const f32 rad = 8.0f + g * 1.4f;', 'const f32 rad = (8.0f + g * 1.4f) * c->sc;', rel + ' (rad)')
t = rep(t, 'const f32 px = c->x + sx * (rad + 0.25f * (9 - k * k) / 3.0f), py = c->y + k * 1.7f;',
        'const f32 px = c->x + sx * (rad + 0.25f * (9 - k * k) / 3.0f * c->sc), py = c->y + k * 1.7f * c->sc;', rel + ' (bracket)')
t = rep(t, '                    q[n][0] = px - 0.5f;\n                    q[n][1] = py - 1.0f;\n                    q[n][2] = px + 0.5f;\n                    q[n][3] = py + 1.0f;\n',
        '                    q[n][0] = px - 0.5f * c->th;\n                    q[n][1] = py - 1.0f * c->sc;\n                    q[n][2] = px + 0.5f * c->th;\n                    q[n][3] = py + 1.0f * c->sc;\n', rel + ' (bars)')
t = rep(t, 'const f32 gap = 2.0f + g, len = 2.2f, half = 0.45f, dot = 0.45f;',
        'const f32 gap = (2.0f + g) * c->sc, len = 2.2f * c->sc, half = 0.45f * c->th, dot = 0.45f * c->th;', rel + ' (pistol)')
t = rep(t, 'const f32 gap = 1.4f + c->gap, len = 3.8f, half = 0.55f, edge = 0.6f, dot = 0.6f;',
        'const f32 gap = (1.4f + c->gap) * c->sc, len = 3.8f * c->sc, half = 0.55f * c->th, edge = 0.6f * c->th, dot = 0.6f * c->th;', rel + ' (dynamic)')
out[rel] = t

# ---------------- IPC ----------------
rel = RT + 're4_core_ipc.h'
t = read(rel)
m = re.search(r'enum MsgType : uint32_t \{(.*?)\n\};', t, re.S)
if not m or 'kSetRandomizer' not in m.group(1):
    fail('falta randomizador.py (aplicalo primero)')
codes = [int(x) for x in re.findall(r'^\s*k\w+\s*=\s*(\d+)\s*,', m.group(1), re.M)]
CODE = max(codes) + 1
out[rel] = sub(t, r'^(\s*kSetRandomizer\s*=\s*\d+,.*)$',
               lambda m: m.group(1) + '\n    kSetSightSize = %d,     // a = size %%, b = thickness %% of the Requiem / dynamic crosshair (re4_core_set_sight_size)' % CODE, 1, rel)

rel = RT + 're4_core.h'
out[rel] = after(read(rel), 'void re4_core_set_randomizer(int flags, int seed);',
                 '/* The Requiem / dynamic crosshair\'s size and thickness in percent (40..400); runtime/laser_colour.cpp; any thread */\nvoid re4_core_set_sight_size(int size, int thick);', rel)

rel = RT + 'core_ipc_client.cpp'
out[rel] = sub(read(rel), r'(^void re4ipc_set_randomizer\(int flags, int seed\)\n\{\n.*\n\}\n)',
               lambda m: m.group(1) + '\n// The crosshair\'s size and thickness: to the core process, no reply\nvoid re4ipc_set_sight_size(int size, int thick)\n{\n    post(kSetSightSize, size, thick, 0);\n}\n', 1, rel)

rel = RT + 're4_core_client.h'
out[rel] = after(read(rel), 'void re4ipc_set_randomizer(int flags, int seed);', 'void re4ipc_set_sight_size(int size, int thick);', rel)

rel = 'port/whole/host/coreproc.cpp'
t = read(rel)
t = after(t, 'void (*setRandomizer)(int, int);', '    void (*setSightSize)(int, int);  // optional: the crosshair\'s size', rel)
t = after(t, 'bind(core.setRandomizer, "re4_core_set_randomizer", false);', '    bind(core.setSightSize, "re4_core_set_sight_size", false);', rel)
out[rel] = sub(t, r'(        case kSetRandomizer:\n.*\n            break;\n)',
               lambda m: m.group(1) + '        case kSetSightSize:\n            if (core.setSightSize) core.setSightSize(h.a, h.b);\n            break;\n', 1, rel)

rel = APP + 'cpp/core_mode.cpp'
t = read(rel)
t = after(t, 'void (*setRandomizer)(int, int){};', '  void (*setSightSize)(int, int){};  // optional: the crosshair\'s size', rel)
t = after(t, 'api.setRandomizer = reinterpret_cast<void (*)(int, int)>(dlsym(api.main, "re4_core_set_randomizer"));',
          '  api.setSightSize = reinterpret_cast<void (*)(int, int)>(dlsym(api.main, "re4_core_set_sight_size"));', rel)
t = after(t, 'api.setRandomizer = re4ipc_set_randomizer;', '  api.setSightSize = re4ipc_set_sight_size;', rel)
out[rel] = before(t, 'Java_com_ast_re4decomp_CoreBridge_setRandomizer(',
                  'extern "C" JNIEXPORT void JNICALL Java_com_ast_re4decomp_CoreBridge_setSightSize(JNIEnv *, jclass, jint size, jint thick) {\n'
                  '  if (api.setSightSize) api.setSightSize(size, thick);\n}\n', rel)

rel = JAVA + 'CoreBridge.java'
out[rel] = after(read(rel), 'public static native void setRandomizer(int flags, int seed);', '  public static native void setSightSize(int size, int thick);', rel)

# ---------------- Apariencia ----------------
rel = JAVA + 'AppearanceDialog.java'
t = read(rel)
t = rep(t, 'RD_OBJ = "rdObj",', 'SIGHT_SIZE = "apSightSize", SIGHT_THICK = "apSightThick", RD_OBJ = "rdObj",', rel + ' (claves)')
t = after(t, 'private TextView rdSeedVal;', '  private TextView sightSizeVal, sightThickVal;', rel + ' (campos)')
t = after(t, 'CoreBridge.setRandomizer(p.getInt(RD_OBJ, 0) | (p.getInt(RD_STAT, 0) << 2), p.getInt(RD_SEED, 1));',
          '    CoreBridge.setSightSize(p.getInt(SIGHT_SIZE, 100), p.getInt(SIGHT_THICK, 100));', rel + ' (applyAll)')
SECTION = '''    // ----- the crosshair's size and thickness
    list.addView(heading(getContext().getString(R.string.sight_title)));
    sightSizeVal = row(list, getContext().getString(R.string.sight_size), 10, 50, d -> {
      prefs.edit().putInt(SIGHT_SIZE, Math.max(40, Math.min(400, prefs.getInt(SIGHT_SIZE, 100) + d))).apply();
      sendSight();
      refresh();
    });
    sightThickVal = row(list, getContext().getString(R.string.sight_thick), 10, 50, d -> {
      prefs.edit().putInt(SIGHT_THICK, Math.max(40, Math.min(400, prefs.getInt(SIGHT_THICK, 100) + d))).apply();
      sendSight();
      refresh();
    });'''
t = before(t, '// ----- the randomizer', SECTION, rel + ' (seccion)')
t = before(t, 'private void sendRand() {',
           '  private void sendSight() {\n    CoreBridge.setSightSize(prefs.getInt(SIGHT_SIZE, 100), prefs.getInt(SIGHT_THICK, 100));\n  }\n', rel + ' (envio)')
t = after(t, 'if (rdObjBtn == null) return;',
          '    sightSizeVal.setText(prefs.getInt(SIGHT_SIZE, 100) + "%");\n    sightThickVal.setText(prefs.getInt(SIGHT_THICK, 100) + "%");', rel + ' (refresh)')
out[rel] = t

STR = {
    'values': (('sight_title', 'Crosshair (Requiem and dynamic)'), ('sight_size', 'Size'), ('sight_thick', 'Thickness')),
    'values-es': (('sight_title', 'Mirilla (Requiem y dinámica)'), ('sight_size', 'Tamaño'), ('sight_thick', 'Grosor')),
}
for folder, items in STR.items():
    r = APP + 'res/%s/strings_ingame.xml' % folder
    add = '\n'.join('    <string name="%s">%s</string>' % (k, v) for k, v in items)
    out[r] = after(read(r), 'name="rd_title"', add, r)

for rel, text in out.items():
    (ROOT / rel).write_text(text, encoding='utf-8', errors='surrogateescape')
print('LISTO: tamano y grosor de la mirilla en Apariencia (codigo IPC %d).' % CODE)
