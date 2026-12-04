#!/usr/bin/env python3
"""Anade a villageNight4 el dialogo "Apariencia": color del laser (cualquier RGB), mover el HUD y mover el minimapa.
Necesita supervivencia + extras ya aplicados. Ejecutar dentro de ~/cube-update."""
import difflib, re, subprocess, sys, tempfile
from pathlib import Path

ROOT = Path.cwd()
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / 'port' / 'tools'))
APP = 'port/android-decomp/app/src/main/'
JAVA = APP + 'java/com/ast/re4decomp/'
RT = 'port/whole/runtime/'
DIALOG = 'package com.ast.re4decomp;\n\nimport android.app.Dialog;\nimport android.content.Context;\nimport android.content.SharedPreferences;\nimport android.graphics.Color;\nimport android.graphics.drawable.GradientDrawable;\nimport android.view.Gravity;\nimport android.view.View;\nimport android.view.ViewGroup;\nimport android.view.Window;\nimport android.widget.Button;\nimport android.widget.LinearLayout;\nimport android.widget.ScrollView;\nimport android.widget.TextView;\n\n/** "Appearance" (villageNight4): the laser\'s own colour (any red / green / blue), and where the game\'s HUD and the\n *  map sit (a shift from their usual place). Each change is saved and sent to the game at once; the game runs again\n *  when the menu is closed. */\nfinal class AppearanceDialog extends Dialog {\n  static final String LASER_ON = "apLaserOn", LASER_R = "apLaserR", LASER_G = "apLaserG", LASER_B = "apLaserB";\n  static final String HUD_X = "apHudX", HUD_Y = "apHudY", MAP_X = "apMapX", MAP_Y = "apMapY";\n  private static final int[][] PRESETS = {\n      {255, 0, 0}, {255, 120, 0}, {255, 230, 0}, {0, 255, 0}, {0, 255, 255}, {0, 110, 255}, {170, 0, 255},\n      {255, 0, 200}, {255, 255, 255}};\n\n  private final SharedPreferences prefs;\n  private TextView swatch;\n  private Button onButton;\n  private final TextView[] rgbValues = new TextView[3];\n  private final TextView[] posValues = new TextView[4];\n\n  AppearanceDialog(Context context, SharedPreferences prefs) {\n    super(context);\n    this.prefs = prefs;\n    requestWindowFeature(Window.FEATURE_NO_TITLE);\n  }\n\n  /** Sends every saved value to the core and the map (at the game\'s start). */\n  static void applyAll(SharedPreferences p) {\n    CoreBridge.setLaserRgb(p.getBoolean(LASER_ON, false)\n        ? (p.getInt(LASER_R, 255) << 16 | p.getInt(LASER_G, 0) << 8 | p.getInt(LASER_B, 0)) : -1);\n    CoreBridge.setHudMove(p.getInt(HUD_X, 0), p.getInt(HUD_Y, 0));\n    CoreBridge.setMinimapMove(p.getInt(MAP_X, 0), p.getInt(MAP_Y, 0));\n  }\n\n  private int dp(int n) { return Math.round(n * getContext().getResources().getDisplayMetrics().density); }\n\n  private GradientDrawable shape(int fill, int stroke, int radius) {\n    GradientDrawable d = new GradientDrawable();\n    d.setColor(fill);\n    d.setStroke(dp(1), stroke);\n    d.setCornerRadius(dp(radius));\n    return d;\n  }\n\n  private Button small(String label, View.OnClickListener click) {\n    Button b = new Button(getContext());\n    b.setText(label);\n    b.setAllCaps(false);\n    b.setTextColor(0xffffffff);\n    b.setTextSize(15);\n    b.setMinWidth(0);\n    b.setMinimumWidth(0);\n    b.setPadding(dp(6), 0, dp(6), 0);\n    b.setBackground(shape(0xff2c362c, 0xff55705a, 6));\n    b.setOnClickListener(click);\n    return b;\n  }\n\n  private TextView text(String label, int size, boolean bold) {\n    TextView t = new TextView(getContext());\n    t.setText(label);\n    t.setTextSize(size);\n    t.setTextColor(0xffffffff);\n    if (bold) t.setTypeface(android.graphics.Typeface.DEFAULT_BOLD);\n    return t;\n  }\n\n  private interface Step { void apply(int delta); }\n\n  /** A row: name, the value, and four buttons (-big, -small, +small, +big). */\n  private TextView row(LinearLayout list, String name, int small, int big, Step step) {\n    LinearLayout row = new LinearLayout(getContext());\n    row.setOrientation(LinearLayout.HORIZONTAL);\n    row.setGravity(Gravity.CENTER_VERTICAL);\n    row.setPadding(0, dp(4), 0, dp(4));\n    row.addView(text(name, 14, false), new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1.2f));\n    TextView value = text("", 16, true);\n    value.setGravity(Gravity.CENTER);\n    row.addView(value, new LinearLayout.LayoutParams(dp(52), ViewGroup.LayoutParams.WRAP_CONTENT));\n    int[] deltas = {-big, -small, small, big};\n    String[] names = {"−−", "−", "+", "++"};\n    for (int k = 0; k < 4; k++) {\n      final int delta = deltas[k];\n      LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(dp(46), dp(42));\n      lp.setMargins(dp(2), 0, dp(2), 0);\n      row.addView(small(names[k], v -> step.apply(delta)), lp);\n    }\n    list.addView(row);\n    return value;\n  }\n\n  private TextView heading(String label) {\n    TextView t = text(label, 17, true);\n    t.setPadding(0, dp(12), 0, dp(4));\n    return t;\n  }\n\n  @Override protected void onCreate(android.os.Bundle state) {\n    super.onCreate(state);\n    LinearLayout root = new LinearLayout(getContext());\n    root.setOrientation(LinearLayout.VERTICAL);\n    root.setBackgroundColor(0xf2141814);\n    root.setPadding(dp(12), dp(10), dp(12), dp(10));\n    root.addView(text(getContext().getString(R.string.ap_title), 20, true));\n\n    LinearLayout list = new LinearLayout(getContext());\n    list.setOrientation(LinearLayout.VERTICAL);\n\n    // ----- the laser\n    list.addView(heading(getContext().getString(R.string.ap_laser)));\n    onButton = small("", v -> {\n      prefs.edit().putBoolean(LASER_ON, !prefs.getBoolean(LASER_ON, false)).apply();\n      sendLaser();\n      refresh();\n    });\n    list.addView(onButton, new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, dp(46)));\n    swatch = text("", 14, true);\n    swatch.setGravity(Gravity.CENTER);\n    swatch.setTextColor(0xff000000);\n    list.addView(swatch, new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, dp(34)));\n    final String[] keys = {LASER_R, LASER_G, LASER_B};\n    final int[] defaults = {255, 0, 0};\n    final int[] names = {R.string.ap_red, R.string.ap_green, R.string.ap_blue};\n    for (int c = 0; c < 3; c++) {\n      final int ch = c;\n      rgbValues[c] = row(list, getContext().getString(names[c]), 5, 25, d -> {\n        int v = Math.max(0, Math.min(255, prefs.getInt(keys[ch], defaults[ch]) + d));\n        prefs.edit().putInt(keys[ch], v).putBoolean(LASER_ON, true).apply();\n        sendLaser();\n        refresh();\n      });\n    }\n    LinearLayout line = null;\n    for (int i = 0; i < PRESETS.length; i++) {\n      if (i % 5 == 0) {\n        line = new LinearLayout(getContext());\n        line.setOrientation(LinearLayout.HORIZONTAL);\n        list.addView(line);\n      }\n      final int[] p = PRESETS[i];\n      Button b = new Button(getContext());\n      b.setBackground(shape(Color.rgb(p[0], p[1], p[2]), 0xffffffff, 6));\n      b.setOnClickListener(v -> {\n        prefs.edit().putInt(LASER_R, p[0]).putInt(LASER_G, p[1]).putInt(LASER_B, p[2])\n            .putBoolean(LASER_ON, true).apply();\n        sendLaser();\n        refresh();\n      });\n      LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(0, dp(40), 1f);\n      lp.setMargins(dp(3), dp(3), dp(3), dp(3));\n      line.addView(b, lp);\n    }\n\n    // ----- the HUD and the map\n    list.addView(heading(getContext().getString(R.string.ap_hud)));\n    posValues[0] = row(list, getContext().getString(R.string.ap_x), 5, 25, d -> move(HUD_X, d, -300, 300));\n    posValues[1] = row(list, getContext().getString(R.string.ap_y), 5, 25, d -> move(HUD_Y, d, -220, 220));\n    list.addView(heading(getContext().getString(R.string.ap_map)));\n    posValues[2] = row(list, getContext().getString(R.string.ap_x), 1, 5, d -> move(MAP_X, d, -100, 100));\n    posValues[3] = row(list, getContext().getString(R.string.ap_y), 1, 5, d -> move(MAP_Y, d, -100, 100));\n    TextView hint = text(getContext().getString(R.string.ap_hint), 13, false);\n    hint.setPadding(0, dp(8), 0, 0);\n    list.addView(hint);\n\n    ScrollView scroll = new ScrollView(getContext());\n    scroll.addView(list);\n    root.addView(scroll, new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, 0, 1f));\n\n    LinearLayout bottom = new LinearLayout(getContext());\n    bottom.setOrientation(LinearLayout.HORIZONTAL);\n    LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(0, dp(48), 1f);\n    lp.setMargins(dp(2), dp(6), dp(2), 0);\n    bottom.addView(small(getContext().getString(R.string.ap_reset), v -> reset()), lp);\n    bottom.addView(small(getContext().getString(R.string.ap_close), v -> dismiss()), lp);\n    root.addView(bottom);\n\n    setContentView(root);\n    if (getWindow() != null) getWindow().setLayout(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT);\n    refresh();\n  }\n\n  private void move(String key, int delta, int lo, int hi) {\n    prefs.edit().putInt(key, Math.max(lo, Math.min(hi, prefs.getInt(key, 0) + delta))).apply();\n    sendMoves();\n    refresh();\n  }\n\n  private void sendLaser() {\n    CoreBridge.setLaserRgb(prefs.getBoolean(LASER_ON, false)\n        ? (prefs.getInt(LASER_R, 255) << 16 | prefs.getInt(LASER_G, 0) << 8 | prefs.getInt(LASER_B, 0)) : -1);\n  }\n\n  private void sendMoves() {\n    CoreBridge.setHudMove(prefs.getInt(HUD_X, 0), prefs.getInt(HUD_Y, 0));\n    CoreBridge.setMinimapMove(prefs.getInt(MAP_X, 0), prefs.getInt(MAP_Y, 0));\n  }\n\n  private void refresh() {\n    final boolean on = prefs.getBoolean(LASER_ON, false);\n    final int r = prefs.getInt(LASER_R, 255), g = prefs.getInt(LASER_G, 0), b = prefs.getInt(LASER_B, 0);\n    onButton.setText(getContext().getString(on ? R.string.ap_laser_on : R.string.ap_laser_off));\n    onButton.setBackground(on ? shape(0xff3f7a46, 0xff9be0a5, 6) : shape(0xff2c362c, 0xff55705a, 6));\n    rgbValues[0].setText(String.valueOf(r));\n    rgbValues[1].setText(String.valueOf(g));\n    rgbValues[2].setText(String.valueOf(b));\n    swatch.setBackground(shape(Color.rgb(r, g, b), 0xffffffff, 6));\n    swatch.setText(String.format("#%02X%02X%02X", r, g, b));\n    swatch.setTextColor(r * 3 + g * 6 + b > 1280 ? 0xff000000 : 0xffffffff);\n    posValues[0].setText(String.valueOf(prefs.getInt(HUD_X, 0)));\n    posValues[1].setText(String.valueOf(prefs.getInt(HUD_Y, 0)));\n    posValues[2].setText(String.valueOf(prefs.getInt(MAP_X, 0)));\n    posValues[3].setText(String.valueOf(prefs.getInt(MAP_Y, 0)));\n  }\n\n  private void reset() {\n    prefs.edit().putBoolean(LASER_ON, false).putInt(LASER_R, 255).putInt(LASER_G, 0).putInt(LASER_B, 0)\n        .putInt(HUD_X, 0).putInt(HUD_Y, 0).putInt(MAP_X, 0).putInt(MAP_Y, 0).apply();\n    sendLaser();\n    sendMoves();\n    refresh();\n  }\n}\n'


