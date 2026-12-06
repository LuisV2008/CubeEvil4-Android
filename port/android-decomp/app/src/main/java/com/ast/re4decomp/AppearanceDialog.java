package com.ast.re4decomp;

import android.app.Dialog;
import android.content.Context;
import android.content.SharedPreferences;
import android.graphics.Color;
import android.graphics.drawable.GradientDrawable;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.view.Window;
import android.widget.Button;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;

/** "Appearance" (villageNight4): the laser's own colour (any red / green / blue), and where the game's HUD and the
 *  map sit (a shift from their usual place). Each change is saved and sent to the game at once; the game runs again
 *  when the menu is closed. */
final class AppearanceDialog extends Dialog {
  static final String LASER_ON = "apLaserOn", LASER_R = "apLaserR", LASER_G = "apLaserG", LASER_B = "apLaserB";
  static final String REQ_HUD = "apReqHud", SIGHT_SIZE = "apSightSize", SIGHT_THICK = "apSightThick", RD_OBJ = "rdObj", RD_STAT = "rdStat", RD_SEED = "rdSeed", HUD_X = "apHudX", HUD_Y = "apHudY", MAP_X = "apMapX", MAP_Y = "apMapY";
  private static final int[][] PRESETS = {
      {255, 0, 0}, {255, 120, 0}, {255, 230, 0}, {0, 255, 0}, {0, 255, 255}, {0, 110, 255}, {170, 0, 255},
      {255, 0, 200}, {255, 255, 255}};

  private final SharedPreferences prefs;
  private TextView swatch;
  private Button onButton;
  private Button rdObjBtn, rdStatBtn;
  private TextView rdSeedVal;
  private TextView sightSizeVal, sightThickVal;
  private Button reqButton;
  private final TextView[] rgbValues = new TextView[3];
  private final TextView[] posValues = new TextView[4];

  AppearanceDialog(Context context, SharedPreferences prefs) {
    super(context);
    this.prefs = prefs;
    requestWindowFeature(Window.FEATURE_NO_TITLE);
  }

  /** Sends every saved value to the core and the map (at the game's start). */
  static void applyAll(SharedPreferences p) {
    CoreBridge.setLaserRgb(p.getBoolean(LASER_ON, false)
        ? (p.getInt(LASER_R, 255) << 16 | p.getInt(LASER_G, 0) << 8 | p.getInt(LASER_B, 0)) : -1);
    CoreBridge.setHudMove(p.getInt(HUD_X, 0), p.getInt(HUD_Y, 0));
    CoreBridge.setMinimapMove(p.getInt(MAP_X, 0), p.getInt(MAP_Y, 0));
    CoreBridge.setRandomizer(p.getInt(RD_OBJ, 0) | (p.getInt(RD_STAT, 0) << 2), p.getInt(RD_SEED, 1));
    CoreBridge.setSightSize(p.getInt(SIGHT_SIZE, 100), p.getInt(SIGHT_THICK, 100));
    CoreBridge.setReqHud(p.getBoolean(REQ_HUD, false) ? 1 : 0);
  }

  private int dp(int n) { return Math.round(n * getContext().getResources().getDisplayMetrics().density); }

  private GradientDrawable shape(int fill, int stroke, int radius) {
    GradientDrawable d = new GradientDrawable();
    d.setColor(fill);
    d.setStroke(dp(1), stroke);
    d.setCornerRadius(dp(radius));
    return d;
  }

  private Button small(String label, View.OnClickListener click) {
    Button b = new Button(getContext());
    b.setText(label);
    b.setAllCaps(false);
    b.setTextColor(0xffffffff);
    b.setTextSize(15);
    b.setMinWidth(0);
    b.setMinimumWidth(0);
    b.setPadding(dp(6), 0, dp(6), 0);
    b.setBackground(shape(0xff2c362c, 0xff55705a, 6));
    b.setOnClickListener(click);
    return b;
  }

  private TextView text(String label, int size, boolean bold) {
    TextView t = new TextView(getContext());
    t.setText(label);
    t.setTextSize(size);
    t.setTextColor(0xffffffff);
    if (bold) t.setTypeface(android.graphics.Typeface.DEFAULT_BOLD);
    return t;
  }

  private interface Step { void apply(int delta); }

