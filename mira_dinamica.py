#!/usr/bin/env python3
"""Anade la "Reticula dinamica" (estilo RE4 Remake) a villageNight4: cuatro marcas y un punto que se abren al
caminar y al disparar, y se cierran al quedarte quieto. Aparece como una opcion mas en Controles > Ayuda de punteria.
Ejecutar dentro de ~/cube-update."""
import re, sys
from pathlib import Path

ROOT = Path.cwd()
APP = 'port/android-decomp/app/src/main/'
JAVA = APP + 'java/com/ast/re4decomp/'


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


out = {}
rel = 'port/whole/runtime/laser_colour.cpp'
t = read(rel)
if 'kDyn' in t:
    fail('esto ya esta aplicado')
t = rep(t, '#include "math_sub_decl.h"\n', '#include "math_sub_decl.h"\n#include "item.h"\n#include "player.h"\n\n#include <math.h>\n', rel + ' (includes)')
t = rep(t, 'enum { kBeam = 0, kDot = 1, kCross = 2, kOff = 3 };', 'enum { kBeam = 0, kDot = 1, kCross = 2, kOff = 3, kDyn = 4 };  // kDyn: villageNight4, the dynamic crosshair', rel + ' (enum)')
t = rep(t, "*e >= '0' && *e <= '3' ? *e - '0' : kBeam;", "*e >= '0' && *e <= '4' ? *e - '0' : kBeam;", rel + ' (getenv)')
t = rep(t, 'const int wantMode = modeWanted <= 3 ? modeWanted : kBeam;', 'const int wantMode = modeWanted <= 4 ? modeWanted : kBeam;', rel + ' (set)')
t = rep(t, 'wantMode == kCross ? "crosshair" : "off");', 'wantMode == kCross ? "crosshair" : wantMode == kDyn ? "dynamic crosshair" : "off");', rel + ' (log)')
t = rep(t, 'if (m == kCross && aim) {', 'if ((m == kCross || m == kDyn) && aim) {', rel + ' (beam)')
t = rep(t, 'if (mode() != kCross || !pG || re4_hud_off_now()) {', 'if ((mode() != kCross && mode() != kDyn) || !pG || re4_hud_off_now()) {', rel + ' (frame)')
t = rep(t, '    f32 vw, vh;  // the viewport\n    u8 r, g, b;\n};', '    f32 vw, vh;  // the viewport\n    u8 r, g, b;\n    f32 gap;     // the dynamic crosshair: how far its marks stand from the aim\n    int dyn;     // 1 the dynamic crosshair\n};', rel + ' (struct)')
t = rep(t, '    const f32 arm = 5.0f, half = 0.6f, edge = 0.7f;  // in the 512 units of the game\'s screen\n',
        """    if (c->dyn) {
        // four marks and a dot (as RE4 Remake): the marks stand `gap` away from the aim, in the 512 units of the screen
        const f32 gap = 1.4f + c->gap, len = 3.8f, half = 0.55f, edge = 0.6f, dot = 0.6f;
        const f32 r[4][4] = {{-gap - len, -half, -gap, half}, {gap, -half, gap + len, half},
                             {-half, -gap - len, half, -gap}, {-half, gap, half, gap + len}};
        re4_hud_quads_begin(c->vw, c->vh, 10);
        for (int i = 0; i < 4; i++) {
            re4_hud_quad(c->x + r[i][0] - edge, c->y + r[i][1] - edge, c->x + r[i][2] + edge, c->y + r[i][3] + edge, 0, 0, 0, 90);
        }
        re4_hud_quad(c->x - dot - edge, c->y - dot - edge, c->x + dot + edge, c->y + dot + edge, 0, 0, 0, 90);
        for (int i = 0; i < 4; i++) {
            re4_hud_quad(c->x + r[i][0], c->y + r[i][1], c->x + r[i][2], c->y + r[i][3], c->r, c->g, c->b, 225);
        }
        re4_hud_quad(c->x - dot, c->y - dot, c->x + dot, c->y + dot, c->r, c->g, c->b, 225);
        re4_hud_quads_end();
        return;
    }
    const f32 arm = 5.0f, half = 0.6f, edge = 0.7f;  // in the 512 units of the game's screen
""", rel + ' (draw)')
t = rep(t, 'unsigned gLogged;\n', """unsigned gLogged;

// (villageNight4) the dynamic crosshair's opening: it widens with Leon's walk and with each shot, and closes when he
// stands still. Run once a frame while the crosshair is drawn; a break of frames starts it closed again.
f32 gDynGap, gDynBloom, gPrevX, gPrevZ;
int gPrevAmmo = -1, gPrevWep = -1;
u32 gDynFrame;
bool gPrevPos;

f32 dynGap()
{
    if (pG->Frame_cnt - gDynFrame > 3u) {
        gDynGap = gDynBloom = 0.0f;
        gPrevPos = false;
        gPrevAmmo = -1;
    }
    gDynFrame = pG->Frame_cnt;
    f32 move = 0.0f;
    if (pPL) {
        const f32 dx = pPL->pos.x - gPrevX, dz = pPL->pos.z - gPrevZ;
        const f32 v = sqrtf(dx * dx + dz * dz);
        if (gPrevPos && v < 200.0f) {
            move = v / 14.0f > 1.0f ? 1.0f : v / 14.0f;
        }
        gPrevX = pPL->pos.x;
        gPrevZ = pPL->pos.z;
        gPrevPos = true;
    }
    const int wep = pG->weapon_no, ammo = (int) ItemMgr.bulletNum();
    if (wep == gPrevWep && gPrevAmmo >= 0 && ammo < gPrevAmmo) {
        gDynBloom += 1.0f;  // a shot
    }
    gPrevWep = wep;
    gPrevAmmo = ammo;
    if (gDynBloom > 1.5f) {
        gDynBloom = 1.5f;
    }
    gDynBloom *= 0.9f;
    const f32 target = move * 3.0f + gDynBloom * 5.0f;
    gDynGap += (target - gDynGap) * (target > gDynGap ? 0.4f : 0.15f);
    return gDynGap;
}
""", rel + ' (state)')
t = rep(t, '    c->vh = vh;\n    u8 own[3]', '    c->vh = vh;\n    c->dyn = mode() == kDyn;\n    c->gap = c->dyn ? dynGap() : 0.0f;\n    u8 own[3]', rel + ' (frame fill)')
out[rel] = t

