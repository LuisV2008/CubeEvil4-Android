#!/usr/bin/env python3
"""Skins de controles personalizadas (importar .json) + skin Requiem.
Uso, dentro de ~/cube-update:   python skins_controles.py
Anade: boton "Skins personalizadas" en Controles, dialogo con ayuda, importar, usar y borrar skins.
Deja ~/storage/downloads/requiem.json listo para importar."""
import os, sys, base64, zlib, re, shutil

FILES = {
  "TouchSkinFile.java": """
eNrNWu922kiW/+6nqDBnJ1KHKLbjziQmnTnYxgnbGDJgT09P4uMjQIDaQqJVAsdJ+8n2wz7SvsL+7q2SVBIC07O9e9YfDFTde+vW
/V+3auGObt2pJ0bR3HFl4sTe0djDj0Vjb8+fL6I4EW44jiN/7IyiMPHCxDmlzy9JozwfeolzFfs5Yk4ziaMkWo5mTp++XtLXk2WS
ROFg5i68xu9BSO6DHRFOoyCK5W6wZwt3/DtItyGL3SA7UXS7G+Tg1t+R5iDxR7fv3cTLRf2Lu3IdP3JO7hOvGcfufW+ZLJbJIIk9
d94oQ537xkbNwa1Y7XDDXIjJ0cyNJQxgkMAc3Hh8qn7LIuQy8QOH+ev4Mtk0V4UEZQbeKPGjsGp2A7VONHIDQ0pRPHV+kVHo/Pug
1+WlGpVTrS8jb0FrVU/3hr+AFZB98d13e+I7cbqUSTQXEgqUIpqIZOYJ1pkgl4mjQArrwDl03ohJFN+KO1/O7GPhCjl3g0AQRTGB
8AUkOxZ+mESYK9qFsEYw5mUs68IHTVmnZQN36AUYkeRDvLC38uJ7MWRHqTMbZ89h2OrrPFp5QpLpqN/8VUxhRrZjLCfGsXsnFalk
5odT4SfSCyZYJ6JVF/4oWcZYz409EUaJWERS+sPAq4soDO7F3cxNCEWLY+SGQrr3jmizIL0xb1WKwAc32Bj/esHSumGMFyOW5k23
edFSIseqL/YmfugGYhS4UopMLGSy4tueEIvYX2EjxRnLFt8e9jArExd7FYoE5Csumv+4Ofn5sjUQP4hXR9jUwf7hUZ2HBz+2uzR8
uN8oY8L0SRwf+63z9j8AUtOc1hpriyg+2+EkYvZEiutDF6E79xo8yOxP2BeFeNhAhHaT2aNA3PXCsRT5iKZvQll6tbknJWI7xCDk
cuHFVjrQwGrFFZmVsR9bOriLEWEh+izjUITeHQNYI2fqJfRNngHUrouaobgakwVJeIW4hIH5qcZ5ui6G97x3h9SZLUye+5YE9Q4m
IZPC+rwzAyBaJhA7cZOFkLfvLDsX5qdrbV0/8F5GtkM0meEUzJ8IS8OA1DII7HSXoK5AVAxyJJhXoBoVzisspTNxrBZKmcwUHGLp
CUmpi52ma6pVn4QO9hwn8ic/mVnKimzx228CE6RTHq6xyddsm0OHHy69lEQCz04Xy5YjYC0SNWJRDLHotxnWjchtTWzorRylnavL
85vXGbtCma5P/xR1+m0Z8zTl+GOadeRyKNXi+7BuJ/DCKXZii+fi+zIGhzlIqDRMZoHhBTFj0Z7q6QL2uiwFacpxx2OLYLLhB4Sa
BOHLMpzFNiT24gWi6jCObj0VdITPIWqxgIFafsKBaggf8AKPbBbGOoOM7JT6Xv6/aC+Zybc4+BaMHoE2AvgURujFiPvJzAy0VsZP
FJrs2BUeUkwH8JUIaq72lTLo/5HX/H/yjtRAlEH9Ud5Rf8TW7Z1tMa2YdZEyde6gy9hror5Z+cm9c9l8n8ZWtiNRE88gvGf41DZy
zEMeyfJCBXXLWP5xY+1DEAjJo5k3upXEj7j1vIWkouRWZ+WGqhLoJ2xT0SFfSe1ZOQnBoMgKvLhktqUCRvnFeRzNc7OtCxwXxDL2
bZCJo7tysiukTtK82iDp2jKURmXED4Jz06k6ovQ9GQVwR8t2ooUXmgqm1XJVkOURdmrUzIYKp4WEWutGQnpisRyjNhvGfiy8AAXQ
aOavIqeWCX5DOPbDx0JuZjClbJ9zqjjzSuBbQLdvIvC8yj08ZO7OpVdm3+/Evvjzn3mDXOo3E2vfJrk9/a//+M+ndrpzns995EBT
zYtmEUdRkqsxZZlGteByWGahLKBCeb7TrlvZLlGuCoSwZahq7pUb+ONoiyc9mPancxRxCqNKtH5rNFyDs9ZsByNzM2BysePL1nyR
3IPmZg7P3SBxSRsjF14iPjPRz7VMKVnxiPV19flMyGA55SU0kFEnzdwVscr11EhPD6Mo8JDiYm8RuCMO9hM3kJ4RvFXOR/AmfFv5
BlKw4/26BKSFZGyb6Emchl+O39kMzIQIONL/SiX4ux/yunqLDH52gXXPusjLcB3wcOQD/0hewg2my9DNBFOKMRyrSmXE2Eh0Ypyl
OIPxMXSEchYGF8XQE/GPsfktAOVWtRnuNIKfxziQQYPxwoMyxypyyoxVDlrlI7aRm8tTVlZ0j2kXJIo0+eU2T3nuLvYTtVsyYTr/
S2tDrLH/qOgxXYK42jDtshQ9dMqR3M8oHjNSK1RVlpkJsoLTOHdkJaOj4dMTRnrcS6li0yhiONYW80KWWMpJpbJPYqijcj51br3e
cDnR0DxwtP/m1bW2K5wxw/UodzcjI7QsMlJIjfkFEZvDq12qX5ReMV0XVGqYlTSsliBSB8uPs/ZOURDNAlfMXUlGitPvjydGBtOl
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
""",
  "TouchSkinUi.java": """
eNqtV81y2zYQvuspdnQibRVuOpke7DSdxnYSzdhORnJ68XgShFxJqEiABUDbqsdP0Wufrk/SBcAfkZaUurUvBncX+//tQgVPlnyO
kKiccWOZxpcp0kdxNBiIvFDaApepViJlvCjYL4kVN8KujjYyM9T2RPBMzR/xJVr2SYtH9FuRzok1TbTKsl8F3m6TuMQ7u5OvyP3W
6TYeq5VVZbJgE3e8dMfpUshW9Dd+w1lpRcbOhFdxsLcHlwuE1IcCw+PSWJWTSkkKMjB02wwhOg7fBgpKYHwItwtOXnk2zERGOeUS
kgWXcxzB2NsaOa/Bku5gG9OgjcHewWAmJM8gybgx0Lj5ScD9AKDQ4oZbXKdHMdw/DIhXu5tzMhx8PvQ28K7IuORWKNk6cL4KJkdw
nCmDDL4UIll+AVWgNP6a990RUbsgNdZFj72bAMaSzgRuKPtgFuo2Cp7XYsBHECje2yZNVf5MzZ2UUvKvla3YhwlQlxksHeAnkHSs
aRGPj7yQ4zGD1jEizqj8U6uFnEcTZvyB+RA/LzAr4g13puIPjF68nFUsIS3VMCVrER1jiF78CHvg9U7QqFInaKLYfZ4IQyldnVMn
icTRUkqay0zXxkeeps4dUjrymg/gB39ovjY4NTZTzDCxLiWR1SVWMi00wPhjlZWW3uQl8BlZ92SnveKM8xy1ETfIfMHc/TW0sjel
yFLUpMhLuz/vlrDkSy+p1hG7ct5aMN5lfFSUHbL6prRWyb4mUbVkRHm5jeG7174TmC5lFHf1XGBpNc82q8mFxHUl7juiHmz7zTdY
X+Ocb/cscdAYgSw7ASUaCYNR6KgO9LpoPiTUK1IASiJYBaU7akipvBYrDNWAXseSd/wZsRRYbqi9aubGWwI3G8uZeg0ZMaiXuixH
bPpJzCByBCbMaV7YFYVeqSagunnLcr7EgMIR9HIolStLEDs7vXh3+f7z2YeLd3HowMoChAHyuFo1m+Z3qWX4egh48EaurkHyHE0N
hkD0zhqH7vg63JlR4h2qQZDk90f071W4yDKUc7sgyv5+XWPPuBLXJOo1EeIjETNHhv0qFRWNFg/+XvLMRLXjPuxx6nL0MwwB/v7r
zyEcwnD4/BB0jdIVG1vMTeT9r6CwEMnCw0FtQsOoDTBIPgkeX7nT0CJuSw13QmcTANTz9H/nSqfpadTPVN3D/6cgTo/vi6fMu9J0
5tR9cxWaeBjJOI+DAZE2ONgMuR27jx5kmUAy1rraQ+P0/YfJZR+OVJ0njN4w0rYF5cZHFcd2sMSPYw91sytXtJPp1drn5PS6l5H1
CgdvXF58mXenbmMk6b9LEWzbMTuy+BQ8fXuDbV9FtHoMVg/QzuuNKVkf6VVTZjZ2ewrpmUd2l1jQItY4p6mAmhaZe6dSPdINT756
2UXrIN0GT3rzQ6lFjTmrV02LdN/j4d3cX0fB1lutcpcPp6hOcdM19NrxXePuP+bWPeW4Diy+544G/wFQddgjqHVdEKhI2zeX3AP9
ErDJAqJubO5wepdQ5umBDtiu1qcPph27YsbJVtoXPUdj6FdLhC6O+iPuS/XGWf2Lq7Gglv03Ur81w9J+GDwM/gFPzKe8
""",
  "requiem.json": """
eNqVVMtuwjAQvPMVkXtFCBOgpTdA8AFcqyoyiQMWjp360RYQ/17bIa5JIZTkkt3Zmd2MvD52oggwVGDwGoEV/tAEF6Brk2skXZKk
nMkqlXLKhTTJo4lMnBNKbckTHMIxnLoiy+Qiw8IBL/NJf/JcA1bKpRcT887rdCmwlDhLvNxo0V/CYRMOZBeDeBbPmgVefumeGqZI
pdtQPp7CPhw14ZvydUFT3qCnyimtlPXI+4LsZwTkFpXOQsE1y0A3NPDCpbpf4NC5R3SqetguV0U9/N0O79vhQwNOUSk1xXYkJEuc
KpOEvbGvp9fkjEfCll6SJiPPEo+w7toVeCMVEuofvzDoQc8pMNMPUkRcEShaY3eUVrGtvWVqKhVJdw3KvI1x4LwgrGLUR6GkWt7j
cK0uSUalnYVIEUxX01LBpWEQ0Tysv5v7x/sdIzm+ouXyptCvSVai7HdHpNpTN1jOtUjqFQouCtv5DZjN+xScJbp0I52jjH+xMKY4
V2EsyGarwLtv7cZLNkgFVnROnR8DDV22
""",
}

