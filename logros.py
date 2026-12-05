#!/usr/bin/env python3
"""Anade a villageNight4 los "Logros": 14 logros propios del port (muertes, disparos, aciertos, puntería, dinero, tiempo y
capítulos), con aviso en pantalla y una lista en Apariencia > Logros. La app lee los contadores del propio juego cada
pocos segundos; no toca el combate. Necesita randomizador.py ya aplicado. Ejecutar dentro de ~/cube-update."""
import re, sys
from pathlib import Path

ROOT = Path.cwd()
sys.dont_write_bytecode = True
APP = 'port/android-decomp/app/src/main/'
JAVA = APP + 'java/com/ast/re4decomp/'
RT = 'port/whole/runtime/'
CPP = '// "Achievements" (villageNight4): the app asks for the game\'s own counters now and then (re4_core_stats) and keeps the\n// achievements itself. out[0] kills, [1] shots that hit, [2] shots fired, [3] pesetas in hand, [4] seconds played,\n// [5] the chapter (1 village, 2 castle, 3 island; 0 elsewhere), [6] max life, [7] 1 while a game runs. Returns 8.\nstruct cPlayer;\nextern cPlayer* pPL;  // game: the player (include/em.h)\n\nint re4_core_stats(int* out, int max)\n{\n    if (!out || max < 8) {\n        return 0;\n    }\n    for (int i = 0; i < 8; i++) {\n        out[i] = 0;\n    }\n    if (!pG || !pPL) {\n        return 8;\n    }\n    out[0] = (int) pG->g_kill_cnt;\n    out[1] = (int) pG->g_hit_cnt;\n    out[2] = (int) pG->g_shot_cnt;\n    out[3] = (int) pG->peseta;\n    out[4] = (int) pG->play_time;\n    const int stage = (int) (pG->room_id >> 8);\n    out[5] = stage >= 1 && stage <= 3 ? stage : 0;\n    out[6] = (int) (s16) pG->pl_life_max;\n    out[7] = 1;\n    return 8;\n}\n\n'
STORE = 'package com.ast.re4decomp;\n\nimport android.content.Context;\nimport android.content.SharedPreferences;\nimport java.util.ArrayList;\nimport java.util.List;\nimport java.util.Locale;\n\n/** Achievements (villageNight4): defined here, checked against the game\'s own counters (CoreBridge.getStats) and kept in\n *  their own preferences. A counter only goes up here (the highest seen), so a new game does not take an achievement back. */\nfinal class AchievementStore {\n  static final String PREFS = "achievements";\n  // the counters (CoreBridge.getStats): kills, shots that hit, shots fired, pesetas, seconds, chapter, max life, in game\n  static final int KILLS = 0, HITS = 1, SHOTS = 2, PESETAS = 3, SECS = 4, STAGE = 5, LIVE = 7;\n  static final int ACCURACY = 100;  // the special one: 70 % of the shots hit, with 100 shots at least\n\n  static final class Def {\n    final String id, es, esDesc, en, enDesc;\n    final int stat, goal;\n\n    Def(String id, int stat, int goal, String es, String esDesc, String en, String enDesc) {\n      this.id = id;\n      this.stat = stat;\n      this.goal = goal;\n      this.es = es;\n      this.esDesc = esDesc;\n      this.en = en;\n      this.enDesc = enDesc;\n    }\n\n    String name() { return isEs() ? es : en; }\n\n    String desc() { return isEs() ? esDesc : enDesc; }\n  }\n\n  static final Def[] ALL = {\n      new Def("kill1", KILLS, 1, "Primera sangre", "Mata a tu primer enemigo.", "First blood", "Kill your first enemy."),\n      new Def("kill100", KILLS, 100, "Exterminador", "Mata a 100 enemigos.", "Exterminator", "Kill 100 enemies."),\n      new Def("kill500", KILLS, 500, "Matanza", "Mata a 500 enemigos.", "Slaughter", "Kill 500 enemies."),\n      new Def("kill1000", KILLS, 1000, "Carnicero", "Mata a 1000 enemigos.", "Butcher", "Kill 1000 enemies."),\n      new Def("hit100", HITS, 100, "Buen tirador", "Acierta 100 disparos.", "Good shot", "Hit with 100 shots."),\n      new Def("hit500", HITS, 500, "Francotirador", "Acierta 500 disparos.", "Sharpshooter", "Hit with 500 shots."),\n      new Def("shot1000", SHOTS, 1000, "Gatillo fácil", "Dispara 1000 veces.", "Trigger happy", "Fire 1000 shots."),\n      new Def("accuracy", ACCURACY, 70, "Puntería", "70 % de aciertos con al menos 100 disparos.", "Accuracy",\n          "70 % of the shots hit, with at least 100 shots."),\n      new Def("money50k", PESETAS, 50000, "Rico", "Ten 50 000 pesetas a la vez.", "Rich", "Hold 50 000 pesetas at once."),\n      new Def("money100k", PESETAS, 100000, "Millonario", "Ten 100 000 pesetas a la vez.", "Millionaire",\n          "Hold 100 000 pesetas at once."),\n      new Def("time1h", SECS, 3600, "Una hora de pesadilla", "Juega una hora.", "An hour of nightmare", "Play for an hour."),\n      new Def("time5h", SECS, 18000, "Superviviente", "Juega cinco horas.", "Survivor", "Play for five hours."),\n      new Def("castle", STAGE, 2, "Del pueblo al castillo", "Llega al castillo.", "From the village to the castle",\n          "Reach the castle."),\n      new Def("island", STAGE, 3, "Rumbo a la isla", "Llega a la isla.", "Bound for the island", "Reach the island."),\n  };\n\n  private AchievementStore() {}\n\n  static boolean isEs() { return "es".equals(Locale.getDefault().getLanguage()); }\n\n  private static SharedPreferences prefs(Context c) { return c.getSharedPreferences(PREFS, Context.MODE_PRIVATE); }\n\n  static boolean unlocked(Context c, Def d) { return prefs(c).getBoolean("u_" + d.id, false); }\n\n  static int unlockedCount(Context c) {\n    int n = 0;\n    for (Def d : ALL) {\n      if (unlocked(c, d)) n++;\n    }\n    return n;\n  }\n\n  static String title(Context c) {\n    return (isEs() ? "Logros (" : "Achievements (") + unlockedCount(c) + "/" + ALL.length + ")";\n  }\n\n  /** The highest value seen of the counter (the accuracy: of the percent). */\n  static int best(Context c, int stat) { return prefs(c).getInt("s" + stat, 0); }\n\n  private static int value(Def d, int[] s) {\n    if (d.stat == ACCURACY) return s[SHOTS] >= 100 ? (int) ((long) s[HITS] * 100L / s[SHOTS]) : 0;\n    return d.stat >= 0 && d.stat < s.length ? s[d.stat] : 0;\n  }\n\n  /** Compares the counters with the achievements; returns the names of the ones unlocked just now (empty: none). */\n  static List<String> check(Context c, int[] s) {\n    List<String> fresh = new ArrayList<>();\n    if (s == null || s.length < 8 || s[LIVE] == 0) return fresh;\n    SharedPreferences p = prefs(c);\n    SharedPreferences.Editor e = p.edit();\n    for (int stat = 0; stat < 6; stat++) {\n      if (stat != STAGE && s[stat] > p.getInt("s" + stat, 0)) e.putInt("s" + stat, s[stat]);\n    }\n    for (Def d : ALL) {\n      if (p.getBoolean("u_" + d.id, false)) continue;\n      if (value(d, s) >= d.goal) {\n        e.putBoolean("u_" + d.id, true);\n        fresh.add(d.name());\n      }\n    }\n    e.apply();\n    return fresh;\n  }\n\n  /** Text of the progress of a not yet unlocked achievement. */\n  static String progress(Context c, Def d) {\n    final SharedPreferences p = prefs(c);\n    if (d.stat == ACCURACY) {\n      final int shots = p.getInt("s" + SHOTS, 0), hits = p.getInt("s" + HITS, 0);\n      return shots >= 100 ? (hits * 100 / shots) + " % / " + d.goal + " %" : shots + " / 100";\n    }\n    if (d.stat == STAGE) return "";\n    return Math.min(p.getInt("s" + d.stat, 0), d.goal) + " / " + d.goal;\n  }\n}\n'
DIALOG = 'package com.ast.re4decomp;\n\nimport android.app.Dialog;\nimport android.content.Context;\nimport android.graphics.drawable.GradientDrawable;\nimport android.view.ViewGroup;\nimport android.view.Window;\nimport android.widget.Button;\nimport android.widget.LinearLayout;\nimport android.widget.ScrollView;\nimport android.widget.TextView;\n\n/** The list of the achievements (villageNight4): the unlocked ones in green, the others with their progress. */\nfinal class AchievementsDialog extends Dialog {\n  AchievementsDialog(Context context) {\n    super(context);\n    requestWindowFeature(Window.FEATURE_NO_TITLE);\n  }\n\n  private int dp(int n) { return Math.round(n * getContext().getResources().getDisplayMetrics().density); }\n\n  private TextView text(String label, int size, boolean bold, int color) {\n    TextView t = new TextView(getContext());\n    t.setText(label);\n    t.setTextSize(size);\n    t.setTextColor(color);\n    if (bold) t.setTypeface(android.graphics.Typeface.DEFAULT_BOLD);\n    return t;\n  }\n\n  @Override protected void onCreate(android.os.Bundle state) {\n    super.onCreate(state);\n    final Context c = getContext();\n    LinearLayout root = new LinearLayout(c);\n    root.setOrientation(LinearLayout.VERTICAL);\n    root.setBackgroundColor(0xf2141814);\n    root.setPadding(dp(12), dp(10), dp(12), dp(10));\n    root.addView(text(AchievementStore.title(c), 20, true, 0xffffffff));\n\n    LinearLayout list = new LinearLayout(c);\n    list.setOrientation(LinearLayout.VERTICAL);\n    for (AchievementStore.Def d : AchievementStore.ALL) {\n      final boolean done = AchievementStore.unlocked(c, d);\n      LinearLayout card = new LinearLayout(c);\n      card.setOrientation(LinearLayout.VERTICAL);\n      card.setPadding(dp(10), dp(6), dp(10), dp(6));\n      GradientDrawable bg = new GradientDrawable();\n      bg.setColor(done ? 0xff22442a : 0xff222622);\n      bg.setStroke(dp(1), done ? 0xff9be0a5 : 0xff44504a);\n      bg.setCornerRadius(dp(6));\n      card.setBackground(bg);\n      card.addView(text((done ? "★ " : "☆ ") + d.name(), 16, true, done ? 0xffd9ffe0 : 0xffcfd6d0));\n      card.addView(text(d.desc(), 13, false, 0xffb8c0ba));\n      if (!done) {\n        String pr = AchievementStore.progress(c, d);\n        if (!pr.isEmpty()) card.addView(text(pr, 13, true, 0xff9bb0a0));\n      }\n      LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT,\n          ViewGroup.LayoutParams.WRAP_CONTENT);\n      lp.setMargins(0, dp(5), 0, 0);\n      list.addView(card, lp);\n    }\n    ScrollView scroll = new ScrollView(c);\n    scroll.addView(list);\n    root.addView(scroll, new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, 0, 1f));\n\n    Button close = new Button(c);\n    close.setText(AchievementStore.isEs() ? "Cerrar" : "Close");\n    close.setAllCaps(false);\n    close.setTextColor(0xffffffff);\n    GradientDrawable cb = new GradientDrawable();\n    cb.setColor(0xff2c362c);\n    cb.setStroke(dp(1), 0xff55705a);\n    cb.setCornerRadius(dp(6));\n    close.setBackground(cb);\n    close.setOnClickListener(v -> dismiss());\n    LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, dp(48));\n    lp.setMargins(0, dp(6), 0, 0);\n    root.addView(close, lp);\n\n    setContentView(root);\n    if (getWindow() != null) getWindow().setLayout(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT);\n  }\n}\n'