def fail(msg):
    sys.exit('ERROR: ' + msg + '\nNo se cambio ningun archivo.')


if not (ROOT / 'port/tools/whole_make_patch.py').exists():
    fail('ejecutalo dentro de la carpeta cube-update')
if (ROOT / (JAVA + 'AppearanceDialog.java')).exists():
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


patch = ''

out = {}

# ---------------- runtime ----------------
rel = RT + 'picture.cpp'
t = read(rel)
t = sub(t, r'^extern "C" float \(\*re4_hud_scrn\(const void\* unit\)\)\[4\]\n\{\n    static Mtx moved;',
        'static float (*hudScrnBase(const void* unit))[4]\n{\n    static Mtx moved;', 1, rel)
out[rel] = before(t, '// (1.1.7, runtime/quick_weapon.cpp) the ring\'s box as last drawn',
"""// "Appearance" (villageNight4): the shift of the whole cockpit (action button, life gauge with the ammo, gauge, count
// down) in the game's units (one a pixel of 480 lines; +x right, +y up), on top of where the game or the corner puts it
static int gHudDx, gHudDy;

extern "C" void re4_core_set_hud_move(int dx, int dy)
{
    __atomic_store_n(&gHudDx, dx < -400 ? -400 : dx > 400 ? 400 : dx, __ATOMIC_RELAXED);
    __atomic_store_n(&gHudDy, dy < -300 ? -300 : dy > 300 ? 300 : dy, __ATOMIC_RELAXED);
}

extern "C" float (*re4_hud_scrn(const void* unit))[4]
{
    static Mtx shifted;
    float (*base)[4] = hudScrnBase(unit);
    const ID_UNIT* u = (const ID_UNIT*) unit;
    const int dx = __atomic_load_n(&gHudDx, __ATOMIC_RELAXED), dy = __atomic_load_n(&gHudDy, __ATOMIC_RELAXED);
    if (!u || (dx == 0 && dy == 0)) {
        return base;
    }
    const ID_UNIT* root = u;
    for (int depth = 0; root->pParent && depth < 16; depth++) {
        root = root->pParent;
    }
    if (root->classNo < IDC_ACT_BUTTON || root->classNo > IDC_COUNT_DOWN) {
        return base;
    }
    memcpy(shifted, base, sizeof(shifted));
    shifted[0][3] += (float) dx;
    shifted[1][3] += (float) dy;
    return shifted;
}

""", rel)

