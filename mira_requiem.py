#!/usr/bin/env python3
"""Anade la "Mirilla Requiem": una mira que cambia segun el arma, como en RE Requiem.
 - pistolas y el resto: un punto diminuto con cuatro marcas cortas muy juntas; al disparar se abren y se vuelven a cerrar
 - Requiem y magnums: cuatro marcas en diagonal
 - escopetas: dos parentesis ( ) a los lados
Se abre al caminar y al disparar. Es otra opcion en Controles > Ayuda de punteria. Usa el color del laser.
Necesita mira_dinamica.py ya aplicado. Ejecutar dentro de ~/cube-update."""
import sys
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
        fail('%s: esperaba 1 coincidencia y hay %d de: %s (mira_dinamica.py aplicado?)' % (where, n, old[:80]))
    return text.replace(old, new)


out = {}
rel = 'port/whole/runtime/laser_colour.cpp'
t = read(rel)
if 'kReq' in t:
    fail('esto ya esta aplicado')
t = rep(t, 'kDyn = 4 };', 'kDyn = 4, kReq = 5 };  // kReq: villageNight4, the Requiem crosshair', rel + ' (enum)')
t = rep(t, "*e >= '0' && *e <= '4' ? *e - '0' : kBeam;", "*e >= '0' && *e <= '5' ? *e - '0' : kBeam;", rel + ' (getenv)')
t = rep(t, 'const int wantMode = modeWanted <= 4 ? modeWanted : kBeam;', 'const int wantMode = modeWanted <= 5 ? modeWanted : kBeam;', rel + ' (set)')
t = rep(t, 'wantMode == kDyn ? "dynamic crosshair" : "off");', 'wantMode == kDyn ? "dynamic crosshair" : wantMode == kReq ? "Requiem crosshair" : "off");', rel + ' (log)')
t = rep(t, 'if ((m == kCross || m == kDyn) && aim) {', 'if ((m == kCross || m == kDyn || m == kReq) && aim) {', rel + ' (beam)')
t = rep(t, 'if ((mode() != kCross && mode() != kDyn) || !pG || re4_hud_off_now()) {', 'if ((mode() != kCross && mode() != kDyn && mode() != kReq) || !pG || re4_hud_off_now()) {', rel + ' (frame)')
t = rep(t, '    int dyn;     // 1 the dynamic crosshair\n};', '    int dyn;     // 1 the dynamic crosshair\n    int req;     // 1 the Requiem crosshair (it opens like the dynamic one)\n    int kind;    // the Requiem crosshair\'s shape: 0 handgun, 1 diagonal marks, 2 shotgun brackets\n};', rel + ' (struct)')
t = rep(t, '    if (c->dyn) {\n', """    if (c->req) {
        // the Requiem crosshair, in the 512 units of the screen; marks stand `gap` away from the aim and open with it
        const f32 edge = 0.55f, g = c->gap;
        f32 q[40][4];
        int n = 0;
        if (c->kind == 1) {
            // four diagonal marks of three small squares
            const f32 d = 2.6f + g * 0.8f, sq = 0.55f;
            for (int sx = -1; sx <= 1; sx += 2) {
                for (int sy = -1; sy <= 1; sy += 2) {
                    for (int i = 0; i < 3; i++) {
                        const f32 px = c->x + sx * (d + i * 1.3f), py = c->y + sy * (d + i * 1.3f);
                        q[n][0] = px - sq;
                        q[n][1] = py - sq;
                        q[n][2] = px + sq;
                        q[n][3] = py + sq;
                        n++;
                    }
                }
            }
        } else if (c->kind == 2) {
            // two brackets ( ) of seven small bars, wider as the aim opens
            const f32 rad = 8.0f + g * 1.4f;
            for (int sx = -1; sx <= 1; sx += 2) {
                for (int k = -3; k <= 3; k++) {
                    const f32 px = c->x + sx * (rad + 0.25f * (9 - k * k) / 3.0f), py = c->y + k * 1.7f;
                    q[n][0] = px - 0.5f;
                    q[n][1] = py - 1.0f;
                    q[n][2] = px + 0.5f;
                    q[n][3] = py + 1.0f;
                    n++;
                }
            }
        } else {
            // a tiny dot and four short marks
            const f32 gap = 2.0f + g, len = 2.2f, half = 0.45f, dot = 0.45f;
            const f32 r[4][4] = {{-gap - len, -half, -gap, half}, {gap, -half, gap + len, half},
                                 {-half, -gap - len, half, -gap}, {-half, gap, half, gap + len}};
            for (int i = 0; i < 4; i++) {
                q[n][0] = c->x + r[i][0];
                q[n][1] = c->y + r[i][1];
                q[n][2] = c->x + r[i][2];
                q[n][3] = c->y + r[i][3];
                n++;
            }
            q[n][0] = c->x - dot;
            q[n][1] = c->y - dot;
            q[n][2] = c->x + dot;
            q[n][3] = c->y + dot;
            n++;
        }
        re4_hud_quads_begin(c->vw, c->vh, n * 2);
        for (int i = 0; i < n; i++) {
            re4_hud_quad(q[i][0] - edge, q[i][1] - edge, q[i][2] + edge, q[i][3] + edge, 0, 0, 0, 90);
        }
        for (int i = 0; i < n; i++) {
            re4_hud_quad(q[i][0], q[i][1], q[i][2], q[i][3], c->r, c->g, c->b, 225);
        }
        re4_hud_quads_end();
        return;
    }
    if (c->dyn) {
""", rel + ' (draw)')
t = rep(t, 'f32 dynGap()\n{', """// the Requiem crosshair's shape by the weapon in hand: 1 the Requiem and the magnums, 2 the shotguns, 0 the rest
int reqKind()
{
    const int id = (int) ItemMgr.weaponId();
    const int bullet = (int) WeaponId2BulletId((ITEM_ID) id, 0);
    if (id == 0x37 || id == 0x29 || bullet == (int) WeaponId2BulletId((ITEM_ID) 0x29, 0)) {
        return 1;
    }
    if (bullet == (int) WeaponId2BulletId((ITEM_ID) 0x2C, 0)) {
        return 2;
    }
    return 0;
}

f32 dynGap()
{""", rel + ' (kind)')
t = rep(t, '    c->dyn = mode() == kDyn;\n', '    c->req = mode() == kReq;\n    c->dyn = mode() == kDyn || c->req;\n    c->kind = c->req ? reqKind() : 0;\n', rel + ' (fill)')
out[rel] = t

