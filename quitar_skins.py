#!/usr/bin/env python3
"""Quita las skins de controles personalizadas (deshace skins_controles.py). Uso (en ~/cube-update): python quitar_skins.py"""
import os, re, sys
APP = "port/android-decomp/app/src/main"
J = APP + "/java/com/ast/re4decomp/"
if not os.path.isdir(J): sys.exit("Ejecuta esto dentro de ~/cube-update")
def rd(p): return open(p, encoding="utf-8").read()
def wr(p, s): open(p, "w", encoding="utf-8", newline="\n").write(s)
def cut(path, old, new=""):
    s = rd(path)
    if old not in s: print("  (ya no estaba)", os.path.basename(path), old.strip()[:50]); return
    wr(path, s.replace(old, new, 1)); print("  ok", os.path.basename(path))
for n in ("TouchSkinFile.java", "TouchSkinUi.java"):
    if os.path.exists(J + n): os.remove(J + n); print("  borrado", n)
cut(J + "TouchControls.java", """    // the imported skins (TouchSkinFile), after the four of the app
    for (com.ast.retrotouch.RetroTouchSkin skin : TouchSkinFile.load(view.getContext())) view.registerSkin(skin);
  }

  /** An imported skin, registered at once. */
  void addSkin(com.ast.retrotouch.RetroTouchSkin skin) { view.registerSkin(skin); }

  /** The skin ID in use. */
  String skinId() { return view.getSkin(); }

  /** A skin by its ID, at once (RetroTouch saves the choice). */
  void useSkin(String id) {
    view.setSkin(id);
    Log.i(CoreActivity.TAG, "touch controls: skin " + view.getSkin() + " (imported skins)");
  }
""", "  }\n")
cut(J + "CoreMenu.java", "    /** \"Custom skins\" on the Controls page: the dialog to import and use skins of the touch controls. */\n    default void touchSkinsDialog() { }\n")
cut(J + "CoreMenu.java", """    // custom skins of the touch controls, imported from a JSON file (TouchSkinFile / TouchSkinUi)
    MenuLayout.Buttons skinRow = cheatRow(labelledOptions(R.string.skins_label));
    cellAction(skinRow, s(R.string.skins_open), v -> { if (host != null) host.touchSkinsDialog(); });
""")
cut(J + "CoreActivity.java", "REQUEST_LANGUAGE_ZIP = 8,\n      REQUEST_TOUCH_SKIN = 9;", "REQUEST_LANGUAGE_ZIP = 8;")
cut(J + "CoreActivity.java", """
    @Override public void touchSkinsDialog() {
      TouchSkinUi.show(CoreActivity.this, touchControls, () -> startForResult(
          new Intent(Intent.ACTION_OPEN_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE).setType("*/*"), REQUEST_TOUCH_SKIN));
    }
""")
cut(J + "CoreActivity.java", """      } else if (request == REQUEST_TOUCH_SKIN && data.getData() != null) {
        TouchSkinUi.imported(this, touchControls, data.getData());
""")
for d in os.listdir(APP + "/res"):
    p = APP + "/res/" + d + "/strings_ingame.xml"
    if os.path.isfile(p):
        s = rd(p); n = re.sub(r'^[ \t]*<string name="skins_[a-z_]+">.*</string>\n', "", s, flags=re.M)
        if n != s: wr(p, n); print("  textos limpiados en", d)
bad = [f for f in (J + "TouchControls.java", J + "CoreMenu.java", J + "CoreActivity.java") if re.search(r"TouchSkinFile|TouchSkinUi|R\.string\.skins_|touchSkinsDialog", rd(f))]
print("QUEDAN RESTOS en: " + ", ".join(bad) if bad else "LISTO: skins quitadas")
