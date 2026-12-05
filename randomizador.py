#!/usr/bin/env python3
"""Anade a villageNight4 el "Randomizador" (en Apariencia): los objetos del mundo, las cajas, los barriles y los enemigos
sueltan otros objetos (mismo tipo, o caos con armas) y las armas que recoges traen estadisticas al azar.
Necesita muni_enemigos.py y apariencia.py ya aplicados. Ejecutar dentro de ~/cube-update."""
import difflib, re, subprocess, sys, tempfile
from pathlib import Path

ROOT = Path.cwd()
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / 'port' / 'tools'))
NAME = '0903-randomizer'
PATCH = ROOT / 'port/whole/patches' / (NAME + '.patch')
APP = 'port/android-decomp/app/src/main/'
JAVA = APP + 'java/com/ast/re4decomp/'
RT = 'port/whole/runtime/'
CPP = '// "Randomizer" (villageNight4, patch 0903): objects of the world and of drops become other ones, and a weapon picked up has\n// random tune levels. Mode 1 keeps the kind (ammo for ammo, herb for herb, weapon for weapon); mode 2 is chaos: weapons,\n// ammo and healing mix. Keys, treasures, files, money and everything else are never touched, so the story cannot be blocked.\n// World items (sceAtSetItem) are chosen from the seed, the room and the place, so the same seed gives the same result and\n// the same item stays the same one every frame; the drops of boxes, barrels and enemies (SceAtCreateItemAt) are random.\nstatic std::atomic<int> gRandObj(0), gRandStat(0), gRandSeed(1);\nstatic unsigned gRandState = 88172645u;\nstatic const u16 kRandWeapons[] = {0x21, 0x23, 0x25, 0x27, 0x29, 0x2A, 0x2C, 0x2D, 0x2E, 0x2F, 0x30, 0x36};\nstatic const u16 kRandAmmo[] = {0x04, 0x20, 0x18, 0x07, 0x00, 0x46, 0x72};\nstatic const u16 kRandHeal[] = {0x01, 0x05, 0x06, 0x08, 0x09, 0x0A, 0x0E};\n\nvoid re4_core_set_randomizer(int flags, int seed)\n{\n    gRandObj.store((flags & 3) > 2 ? 0 : (flags & 3));\n    gRandStat.store((flags >> 2) & 1);\n    gRandSeed.store(seed);\n}\n\nstatic unsigned randMix(unsigned h)\n{\n    h ^= h >> 16;\n    h *= 0x7feb352du;\n    h ^= h >> 15;\n    h *= 0x846ca68bu;\n    h ^= h >> 16;\n    return h;\n}\n\nstatic unsigned randNext()\n{\n    gRandState ^= gRandState << 13;\n    gRandState ^= gRandState >> 17;\n    gRandState ^= gRandState << 5;\n    return gRandState;\n}\n\nstatic int randKind(int id)  // 1 weapon, 2 ammo, 3 healing, 0 untouchable\n{\n    for (u16 w : kRandWeapons) {\n        if (w == id) return 1;\n    }\n    for (u16 a : kRandAmmo) {\n        if (a == id) return 2;\n    }\n    for (u16 h : kRandHeal) {\n        if (h == id) return 3;\n    }\n    return 0;\n}\n\n// fixed = 1: from the hash alone (world items); 0: a fresh random one (drops). pos: the item\'s position (or null)\nextern "C" void re4_rand_item(int* id, int* num, const float* pos, int fixed)\n{\n    const int mode = gRandObj.load(std::memory_order_relaxed);\n    if (mode <= 0 || !id || !num || *id < 0 || *id > 0xFE) {\n        return;\n    }\n    const int kind = randKind(*id);\n    if (kind == 0) {\n        return;\n    }\n    unsigned h;\n    if (fixed && pos) {\n        h = randMix((unsigned) gRandSeed.load(std::memory_order_relaxed) * 2654435761u ^ (unsigned) pG->room_id * 40503u ^\n                    (unsigned) (int) (pos[0] / 10.0f) * 73856093u ^ (unsigned) (int) (pos[2] / 10.0f) * 19349663u);\n    } else {\n        h = randNext();\n    }\n    int to = kind;\n    if (mode == 2) {\n        const unsigned r = h % 100u;\n        to = r < 25 ? 1 : (r < 65 ? 2 : 3);\n    }\n    h = randMix(h + 0x9e3779b9u);\n    int pick;\n    if (to == 1) {\n        pick = kRandWeapons[h % (sizeof(kRandWeapons) / sizeof(kRandWeapons[0]))];\n    } else if (to == 2) {\n        pick = kRandAmmo[h % (sizeof(kRandAmmo) / sizeof(kRandAmmo[0]))];\n    } else {\n        pick = kRandHeal[h % (sizeof(kRandHeal) / sizeof(kRandHeal[0]))];\n    }\n    int n = 1;\n    if (to == 2) {\n        const long maxNew = itemMaxNum((ITEM_ID) pick), def = itemDefNum((ITEM_ID) pick) > 0 ? itemDefNum((ITEM_ID) pick) : 10;\n        long c = def * (long) (1 + (int) ((h >> 8) % 3u));\n        n = (int) (maxNew > 0 && c > maxNew ? maxNew : c);\n    }\n    *id = pick;\n    *num = n;\n}\n\n// The new weapon in the inventory gets random tune levels (power, speed, reload, capacity), each from 0 to the weapon\'s top.\nextern "C" int re4_rand_get(int id, int num)\n{\n    const int r = ItemMgr.get((ITEM_ID) id, num);\n    if (!r || !gRandStat.load(std::memory_order_relaxed) || id < 0 || id > 0xFE || itemType((ITEM_ID) id) != 1 || id == 0x34 ||\n        id == 0x40) {\n        return r;\n    }\n    cItem* p = ItemMgr.newbie();\n    if (!p || p->id != id) {\n        return r;\n    }\n    int lv[4];\n    for (int t = 0; t < 4; t++) {\n        const int top = WeaponId2MaxLevel((ITEM_ID) id, t);\n        lv[t] = top > 1 ? (int) (randNext() % (unsigned) top) : 0;\n    }\n    p->setPowerLevel(lv[0]);\n    p->setSpeedLevel(lv[1]);\n    p->setReloadLevel(lv[2]);\n    p->setBulletLevel(lv[3]);\n    const unsigned n = WeaponId2ChargeNum((ITEM_ID) id, lv[3] + 1);\n    p->bullet = (u16) ((p->bullet & 0xE000) | (n & 0x1FFF));\n    return r;\n}\n\n'