rel = JAVA + 'CoreActivity.java'
out[rel] = rep(read(rel), 'int sight = Math.max(0, Math.min(4, input.getInt(AIM_SIGHT, 0)));', 'int sight = Math.max(0, Math.min(5, input.getInt(AIM_SIGHT, 0)));', rel)

rel = JAVA + 'CoreMenu.java'
t = read(rel)
t = rep(t, 's(R.string.ingame_aim_sight_dyn)},\n        Math.max(0, Math.min(4, input.getInt(CoreActivity.AIM_SIGHT, 0))), 0, step -> {',
        's(R.string.ingame_aim_sight_dyn), s(R.string.ingame_aim_sight_req)},\n        Math.max(0, Math.min(5, input.getInt(CoreActivity.AIM_SIGHT, 0))), 0, step -> {', rel)
out[rel] = t

for folder, text in (('values', 'Requiem crosshair'), ('values-es', 'Mirilla Requiem')):
    r = APP + 'res/%s/strings_ingame.xml' % folder
    lines = read(r).split('\n')
    idx = [i for i, l in enumerate(lines) if 'name="ingame_aim_sight_dyn"' in l]
    if len(idx) != 1:
        fail(r + ': no encuentro ingame_aim_sight_dyn (mira_dinamica.py aplicado?)')
    lines.insert(idx[0] + 1, '    <string name="ingame_aim_sight_req">%s</string>' % text)
    out[r] = '\n'.join(lines)

for rel, text in out.items():
    (ROOT / rel).write_text(text, encoding='utf-8', errors='surrogateescape')
print('LISTO: "Mirilla Requiem" anadida (Controles > Ayuda de punteria, la ultima opcion).')
