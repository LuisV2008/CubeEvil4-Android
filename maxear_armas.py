#!/usr/bin/env python3
"""Anade a villageNight4 "Mejorar mis armas" (Trucos > Armas): eliges el nivel de potencia, cadencia, recarga y capacidad
(Max o 1..7) y un boton lo aplica a TODAS las armas del maletin (nunca por encima del maximo de cada arma).
Ejecutar dentro de ~/cube-update. No necesita parche."""
import re, sys
from pathlib import Path

ROOT = Path.cwd()
APP = 'port/android-decomp/app/src/main/'
JAVA = APP + 'java/com/ast/re4decomp/'
RT = 'port/whole/runtime/'

TUNE_CPP = '''// "Upgrade my weapons" (villageNight4): the action 0x10000 | power << 12 | speed << 8 | reload << 4 | capacity; a nibble 0
// is the weapon's own highest level, 1..7 that level (never above the weapon's highest). Every tunable weapon in the
// case; the exclusive tune-up and what is not tunable (the endless rocket launcher) stay. A changed capacity fills the magazine.
static int tuneAll(int what)
{
    const int want[4] = {(what >> 12) & 0xF, (what >> 8) & 0xF, (what >> 4) & 0xF, what & 0xF};
    int n = 0;
    for (int id = 0; id <= 0xFE; id++) {
        if (itemType(id) != 1) {
            continue;
        }
        cItem* p = ItemMgr.search((u16) id);
        if (!p) {
            continue;
        }
        const int capBefore = p->getBulletLevel();
        for (int t = 0; t < 4; t++) {
            const int mx = WeaponId2MaxLevel((ITEM_ID) id, t);
            if (mx <= 0) {
                continue;
            }
            const int lv = (want[t] == 0 || want[t] > mx) ? mx : want[t];
            if (t == 0) {
                p->setPowerLevel(lv - 1);
            } else if (t == 1) {
                p->setSpeedLevel(lv - 1);
            } else if (t == 2) {
                p->setReloadLevel(lv - 1);
            } else {
                p->setBulletLevel(lv - 1);
            }
        }
        if (p->getBulletLevel() != capBefore) {
            const u16 full = WeaponId2ChargeNum((ITEM_ID) id, p->getBulletLevel() + 1);
            if (full != 0xFF) {
                p->bullet = (u16) ((p->bullet & 0xE000) | (full & 0x1FFF));
            }
        }
        if (ItemMgr.weapon() == p) {
            ItemMgr.arm(p);
        }
        re4_log("cheat: tune weapon 0x%02x -> levels 0x%04x", id, p->lv);
        n++;
    }
    re4_log("cheat: upgrade my weapons: %d weapons", n);
    return 1;
}

'''

UI = '''    // (villageNight4) "Upgrade my weapons": the four levels at your liking, for every weapon in the case
    LinearLayout tuneGroup = labelledOptions(R.string.tune_side);
    MenuLayout.Buttons tuneA = cheatRow(tuneGroup);
    MenuLayout.Buttons tuneB = cheatRow(tuneGroup);
    final String[] tuneLabels = {s(R.string.tune_max), "1", "2", "3", "4", "5", "6", "7"};
    selector(tuneA, R.string.tune_power, tuneLabels, tuneLv[0], 0, i -> tuneLv[0] = i);
    selector(tuneA, R.string.tune_speed, tuneLabels, tuneLv[1], 0, i -> tuneLv[1] = i);
    selector(tuneB, R.string.tune_reload, tuneLabels, tuneLv[2], 0, i -> tuneLv[2] = i);
    selector(tuneB, R.string.tune_capacity, tuneLabels, tuneLv[3], 0, i -> tuneLv[3] = i);
    MenuLayout.Buttons tuneC = cheatRow(tuneGroup);
    cellAction(tuneC, s(R.string.tune_apply), v -> {
      v.setSelected(true); main.postDelayed(() -> v.setSelected(false), CHEAT_FLASH_MS);
      cheatAction(0x10000 | (tuneLv[0] << 12) | (tuneLv[1] << 8) | (tuneLv[2] << 4) | tuneLv[3], s(R.string.tune_apply), false);
    });
    help(R.string.tune_help);
'''