def fail(msg):
    sys.exit('ERROR: ' + msg + '\nNo se cambio ningun archivo.')


if not (ROOT / 'port/tools/whole_make_patch.py').exists():
    fail('ejecutalo dentro de la carpeta cube-update')
if PATCH.exists():
    fail('esto ya esta aplicado')
if not (ROOT / 'port/whole/patches/0902-enemy-ammo-drop.patch').exists():
    fail('falta muni_enemigos.py (aplicalo primero)')
import whole_make_patch as _wmp
_orig_sections = _wmp.file_sections


def _sections(patch_text, rel):
    part = _orig_sections(patch_text, rel)
    return ''.join(l for l in part.splitlines(True)
                   if not l.startswith(('diff --git ', 'index ', 'new file mode ', 'deleted file mode ', 'similarity ')))


_wmp.file_sections = _sections
base_text = _wmp.base_text


def read(rel):
    return (ROOT / rel).read_text(encoding='utf-8', errors='surrogateescape')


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


# ---------------- codigo del juego (parche nuevo) ----------------
def item_h(t):
    return after(t, 'extern cItemMgr ItemMgr;',
                 'extern "C" void re4_rand_item(int* id, int* num, const float* pos, int fixed); /* port (patch 0903): runtime/aim_options.cpp, "Randomizer" */\n'
                 'extern "C" int re4_rand_get(int id, int num); /* port (patch 0903) */', 'item.h')