def data(n): return zlib.decompress(base64.b64decode("".join(FILES[n].split())))

ROOT = os.getcwd()
APP = os.path.join(ROOT, "port/android-decomp/app/src/main")
JAVA = os.path.join(APP, "java/com/ast/re4decomp")
if not os.path.isdir(JAVA):
    sys.exit("Ejecuta esto dentro de ~/cube-update")

def rd(p): return open(p, encoding="utf-8").read()
def wr(p, s): open(p, "w", encoding="utf-8", newline="\n").write(s)

def sub(path, old, new, count=1):
    s = rd(path)
    if "skins_title" in s and path.endswith(".xml"): return
    n = s.count(old)
    if n != count:
        sys.exit("ANCLA NO ENCONTRADA (%d veces, esperaba %d) en %s:\n%s" % (n, count, os.path.basename(path), old[:90]))
    wr(path, s.replace(old, new))

if os.path.exists(os.path.join(JAVA, "TouchSkinFile.java")):
    sys.exit("Ya aplicado (TouchSkinFile.java existe).")

# 1. clases nuevas
for n in ["TouchSkinFile.java", "TouchSkinUi.java"]:
    open(os.path.join(JAVA, n), "wb").write(data(n))

# 2. TouchControls: registrar las skins importadas y metodos de uso
tc = os.path.join(JAVA, "TouchControls.java")
sub(tc, "    for (com.ast.retrotouch.RetroTouchSkin skin : TouchStyle.skins(shoulder)) view.registerSkin(skin);\n  }\n",
"""    for (com.ast.retrotouch.RetroTouchSkin skin : TouchStyle.skins(shoulder)) view.registerSkin(skin);
    // the imported skins (TouchSkinFile), after the four of the app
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
""")

