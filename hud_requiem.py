#!/usr/bin/env python3
"""Anade a villageNight4 el "HUD estilo Requiem": anillo fino de vida (cian, ambar y rojo parpadeante), balas del cargador y
reserva en numeros, y una barra para Ashley. Es un interruptor dentro de Apariencia. Necesita apariencia.py ya aplicado.
Ejecutar dentro de ~/cube-update."""
import re, sys
from pathlib import Path

ROOT = Path.cwd()
sys.dont_write_bytecode = True
APP = 'port/android-decomp/app/src/main/'
JAVA = APP + 'java/com/ast/re4decomp/'
RT = 'port/whole/runtime/'
REQ = '// ---- "Requiem HUD" (villageNight4): the life ring and the ammo of RE9 Requiem, drawn in place of the game\'s own ----\n// picture.cpp hides the game\'s life meter (its units are drawn off the screen) while it is on; this draws a thin ring\n// (cyan with full life, amber, then a pulsing red), the loaded rounds with the rounds left beside it, and a thin bar\n// for Ashley. Flat shapes in the HUD\'s table 0x13, as the bars and the crosshair; the units are the viewport\'s.\nextern "C" int re4_req_hud_on(void);                   // picture.cpp\nextern "C" void re4_hud_offset_get(int* dx, int* dy);  // picture.cpp\n\nnamespace {\n\nstruct ReqHud {\n    f32 vw, vh, cx, cy;\n    f32 life;     // 0..1\n    f32 ashley;   // 0..1, -1 when she is not with Leon\n    int loaded;   // the rounds in the weapon, -1 none to show\n    int reserve;  // the rounds left in the case, -1 none to show\n    unsigned frame;\n};\n\nf32 mixf(f32 a, f32 b, f32 t)\n{\n    return a + (b - a) * t;\n}\n\nvoid reqVertex(f32 x, f32 y, u8 r, u8 g, u8 b, u8 a)\n{\n    re4_gx_put_f32(x);\n    re4_gx_put_f32(y);\n    GXColor4u8(r, g, b, a);\n}\n\n// A ring or an arc as a triangle strip: from angle a0 to a1 (degrees, 0 at the top, clockwise), between the radii\n// r0 and r1 (r0 = 0: a disc)\nvoid reqArc(const ReqHud* h, f32 a0, f32 a1, f32 r0, f32 r1, u8 r, u8 g, u8 b, u8 a)\n{\n    int n = (int) ((a1 - a0) / 6.0f + 0.999f);\n    n = n < 1 ? 1 : (n > 70 ? 70 : n);\n    hudState(h->vw, h->vh);\n    GXBegin(0x98, 0, (u16) (2 * (n + 1)));  // GX_TRIANGLESTRIP\n    for (int i = 0; i <= n; i++) {\n        const f32 ang = (a0 + (a1 - a0) * (f32) i / (f32) n) * 0.017453292f;\n        const f32 s = sinf(ang), c = cosf(ang);\n        reqVertex(h->cx + s * r0, h->cy - c * r0, r, g, b, a);\n        reqVertex(h->cx + s * r1, h->cy - c * r1, r, g, b, a);\n    }\n    LightMgr.setFog();\n}\n\n// seven segments a b c d e f g (bits 0..6) of the digits 0..9\nconst u8 kSeg[10] = {0x3F, 0x06, 0x5B, 0x4F, 0x66, 0x6D, 0x7D, 0x07, 0x7F, 0x6F};\n\nint segs(int n)\n{\n    int total = 0;\n    do {\n        for (u8 m = kSeg[n % 10]; m; m >>= 1) {\n            total += m & 1;\n        }\n        n /= 10;\n    } while (n > 0);\n    return total;\n}\n\n// the number n at x, y (its top left), digits w wide, hh high, t thick, one every pitch\nvoid reqNumber(f32 x, f32 y, f32 w, f32 hh, f32 t, f32 pitch, int n)\n{\n    int d[4], count = 0;\n    do {\n        d[count++] = n % 10;\n        n /= 10;\n    } while (n > 0 && count < 4);\n    const f32 m = hh * 0.5f, ht = t * 0.5f;\n    for (int i = count - 1; i >= 0; i--) {\n        const f32 x0 = x + (f32) (count - 1 - i) * pitch, x1 = x0 + w;\n        const u8 mask = kSeg[d[i]];\n        const f32 r[7][4] = {{x0, y, x1, y + t},               {x1 - t, y, x1, y + m + ht},\n                             {x1 - t, y + m - ht, x1, y + hh}, {x0, y + hh - t, x1, y + hh},\n                             {x0, y + m - ht, x0 + t, y + hh}, {x0, y, x0 + t, y + m + ht},\n                             {x0, y + m - ht, x1, y + m + ht}};\n        for (int s = 0; s < 7; s++) {\n            if (mask & (1 << s)) {\n                quad(r[s][0], r[s][1], r[s][2], r[s][3], 240, 244, 245, 255);\n            }\n        }\n    }\n}\n\nvoid drawReq(void* data)\n{\n    const ReqHud* h = (const ReqHud*) data;\n    if (!h) {\n        return;\n    }\n    const f32 L = h->life;\n    u8 r, g, b, a = 235;\n    if (L > 0.5f) {\n        const f32 t = (1.0f - L) / 0.5f;\n        r = (u8) mixf(70, 240, t), g = (u8) mixf(235, 200, t), b = (u8) mixf(215, 50, t);\n    } else if (L > 0.25f) {\n        const f32 t = (0.5f - L) / 0.25f;\n        r = (u8) mixf(240, 235, t), g = (u8) mixf(200, 45, t), b = (u8) mixf(50, 40, t);\n    } else {\n        r = 235, g = 45, b = 40;\n        a = (u8) (170.0f + 85.0f * sinf((f32) h->frame * 0.35f));  // it pulses\n    }\n    reqArc(h, 0.0f, 360.0f, 0.0f, 27.0f, 0, 0, 0, 130);                 // the dark disc\n    reqArc(h, 0.0f, 360.0f, 28.0f, 29.2f, 150, 170, 175, 170);          // the outer ring\n    reqArc(h, 0.0f, 360.0f, 15.6f, 16.4f, r, g, b, 90);                 // the inner ring\n    reqArc(h, -135.0f, 135.0f, 20.0f, 24.5f, r, g, b, 55);              // the gauge\'s track\n    if (L > 0.005f) {\n        reqArc(h, -135.0f, -135.0f + 270.0f * L, 20.0f, 24.5f, r, g, b, a);  // the gauge\n    }\n    int q = h->ashley >= 0.0f ? 2 : 0;\n    if (h->loaded >= 0) {\n        q += segs(h->loaded);\n    }\n    if (h->reserve >= 0) {\n        q += segs(h->reserve);\n    }\n    if (q <= 0) {\n        return;\n    }\n    re4_hud_quads_begin(h->vw, h->vh, q);\n    if (h->ashley >= 0.0f) {\n        const f32 x0 = h->cx - 29.0f, x1 = h->cx + 51.0f, y0 = h->cy + 33.0f, y1 = y0 + 2.4f;\n        quad(x0, y0, x1, y1, 255, 255, 255, 60);\n        quad(x0, y0, x0 + (x1 - x0) * h->ashley, y1, 110, 235, 120, 235);\n    }\n    if (h->loaded >= 0) {\n        reqNumber(h->cx + 32.0f, h->cy - 14.0f, 6.0f, 11.0f, 1.7f, 8.6f, h->loaded);\n    }\n    if (h->reserve >= 0) {\n        reqNumber(h->cx + 32.0f, h->cy + 2.0f, 4.2f, 7.5f, 1.2f, 6.0f, h->reserve);\n    }\n    re4_hud_quads_end();\n}\n\n}  // namespace\n\nstatic void reqHudFrame()\n{\n    if (!re4_req_hud_on() || !pG || !pPL || re4_hud_off_now()) {\n        return;\n    }\n    ReqHud* h = (ReqHud*) GetPrimBuff(sizeof(ReqHud));\n    if (!h) {\n        return;\n    }\n    f32 vp[6];\n    GXGetViewportv(vp);\n    h->vw = vp[2] > 1.0f ? vp[2] : 512.0f;\n    h->vh = vp[3] > 1.0f ? vp[3] : 448.0f;\n    int dx = 0, dy = 0;\n    re4_hud_offset_get(&dx, &dy);\n    const f32 k = h->vh / 480.0f;\n    h->cx = h->vw - 62.0f + (f32) dx * k;\n    h->cy = h->vh - 78.0f - (f32) dy * k;\n    h->life = pG->pl_life_max > 0 ? (f32) (s16) pG->pl_life / (f32) pG->pl_life_max : 1.0f;\n    h->life = h->life < 0.0f ? 0.0f : (h->life > 1.0f ? 1.0f : h->life);\n    h->ashley = -1.0f;\n    if (pSUB && pG->ashley_life_max > 0) {\n        const f32 al = (f32) (s16) pG->ashley_life / (f32) pG->ashley_life_max;\n        h->ashley = al < 0.0f ? 0.0f : (al > 1.0f ? 1.0f : al);\n    }\n    cItemMgr* im = &ItemMgr;\n    const int wid = im->weaponId(), loaded = (int) im->bulletNum();\n    int bid = -1;\n    if (wid >= 0 && wid <= 0xFE) {\n        if (itemType((ITEM_ID) wid) == 1 && im->weapon()) {\n            bid = WeaponId2BulletId((ITEM_ID) im->weapon()->id, im->weapon()->getBulletType());\n        } else {\n            bid = WeaponId2BulletId((ITEM_ID) wid, 0);\n        }\n    }\n    const bool ammo = bid >= 0 && bid <= 0xFE && itemType((ITEM_ID) bid) == 2;\n    h->loaded = ammo || loaded > 0 ? (loaded > 999 ? 999 : loaded) : -1;\n    h->reserve = ammo ? (int) im->num(bid) : -1;\n    h->reserve = h->reserve > 999 ? 999 : h->reserve;\n    h->frame = pG->Frame_cnt;\n    AddOtDirect(0x13, h, (void (*)()) drawReq, 0xFFFF, 0x1000, 0, 0.0f);\n}\n\n'


