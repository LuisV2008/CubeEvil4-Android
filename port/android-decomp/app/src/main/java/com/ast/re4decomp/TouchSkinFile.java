package com.ast.re4decomp;

import android.content.Context;
import android.net.Uri;

import com.ast.retrotouch.RetroTouchButtonShape;
import com.ast.retrotouch.RetroTouchButtonStyle;
import com.ast.retrotouch.RetroTouchColors;
import com.ast.retrotouch.RetroTouchDpadStyle;
import com.ast.retrotouch.RetroTouchIcon;
import com.ast.retrotouch.RetroTouchLook;
import com.ast.retrotouch.RetroTouchSkin;
import com.ast.retrotouch.RetroTouchStickGate;

import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.FileOutputStream;
import java.io.InputStream;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.Collections;
import java.util.List;
import java.util.Locale;

import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;

/**
 * Custom skins of the touch controls (1.2.9 fork wish): a small JSON file read into a RetroTouchSkin (colours, icons,
 * labels, shapes of every button, the D-pad, the move stick, the stick gate). RetroTouch draws everything itself, so
 * pictures are not possible, only what its skins can say. Imported files live in files/touch_skins/custom_NAME.json.
 */
final class TouchSkinFile {
  private TouchSkinFile() {}

  static final int MAX_BYTES = 64 * 1024, MAX_SKINS = 20;
  static final String PREFIX = "custom_";

  static final class Info {
    String id, name;
    File file;
  }

  static final class SkinException extends Exception {
    SkinException(String message) { super(message); }
  }

  static File dir(Context c) { return new File(c.getFilesDir(), "touch_skins"); }

  /** The imported skins, by name. */
  static List<Info> list(Context c) {
    List<Info> out = new ArrayList<>();
    File[] files = dir(c).listFiles();
    if (files == null) return out;
    Arrays.sort(files);
    for (File f : files) {
      String n = f.getName();
      if (!n.startsWith(PREFIX) || !n.endsWith(".json")) continue;
      try {
        String json = new String(read(new java.io.FileInputStream(f)), StandardCharsets.UTF_8);
        Info info = new Info();
        info.id = n.substring(0, n.length() - 5);
        info.file = f;
        info.name = parse(json, info.id).getName();
        out.add(info);
      } catch (Exception e) {
        // a broken file is skipped (it can be deleted by hand)
      }
    }
    return out;
  }

  /** Every imported skin, to register with RetroTouch (a broken one is skipped). */
  static List<RetroTouchSkin> load(Context c) {
    List<RetroTouchSkin> out = new ArrayList<>();
    File[] files = dir(c).listFiles();
    if (files == null) return out;
    for (File f : files) {
      String n = f.getName();
      if (!n.startsWith(PREFIX) || !n.endsWith(".json")) continue;
      try {
        out.add(parse(new String(read(new java.io.FileInputStream(f)), StandardCharsets.UTF_8), n.substring(0, n.length() - 5)));
      } catch (Exception e) {
        android.util.Log.w(CoreActivity.TAG, "touch skin " + n + " skipped: " + e.getMessage());
      }
    }
    return out;
  }

  /** Reads, checks and keeps a skin file; the skin is returned (registered by the caller). */
  static RetroTouchSkin importFrom(Context c, Uri uri) throws SkinException {
    String json;
    try (InputStream in = c.getContentResolver().openInputStream(uri)) {
      if (in == null) throw new SkinException("No se pudo abrir el archivo.");
      json = new String(read(in), StandardCharsets.UTF_8);
    } catch (SkinException e) {
      throw e;
    } catch (Exception e) {
      throw new SkinException("No se pudo leer el archivo.");
    }
    if (json.length() > 0 && json.charAt(0) == '﻿') json = json.substring(1);
    JSONObject root;
    try {
      root = new JSONObject(json);
    } catch (JSONException e) {
      throw new SkinException("El archivo no es un JSON valido: " + e.getMessage());
    }
    String name = root.optString("name", "").trim();
    if (name.isEmpty()) throw new SkinException("Falta el campo \"name\".");
    String id = PREFIX + slug(name);
    List<Info> have = list(c);
    boolean replaces = false;
    for (Info i : have) if (i.id.equals(id)) replaces = true;
    if (!replaces && have.size() >= MAX_SKINS) throw new SkinException("Ya hay " + MAX_SKINS + " skins; borra alguna.");
    RetroTouchSkin skin = parse(json, id);
    File d = dir(c);
    if (!d.isDirectory() && !d.mkdirs()) throw new SkinException("No se pudo crear la carpeta de skins.");
    try (FileOutputStream out = new FileOutputStream(new File(d, id + ".json"))) {
      out.write(json.getBytes(StandardCharsets.UTF_8));
    } catch (Exception e) {
      throw new SkinException("No se pudo guardar la skin.");
    }
    return skin;
  }

