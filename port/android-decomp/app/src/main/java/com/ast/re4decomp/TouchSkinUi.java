package com.ast.re4decomp;

import android.app.Activity;
import android.app.AlertDialog;
import android.net.Uri;
import android.widget.ScrollView;
import android.widget.TextView;
import android.widget.Toast;

import com.ast.retrotouch.RetroTouchSkin;

import java.util.List;

/** The dialog "Custom control skins" (Controls page): what a skin file can change, Import, and the imported skins. */
final class TouchSkinUi {
  private TouchSkinUi() {}

  /** The main dialog: the explanation, Import, My skins, Close. `pick` opens the file picker (CoreActivity). */
  static void show(final Activity a, final TouchControls controls, final Runnable pick) {
    TextView text = new TextView(a);
    text.setText(a.getString(R.string.skins_help));
    text.setTextSize(14f);
    int pad = (int) (16 * a.getResources().getDisplayMetrics().density);
    text.setPadding(pad, pad / 2, pad, pad / 2);
    text.setTextIsSelectable(true);
    ScrollView scroll = new ScrollView(a);
    scroll.addView(text);
    Immersive.show(new AlertDialog.Builder(a)
        .setTitle(R.string.skins_title)
        .setView(scroll)
        .setPositiveButton(R.string.skins_import, (d, w) -> pick.run())
        .setNeutralButton(R.string.skins_mine, (d, w) -> mine(a, controls, pick))
        .setNegativeButton(R.string.skins_close, null)
        .create());
  }

  /** The imported skins: choose one to use or delete. */
  private static void mine(final Activity a, final TouchControls controls, final Runnable pick) {
    final List<TouchSkinFile.Info> list = TouchSkinFile.list(a);
    if (list.isEmpty()) {
      Toast.makeText(a, R.string.skins_none, Toast.LENGTH_LONG).show();
      show(a, controls, pick);
      return;
    }
    String[] names = new String[list.size()];
    for (int i = 0; i < names.length; i++)
      names[i] = list.get(i).name + (list.get(i).id.equals(controls.skinId()) ? "  ✓" : "");
    Immersive.show(new AlertDialog.Builder(a)
        .setTitle(R.string.skins_mine)
        .setItems(names, (d, which) -> one(a, controls, pick, list.get(which)))
        .setNegativeButton(R.string.skins_back, (d, w) -> show(a, controls, pick))
        .create());
  }

  private static void one(final Activity a, final TouchControls controls, final Runnable pick, final TouchSkinFile.Info info) {
    Immersive.show(new AlertDialog.Builder(a)
        .setTitle(info.name)
        .setPositiveButton(R.string.skins_use, (d, w) -> {
          controls.useSkin(info.id);
          Toast.makeText(a, a.getString(R.string.skins_applied, info.name), Toast.LENGTH_SHORT).show();
        })
        .setNeutralButton(R.string.skins_delete, (d, w) -> {
          if (info.id.equals(controls.skinId())) controls.useSkin(TouchStyle.IDS[TouchStyle.RE]);
          TouchSkinFile.delete(a, info);
          Toast.makeText(a, R.string.skins_deleted, Toast.LENGTH_SHORT).show();
          mine(a, controls, pick);
        })
        .setNegativeButton(R.string.skins_back, (d, w) -> mine(a, controls, pick))
        .create());
  }

  /** The chosen file (CoreActivity.onActivityResult): checked, kept, registered and used. */
  static void imported(Activity a, TouchControls controls, Uri uri) {
    try {
      RetroTouchSkin skin = TouchSkinFile.importFrom(a, uri);
      controls.addSkin(skin);
      controls.useSkin(skin.getId());
      Toast.makeText(a, a.getString(R.string.skins_imported, skin.getName()), Toast.LENGTH_LONG).show();
    } catch (TouchSkinFile.SkinException e) {
      Immersive.show(new AlertDialog.Builder(a)
          .setTitle(R.string.skins_failed)
          .setMessage(e.getMessage())
          .setPositiveButton(android.R.string.ok, null)
          .create());
    }
  }
}