def fail(msg):
    sys.exit('ERROR: ' + msg + '\nNo se cambio ningun archivo.')


def read(rel):
    p = ROOT / rel
    if not p.exists():
        fail('no existe ' + rel + ' (ejecutalo dentro de cube-update y con apariencia.py aplicado)')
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


out = {}

# ---------------- dibujo (health_bars.cpp) ----------------
rel = RT + 'health_bars.cpp'
t = read(rel)
if 'Requiem HUD' in t:
    fail('esto ya esta aplicado')
if '#include "item.h"' not in t:
    t = rep(t, '#include "main.h"\n', '#include "main.h"\n#include "item.h"\n', rel + ' (include)')
t = rep(t, 'extern "C" void re4_hud_quads_begin(f32 vw, f32 vh, int quads)\n{\n',
        'static void hudState(f32 vw, f32 vh)\n{\n', rel + ' (state)')
t = rep(t, '    GXBegin(0x80, 0, (u16) (quads * 4));  // GX_QUADS\n}\n',
        '}\n\nextern "C" void re4_hud_quads_begin(f32 vw, f32 vh, int quads)\n{\n    hudState(vw, vh);\n'
        '    GXBegin(0x80, 0, (u16) (quads * 4));  // GX_QUADS\n}\n', rel + ' (begin)')