rel = RT + 'laser_colour.cpp'
t = read(rel)
t = after(t, 'volatile int gColour = -1;', 'volatile int gCustom = -1;  // "Appearance" (1.2.4 villageNight4): 0xRRGGBB of the own colour, -1 none', rel)
t = sub(t, r'^    const u8\* rgb = kCrossColour\[colour\(\)\];\n',
        '    u8 own[3] = {(u8) (gCustom >> 16), (u8) (gCustom >> 8), (u8) gCustom};\n'
        '    const u8* rgb = gCustom >= 0 ? own : kCrossColour[colour()];\n', 1, rel)
t = sub(t, r'^    const int c = colour\(\);\n    if \(!esp \|\| c == 0\)\n        return;\n    const float\* t = kTint\[c\];\n',
        '    const int c = colour();\n    const int cu = gCustom;\n    if (!esp || (c == 0 && cu < 0))\n        return;\n'
        '    float own[3] = {1.0f, 0.0f, 0.0f};\n'
        '    if (cu >= 0) {\n'
        '        own[0] = (float) ((cu >> 16) & 255);\n        own[1] = (float) ((cu >> 8) & 255);\n        own[2] = (float) (cu & 255);\n'
        '        const float mx = own[0] > own[1] ? (own[0] > own[2] ? own[0] : own[2]) : (own[1] > own[2] ? own[1] : own[2]);\n'
        '        for (int i = 0; i < 3; i++) {\n            own[i] = mx > 0.0f ? own[i] / mx : 0.0f;\n        }\n'
        '    }\n'
        '    const float* t = cu >= 0 ? own : kTint[c];\n', 1, rel)
