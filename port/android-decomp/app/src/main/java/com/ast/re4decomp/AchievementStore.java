package com.ast.re4decomp;

import android.content.Context;
import android.content.SharedPreferences;
import java.util.ArrayList;
import java.util.List;
import java.util.Locale;

/** Achievements (villageNight4): defined here, checked against the game's own counters (CoreBridge.getStats) and kept in
 *  their own preferences. A counter only goes up here (the highest seen), so a new game does not take an achievement back. */
final class AchievementStore {
  static final String PREFS = "achievements";
  // the counters (CoreBridge.getStats): kills, shots that hit, shots fired, pesetas, seconds, chapter, max life, in game
  static final int KILLS = 0, HITS = 1, SHOTS = 2, PESETAS = 3, SECS = 4, STAGE = 5, LIVE = 7;
  static final int ACCURACY = 100;  // the special one: 70 % of the shots hit, with 100 shots at least

  static final class Def {
    final String id, es, esDesc, en, enDesc;
    final int stat, goal;

    Def(String id, int stat, int goal, String es, String esDesc, String en, String enDesc) {
      this.id = id;
      this.stat = stat;
      this.goal = goal;
      this.es = es;
      this.esDesc = esDesc;
      this.en = en;
      this.enDesc = enDesc;
    }

    String name() { return isEs() ? es : en; }

    String desc() { return isEs() ? esDesc : enDesc; }
  }

  static final Def[] ALL = {
      new Def("kill1", KILLS, 1, "Primera sangre", "Mata a tu primer enemigo.", "First blood", "Kill your first enemy."),
      new Def("kill100", KILLS, 100, "Exterminador", "Mata a 100 enemigos.", "Exterminator", "Kill 100 enemies."),
      new Def("kill500", KILLS, 500, "Matanza", "Mata a 500 enemigos.", "Slaughter", "Kill 500 enemies."),
      new Def("kill1000", KILLS, 1000, "Carnicero", "Mata a 1000 enemigos.", "Butcher", "Kill 1000 enemies."),
      new Def("hit100", HITS, 100, "Buen tirador", "Acierta 100 disparos.", "Good shot", "Hit with 100 shots."),
      new Def("hit500", HITS, 500, "Francotirador", "Acierta 500 disparos.", "Sharpshooter", "Hit with 500 shots."),
      new Def("shot1000", SHOTS, 1000, "Gatillo fácil", "Dispara 1000 veces.", "Trigger happy", "Fire 1000 shots."),
      new Def("accuracy", ACCURACY, 70, "Puntería", "70 % de aciertos con al menos 100 disparos.", "Accuracy",
          "70 % of the shots hit, with at least 100 shots."),
      new Def("money50k", PESETAS, 50000, "Rico", "Ten 50 000 pesetas a la vez.", "Rich", "Hold 50 000 pesetas at once."),
      new Def("money100k", PESETAS, 100000, "Millonario", "Ten 100 000 pesetas a la vez.", "Millionaire",
          "Hold 100 000 pesetas at once."),
      new Def("time1h", SECS, 3600, "Una hora de pesadilla", "Juega una hora.", "An hour of nightmare", "Play for an hour."),
      new Def("time5h", SECS, 18000, "Superviviente", "Juega cinco horas.", "Survivor", "Play for five hours."),
      new Def("castle", STAGE, 2, "Del pueblo al castillo", "Llega al castillo.", "From the village to the castle",
          "Reach the castle."),
      new Def("island", STAGE, 3, "Rumbo a la isla", "Llega a la isla.", "Bound for the island", "Reach the island."),
  };

  private AchievementStore() {}

  static boolean isEs() { return "es".equals(Locale.getDefault().getLanguage()); }

  private static SharedPreferences prefs(Context c) { return c.getSharedPreferences(PREFS, Context.MODE_PRIVATE); }

  static boolean unlocked(Context c, Def d) { return prefs(c).getBoolean("u_" + d.id, false); }

  static int unlockedCount(Context c) {
    int n = 0;
    for (Def d : ALL) {
      if (unlocked(c, d)) n++;
    }
    return n;
  }

  static String title(Context c) {
    return (isEs() ? "Logros (" : "Achievements (") + unlockedCount(c) + "/" + ALL.length + ")";
  }

  /** The highest value seen of the counter (the accuracy: of the percent). */
  static int best(Context c, int stat) { return prefs(c).getInt("s" + stat, 0); }

  private static int value(Def d, int[] s) {
    if (d.stat == ACCURACY) return s[SHOTS] >= 100 ? (int) ((long) s[HITS] * 100L / s[SHOTS]) : 0;
    return d.stat >= 0 && d.stat < s.length ? s[d.stat] : 0;
  }

  /** Compares the counters with the achievements; returns the names of the ones unlocked just now (empty: none). */
  static List<String> check(Context c, int[] s) {
    List<String> fresh = new ArrayList<>();
    if (s == null || s.length < 8 || s[LIVE] == 0) return fresh;
    SharedPreferences p = prefs(c);
    SharedPreferences.Editor e = p.edit();
    for (int stat = 0; stat < 6; stat++) {
      if (stat != STAGE && s[stat] > p.getInt("s" + stat, 0)) e.putInt("s" + stat, s[stat]);
    }
    for (Def d : ALL) {
      if (p.getBoolean("u_" + d.id, false)) continue;
      if (value(d, s) >= d.goal) {
        e.putBoolean("u_" + d.id, true);
        fresh.add(d.name());
      }
    }
    e.apply();
    return fresh;
  }

  /** Text of the progress of a not yet unlocked achievement. */
  static String progress(Context c, Def d) {
    final SharedPreferences p = prefs(c);
    if (d.stat == ACCURACY) {
      final int shots = p.getInt("s" + SHOTS, 0), hits = p.getInt("s" + HITS, 0);
      return shots >= 100 ? (hits * 100 / shots) + " % / " + d.goal + " %" : shots + " / 100";
    }
    if (d.stat == STAGE) return "";
    return Math.min(p.getInt("s" + d.stat, 0), d.goal) + " / " + d.goal;
  }
}