t = rep(t, 'extern "C" void re4_aim_sight_frame(void);  // runtime/laser_colour.cpp (1.2.3)\n',
        REQ + 'extern "C" void re4_aim_sight_frame(void);  // runtime/laser_colour.cpp (1.2.3)\n', rel + ' (bloque)')
t = rep(t, 'void re4_health_bars_call()\n{\n    re4_aim_sight_frame();', 'void re4_health_bars_call()\n{\n    reqHudFrame();\n    re4_aim_sight_frame();', rel + ' (call)')
out[rel] = t

# ---------------- ocultar el anillo del juego (picture.cpp) ----------------
rel = RT + 'picture.cpp'
t = read(rel)
t = rep(t, 'static int gHudDx, gHudDy;\n', 'static int gHudDx, gHudDy, gReqHud;\n', rel + ' (flag)')
OLD = ("    if (!u || (dx == 0 && dy == 0)) {\n        return base;\n    }\n"
       "    const ID_UNIT* root = u;\n    for (int depth = 0; root->pParent && depth < 16; depth++) {\n        root = root->pParent;\n    }\n")
NEW = ("    if (!u) {\n        return base;\n    }\n"
       "    const ID_UNIT* root = u;\n    for (int depth = 0; root->pParent && depth < 16; depth++) {\n        root = root->pParent;\n    }\n"
       "    // \"Requiem HUD\": the game's ring and ammo (the life meter's units) are drawn off the screen; runtime/health_bars.cpp\n"
       "    // draws the new ones\n"
       "    if (__atomic_load_n(&gReqHud, __ATOMIC_RELAXED) && root->classNo == IDC_LIFE_METER) {\n"
       "        memcpy(shifted, base, sizeof(shifted));\n        shifted[0][3] += 6000.0f;\n        return shifted;\n    }\n"
       "    if (dx == 0 && dy == 0) {\n        return base;\n    }\n")