out[rel] = before(t, '// The colour in bits 0..3, the aim sight in bits 4..7',
                  '// "Appearance": the laser\'s own colour 0xRRGGBB, or -1 for the chosen preset (any thread)\n'
                  'void re4_core_set_laser_rgb(int rgb)\n{\n    gCustom = rgb < 0 ? -1 : (rgb & 0xFFFFFF);\n}\n\n', rel)

# ---------------- IPC: dos codigos nuevos ----------------
rel = RT + 're4_core_ipc.h'
t = read(rel)
m = re.search(r'enum MsgType : uint32_t \{(.*?)\n\};', t, re.S)
if not m or 'kSetExtras' not in m.group(1):
    fail('falta extras.py (aplicalo primero)')
codes = [int(x) for x in re.findall(r'^\s*k\w+\s*=\s*(\d+)\s*,', m.group(1), re.M)]
C1, C2 = max(codes) + 1, max(codes) + 2
t = sub(t, r'^(\s*kSetExtras\s*=\s*\d+,.*)$',
        lambda m: m.group(1) + '\n    kSetLaserRgb = %d,      // a = 0xRRGGBB, -1 none (re4_core_set_laser_rgb)\n'
        '    kSetHudMove = %d,       // a = x, b = y (re4_core_set_hud_move)' % (C1, C2), 1, rel)