  static boolean delete(Context c, Info info) { return info.file.delete(); }

  private static byte[] read(InputStream in) throws Exception {
    ByteArrayOutputStream out = new ByteArrayOutputStream();
    byte[] buf = new byte[4096];
    int n;
    try {
      while ((n = in.read(buf)) > 0) {
        out.write(buf, 0, n);
        if (out.size() > MAX_BYTES) throw new SkinException("El archivo pesa mas de 64 KB.");
      }
    } finally {
      in.close();
    }
    return out.toByteArray();
  }

  private static String slug(String name) {
    StringBuilder b = new StringBuilder();
    for (char ch : name.toLowerCase(Locale.ROOT).toCharArray()) {
      if ((ch >= 'a' && ch <= 'z') || (ch >= '0' && ch <= '9')) b.append(ch);
      else if (b.length() > 0 && b.charAt(b.length() - 1) != '_') b.append('_');
    }
    String s = b.toString();
    while (s.endsWith("_")) s = s.substring(0, s.length() - 1);
    if (s.length() > 32) s = s.substring(0, 32);
    return s.isEmpty() ? "skin" : s;
  }

  // ------------------------------------------------------------------------------------------------ parsing

  static RetroTouchSkin parse(String json, String id) throws SkinException {
    try {
      JSONObject root = new JSONObject(json);
      String name = root.optString("name", "").trim();
      if (name.isEmpty()) throw new SkinException("Falta el campo \"name\".");
      if (name.length() > 24) name = name.substring(0, 24);
      String base = root.optString("base", "icons").toLowerCase(Locale.ROOT);
      RetroTouchButtonStyle style;
      if (base.equals("icons")) style = RetroTouchButtonStyle.ICONS;
      else if (base.equals("labels")) style = RetroTouchButtonStyle.LABELS;
      else throw new SkinException("\"base\" debe ser \"icons\" o \"labels\".");
      RetroTouchSkin skin = new RetroTouchSkin(id, name, style);

      JSONObject colors = root.optJSONObject("colors");
      final int[] defaults = values(colors, BASE, "colors");
      skin.setDefaultColors(make(defaults));

      JSONObject buttons = root.optJSONObject("buttons");
      if (buttons != null) {
        java.util.Iterator<String> keys = buttons.keys();
        while (keys.hasNext()) {
          String action = keys.next();
          if (!Arrays.asList(CoreTouch.ACTIONS).contains(action))
            throw new SkinException("Boton desconocido: \"" + action + "\".");
          JSONObject b = buttons.optJSONObject(action);
          if (b == null) throw new SkinException("\"" + action + "\" debe ser un objeto.");
          skin.setLook(action, look(b, defaults, "buttons." + action));
        }
      }
      JSONObject move = root.optJSONObject("move_stick");
      if (move != null) skin.setMoveStickLook(look(move, defaults, "move_stick"));

      JSONObject dpad = root.optJSONObject("dpad");
      if (dpad != null) {
        String ds = dpad.optString("style", "cross").toLowerCase(Locale.ROOT);
        if (ds.equals("cross")) skin.setDpadStyle(RetroTouchDpadStyle.CROSS);
        else if (ds.equals("four_buttons")) skin.setDpadStyle(RetroTouchDpadStyle.FOUR_BUTTONS);
        else throw new SkinException("dpad.style: \"cross\" o \"four_buttons\".");
        JSONArray icons = dpad.optJSONArray("icons");
        if (icons != null) {
          if (icons.length() != 4) throw new SkinException("dpad.icons necesita 4 iconos: arriba, abajo, izquierda, derecha.");
          RetroTouchIcon[] ic = new RetroTouchIcon[4];
          for (int i = 0; i < 4; i++) {
            ic[i] = icon(icons.optString(i, ""));
            if (ic[i] == null) throw new SkinException("dpad.icons: icono desconocido \"" + icons.optString(i, "") + "\".");
          }
          skin.setDpadIcons(ic[0], ic[1], ic[2], ic[3]);
        }
        if (dpad.optJSONObject("colors") != null) skin.setDpadColors(make(values(dpad.optJSONObject("colors"), defaults, "dpad.colors")));
      }
      String gate = root.optString("stick_gate", "");
      if (gate.equalsIgnoreCase("octagon")) skin.setStickGate(RetroTouchStickGate.OCTAGON);
      else if (gate.equalsIgnoreCase("round")) skin.setStickGate(RetroTouchStickGate.ROUND);
      else if (!gate.isEmpty()) throw new SkinException("stick_gate: \"round\" u \"octagon\".");
      return skin;
    } catch (JSONException e) {
      throw new SkinException("JSON no valido: " + e.getMessage());
    }
  }