t = rep(t, OLD, NEW, rel + ' (ocultar)')
FUN = ('extern "C" void re4_core_set_req_hud(int on)\n{\n    __atomic_store_n(&gReqHud, on ? 1 : 0, __ATOMIC_RELAXED);\n}\n\n'
       'extern "C" int re4_req_hud_on(void)\n{\n    return __atomic_load_n(&gReqHud, __ATOMIC_RELAXED);\n}\n\n'
       'extern "C" void re4_hud_offset_get(int* dx, int* dy)\n{\n    *dx = __atomic_load_n(&gHudDx, __ATOMIC_RELAXED);\n'
       '    *dy = __atomic_load_n(&gHudDy, __ATOMIC_RELAXED);\n}\n\n')
t = rep(t, 'extern "C" float (*re4_hud_scrn(const void* unit))[4]\n{', FUN + 'extern "C" float (*re4_hud_scrn(const void* unit))[4]\n{', rel + ' (funciones)')
out[rel] = t

# ---------------- IPC ----------------
rel = RT + 're4_core_ipc.h'
t = read(rel)
m = re.search(r'enum MsgType : uint32_t \{(.*?)\n\};', t, re.S)
if not m or 'kSetHudMove' not in m.group(1):
    fail('falta apariencia.py (aplicalo primero)')
codes = [int(x) for x in re.findall(r'^\s*k\w+\s*=\s*(\d+)\s*,', m.group(1), re.M)]
CODE = max(codes) + 1
out[rel] = sub(t, r'^(\s*kSetHudMove\s*=\s*\d+,.*)$',
               lambda m: m.group(1) + '\n    kSetReqHud = %d,        // a = 1 on (re4_core_set_req_hud)' % CODE, 1, rel)

rel = RT + 're4_core.h'
out[rel] = after(read(rel), 'void re4_core_set_hud_move(int dx, int dy);', 'void re4_core_set_req_hud(int on);  /* "Requiem HUD": runtime/picture.cpp */', rel)

rel = RT + 'core_ipc_client.cpp'
out[rel] = sub(read(rel), r'(^void re4ipc_set_hud_move\(int dx, int dy\)\n\{\n.*\n\}\n)',
               lambda m: m.group(1) + '\nvoid re4ipc_set_req_hud(int on)\n{\n    post(kSetReqHud, on, 0, 0);\n}\n', 1, rel)

rel = RT + 're4_core_client.h'
out[rel] = after(read(rel), 'void re4ipc_set_hud_move(int dx, int dy);', 'void re4ipc_set_req_hud(int on);', rel)

rel = 'port/whole/host/coreproc.cpp'
t = read(rel)
t = after(t, 'void (*setHudMove)(int, int);', '    void (*setReqHud)(int);         // optional: "Requiem HUD"', rel)
t = after(t, 'bind(core.setHudMove, "re4_core_set_hud_move", false);', '    bind(core.setReqHud, "re4_core_set_req_hud", false);', rel)
out[rel] = sub(t, r'(        case kSetHudMove:\n.*\n            break;\n)',
               lambda m: m.group(1) + '        case kSetReqHud:\n            if (core.setReqHud) core.setReqHud(h.a);\n            break;\n', 1, rel)

rel = APP + 'cpp/core_mode.cpp'
t = read(rel)
t = after(t, 'void (*setHudMove)(int, int){};', '  void (*setReqHud)(int){};         // optional: "Requiem HUD"', rel)
t = after(t, 'api.setHudMove = reinterpret_cast<void (*)(int, int)>(dlsym(api.main, "re4_core_set_hud_move"));',
          '  api.setReqHud = reinterpret_cast<void (*)(int)>(dlsym(api.main, "re4_core_set_req_hud"));', rel)