out[rel] = t

rel = RT + 're4_core.h'
out[rel] = after(read(rel), 'void re4_core_set_extras(int mask);',
                 '/* "Appearance": the laser\'s own colour (0xRRGGBB, -1 none) and the HUD\'s shift; runtime/laser_colour.cpp, aim_options.cpp; any thread */\n'
                 'void re4_core_set_laser_rgb(int rgb);\nvoid re4_core_set_hud_move(int dx, int dy);', rel)

rel = RT + 'core_ipc_client.cpp'
out[rel] = sub(read(rel), r'(^void re4ipc_set_extras\(int mask\)\n\{\n.*\n\}\n)',
               lambda m: m.group(1) + '\n// "Appearance": the laser\'s colour and the HUD\'s shift, to the core process, no reply\n'
               'void re4ipc_set_laser_rgb(int rgb)\n{\n    post(kSetLaserRgb, rgb, 0, 0);\n}\n\n'
               'void re4ipc_set_hud_move(int dx, int dy)\n{\n    post(kSetHudMove, dx, dy, 0);\n}\n', 1, rel)

rel = RT + 're4_core_client.h'
out[rel] = after(read(rel), 'void re4ipc_set_extras(int mask);', 'void re4ipc_set_laser_rgb(int rgb);\nvoid re4ipc_set_hud_move(int dx, int dy);', rel)

rel = 'port/whole/host/coreproc.cpp'
t = read(rel)
t = after(t, 'void (*setExtras)(int);', '    void (*setLaserRgb)(int);       // optional: "Appearance"\n    void (*setHudMove)(int, int);   // optional: "Appearance"', rel)
t = after(t, 'bind(core.setExtras, "re4_core_set_extras", false);',
          '    bind(core.setLaserRgb, "re4_core_set_laser_rgb", false);\n    bind(core.setHudMove, "re4_core_set_hud_move", false);', rel)
