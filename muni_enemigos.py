#!/usr/bin/env python3
"""Anade a villageNight4 "Municion de enemigos": elegir que municion sueltan los enemigos al morir.
Modos: Normal / De mi arma equipada / De mis armas / Tipo fijo (+ el tipo). Necesita extras.py ya aplicado.
Ejecutar dentro de ~/cube-update."""
import difflib, re, subprocess, sys, tempfile
from pathlib import Path

ROOT = Path.cwd()
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / 'port' / 'tools'))
NAME = '0902-enemy-ammo-drop'
PATCH = ROOT / 'port/whole/patches' / (NAME + '.patch')
APP = 'port/android-decomp/app/src/main/'
JAVA = APP + 'java/com/ast/re4decomp/'
RT = 'port/whole/runtime/'


def fail(msg):
    sys.exit('ERROR: ' + msg + '\nNo se cambio ningun archivo.')


if not (ROOT / 'port/tools/whole_make_patch.py').exists():
    fail('ejecutalo dentro de la carpeta cube-update')
if PATCH.exists():
    fail('esto ya esta aplicado')
if not (ROOT / 'port/whole/patches/0901-auto-pickup-slowmo.patch').exists():
    fail('falta extras.py (aplicalo primero)')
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


# ---------------- codigo del juego (parche nuevo): el botin ----------------
def em_sub(t):
    t = before(t, 'void EmSetDropItem(cEm* pEm)',
               'extern "C" void re4_drop_ammo(int* id, int* num); /* port (patch 0902): runtime/aim_options.cpp, "Enemy ammo" */\n', 'em_sub')
    swap = ('    { int rid = pEm->Item_id, rnum = pEm->Item_num; re4_drop_ammo(&rid, &rnum); pEm->Item_id = (u16) rid; '
            'pEm->Item_num = (u16) rnum; } /* port (patch 0902) */\n')
    t = sub(t, r'^(        if \(TrolleyItemSetCk\(&pEm->pos, pEm->Item_id, pEm->Item_num\)\) \{\n)',
            lambda m: '    ' + swap + m.group(1), 1, 'em_sub (EmSetDropItem)')
    t = sub(t, r'^(    SceAtReserveItemAt\(pEm, &pEm->pos, pEm->Item_id, pEm->Item_num, \(s8\) pEm->itemFlag, -1\);\n)',
            lambda m: swap + m.group(1), 1, 'em_sub (EmReserveDropItem)')
    return sub(t, r'^(    if \(TrolleyItemSetCk\(&pEm->pos, id, num\)\) \{\n)',
               lambda m: '    re4_drop_ammo(&id, &num); /* port (patch 0902) */\n' + m.group(1), 1, 'em_sub (RandomItemSet)')


GAME = {'src/game/em_sub.cpp': em_sub}
patch = ''
for rel, edit in GAME.items():
    old = base_text(NAME, rel)
    new = edit(old)
    patch += ''.join(difflib.unified_diff(old.splitlines(True), new.splitlines(True), 'a/' + rel, 'b/' + rel))

out = {}

# ---------------- runtime ----------------
rel = RT + 'aim_options.cpp'
t = read(rel)
if '#include "item.h"' not in t:
    t = after(t, '#include "main.h"', '#include "item.h"', rel)
out[rel] = before(t, 'void re4_aim_set(int bits)', """// "Enemy ammo" (patch 0902, em_sub.cpp: the three places that make an enemy's drop): the ammo an enemy drops is
// another kind. Mode 0 as the game, 1 the ammo of the weapon in the hand, 2 the ammo of a weapon Leon has (by chance),
// 3 one kind (gAmmoType: the ammo of weapon kAmmoRep[type]). The count keeps its share of the stack: n * max(new) / max(old).
static std::atomic<int> gAmmoMode(0), gAmmoType(0);
static const u16 kAmmoRep[8] = {0x23, 0x2C, 0x2E, 0x29, 0x30, 0x36, 0x34, 0x37};  // handgun, shotgun, rifle, magnum, TMP, bowgun, Chicago, Handcannon
static unsigned gAmmoRnd = 2463534242u;
void re4_core_set_ammo_drop(int mode, int type)
{
    gAmmoMode.store(mode < 0 || mode > 3 ? 0 : mode);
    gAmmoType.store(type < 0 || type > 7 ? 0 : type);
}
static int ammoOfWeapon(int weaponId, int bulletType)
{
    if (weaponId < 0 || weaponId > 0xFE || itemType((ITEM_ID) weaponId) != 1) {
        return -1;
    }
    const int b = WeaponId2BulletId((ITEM_ID) weaponId, bulletType);
    return b >= 0 && b <= 0xFE && itemType((ITEM_ID) b) == 2 ? b : -1;
}
extern "C" void re4_drop_ammo(int* id, int* num)
{
    const int mode = gAmmoMode.load(std::memory_order_relaxed);
    if (mode <= 0 || !id || !num || *id < 0 || *id > 0xFE || itemType((ITEM_ID) *id) != 2) {
        return;
    }
    int pick = -1;
    if (mode == 1) {
        cItem* w = ItemMgr.weapon();
        pick = ammoOfWeapon(ItemMgr.weaponId(), w ? w->getBulletType() : 0);
    } else if (mode == 2) {
        int found[24], n = 0;
        for (int wid = 0; wid <= 0xFE && n < 24; wid++) {
            if (itemType((ITEM_ID) wid) != 1) {
                continue;
            }
            cItem* p = ItemMgr.search((u16) wid);
            if (!p) {
                continue;
            }
            const int b = ammoOfWeapon(wid, p->getBulletType());
            bool dup = false;
            for (int i = 0; i < n; i++) {
                dup = dup || found[i] == b;
            }
            if (b >= 0 && !dup) {
                found[n++] = b;
            }
        }
        if (n > 0) {
            gAmmoRnd ^= gAmmoRnd << 13;
            gAmmoRnd ^= gAmmoRnd >> 17;
            gAmmoRnd ^= gAmmoRnd << 5;
            pick = found[gAmmoRnd % (unsigned) n];
        }
    } else {
        pick = ammoOfWeapon(kAmmoRep[gAmmoType.load(std::memory_order_relaxed)], 0);
    }
    if (pick < 0 || pick == *id) {
        return;
    }
    const long maxOld = itemMaxNum((ITEM_ID) *id), maxNew = itemMaxNum((ITEM_ID) pick);
    long n = maxOld > 0 ? ((long) *num * maxNew + maxOld / 2) / maxOld : (long) *num;
    n = n < 1 ? 1 : (n > maxNew && maxNew > 0 ? maxNew : n);
    *id = pick;
    *num = (int) n;
}
""", rel)