t = after(t, 'api.setHudMove = re4ipc_set_hud_move;', '  api.setReqHud = re4ipc_set_req_hud;', rel)
out[rel] = rep(t, 'extern "C" JNIEXPORT void JNICALL Java_com_ast_re4decomp_CoreBridge_setMinimapMove(',
               'extern "C" JNIEXPORT void JNICALL Java_com_ast_re4decomp_CoreBridge_setReqHud(JNIEnv *, jclass, jint on) {\n  if (api.setReqHud) api.setReqHud(on);\n}\n\n'
               'extern "C" JNIEXPORT void JNICALL Java_com_ast_re4decomp_CoreBridge_setMinimapMove(', rel)

rel = JAVA + 'CoreBridge.java'
out[rel] = after(read(rel), 'public static native void setHudMove(int dx, int dy);', '  public static native void setReqHud(int on);', rel)

rel = JAVA + 'AppearanceDialog.java'
t = read(rel)
t = rep(t, 'HUD_X = "apHudX"', 'REQ_HUD = "apReqHud", HUD_X = "apHudX"', rel + ' (clave)')
t = rep(t, '  private Button onButton;\n', '  private Button onButton;\n  private Button reqButton;\n', rel + ' (campo)')
t = rep(t, '    CoreBridge.setHudMove(p.getInt(HUD_X, 0), p.getInt(HUD_Y, 0));\n    CoreBridge.setMinimapMove(p.getInt(MAP_X, 0), p.getInt(MAP_Y, 0));\n  }',
        '    CoreBridge.setHudMove(p.getInt(HUD_X, 0), p.getInt(HUD_Y, 0));\n    CoreBridge.setMinimapMove(p.getInt(MAP_X, 0), p.getInt(MAP_Y, 0));\n'
        '    CoreBridge.setReqHud(p.getBoolean(REQ_HUD, false) ? 1 : 0);\n  }', rel + ' (applyAll)')
t = rep(t, '    list.addView(heading(getContext().getString(R.string.ap_hud)));\n',
        '    list.addView(heading(getContext().getString(R.string.ap_hud)));\n'
        '    reqButton = small("", v -> {\n'
        '      prefs.edit().putBoolean(REQ_HUD, !prefs.getBoolean(REQ_HUD, false)).apply();\n'
        '      CoreBridge.setReqHud(prefs.getBoolean(REQ_HUD, false) ? 1 : 0);\n'
        '      refresh();\n'
        '    });\n'
        '    list.addView(reqButton, new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, dp(46)));\n', rel + ' (boton)')
t = rep(t, '    posValues[0].setText(String.valueOf(prefs.getInt(HUD_X, 0)));\n',
        '    final boolean req = prefs.getBoolean(REQ_HUD, false);\n'
        '    reqButton.setText(getContext().getString(req ? R.string.ap_req_on : R.string.ap_req_off));\n'
        '    reqButton.setBackground(req ? shape(0xff3f7a46, 0xff9be0a5, 6) : shape(0xff2c362c, 0xff55705a, 6));\n'
        '    posValues[0].setText(String.valueOf(prefs.getInt(HUD_X, 0)));\n', rel + ' (refresh)')
t = rep(t, '.putInt(HUD_X, 0).putInt(HUD_Y, 0).putInt(MAP_X, 0).putInt(MAP_Y, 0).apply();\n    sendLaser();',
        '.putInt(HUD_X, 0).putInt(HUD_Y, 0).putInt(MAP_X, 0).putInt(MAP_Y, 0).putBoolean(REQ_HUD, false).apply();\n    CoreBridge.setReqHud(0);\n    sendLaser();', rel + ' (reset)')
out[rel] = t

for folder, on, off in (('values', 'Requiem-style HUD: ON', 'Requiem-style HUD: OFF (the game itself)'),
                        ('values-es', 'HUD estilo Requiem: SÍ', 'HUD estilo Requiem: NO (el del juego)')):
    r = APP + 'res/%s/strings_ingame.xml' % folder
    t = read(r)
    lines = t.split('\n')
    idx = [i for i, l in enumerate(lines) if 'name="ap_hud"' in l]
    if len(idx) != 1:
        fail(r + ': no encuentro ap_hud (aplica apariencia.py primero)')
    lines[idx[0] + 1:idx[0] + 1] = ['    <string name="ap_req_on">%s</string>' % on, '    <string name="ap_req_off">%s</string>' % off]
    out[r] = '\n'.join(lines)

for rel, text in out.items():
    (ROOT / rel).write_text(text, encoding='utf-8', errors='surrogateescape')
print('LISTO: "HUD estilo Requiem" anadido (Apariencia, el boton antes de HUD).')