out[rel] = sub(t, r'(        case kSetExtras:\n.*\n            break;\n)',
               lambda m: m.group(1) + '        case kSetLaserRgb:\n            if (core.setLaserRgb) core.setLaserRgb(h.a);\n            break;\n'
               '        case kSetHudMove:\n            if (core.setHudMove) core.setHudMove(h.a, h.b);\n            break;\n', 1, rel)

# ---------------- app: JNI y minimapa ----------------
rel = APP + 'cpp/core_mode.cpp'
t = read(rel)
t = after(t, 'void (*setExtras)(int){};', '  void (*setLaserRgb)(int){};       // optional: "Appearance"\n  void (*setHudMove)(int, int){};   // optional: "Appearance"', rel)
t = after(t, 'api.setExtras = reinterpret_cast<void (*)(int)>(dlsym(api.main, "re4_core_set_extras"));',
          '  api.setLaserRgb = reinterpret_cast<void (*)(int)>(dlsym(api.main, "re4_core_set_laser_rgb"));\n'
          '  api.setHudMove = reinterpret_cast<void (*)(int, int)>(dlsym(api.main, "re4_core_set_hud_move"));', rel)
t = after(t, 'api.setExtras = re4ipc_set_extras;', '  api.setLaserRgb = re4ipc_set_laser_rgb;\n  api.setHudMove = re4ipc_set_hud_move;', rel)
t = before(t, 'bool minimapBuild(int format, unsigned xh, bool wide, re4gx::GxOverlay *out) {',
           '// "Appearance": the map\'s shift from its place, in percent of the screen (x right, y up)\nstd::atomic<int> gMapDx{0}, gMapDy{0};\n\n', rel)
t = sub(t, r'^  const re4mm::Rect at = re4mm::Place\(hud, re4mm::Shown\(format, hud, pic\)\);\n',
        '  re4mm::Rect at = re4mm::Place(hud, re4mm::Shown(format, hud, pic));\n'
        '  at.x = std::max(0, std::min(width - at.w, at.x + width * gMapDx.load() / 100));\n'
        '  at.y = std::max(0, std::min(height - at.h, at.y + height * gMapDy.load() / 100));\n', 1, rel)
out[rel] = before(t, 'Java_com_ast_re4decomp_CoreBridge_setExtras(', """extern "C" JNIEXPORT void JNICALL Java_com_ast_re4decomp_CoreBridge_setLaserRgb(JNIEnv *, jclass, jint rgb) {
  if (api.setLaserRgb) api.setLaserRgb(rgb);
}

extern "C" JNIEXPORT void JNICALL Java_com_ast_re4decomp_CoreBridge_setHudMove(JNIEnv *, jclass, jint dx, jint dy) {
  if (api.setHudMove) api.setHudMove(dx, dy);
}

extern "C" JNIEXPORT void JNICALL Java_com_ast_re4decomp_CoreBridge_setMinimapMove(JNIEnv *, jclass, jint dx, jint dy) {
  gMapDx.store(dx);
  gMapDy.store(dy);
}

""", rel)

# ---------------- app: Java ----------------
rel = JAVA + 'CoreBridge.java'
out[rel] = after(read(rel), 'public static native void setExtras(int mask);',
                 '  public static native void setLaserRgb(int rgb);\n  public static native void setHudMove(int dx, int dy);\n  public static native void setMinimapMove(int dx, int dy);', rel)
out[JAVA + 'AppearanceDialog.java'] = DIALOG

rel = JAVA + 'CoreActivity.java'
out[rel] = after(read(rel), 'CoreBridge.setSurvival(getSharedPreferences(GAME_PREFS',
                 '      AppearanceDialog.applyAll(getSharedPreferences(GAME_PREFS, MODE_PRIVATE));', rel)