# ---------------- IPC ----------------
rel = RT + 're4_core_ipc.h'
t = read(rel)
m = re.search(r'enum MsgType : uint32_t \{(.*?)\n\};', t, re.S)
if not m or 'kSetExtras' not in m.group(1):
    fail('falta extras.py (aplicalo primero)')
codes = [int(x) for x in re.findall(r'^\s*k\w+\s*=\s*(\d+)\s*,', m.group(1), re.M)]
CODE = max(codes) + 1
out[rel] = sub(t, r'^(\s*kSetExtras\s*=\s*\d+,.*)$',
               lambda m: m.group(1) + '\n    kSetAmmoDrop = %d,      // a = mode, b = the kind of the fixed mode (re4_core_set_ammo_drop)' % CODE, 1, rel)

rel = RT + 're4_core.h'
out[rel] = after(read(rel), 'void re4_core_set_extras(int mask);',
                 '/* "Enemy ammo": mode 0..3 and the fixed kind 0..7; runtime/aim_options.cpp, patch 0902; any thread */\nvoid re4_core_set_ammo_drop(int mode, int type);', rel)

rel = RT + 'core_ipc_client.cpp'
out[rel] = sub(read(rel), r'(^void re4ipc_set_extras\(int mask\)\n\{\n.*\n\}\n)',
               lambda m: m.group(1) + '\n// "Enemy ammo": to the core process, no reply\nvoid re4ipc_set_ammo_drop(int mode, int type)\n{\n    post(kSetAmmoDrop, mode, type, 0);\n}\n', 1, rel)

rel = RT + 're4_core_client.h'
out[rel] = after(read(rel), 'void re4ipc_set_extras(int mask);', 'void re4ipc_set_ammo_drop(int mode, int type);', rel)

rel = 'port/whole/host/coreproc.cpp'
t = read(rel)
t = after(t, 'void (*setExtras)(int);', '    void (*setAmmoDrop)(int, int);  // optional: "Enemy ammo"', rel)
t = after(t, 'bind(core.setExtras, "re4_core_set_extras", false);', '    bind(core.setAmmoDrop, "re4_core_set_ammo_drop", false);', rel)
out[rel] = sub(t, r'(        case kSetExtras:\n.*\n            break;\n)',
               lambda m: m.group(1) + '        case kSetAmmoDrop:\n            if (core.setAmmoDrop) core.setAmmoDrop(h.a, h.b);\n            break;\n', 1, rel)

# ---------------- app: JNI y Java ----------------
rel = APP + 'cpp/core_mode.cpp'
t = read(rel)
t = after(t, 'void (*setExtras)(int){};', '  void (*setAmmoDrop)(int, int){};  // optional: "Enemy ammo"', rel)
t = after(t, 'api.setExtras = reinterpret_cast<void (*)(int)>(dlsym(api.main, "re4_core_set_extras"));',
          '  api.setAmmoDrop = reinterpret_cast<void (*)(int, int)>(dlsym(api.main, "re4_core_set_ammo_drop"));', rel)
t = after(t, 'api.setExtras = re4ipc_set_extras;', '  api.setAmmoDrop = re4ipc_set_ammo_drop;', rel)
out[rel] = before(t, 'Java_com_ast_re4decomp_CoreBridge_setExtras(',
                  'extern "C" JNIEXPORT void JNICALL Java_com_ast_re4decomp_CoreBridge_setAmmoDrop(JNIEnv *, jclass, jint mode, jint type) {\n  if (api.setAmmoDrop) api.setAmmoDrop(mode, type);\n}\n', rel)