def fail(msg):
    sys.exit('ERROR: ' + msg + '\nNo se cambio ningun archivo.')


def read(rel):
    p = ROOT / rel
    if not p.exists():
        fail('no existe ' + rel + ' (ejecutalo dentro de cube-update, con randomizador.py aplicado)')
    return p.read_text(encoding='utf-8', errors='surrogateescape')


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


if (ROOT / (JAVA + 'AchievementStore.java')).exists():
    fail('esto ya esta aplicado')

out = {}

# ---------------- core: los contadores ----------------
rel = RT + 'aim_options.cpp'
out[rel] = before(read(rel), 'void re4_aim_set(int bits)', CPP, rel)

rel = RT + 're4_core_ipc.h'
t = read(rel)
m = re.search(r'enum MsgType : uint32_t \{(.*?)\n\};', t, re.S)
if not m or 'kSetRandomizer' not in m.group(1):
    fail('falta randomizador.py (aplicalo primero)')
codes = [int(x) for x in re.findall(r'^\s*k\w+\s*=\s*(\d+)\s*,', m.group(1), re.M)]
CODE = max(codes) + 1
out[rel] = sub(t, r'^(\s*kSetRandomizer\s*=\s*\d+,.*)$',
               lambda m: m.group(1) + '\n    kStats = %d,            // -> a = 8; data: 8 ints (re4_core_stats)' % CODE, 1, rel)