# 3. CoreMenu: metodo del Host y boton en Controles
cm = os.path.join(JAVA, "CoreMenu.java")
sub(cm, "    default void knifeParryChanged(boolean on) { }\n",
"    default void knifeParryChanged(boolean on) { }\n    /** \"Custom skins\" on the Controls page: the dialog to import and use skins of the touch controls. */\n    default void touchSkinsDialog() { }\n")
sub(cm, "    help(R.string.ingame_button_style_help);\n",
"""    help(R.string.ingame_button_style_help);
    // custom skins of the touch controls, imported from a JSON file (TouchSkinFile / TouchSkinUi)
    MenuLayout.Buttons skinRow = cheatRow(labelledOptions(R.string.skins_label));
    cellAction(skinRow, s(R.string.skins_open), v -> { if (host != null) host.touchSkinsDialog(); });
""")

# 4. CoreActivity: pedir el archivo, recibirlo
ca = os.path.join(JAVA, "CoreActivity.java")
sub(ca, "REQUEST_LANGUAGE_FOLDER = 7, REQUEST_LANGUAGE_ZIP = 8;", "REQUEST_LANGUAGE_FOLDER = 7, REQUEST_LANGUAGE_ZIP = 8,\n      REQUEST_TOUCH_SKIN = 9;")
sub(ca, "    @Override public void touchLookChanged(int look) { touchControls.setLook(look); }\n",
"""    @Override public void touchLookChanged(int look) { touchControls.setLook(look); }

    @Override public void touchSkinsDialog() {
      TouchSkinUi.show(CoreActivity.this, touchControls, () -> startForResult(
          new Intent(Intent.ACTION_OPEN_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE).setType("*/*"), REQUEST_TOUCH_SKIN));
    }
""")
sub(ca, "      } else if (request == REQUEST_IMPORT) {\n",
"""      } else if (request == REQUEST_TOUCH_SKIN && data.getData() != null) {
        TouchSkinUi.imported(this, touchControls, data.getData());
      } else if (request == REQUEST_IMPORT) {
""")

