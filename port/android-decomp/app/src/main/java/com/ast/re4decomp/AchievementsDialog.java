package com.ast.re4decomp;

import android.app.Dialog;
import android.content.Context;
import android.graphics.drawable.GradientDrawable;
import android.view.ViewGroup;
import android.view.Window;
import android.widget.Button;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;

/** The list of the achievements (villageNight4): the unlocked ones in green, the others with their progress. */
final class AchievementsDialog extends Dialog {
  AchievementsDialog(Context context) {
    super(context);
    requestWindowFeature(Window.FEATURE_NO_TITLE);
  }

  private int dp(int n) { return Math.round(n * getContext().getResources().getDisplayMetrics().density); }

  private TextView text(String label, int size, boolean bold, int color) {
    TextView t = new TextView(getContext());
    t.setText(label);
    t.setTextSize(size);
    t.setTextColor(color);
    if (bold) t.setTypeface(android.graphics.Typeface.DEFAULT_BOLD);
    return t;
  }

  @Override protected void onCreate(android.os.Bundle state) {
    super.onCreate(state);
    final Context c = getContext();
    LinearLayout root = new LinearLayout(c);
    root.setOrientation(LinearLayout.VERTICAL);
    root.setBackgroundColor(0xf2141814);
    root.setPadding(dp(12), dp(10), dp(12), dp(10));
    root.addView(text(AchievementStore.title(c), 20, true, 0xffffffff));

    LinearLayout list = new LinearLayout(c);
    list.setOrientation(LinearLayout.VERTICAL);
    for (AchievementStore.Def d : AchievementStore.ALL) {
      final boolean done = AchievementStore.unlocked(c, d);
      LinearLayout card = new LinearLayout(c);
      card.setOrientation(LinearLayout.VERTICAL);
      card.setPadding(dp(10), dp(6), dp(10), dp(6));
      GradientDrawable bg = new GradientDrawable();
      bg.setColor(done ? 0xff22442a : 0xff222622);
      bg.setStroke(dp(1), done ? 0xff9be0a5 : 0xff44504a);
      bg.setCornerRadius(dp(6));
      card.setBackground(bg);
      card.addView(text((done ? "★ " : "☆ ") + d.name(), 16, true, done ? 0xffd9ffe0 : 0xffcfd6d0));
      card.addView(text(d.desc(), 13, false, 0xffb8c0ba));
      if (!done) {
        String pr = AchievementStore.progress(c, d);
        if (!pr.isEmpty()) card.addView(text(pr, 13, true, 0xff9bb0a0));
      }
      LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT,
          ViewGroup.LayoutParams.WRAP_CONTENT);
      lp.setMargins(0, dp(5), 0, 0);
      list.addView(card, lp);
    }
    ScrollView scroll = new ScrollView(c);
    scroll.addView(list);
    root.addView(scroll, new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, 0, 1f));

    Button close = new Button(c);
    close.setText(AchievementStore.isEs() ? "Cerrar" : "Close");
    close.setAllCaps(false);
    close.setTextColor(0xffffffff);
    GradientDrawable cb = new GradientDrawable();
    cb.setColor(0xff2c362c);
    cb.setStroke(dp(1), 0xff55705a);
    cb.setCornerRadius(dp(6));
    close.setBackground(cb);
    close.setOnClickListener(v -> dismiss());
    LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, dp(48));
    lp.setMargins(0, dp(6), 0, 0);
    root.addView(close, lp);

    setContentView(root);
    if (getWindow() != null) getWindow().setLayout(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT);
  }
}