rel = RT + 're4_core.h'
out[rel] = after(read(rel), 'void re4_core_set_randomizer(int flags, int seed);',
                 '/* "Achievements": the game counters (kills, hits, shots, pesetas, seconds, chapter, max life, in game); returns 8; runtime/aim_options.cpp; any thread */\nint re4_core_stats(int* out, int max);', rel)

rel = RT + 'core_ipc_client.cpp'
out[rel] = sub(read(rel), r'(^void re4ipc_set_randomizer\(int flags, int seed\)\n\{\n.*\n\}\n)',
               lambda m: m.group(1) + '\n// "Achievements": the counters of the core process (8 ints), 0 when it does not answer\n'
               'int re4ipc_stats(int* out, int max)\n{\n    Reply r;\n    if (!out || max < 8 || !call(kStats, 8, 0, 0, nullptr, 0, 2000, &r) || r.dataBytes() != 32) return 0;\n'
               '    memcpy(out, r.data(), 32);\n    return (int) r.header.a;\n}\n', 1, rel)

rel = RT + 're4_core_client.h'
out[rel] = after(read(rel), 'void re4ipc_set_randomizer(int flags, int seed);', 'int re4ipc_stats(int* out, int max);', rel)

rel = 'port/whole/host/coreproc.cpp'
t = read(rel)
t = after(t, 'void (*setRandomizer)(int, int);', '    int (*stats)(int*, int);  // optional: "Achievements"', rel)
t = after(t, 'bind(core.setRandomizer, "re4_core_set_randomizer", false);', '    bind(core.stats, "re4_core_stats", false);', rel)
out[rel] = sub(t, r'(        case kSetRandomizer:\n.*\n            break;\n)',
               lambda m: m.group(1) + '        case kStats: {\n            int data[8] = {};\n            const int n = core.stats ? core.stats(data, 8) : 0;\n'
               '            reply(h.id, n, "", data, sizeof(data));\n            break;\n        }\n', 1, rel)