  private static RetroTouchLook look(JSONObject o, int[] defaults, String where) throws SkinException, JSONException {
    RetroTouchLook look = new RetroTouchLook();
    if (o.has("label")) look = look.withLabel(o.getString("label"));
    if (o.has("icon")) {
      RetroTouchIcon ic = icon(o.getString("icon"));
      if (ic == null) throw new SkinException(where + ".icon: icono desconocido \"" + o.getString("icon") + "\".");
      look = look.withIcon(ic);
    } else if (o.has("icon_paths")) {
      JSONArray p = o.getJSONArray("icon_paths");
      if (p.length() == 0 || p.length() > 8) throw new SkinException(where + ".icon_paths: de 1 a 8 trazos.");
      String[] paths = new String[p.length()];
      for (int i = 0; i < paths.length; i++) {
        paths[i] = p.getString(i);
        if (paths[i].length() > 600 || !paths[i].matches("[MmLlHhVvCcSsQqTtAaZz0-9eE.,\\s-]+"))
          throw new SkinException(where + ".icon_paths: trazo no valido.");
      }
      RetroTouchIcon ic;
      try {
        ic = RetroTouchIcon.fromPaths(24f, paths);
      } catch (RuntimeException e) {
        throw new SkinException(where + ".icon_paths: trazo no valido.");
      }
      if (o.optBoolean("icon_filled", false)) ic = ic.asFilled();
      if (o.has("icon_scale")) ic = ic.withScale(clamp((float) o.getDouble("icon_scale"), 0.3f, 2f));
      look = look.withIcon(ic);
    }
    if (o.has("shape")) {
      try {
        look = look.withShape(RetroTouchButtonShape.valueOf(o.getString("shape").toUpperCase(Locale.ROOT)));
      } catch (IllegalArgumentException e) {
        throw new SkinException(where + ".shape desconocida: \"" + o.getString("shape") + "\".");
      }
    }
    if (o.has("aspect")) look = look.withAspect(clamp((float) o.getDouble("aspect"), 0.5f, 3f));
    if (o.has("rotation")) look = look.withRotation((float) o.getDouble("rotation"));
    if (o.has("offset")) {
      JSONArray a = o.getJSONArray("offset");
      if (a.length() != 2) throw new SkinException(where + ".offset: [x, y].");
      look = look.withOffset(clamp((float) a.getDouble(0), -1f, 1f), clamp((float) a.getDouble(1), -1f, 1f));
    }
    if (o.optJSONObject("colors") != null) look = look.withColors(make(values(o.getJSONObject("colors"), defaults, where + ".colors")));
    return look;
  }