def sce_at(t):
    t = rep(t, '    cObj* obj;\n\n#line 4005 "D:/Bio4/Prog/sce_at.cpp"\n',
            '    cObj* obj;\n'
            '    if (saveNo < 0) { int rid = (int) id, rnum = num; re4_rand_item(&rid, &rnum, (const float*) pos, 0); id = (ITEM_ID) rid; num = rnum; } /* port (patch 0903) */\n\n'
            '#line 4005 "D:/Bio4/Prog/sce_at.cpp"\n', 'sce_at (SceAtCreateItemAt)')
    return rep(t, '    w->waiting_type = 0;\n    w->waiting_no = 0;\n    if (!(it->ctrl_flag & 0x80)) {\n',
               '    { int rid = it->item_id, rnum = it->item_num; if (rid < 0x1000) { re4_rand_item(&rid, &rnum, (const float*) &it->item_pos, 1); '
               'it->item_id = (u16) rid; it->item_num = (u16) rnum; } } /* port (patch 0903) */\n'
               '    w->waiting_type = 0;\n    w->waiting_no = 0;\n    if (!(it->ctrl_flag & 0x80)) {\n', 'sce_at (sceAtSetItem)')


def ss_pzzl(t):
    return rep(t, '        ItemMgr.get(wk->get_item_id, wk->get_item_num);\n',
               '        re4_rand_get(wk->get_item_id, wk->get_item_num); /* port (patch 0903) */\n', 'ss_pzzl')


GAME = {'include/item.h': item_h, 'src/game/sce_at.cpp': sce_at, 'src/Sscrn/ss_pzzl.cpp': ss_pzzl}
patch = ''
for rel, edit in GAME.items():
    old = base_text(NAME, rel)
    new = edit(old)
    patch += ''.join(difflib.unified_diff(old.splitlines(True), new.splitlines(True), 'a/' + rel, 'b/' + rel))

out = {}

# ---------------- runtime ----------------
rel = RT + 'aim_options.cpp'
t = read(rel)
out[rel] = before(t, 'void re4_aim_set(int bits)', CPP, rel)

# ---------------- IPC ----------------
rel = RT + 're4_core_ipc.h'
t = read(rel)
m = re.search(r'enum MsgType : uint32_t \{(.*?)\n\};', t, re.S)
if not m or 'kSetAmmoDrop' not in m.group(1):
    fail('falta muni_enemigos.py (aplicalo primero)')
codes = [int(x) for x in re.findall(r'^\s*k\w+\s*=\s*(\d+)\s*,', m.group(1), re.M)]
CODE = max(codes) + 1
out[rel] = sub(t, r'^(\s*kSetAmmoDrop\s*=\s*\d+,.*)$',
               lambda m: m.group(1) + '\n    kSetRandomizer = %d,    // a = objects (bits 0-1) | weapon stats << 2, b = seed (re4_core_set_randomizer)' % CODE, 1, rel)

rel = RT + 're4_core.h'
out[rel] = after(read(rel), 'void re4_core_set_ammo_drop(int mode, int type);',
                 '/* "Randomizer": flags = objects 0..2 | weapon stats << 2, and the seed; runtime/aim_options.cpp, patch 0903; any thread */\nvoid re4_core_set_randomizer(int flags, int seed);', rel)

rel = RT + 'core_ipc_client.cpp'
out[rel] = sub(read(rel), r'(^void re4ipc_set_ammo_drop\(int mode, int type\)\n\{\n.*\n\}\n)',
               lambda m: m.group(1) + '\n// "Randomizer": to the core process, no reply\nvoid re4ipc_set_randomizer(int flags, int seed)\n{\n    post(kSetRandomizer, flags, seed, 0);\n}\n', 1, rel)

rel = RT + 're4_core_client.h'
out[rel] = after(read(rel), 'void re4ipc_set_ammo_drop(int mode, int type);', 'void re4ipc_set_randomizer(int flags, int seed);', rel)

rel = 'port/whole/host/coreproc.cpp'
t = read(rel)
t = after(t, 'void (*setAmmoDrop)(int, int);', '    void (*setRandomizer)(int, int);  // optional: "Randomizer"', rel)
t = after(t, 'bind(core.setAmmoDrop, "re4_core_set_ammo_drop", false);', '    bind(core.setRandomizer, "re4_core_set_randomizer", false);', rel)
out[rel] = sub(t, r'(        case kSetAmmoDrop:\n.*\n            break;\n)',
               lambda m: m.group(1) + '        case kSetRandomizer:\n            if (core.setRandomizer) core.setRandomizer(h.a, h.b);\n            break;\n', 1, rel)