  /** A row: name, the value, and four buttons (-big, -small, +small, +big). */
  private TextView row(LinearLayout list, String name, int small, int big, Step step) {
    LinearLayout row = new LinearLayout(getContext());
    row.setOrientation(LinearLayout.HORIZONTAL);
    row.setGravity(Gravity.CENTER_VERTICAL);
    row.setPadding(0, dp(4), 0, dp(4));
    row.addView(text(name, 14, false), new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1.2f));
    TextView value = text("", 16, true);
    value.setGravity(Gravity.CENTER);
    row.addView(value, new LinearLayout.LayoutParams(dp(52), ViewGroup.LayoutParams.WRAP_CONTENT));
    int[] deltas = {-big, -small, small, big};
    String[] names = {"−−", "−", "+", "++"};
    for (int k = 0; k < 4; k++) {
      final int delta = deltas[k];
      LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(dp(46), dp(42));
      lp.setMargins(dp(2), 0, dp(2), 0);
      row.addView(small(names[k], v -> step.apply(delta)), lp);
    }
    list.addView(row);
    return value;
  }

  private TextView heading(String label) {
    TextView t = text(label, 17, true);
    t.setPadding(0, dp(12), 0, dp(4));
    return t;
  }

  @Override protected void onCreate(android.os.Bundle state) {
    super.onCreate(state);
    LinearLayout root = new LinearLayout(getContext());
    root.setOrientation(LinearLayout.VERTICAL);
    root.setBackgroundColor(0xf2141814);
    root.setPadding(dp(12), dp(10), dp(12), dp(10));
    root.addView(text(getContext().getString(R.string.ap_title), 20, true));

    LinearLayout list = new LinearLayout(getContext());
    list.setOrientation(LinearLayout.VERTICAL);

    Button achBtn = small(AchievementStore.title(getContext()), v -> {
      AchievementsDialog dlg = new AchievementsDialog(getContext());
      dlg.setOnDismissListener(d -> ((Button) v).setText(AchievementStore.title(getContext())));
      dlg.show();
    });
    list.addView(achBtn, new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, dp(46)));
    // ----- the laser
    list.addView(heading(getContext().getString(R.string.ap_laser)));
    onButton = small("", v -> {
      prefs.edit().putBoolean(LASER_ON, !prefs.getBoolean(LASER_ON, false)).apply();
      sendLaser();
      refresh();
    });
    list.addView(onButton, new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, dp(46)));
    swatch = text("", 14, true);
    swatch.setGravity(Gravity.CENTER);
    swatch.setTextColor(0xff000000);
    list.addView(swatch, new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, dp(34)));
    final String[] keys = {LASER_R, LASER_G, LASER_B};
    final int[] defaults = {255, 0, 0};
    final int[] names = {R.string.ap_red, R.string.ap_green, R.string.ap_blue};
    for (int c = 0; c < 3; c++) {
      final int ch = c;
      rgbValues[c] = row(list, getContext().getString(names[c]), 5, 25, d -> {
        int v = Math.max(0, Math.min(255, prefs.getInt(keys[ch], defaults[ch]) + d));
        prefs.edit().putInt(keys[ch], v).putBoolean(LASER_ON, true).apply();
        sendLaser();
        refresh();
      });
    }
    LinearLayout line = null;
    for (int i = 0; i < PRESETS.length; i++) {
      if (i % 5 == 0) {
        line = new LinearLayout(getContext());
        line.setOrientation(LinearLayout.HORIZONTAL);
        list.addView(line);
      }
      final int[] p = PRESETS[i];
      Button b = new Button(getContext());
      b.setBackground(shape(Color.rgb(p[0], p[1], p[2]), 0xffffffff, 6));
      b.setOnClickListener(v -> {
        prefs.edit().putInt(LASER_R, p[0]).putInt(LASER_G, p[1]).putInt(LASER_B, p[2])
            .putBoolean(LASER_ON, true).apply();
        sendLaser();
        refresh();
      });
      LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(0, dp(40), 1f);
      lp.setMargins(dp(3), dp(3), dp(3), dp(3));
      line.addView(b, lp);
    }

    // ----- the HUD and the map
    list.addView(heading(getContext().getString(R.string.ap_hud)));
    reqButton = small("", v -> {
      prefs.edit().putBoolean(REQ_HUD, !prefs.getBoolean(REQ_HUD, false)).apply();
      CoreBridge.setReqHud(prefs.getBoolean(REQ_HUD, false) ? 1 : 0);
      refresh();
    });
    list.addView(reqButton, new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, dp(46)));
    posValues[0] = row(list, getContext().getString(R.string.ap_x), 5, 25, d -> move(HUD_X, d, -300, 300));
    posValues[1] = row(list, getContext().getString(R.string.ap_y), 5, 25, d -> move(HUD_Y, d, -220, 220));
    list.addView(heading(getContext().getString(R.string.ap_map)));
    posValues[2] = row(list, getContext().getString(R.string.ap_x), 1, 5, d -> move(MAP_X, d, -100, 100));
    posValues[3] = row(list, getContext().getString(R.string.ap_y), 1, 5, d -> move(MAP_Y, d, -100, 100));
    // ----- the crosshair's size and thickness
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
    });
    // ----- the randomizer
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
    list.addView(rdHint);
    TextView hint = text(getContext().getString(R.string.ap_hint), 13, false);
    hint.setPadding(0, dp(8), 0, 0);
    list.addView(hint);

    ScrollView scroll = new ScrollView(getContext());
    scroll.addView(list);
    root.addView(scroll, new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, 0, 1f));

    LinearLayout bottom = new LinearLayout(getContext());
    bottom.setOrientation(LinearLayout.HORIZONTAL);
    LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(0, dp(48), 1f);
    lp.setMargins(dp(2), dp(6), dp(2), 0);
    bottom.addView(small(getContext().getString(R.string.ap_reset), v -> reset()), lp);
    bottom.addView(small(getContext().getString(R.string.ap_close), v -> dismiss()), lp);
    root.addView(bottom);

    setContentView(root);
    if (getWindow() != null) getWindow().setLayout(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT);
    refresh();
  }

  private void move(String key, int delta, int lo, int hi) {
    prefs.edit().putInt(key, Math.max(lo, Math.min(hi, prefs.getInt(key, 0) + delta))).apply();
    sendMoves();
    refresh();
  }

  private void sendLaser() {
    CoreBridge.setLaserRgb(prefs.getBoolean(LASER_ON, false)
        ? (prefs.getInt(LASER_R, 255) << 16 | prefs.getInt(LASER_G, 0) << 8 | prefs.getInt(LASER_B, 0)) : -1);
  }

  private void sendMoves() {
    CoreBridge.setHudMove(prefs.getInt(HUD_X, 0), prefs.getInt(HUD_Y, 0));
    CoreBridge.setMinimapMove(prefs.getInt(MAP_X, 0), prefs.getInt(MAP_Y, 0));
  }

  private void refresh() {
    final boolean on = prefs.getBoolean(LASER_ON, false);
    refreshRand();
    final int r = prefs.getInt(LASER_R, 255), g = prefs.getInt(LASER_G, 0), b = prefs.getInt(LASER_B, 0);
    onButton.setText(getContext().getString(on ? R.string.ap_laser_on : R.string.ap_laser_off));
    onButton.setBackground(on ? shape(0xff3f7a46, 0xff9be0a5, 6) : shape(0xff2c362c, 0xff55705a, 6));
    rgbValues[0].setText(String.valueOf(r));
    rgbValues[1].setText(String.valueOf(g));
    rgbValues[2].setText(String.valueOf(b));
    swatch.setBackground(shape(Color.rgb(r, g, b), 0xffffffff, 6));
    swatch.setText(String.format("#%02X%02X%02X", r, g, b));
    swatch.setTextColor(r * 3 + g * 6 + b > 1280 ? 0xff000000 : 0xffffffff);
    final boolean req = prefs.getBoolean(REQ_HUD, false);
    reqButton.setText(getContext().getString(req ? R.string.ap_req_on : R.string.ap_req_off));
    reqButton.setBackground(req ? shape(0xff3f7a46, 0xff9be0a5, 6) : shape(0xff2c362c, 0xff55705a, 6));
    posValues[0].setText(String.valueOf(prefs.getInt(HUD_X, 0)));
    posValues[1].setText(String.valueOf(prefs.getInt(HUD_Y, 0)));
    posValues[2].setText(String.valueOf(prefs.getInt(MAP_X, 0)));
    posValues[3].setText(String.valueOf(prefs.getInt(MAP_Y, 0)));
  }

  private void sendSight() {
    CoreBridge.setSightSize(prefs.getInt(SIGHT_SIZE, 100), prefs.getInt(SIGHT_THICK, 100));
  }

  private void sendRand() {
    CoreBridge.setRandomizer(prefs.getInt(RD_OBJ, 0) | (prefs.getInt(RD_STAT, 0) << 2), prefs.getInt(RD_SEED, 1));
  }

  private void refreshRand() {
    if (rdObjBtn == null) return;
    sightSizeVal.setText(prefs.getInt(SIGHT_SIZE, 100) + "%");
    sightThickVal.setText(prefs.getInt(SIGHT_THICK, 100) + "%");
    final int m = prefs.getInt(RD_OBJ, 0);
    rdObjBtn.setText(getContext().getString(m == 0 ? R.string.rd_obj_off : (m == 1 ? R.string.rd_obj_same : R.string.rd_obj_chaos)));
    rdObjBtn.setBackground(m != 0 ? shape(0xff3f7a46, 0xff9be0a5, 6) : shape(0xff2c362c, 0xff55705a, 6));
    final boolean s = prefs.getInt(RD_STAT, 0) != 0;
    rdStatBtn.setText(getContext().getString(s ? R.string.rd_stat_on : R.string.rd_stat_off));
    rdStatBtn.setBackground(s ? shape(0xff3f7a46, 0xff9be0a5, 6) : shape(0xff2c362c, 0xff55705a, 6));
    rdSeedVal.setText(String.valueOf(prefs.getInt(RD_SEED, 1)));
  }

  private void reset() {
    prefs.edit().putBoolean(LASER_ON, false).putInt(LASER_R, 255).putInt(LASER_G, 0).putInt(LASER_B, 0)
        .putInt(HUD_X, 0).putInt(HUD_Y, 0).putInt(MAP_X, 0).putInt(MAP_Y, 0).putBoolean(REQ_HUD, false).apply();
    CoreBridge.setReqHud(0);
    sendLaser();
    sendMoves();
    refresh();
  }
}