  private static float clamp(float v, float lo, float hi) { return Math.max(lo, Math.min(hi, v)); }

  private static final String[] KEYS = {"fill", "border", "icon", "pressed_fill", "pressed_border", "pressed_icon",
      "latched_fill", "latched_border", "latched_icon"};

  /** The values (9 ARGB) of a colours object over a base set: a missing key keeps the base's value; a pressed or latched
   *  colour not given follows the main one given here. */
  private static int[] values(JSONObject o, int[] base, String where) throws SkinException {
    int[] v = base.clone();
    if (o == null) return v;
    boolean[] given = new boolean[9];
    for (int i = 0; i < 9; i++) {
      if (!o.has(KEYS[i])) continue;
      v[i] = argb(o.optString(KEYS[i], ""), where + "." + KEYS[i]);
      given[i] = true;
    }
    for (int g = 3; g < 9; g++) if (!given[g] && given[g % 3]) v[g] = v[g % 3];
    return v;
  }

  private static RetroTouchColors make(int[] v) {
    return TouchStyle.colours(v[0], v[1], v[2], v[3], v[4], v[5], v[6], v[7], v[8]);
  }

  /** RE's colours: where a file says nothing. */
  private static final int[] BASE = {TouchStyle.FILL, TouchStyle.BORDER, TouchStyle.ICON, TouchStyle.PRESSED_FILL,
      TouchStyle.PRESSED_BORDER, TouchStyle.PRESSED_ICON, TouchStyle.LATCHED_FILL, TouchStyle.LATCHED_BORDER,
      TouchStyle.LATCHED_ICON};

  static int argb(String s, String where) throws SkinException {
    if (!s.matches("#([0-9a-fA-F]{6}|[0-9a-fA-F]{8})")) throw new SkinException(where + ": color no valido \"" + s + "\" (use #RRGGBB).");
    long n = Long.parseLong(s.substring(1), 16);
    return s.length() == 7 ? (int) (0xFF000000L | n) : (int) n;
  }

  static RetroTouchIcon icon(String name) {
    switch (name.toLowerCase(Locale.ROOT)) {
      case "hand": return RetroTouchIcon.HAND;
      case "footprints": return RetroTouchIcon.FOOTPRINTS;
      case "user": return RetroTouchIcon.USER;
      case "briefcase": return RetroTouchIcon.BRIEFCASE;
      case "map": return RetroTouchIcon.MAP;
      case "knife": return RetroTouchIcon.KNIFE_HORIZONTAL;
      case "crosshair": return RetroTouchIcon.CROSSHAIR;
      case "cartridge": return RetroTouchIcon.CARTRIDGE_HORIZONTAL;
      case "pause": return RetroTouchIcon.CIRCLE_PAUSE;
      case "menu": return RetroTouchIcon.MENU;
      case "chevron_up": return RetroTouchIcon.CHEVRON_UP;
      case "chevron_down": return RetroTouchIcon.CHEVRON_DOWN;
      case "chevron_left": return RetroTouchIcon.CHEVRON_LEFT;
      case "chevron_right": return RetroTouchIcon.CHEVRON_RIGHT;
      case "cross": return RetroTouchIcon.SYMBOL_CROSS;
      case "circle": return RetroTouchIcon.SYMBOL_CIRCLE;
      case "square": return RetroTouchIcon.SYMBOL_SQUARE;
      case "triangle": return RetroTouchIcon.SYMBOL_TRIANGLE;
      case "arrow_up": return RetroTouchIcon.ARROW_UP;
      case "arrow_down": return RetroTouchIcon.ARROW_DOWN;
      case "arrow_left": return RetroTouchIcon.ARROW_LEFT;
      case "arrow_right": return RetroTouchIcon.ARROW_RIGHT;
      case "plus": return TouchStyle.PLUS;
      case "minus": return TouchStyle.MINUS;
      default: return null;
    }
  }
}