rel = JAVA + 'CoreActivity.java'
out[rel] = rep(read(rel), 'int sight = Math.max(0, Math.min(3, input.getInt(AIM_SIGHT, 0)));', 'int sight = Math.max(0, Math.min(4, input.getInt(AIM_SIGHT, 0)));', rel)

rel = JAVA + 'CoreMenu.java'
t = read(rel)
t = rep(t, 's(R.string.ingame_aim_sight_dot), s(R.string.ingame_aim_sight_cross), s(R.string.ingame_off)},\n        Math.max(0, Math.min(3, input.getInt(CoreActivity.AIM_SIGHT, 0))), 0, step -> {',
        's(R.string.ingame_aim_sight_dot), s(R.string.ingame_aim_sight_cross), s(R.string.ingame_off),\n        s(R.string.ingame_aim_sight_dyn)},\n        Math.max(0, Math.min(4, input.getInt(CoreActivity.AIM_SIGHT, 0))), 0, step -> {', rel)
out[rel] = t

for folder, text in (('values', 'Dynamic crosshair'), ('values-es', 'Retícula dinámica')):
    r = APP + 'res/%s/strings_ingame.xml' % folder
    t = read(r)
    key = 'name="ingame_aim_sight_cross"'
    lines = t.split('\n')
    idx = [i for i, l in enumerate(lines) if key in l]
    if len(idx) != 1:
        fail(r + ': no encuentro ingame_aim_sight_cross')
    lines.insert(idx[0] + 1, '    <string name="ingame_aim_sight_dyn">%s</string>' % text)
    out[r] = '\n'.join(lines)

for rel, text in out.items():
    (ROOT / rel).write_text(text, encoding='utf-8', errors='surrogateescape')
print('LISTO: "Reticula dinamica" anadida (Controles > Ayuda de punteria, la ultima opcion).')