# ---------------- app ----------------
rel = APP + 'cpp/core_mode.cpp'
t = read(rel)
t = after(t, 'void (*setRandomizer)(int, int){};', '  int (*stats)(int *, int){};  // optional: "Achievements"', rel)
t = after(t, 'api.setRandomizer = reinterpret_cast<void (*)(int, int)>(dlsym(api.main, "re4_core_set_randomizer"));',
          '  api.stats = reinterpret_cast<int (*)(int *, int)>(dlsym(api.main, "re4_core_stats"));', rel)
t = after(t, 'api.setRandomizer = re4ipc_set_randomizer;', '  api.stats = re4ipc_stats;', rel)
out[rel] = before(t, 'Java_com_ast_re4decomp_CoreBridge_setRandomizer(',
                  'extern "C" JNIEXPORT jboolean JNICALL Java_com_ast_re4decomp_CoreBridge_getStats(JNIEnv *env, jclass, jintArray out) {\n'
                  '  if (!api.stats || !out || env->GetArrayLength(out) < 8) return JNI_FALSE;\n'
                  '  int s[8] = {};\n  if (api.stats(s, 8) != 8) return JNI_FALSE;\n'
                  '  env->SetIntArrayRegion(out, 0, 8, s);\n  return JNI_TRUE;\n}\n', rel)