def fail(msg):
    sys.exit('ERROR: ' + msg + '\\nNo se cambio ningun archivo.')


if not (ROOT / 'port/whole/runtime/cheats.cpp').exists():
    fail('ejecutalo dentro de la carpeta cube-update')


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

rel = RT + 'cheats.cpp'
t = read(rel)
if 'tuneAll' in t:
    fail('esto ya esta aplicado')
t = before(t, '// "Into the case" (kPicks): 1 put in, 2 owned already', TUNE_CPP, rel + ' (funcion)')
out[rel] = rep(t, '        return putPick(k);  // (1.2.3) "Into the case"\n    }\n',
               '        return putPick(k);  // (1.2.3) "Into the case"\n    }\n    if (what >= 0x10000) {\n        return tuneAll(what);\n    }\n', rel + ' (llamada)')

rel = RT + 'core_api.cpp'
out[rel] = sub(read(rel), r'(\(what < 1 \|\| what > \d+\) && \(what < 0x100 \|\| what > 0x1FF\))\) return 0;',
               r'\1 && (what < 0x10000 || what > 0x1FFFF)) return 0;', 1, rel)

rel = JAVA + 'CoreMenu.java'
t = read(rel)
t = before(t, '  /** A selector of the cheat page\'s "Into the case" (1.2.3)', '  /** "Upgrade my weapons": the levels chosen (0 = the highest, 1..7). */\n  static final int[] tuneLv = {0, 0, 0, 0};\n', rel + ' (campo)')
out[rel] = after(t, '    cheatPicker(picks2, R.string.ingame_cheat_pick_grenade, PICK_GRENADES, PICK_GRENADE_NAMES);', UI.rstrip('\n'), rel + ' (menu)')

STR = {
    'values': (('tune_side', 'Upgrade'), ('tune_power', 'Power'), ('tune_speed', 'Fire rate'), ('tune_reload', 'Reload'),
               ('tune_capacity', 'Capacity'), ('tune_max', 'Max'), ('tune_apply', 'Upgrade my weapons'),
               ('tune_help', 'Upgrade my weapons: choose the level of each stat (Max, or 1 to 7; never above the highest of each weapon) and press the button: every weapon in the case gets them, and its magazine is filled when the capacity changes. Only while Leon plays, outside the case, the map and the cutscenes.')),
    'values-es': (('tune_side', 'Mejora'), ('tune_power', 'Potencia'), ('tune_speed', 'Cadencia'), ('tune_reload', 'Recarga'),
                  ('tune_capacity', 'Capacidad'), ('tune_max', 'Máx'), ('tune_apply', 'Mejorar mis armas'),
                  ('tune_help', 'Mejorar mis armas: elige el nivel de cada característica (Máx, o de 1 a 7; nunca por encima del máximo de cada arma) y pulsa el botón: todas las armas del maletín los reciben, y su cargador se llena si cambia la capacidad. Solo mientras juega Leon, fuera del maletín, el mapa y las secuencias.')),
}
for folder, items in STR.items():
    r = APP + 'res/%s/strings_ingame.xml' % folder
    add = '\n'.join('    <string name="%s">%s</string>' % (k, v) for k, v in items)
    s = read(r)
    if s.count('</resources>') != 1:
        fail('strings: no hay un </resources> unico en ' + r)
    out[r] = s.replace('</resources>', add + '\n</resources>')

for rel, text in out.items():
    (ROOT / rel).write_text(text, encoding='utf-8', errors='surrogateescape')
print('LISTO: "Mejorar mis armas" en Trucos > Armas.')