rel = JAVA + 'CoreMenu.java'
t = read(rel)
t = after(t, 'on -> host.slowmoChanged(on));', """    MenuLayout.Buttons looks = cheatRow(advanced);
    cellAction(looks, s(R.string.ingame_appearance), v -> new AppearanceDialog(getContext(), game).show());""", rel)
out[rel] = after(t, 'help(R.string.ingame_head_slowmo_help);', '    help(R.string.ingame_appearance_help);', rel)

STR = {
    'values': (
        ('ingame_appearance', 'Appearance…'),
        ('ingame_appearance_help', 'Appearance: opens a page to give the laser any colour you like (it replaces the laser colour chosen in the controls while it is on), and to move the HUD of the game (life, ammo, action button) and the map. The game shows the changes when you close the menus.'),
        ('ap_title', 'Appearance'),
        ('ap_laser', 'Laser colour'),
        ('ap_laser_on', 'Own colour: ON'), ('ap_laser_off', 'Own colour: OFF (uses the laser colour of the controls)'),
        ('ap_red', 'Red'), ('ap_green', 'Green'), ('ap_blue', 'Blue'),
        ('ap_hud', 'HUD (life, ammo)'), ('ap_map', 'Map'),
        ('ap_x', 'Right / left'), ('ap_y', 'Up / down'),
        ('ap_hint', 'Positive: right and up. HUD in screen points, map in percent of the screen. Close the menus to see the change in the game.'),
        ('ap_reset', 'Reset all'), ('ap_close', 'Close')),
    'values-es': (
        ('ingame_appearance', 'Apariencia…'),
        ('ingame_appearance_help', 'Apariencia: abre una página para dar al láser el color que quieras (reemplaza el color del láser elegido en los controles mientras esté activo) y para mover el HUD del juego (vida, munición, botón de acción) y el minimapa. El juego muestra los cambios al cerrar los menús.'),
        ('ap_title', 'Apariencia'),
        ('ap_laser', 'Color del láser'),
        ('ap_laser_on', 'Color propio: SÍ'), ('ap_laser_off', 'Color propio: NO (usa el color del láser de los controles)'),
        ('ap_red', 'Rojo'), ('ap_green', 'Verde'), ('ap_blue', 'Azul'),
        ('ap_hud', 'HUD (vida, munición)'), ('ap_map', 'Minimapa'),
        ('ap_x', 'Derecha / izquierda'), ('ap_y', 'Arriba / abajo'),
        ('ap_hint', 'Positivo: derecha y arriba. El HUD en puntos de pantalla, el minimapa en porcentaje de la pantalla. Cierra los menús para ver el cambio en el juego.'),
        ('ap_reset', 'Restablecer todo'), ('ap_close', 'Cerrar')),
}
for folder, items in STR.items():
    r = APP + 'res/%s/strings_ingame.xml' % folder
    add = '\n'.join('    <string name="%s">%s</string>' % (k, v.replace("'", "\\'")) for k, v in items)
    out[r] = after(read(r), 'name="ingame_head_slowmo_help"', add, r)

# ---------------- escribir y comprobar ----------------
saved = {rel: (ROOT / rel).read_bytes() for rel in out if (ROOT / rel).exists()}
created = [ROOT / rel for rel in out if not (ROOT / rel).exists()]
for rel, text in out.items():
    (ROOT / rel).write_text(text, encoding='utf-8', errors='surrogateescape')
print('Cambios escritos. Comprobando los parches (puede tardar varios minutos)...', flush=True)
with tempfile.TemporaryDirectory() as tmp:
    check = subprocess.run([sys.executable, '-B', str(ROOT / 'port/tools/whole_prepare.py'), '--out', tmp],
                           capture_output=True, text=True)
if check.returncode != 0:
    for rel, data in saved.items():
        (ROOT / rel).write_bytes(data)
    for p in created:
        p.unlink()
    print((check.stdout + check.stderr)[-3000:])
    fail('la comprobacion fallo')
print('LISTO: Apariencia anadida (codigos IPC %d y %d) y parches comprobados.' % (C1, C2))