rel = JAVA + 'CoreBridge.java'
out[rel] = after(read(rel), 'public static native void setRandomizer(int flags, int seed);', '  public static native boolean getStats(int[] out);', rel)

rel = JAVA + 'CoreActivity.java'
t = read(rel)
t = after(t, 'AppearanceDialog.applyAll(getSharedPreferences(GAME_PREFS, MODE_PRIVATE));',
          '      main.removeCallbacks(achWatch);\n      main.postDelayed(achWatch, 5000);', rel)
WATCH = '''  /** Every 3 s: the game's counters against the achievements; a new one shows a message. */
  private final int[] achStats = new int[8];
  private final Runnable achWatch = new Runnable() {
    @Override public void run() {
      if (isFinishing()) return;
      if (CoreBridge.getStats(achStats)) {
        List<String> fresh = AchievementStore.check(CoreActivity.this, achStats);
        if (!fresh.isEmpty()) {
          StringBuilder sb = new StringBuilder();
          for (String n : fresh) {
            if (sb.length() > 0) sb.append('\\n');
            sb.append(AchievementStore.isEs() ? "\\u2605 Logro desbloqueado: " : "\\u2605 Achievement unlocked: ").append(n);
          }
          Toast.makeText(CoreActivity.this, sb.toString(), Toast.LENGTH_LONG).show();
        }
      }
      main.postDelayed(this, 3000);
    }
  };

'''
t = before(t, '/** Every 100 ms while the switch is on: a new switch shows its weapon next to the life gauge. */', WATCH, rel)
out[rel] = t

rel = JAVA + 'AppearanceDialog.java'
t = read(rel)
if 'RD_OBJ' not in t:
    fail('falta randomizador.py (aplicalo primero)')
BUTTON = '''    Button achBtn = small(AchievementStore.title(getContext()), v -> {
      AchievementsDialog dlg = new AchievementsDialog(getContext());
      dlg.setOnDismissListener(d -> ((Button) v).setText(AchievementStore.title(getContext())));
      dlg.show();
    });
    list.addView(achBtn, new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, dp(46)));'''
out[rel] = before(t, '// ----- the laser', BUTTON, rel)

out[JAVA + 'AchievementStore.java'] = STORE
out[JAVA + 'AchievementsDialog.java'] = DIALOG

for rel, text in out.items():
    (ROOT / rel).write_text(text, encoding='utf-8', errors='surrogateescape')
print('LISTO: Logros anadidos (codigo IPC %d): boton "Logros" en Apariencia.' % CODE)