# ---------------- app: JNI y Java ----------------
rel = APP + 'cpp/core_mode.cpp'
t = read(rel)
t = after(t, 'void (*setAmmoDrop)(int, int){};', '  void (*setRandomizer)(int, int){};  // optional: "Randomizer"', rel)
t = after(t, 'api.setAmmoDrop = reinterpret_cast<void (*)(int, int)>(dlsym(api.main, "re4_core_set_ammo_drop"));',
          '  api.setRandomizer = reinterpret_cast<void (*)(int, int)>(dlsym(api.main, "re4_core_set_randomizer"));', rel)
t = after(t, 'api.setAmmoDrop = re4ipc_set_ammo_drop;', '  api.setRandomizer = re4ipc_set_randomizer;', rel)
out[rel] = before(t, 'Java_com_ast_re4decomp_CoreBridge_setAmmoDrop(',
                  'extern "C" JNIEXPORT void JNICALL Java_com_ast_re4decomp_CoreBridge_setRandomizer(JNIEnv *, jclass, jint flags, jint seed) {\n  if (api.setRandomizer) api.setRandomizer(flags, seed);\n}\n', rel)

rel = JAVA + 'CoreBridge.java'
out[rel] = after(read(rel), 'public static native void setAmmoDrop(int mode, int type);', '  public static native void setRandomizer(int flags, int seed);', rel)

rel = JAVA + 'AppearanceDialog.java'
t = read(rel)
if not (ROOT / rel).exists() or 'HUD_X' not in t:
    fail('falta apariencia.py (aplicalo primero)')
t = rep(t, 'HUD_X = "apHudX"', 'RD_OBJ = "rdObj", RD_STAT = "rdStat", RD_SEED = "rdSeed", HUD_X = "apHudX"', rel + ' (claves)')
t = after(t, 'private Button onButton;', '  private Button rdObjBtn, rdStatBtn;\n  private TextView rdSeedVal;', rel + ' (campos)')
t = after(t, 'CoreBridge.setMinimapMove(p.getInt(MAP_X, 0), p.getInt(MAP_Y, 0));',
          '    CoreBridge.setRandomizer(p.getInt(RD_OBJ, 0) | (p.getInt(RD_STAT, 0) << 2), p.getInt(RD_SEED, 1));', rel + ' (applyAll)')
SECTION = '''    // ----- the randomizer
    list.addView(heading(getContext().getString(R.string.rd_title)));
    rdObjBtn = small("", v -> {
      prefs.edit().putInt(RD_OBJ, (prefs.getInt(RD_OBJ, 0) + 1) % 3).apply();
      sendRand();
      refresh();
    });
    list.addView(rdObjBtn, new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, dp(46)));
    rdStatBtn = small("", v -> {
      prefs.edit().putInt(RD_STAT, prefs.getInt(RD_STAT, 0) != 0 ? 0 : 1).apply();
      sendRand();
      refresh();
    });
    list.addView(rdStatBtn, new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, dp(46)));
    rdSeedVal = row(list, getContext().getString(R.string.rd_seed), 1, 10, d -> {
      prefs.edit().putInt(RD_SEED, Math.max(0, Math.min(99999, prefs.getInt(RD_SEED, 1) + d))).apply();
      sendRand();
      refresh();
    });
    TextView rdHint = text(getContext().getString(R.string.rd_hint), 13, false);
    rdHint.setPadding(0, dp(4), 0, 0);
    list.addView(rdHint);'''