# 5. textos
EN = """    <string name="skins_label">Custom skins</string>
    <string name="skins_open">Import / use</string>
    <string name="skins_title">Custom control skins</string>
    <string name="skins_import">Import</string>
    <string name="skins_mine">My skins</string>
    <string name="skins_close">Close</string>
    <string name="skins_back">Back</string>
    <string name="skins_use">Use</string>
    <string name="skins_delete">Delete</string>
    <string name="skins_none">No imported skins yet.</string>
    <string name="skins_deleted">Skin deleted.</string>
    <string name="skins_applied">Skin in use: %1$s</string>
    <string name="skins_imported">Skin imported and in use: %1$s</string>
    <string name="skins_failed">Skin not imported</string>
    <string name="skins_help">Import a .json file with the design of your touch buttons. Once imported it is used at once; the editor\\'s style button (the gear at the top right) also goes through it.\\n\\nWHAT CAN CHANGE\\n- Colors (#RRGGBB): fill, border and icon, also when pressed (pressed_*) and when latched (latched_*, L, R and B).\\n- Every button (a, b, x, y, z, l, r, start, menu, r3, cstick, zoomin, zoomout, aimstick, knifestick): label, icon, shape, aspect (width over height), rotation, offset and its own colors.\\n- Shapes: round, rectangle, rounded_rect, capsule, kidney, bumper, trigger, shoulder.\\n- Icons: hand, footprints, user, briefcase, map, knife, crosshair, pause, menu, cross, circle, square, triangle, arrow_up/down/left/right, chevron_up/down/left/right, plus, minus; or your own drawing with icon_paths (SVG strokes in a 24 x 24 box).\\n- D-pad (dpad): style cross or four_buttons, its 4 icons and colors.\\n- Move stick (move_stick) and the stick gate: round or octagon.\\n\\nWHAT CANNOT CHANGE\\nPictures (PNG), fonts, and the size or place of the buttons (move those in the controls editor).\\n\\nMaximum 64 KB and 20 skins. A wrong field is reported when importing and nothing is saved. The file requiem.json is an example.</string>
"""
ES = """    <string name="skins_label">Skins personalizadas</string>
    <string name="skins_open">Importar / usar</string>
    <string name="skins_title">Skins de controles</string>
    <string name="skins_import">Importar</string>
    <string name="skins_mine">Mis skins</string>
    <string name="skins_close">Cerrar</string>
    <string name="skins_back">Atrás</string>
    <string name="skins_use">Usar</string>
    <string name="skins_delete">Borrar</string>
    <string name="skins_none">Aún no hay skins importadas.</string>
    <string name="skins_deleted">Skin borrada.</string>
    <string name="skins_applied">Skin en uso: %1$s</string>
    <string name="skins_imported">Skin importada y en uso: %1$s</string>
    <string name="skins_failed">Skin no importada</string>
    <string name="skins_help">Importa un archivo .json con el diseño de tus botones táctiles. Al importarla se usa al instante; el botón de estilo del editor (el engranaje arriba a la derecha) también pasa por ella.\\n\\nQUÉ SE PUEDE CAMBIAR\\n- Colores (#RRGGBB): relleno (fill), borde (border) e icono (icon), también al pulsar (pressed_*) y al fijar (latched_*, L, R y B).\\n- Cada botón (a, b, x, y, z, l, r, start, menu, r3, cstick, zoomin, zoomout, aimstick, knifestick): texto (label), icono, forma, proporción (aspect, ancho entre alto), rotación, desplazamiento y colores propios.\\n- Formas: round, rectangle, rounded_rect, capsule, kidney, bumper, trigger, shoulder.\\n- Iconos: hand, footprints, user, briefcase, map, knife, crosshair, pause, menu, cross, circle, square, triangle, arrow_up/down/left/right, chevron_up/down/left/right, plus, minus; o un dibujo propio con icon_paths (trazos SVG en un cuadro de 24 x 24).\\n- Cruceta (dpad): estilo cross o four_buttons, sus 4 iconos y colores.\\n- Stick de movimiento (move_stick) y su borde (stick_gate): round u octagon.\\n\\nQUÉ NO SE PUEDE CAMBIAR\\nImágenes (PNG), tipografías, ni el tamaño o lugar de los botones (eso se mueve en el editor de controles).\\n\\nMáximo 64 KB y 20 skins. Un campo mal escrito se avisa al importar y no se guarda. El archivo requiem.json es un ejemplo.</string>
"""
for d, txt in (("values", EN), ("values-es", ES)):
    p = os.path.join(APP, "res", d, "strings_ingame.xml")
    s = rd(p)
    if "skins_title" in s: continue
    if s.count("</resources>") != 1: sys.exit("strings: no hay </resources> unico en " + p)
    wr(p, s.replace("</resources>", txt + "</resources>"))

# 6. skin de ejemplo
dl = os.path.expanduser("~/storage/downloads")
try:
    open(os.path.join(dl, "requiem.json"), "wb").write(data("requiem.json"))
    print("Dejado: ~/storage/downloads/requiem.json")
except Exception as e:
    print("No pude escribir requiem.json en Descargas:", e)
print("LISTO: skins de controles aplicadas.")