rel = JAVA + 'CoreBridge.java'
out[rel] = after(read(rel), 'public static native void setExtras(int mask);', '  public static native void setAmmoDrop(int mode, int type);', rel)

rel = JAVA + 'CoreActivity.java'
out[rel] = after(read(rel), 'CoreBridge.setSurvival(getSharedPreferences(GAME_PREFS',
                 '      CoreBridge.setAmmoDrop(getSharedPreferences(GAME_PREFS, MODE_PRIVATE).getInt("ammoMode", 0),\n'
                 '          getSharedPreferences(GAME_PREFS, MODE_PRIVATE).getInt("ammoType", 0));', rel)

rel = JAVA + 'CoreMenu.java'
t = read(rel)
t = after(t, 'on -> host.slowmoChanged(on));', """    MenuLayout.Buttons ammoRow = cheatRow(advanced);
    final int[] ammoModes = {R.string.ingame_ammo_normal, R.string.ingame_ammo_equipped, R.string.ingame_ammo_owned,
        R.string.ingame_ammo_fixed};
    final int[] ammoKinds = {R.string.ingame_ammo_pistol, R.string.ingame_ammo_shotgun, R.string.ingame_ammo_rifle,
        R.string.ingame_ammo_magnum, R.string.ingame_ammo_tmp, R.string.ingame_ammo_bowgun,
        R.string.ingame_ammo_chicago, R.string.ingame_ammo_requiem};
    selector(ammoRow, R.string.ingame_ammo_drop, texts(ammoModes), game.getInt("ammoMode", 0), 0, next -> {
      game.edit().putInt("ammoMode", next).apply();
      CoreBridge.setAmmoDrop(next, game.getInt("ammoType", 0));
    });
    selector(ammoRow, R.string.ingame_ammo_kind, texts(ammoKinds), game.getInt("ammoType", 0), 0, next -> {
      game.edit().putInt("ammoType", next).apply();
      CoreBridge.setAmmoDrop(game.getInt("ammoMode", 0), next);
    });""", rel)
out[rel] = after(t, 'help(R.string.ingame_head_slowmo_help);', '    help(R.string.ingame_ammo_help);', rel)

STR = {
    'values': (
        ('ingame_ammo_drop', 'Enemy ammo'), ('ingame_ammo_kind', 'Fixed kind'),
        ('ingame_ammo_normal', 'Normal'), ('ingame_ammo_equipped', 'Of my weapon'), ('ingame_ammo_owned', 'Of my weapons'),
        ('ingame_ammo_fixed', 'One kind'),
        ('ingame_ammo_pistol', 'Handgun'), ('ingame_ammo_shotgun', 'Shotgun'), ('ingame_ammo_rifle', 'Rifle'),
        ('ingame_ammo_magnum', 'Magnum'), ('ingame_ammo_tmp', 'TMP'), ('ingame_ammo_bowgun', 'Bowgun'),
        ('ingame_ammo_chicago', 'Chicago'), ('ingame_ammo_requiem', 'Requiem'),
        ('ingame_ammo_help', 'Enemy ammo: the ammo that enemies drop. Normal is the original drop. Of my weapon: the ammo of the weapon in your hand. Of my weapons: the ammo of a weapon you carry, by chance. One kind: always the kind chosen in Fixed kind. Only ammo changes; herbs, pesetas and other items stay. The count keeps its share of the stack.')),
    'values-es': (
        ('ingame_ammo_drop', 'Munición de enemigos'), ('ingame_ammo_kind', 'Tipo fijo'),
        ('ingame_ammo_normal', 'Normal'), ('ingame_ammo_equipped', 'De mi arma'), ('ingame_ammo_owned', 'De mis armas'),
        ('ingame_ammo_fixed', 'Un tipo'),
        ('ingame_ammo_pistol', 'Pistola'), ('ingame_ammo_shotgun', 'Escopeta'), ('ingame_ammo_rifle', 'Rifle'),
        ('ingame_ammo_magnum', 'Magnum'), ('ingame_ammo_tmp', 'Subfusil'), ('ingame_ammo_bowgun', 'Ballesta'),
        ('ingame_ammo_chicago', 'Chicago'), ('ingame_ammo_requiem', 'Requiem'),
        ('ingame_ammo_help', 'Munición de enemigos: la munición que sueltan los enemigos. Normal es la del juego. De mi arma: la munición del arma que llevas en la mano. De mis armas: la munición de un arma que llevas, al azar. Un tipo: siempre el tipo elegido en Tipo fijo. Solo cambia la munición; las hierbas, las pesetas y otros objetos se quedan. La cantidad conserva su parte de la pila.')),
}
for folder, items in STR.items():
    r = APP + 'res/%s/strings_ingame.xml' % folder
    add = '\n'.join('    <string name="%s">%s</string>' % (k, v.replace("'", "\\'")) for k, v in items)
    out[r] = after(read(r), 'name="ingame_survival_help"', add, r)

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
print('LISTO: Municion de enemigos anadida (codigo IPC %d) y parches comprobados.' % CODE)