t = before(t, 'TextView hint = text(getContext().getString(R.string.ap_hint), 13, false);', SECTION, rel + ' (seccion)')
METHODS = '''  private void sendRand() {
    CoreBridge.setRandomizer(prefs.getInt(RD_OBJ, 0) | (prefs.getInt(RD_STAT, 0) << 2), prefs.getInt(RD_SEED, 1));
  }

  private void refreshRand() {
    if (rdObjBtn == null) return;
    final int m = prefs.getInt(RD_OBJ, 0);
    rdObjBtn.setText(getContext().getString(m == 0 ? R.string.rd_obj_off : (m == 1 ? R.string.rd_obj_same : R.string.rd_obj_chaos)));
    rdObjBtn.setBackground(m != 0 ? shape(0xff3f7a46, 0xff9be0a5, 6) : shape(0xff2c362c, 0xff55705a, 6));
    final boolean s = prefs.getInt(RD_STAT, 0) != 0;
    rdStatBtn.setText(getContext().getString(s ? R.string.rd_stat_on : R.string.rd_stat_off));
    rdStatBtn.setBackground(s ? shape(0xff3f7a46, 0xff9be0a5, 6) : shape(0xff2c362c, 0xff55705a, 6));
    rdSeedVal.setText(String.valueOf(prefs.getInt(RD_SEED, 1)));
  }
'''
t = before(t, 'private void reset() {', METHODS, rel + ' (metodos)')
t = after(t, 'final boolean on = prefs.getBoolean(LASER_ON, false);', '    refreshRand();', rel + ' (refresh)')
out[rel] = t

STR = {
    'values': (
        ('rd_title', 'Randomizer'), ('rd_obj_off', 'Objects: OFF'), ('rd_obj_same', 'Objects: same kind'),
        ('rd_obj_chaos', 'Objects: chaos (weapons too)'), ('rd_stat_on', 'Random weapon stats: ON'),
        ('rd_stat_off', 'Random weapon stats: OFF'), ('rd_seed', 'Seed'),
        ('rd_hint', 'Same kind: ammo for ammo, herbs for herbs, weapons for weapons. Chaos: weapons, ammo and healing mix, also in boxes, barrels and enemy drops. Keys, treasures, files and money never change. The seed fixes the objects lying in the world. It applies to the rooms you enter after the change. Random weapon stats: a weapon you pick up has random power, speed, reload and capacity.')),
    'values-es': (
        ('rd_title', 'Randomizador'), ('rd_obj_off', 'Objetos: NO'), ('rd_obj_same', 'Objetos: mismo tipo'),
        ('rd_obj_chaos', 'Objetos: caos (con armas)'), ('rd_stat_on', 'Estadísticas de armas al azar: SÍ'),
        ('rd_stat_off', 'Estadísticas de armas al azar: NO'), ('rd_seed', 'Semilla'),
        ('rd_hint', 'Mismo tipo: munición por munición, hierbas por hierbas, armas por armas. Caos: se mezclan armas, munición y curación, también en cajas, barriles y botín de enemigos. Las llaves, los tesoros, los archivos y el dinero nunca cambian. La semilla fija los objetos que hay en el mundo. Se aplica a las salas a las que entres después del cambio. Estadísticas al azar: un arma que recoges trae potencia, velocidad, recarga y capacidad al azar.')),
}
for folder, items in STR.items():
    r = APP + 'res/%s/strings_ingame.xml' % folder
    add = '\n'.join('    <string name="%s">%s</string>' % (k, v.replace("'", "\\'")) for k, v in items)
    out[r] = after(read(r), 'name="ap_hud"', add, r)

# ---------------- escribir y comprobar ----------------
saved = {rel: (ROOT / rel).read_bytes() for rel in out}
for rel, text in out.items():
    (ROOT / rel).write_text(text, encoding='utf-8', errors='surrogateescape')
PATCH.write_text(patch, encoding='utf-8', errors='surrogateescape')
print('Cambios escritos. Comprobando los parches (puede tardar varios minutos)...', flush=True)
with tempfile.TemporaryDirectory() as tmp:
    check = subprocess.run([sys.executable, '-B', str(ROOT / 'port/tools/whole_prepare.py'), '--out', tmp],
                           capture_output=True, text=True)
if check.returncode != 0:
    for rel, data in saved.items():
        (ROOT / rel).write_bytes(data)
    PATCH.unlink()
    print((check.stdout + check.stderr)[-3000:])
    fail('la comprobacion fallo')
print('LISTO: Randomizador anadido (codigo IPC %d) y parches comprobados.' % CODE)
