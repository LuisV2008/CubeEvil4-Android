#!/usr/bin/env python3
# Sonidos del maletin con TUS archivos WAV (importar desde el menu). Ejecutar en ~/cube-update
import os, re, sys

ROOT = os.getcwd()
def P(p): return os.path.join(ROOT, p)
def need(p):
    if not os.path.exists(P(p)):
        sys.exit("No encuentro %s. Ejecuta esto dentro de ~/cube-update" % p)
def rd(p): return open(P(p), encoding="utf-8").read()
def wr(p, s): open(P(p), "w", encoding="utf-8").write(s)
def sub1(s, old, new, what):
    if s.count(old) != 1:
        sys.exit("No encuentro el punto de insercion: %s" % what)
    return s.replace(old, new)

APP = "port/android-decomp/app/src/main/"
JV = APP + "java/com/ast/re4decomp/"
for p in ["port/whole/CMakeLists.txt", "port/whole/runtime/ai.cpp", "src/game/snd.cpp", JV + "CoreMenu.java",
          JV + "CoreActivity.java", APP + "res/values/strings_ingame.xml", APP + "res/values-es/strings_ingame.xml"]:
    need(p)

# --- (limpieza de la version anterior, por si acaso)
if os.path.exists(P("port/whole/runtime/se_data.inc")):
    os.remove(P("port/whole/runtime/se_data.inc"))

# --- nucleo: se_override.cpp + parche 0904 + ai.cpp + CMake
wr("port/whole/runtime/se_override.cpp", r'''// Sonidos de sustitucion para el maletin (pedido del duenio del fork). Va en libre4_platform junto a ai.cpp.
// El juego no lleva ningun sonido: el usuario importa sus propios WAV desde el menu (Cheats & Mods -> Sonidos del
// maletin); la app los guarda como <RE4_SE_DIR>/<bloque>_<cue en hex 2 cifras>.wav (0_06.wav, 0_0A.wav).
// SndCall (parche 0904) pregunta aqui antes de pedir el sonido al driver: si hay un WAV para (bloque, numero) lo toca
// este modulo y el sonido original no suena. ai.cpp lo mezcla en cada bloque de 5 ms (32 kHz, estereo).
// Sin archivo, o con RE4_SE_OFF=1, todo suena como siempre.
#include <sys/stat.h>

#include <mutex>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

// Sin <vector> ni <memory>: esta biblioteca se compila con las opciones del juego (sin la libc++ completa).
namespace {
struct Pcm { short* data; int frames; };  // 32 kHz, estereo intercalado; los buffers viejos no se liberan (una voz puede usarlos)
// Una ranura = un archivo <bloque>_<cue principal>.wav, que vale para todos los cues de `no` (0 = fin de la lista).
// 0x10A = "mover el objeto en la mano" (el parche 0904 cambia ese SndCall de ss_pzzl.cpp; sin archivo suena el 0xA).
struct Slot { int blk; int main; int no[4]; long long stamp; Pcm pcm; };
Slot gSlot[] = {
    { 0, 0x006, { 0x06, 0, 0, 0 }, -1, { 0, 0 } },         // mover el cursor
    { 0, 0x00A, { 0x0A, 0, 0, 0 }, -1, { 0, 0 } },         // cambiar de apartado
    { 0, 0x027, { 0x27, 0x28, 0x29, 0 }, -1, { 0, 0 } },   // combinar
    { 0, 0x00D, { 0x0D, 0, 0, 0 }, -1, { 0, 0 } },         // levantar un objeto
    { 0, 0x10A, { 0x10A, 0, 0, 0 }, -1, { 0, 0 } },        // mover el objeto en la mano
    { 0, 0x00B, { 0x0B, 0, 0, 0 }, -1, { 0, 0 } },        // girar el objeto
};
const int kSlots = 6;
struct Voice { const short* data; int frames; int pos; int gain; };
const int kVoices = 6;
Voice gVoice[kVoices];
std::mutex gLock;
int gActive = 0;

bool off()
{
    static const bool v = getenv("RE4_SE_OFF") && *getenv("RE4_SE_OFF") == '1';
    return v;
}

unsigned le16(const unsigned char* p) { return p[0] | (p[1] << 8); }
unsigned le32(const unsigned char* p) { return p[0] | (p[1] << 8) | (p[2] << 16) | ((unsigned) p[3] << 24); }

// WAV PCM de 16 bits (1 o 2 canales, cualquier frecuencia) -> 32 kHz estereo
Pcm loadWav(const char* path)
{
    Pcm none = { 0, 0 };
    FILE* f = fopen(path, "rb");
    if (!f) return none;
    fseek(f, 0, SEEK_END);
    long size = ftell(f);
    fseek(f, 0, SEEK_SET);
    if (size < 44 || size > (16 << 20)) { fclose(f); return none; }
    unsigned char* b = (unsigned char*) malloc((size_t) size);
    if (!b) { fclose(f); return none; }
    const size_t got = fread(b, 1, (size_t) size, f);
    fclose(f);
    if ((long) got != size || memcmp(b, "RIFF", 4) || memcmp(b + 8, "WAVE", 4)) { free(b); return none; }
    unsigned ch = 0, rate = 0, bits = 0, tag = 0;
    const unsigned char* data = 0;
    size_t dataLen = 0;
    for (size_t p = 12; p + 8 <= (size_t) size;) {
        const unsigned sz = le32(b + p + 4);
        if (!memcmp(b + p, "fmt ", 4) && p + 8 + 16 <= (size_t) size) {
            tag = le16(b + p + 8); ch = le16(b + p + 10); rate = le32(b + p + 12); bits = le16(b + p + 22);
        } else if (!memcmp(b + p, "data", 4)) {
            data = b + p + 8;
            dataLen = sz;
            if (p + 8 + dataLen > (size_t) size) dataLen = (size_t) size - p - 8;
            break;
        }
        p += 8 + (size_t) sz + (sz & 1);
    }
    if ((tag != 1 && tag != 0xFFFE) || bits != 16 || (ch != 1 && ch != 2) || rate < 8000 || rate > 192000 || !data) {
        free(b);
        return none;
    }
    const size_t frames = dataLen / (2 * ch);
    if (frames == 0) { free(b); return none; }
    const double ratio = (double) rate / 32000.0;
    const size_t outN = (size_t) (frames / ratio);
    int* L = (int*) malloc(frames * sizeof(int));
    int* R = (int*) malloc(frames * sizeof(int));
    long long* cl = (long long*) malloc((frames + 1) * sizeof(long long));
    long long* cr = (long long*) malloc((frames + 1) * sizeof(long long));
    short* out = (short*) malloc(outN * 2 * sizeof(short) + 4);
    if (!L || !R || !cl || !cr || !out || outN == 0) {
        free(b); free(L); free(R); free(cl); free(cr); free(out);
        return none;
    }
    cl[0] = cr[0] = 0;
    for (size_t i = 0; i < frames; i++) {
        L[i] = (short) le16(data + i * 2 * ch);
        R[i] = ch == 2 ? (short) le16(data + i * 4 + 2) : L[i];
        cl[i + 1] = cl[i] + L[i];
        cr[i + 1] = cr[i] + R[i];
    }
    for (size_t j = 0; j < outN; j++) {
        int l, r;
        if (ratio < 1.0) {  // subir la frecuencia: interpolacion lineal
            const double t = j * ratio;
            const size_t i = (size_t) t, i1 = i + 1 < frames ? i + 1 : i;
            const double fr = t - i;
            l = (int) (L[i] + (L[i1] - L[i]) * fr);
            r = (int) (R[i] + (R[i1] - R[i]) * fr);
        } else {  // bajar: promedio de la ventana (filtro de caja)
            const double a = (j - 0.5) * ratio, e = (j + 0.5) * ratio;
            size_t ia = a < 0 ? 0 : (size_t) a, ie = e > (double) frames ? frames : (size_t) e;
            if (ie <= ia) ie = ia + 1;
            l = (int) ((cl[ie] - cl[ia]) / (long long) (ie - ia));
            r = (int) ((cr[ie] - cr[ia]) / (long long) (ie - ia));
        }
        out[j * 2] = (short) l;
        out[j * 2 + 1] = (short) r;
    }
    free(b); free(L); free(R); free(cl); free(cr);
    Pcm res = { out, (int) outN };
    return res;
}

// el archivo de la ranura; se vuelve a leer si cambio (importar un sonido nuevo no pide reiniciar)
Pcm slotPcm(Slot& s)
{
    Pcm none = { 0, 0 };
    const char* dir = getenv("RE4_SE_DIR");
    if (!dir || !*dir) return none;
    char path[1024];
    snprintf(path, sizeof path, "%s/%d_%02X.wav", dir, s.blk, s.main);
    struct stat st;
    if (stat(path, &st) != 0) {
        s.pcm = none;
        s.stamp = -1;
        return none;
    }
    const long long stamp = (long long) st.st_mtime * 1000003LL + (long long) st.st_size;
    if (stamp != s.stamp) {
        s.pcm = loadWav(path);
        s.stamp = stamp;
    }
    return s.pcm;
}
}  // namespace

extern "C" {

// 1 = reemplazado (el juego no debe pedir el sonido original). gain: volumen de efectos del menu, 0..100.
int re4_se_play(int blk, int no, int gain)
{
    if (off()) return 0;
    // primero el cue tal cual; si es 0x1xx (variante) y no hay archivo, el cue de abajo (0x10A -> 0xA)
    for (int pass = 0; pass < 2; pass++) {
      const int want = pass == 0 ? no : (no & 0xFF);
      if (pass == 1 && no < 0x100) break;
      for (int k = 0; k < kSlots; k++) {
        if (gSlot[k].blk != blk) continue;
        bool hit = false;
        for (int j = 0; j < 4; j++) if (gSlot[k].no[j] && gSlot[k].no[j] == want) hit = true;
        if (!hit) continue;
        std::lock_guard<std::mutex> g(gLock);
        Pcm p = slotPcm(gSlot[k]);
        if (!p.data || p.frames <= 0) continue;
        int slot = -1;
        for (int i = 0; i < kVoices; i++) {
            if (!gVoice[i].data) { slot = i; break; }
        }
        if (slot < 0) slot = 0;
        gVoice[slot].data = p.data;
        gVoice[slot].frames = p.frames;
        gVoice[slot].pos = 0;
        gVoice[slot].gain = gain < 0 ? 0 : gain > 100 ? 100 : gain;
        gActive = 1;
        return 1;
      }
    }
    return 0;
}

// Suma las voces a `frames` frames del anillo (L,R; y los dos delanteros de 4 canales), desde la posicion w.
void re4_se_mix(short* ring2, short* ring4, unsigned w, unsigned mask, unsigned frames)
{
    if (!gActive) return;
    std::lock_guard<std::mutex> g(gLock);
    int any = 0;
    for (int i = 0; i < kVoices; i++) {
        Voice& v = gVoice[i];
        if (!v.data) continue;
        const int total = v.frames;
        const short* d = v.data;
        for (unsigned f = 0; f < frames && v.pos < total; f++, v.pos++) {
            const unsigned at = (w + f) & mask;
            const int l = d[v.pos * 2] * v.gain / 100, r = d[v.pos * 2 + 1] * v.gain / 100;
            int a = ring2[at * 2] + l, c = ring2[at * 2 + 1] + r;
            ring2[at * 2] = (short) (a < -32768 ? -32768 : a > 32767 ? 32767 : a);
            ring2[at * 2 + 1] = (short) (c < -32768 ? -32768 : c > 32767 ? 32767 : c);
            a = ring4[at * 4] + l; c = ring4[at * 4 + 1] + r;
            ring4[at * 4] = (short) (a < -32768 ? -32768 : a > 32767 ? 32767 : a);
            ring4[at * 4 + 1] = (short) (c < -32768 ? -32768 : c > 32767 ? 32767 : c);
        }
        if (v.pos >= total) v.data = 0; else any = 1;
    }
    gActive = any;
}

}  // extern "C"
''')


wr("port/whole/patches/0904-se-override.patch", r"""# Port patch (sonidos del maletin, con los WAV del propio usuario): SndCall pregunta primero a runtime/se_override.cpp
# si hay un sonido de sustitucion para (bloque, numero); si lo hay lo toca ese modulo (ai.cpp lo mezcla) y el driver no
# recibe el pedido. Volumen: el de efectos del menu de la app. RE4_SE_OFF=1 lo desactiva. Ademas, el objeto en la mano
# del maletin (ss_pzzl.cpp, PzzlThinking::move) pide 0x10A en vez de 0xA: sin sonido propio suena el 0xA de siempre.
--- a/src/game/snd.cpp
+++ b/src/game/snd.cpp
@@ -710,6 +710,8 @@
 }
 
 void getCam2SndAngle(f32* pan, f32* span, f32* dist, Vec* pos);
+extern "C" int re4_se_play(int blk, int no, int gain);  /* port (patch 0904): runtime/se_override.cpp */
+extern "C" int re4_sound_volume(int music);        /* port: runtime/sound_volume.cpp */
 
 // Plays SE `no` of block `blk` with pan and volume from the camera and the room's distance curves,
 // and sends the request to the driver (Snd_iss_req_para). Positional sounds get a SndSurWork so
@@ -742,6 +744,13 @@
     if (DbgFlagChk(pG, DBG_SE_STOP)) {
         return 0;
     }
+    /* port (patch 0904): replacement sounds (runtime/se_override.cpp) */
+    if (re4_se_play(blk, no, re4_sound_volume(0))) {
+        return 0;
+    }
+    if (no >= 0x100) {
+        no &= 0xFF;  /* variants of a sound (0x10A) fall back to the game's own */
+    }
     pan_calc = 1;
     pan_ok = 1;
     vol_calc = 1;
--- a/src/Sscrn/ss_pzzl.cpp
+++ b/src/Sscrn/ss_pzzl.cpp
@@ -1816,7 +1816,7 @@
     } else {
         switch (wk->puzzlePlayer->movePiece()) {
         case 1:
-            SndCall(0, 0xA, 0, 0, 0, 0);
+            SndCall(0, 0x10A, 0, 0, 0, 0);  /* port (patch 0904): the piece in hand moves (0x10A: own sound, else 0xA) */
             break;
         case 2:
             SndCall(0, 0xB, 0, 0, 0, 0);
""")

s = rd("port/whole/runtime/ai.cpp")
if "re4_se_mix" not in s:
    s = sub1(s, "    gWrite.store(w + frames, std::memory_order_release);\n}\n\n// One AI block",
             "    re4_se_mix(gRing, gRing4, w, kRing - 1, frames);  // replacement sounds (se_override.cpp)\n"
             "    gWrite.store(w + frames, std::memory_order_release);\n}\n\n// One AI block", "ai.cpp play()")
    s = sub1(s, "namespace {\n", 'extern "C" void re4_se_mix(short* ring2, short* ring4, unsigned w, unsigned mask, unsigned frames);\n\nnamespace {\n', "ai.cpp namespace") if s.count("namespace {\n") == 1 else s.replace("namespace {\n", 'extern "C" void re4_se_mix(short* ring2, short* ring4, unsigned w, unsigned mask, unsigned frames);\n\nnamespace {\n', 1)
    wr("port/whole/runtime/ai.cpp", s)

s = rd("port/whole/CMakeLists.txt")
if "runtime/se_override.cpp" not in s:
    s = sub1(s, "add_library(re4_formats_obj OBJECT\n    runtime/ai.cpp\n",
             "add_library(re4_formats_obj OBJECT\n    runtime/ai.cpp\n    runtime/se_override.cpp\n", "CMake re4_formats_obj")
    wr("port/whole/CMakeLists.txt", s)

# --- app: Java
m = rd(JV + "CoreMenu.java")
SLOTS = [("move", 0x06), ("tab", 0x0A), ("comb", 0x27), ("lift", 0x0D), ("hand", 0x10A), ("rot", 0x0B)]
body = "  private void soundPack() {\n    heading(R.string.ingame_snd_title);\n"
for n, (key, cue) in enumerate(SLOTS):
    body += "    MenuLayout.Buttons row%d = cheatRow(labelledOptions(R.string.ingame_snd_%s));\n" % (n, key)
    body += "    cellAction(row%d, s(R.string.ingame_snd_pick), v -> host.importSound(%d));\n" % (n, cue)
body += ("    MenuLayout.Buttons rowX = cheatRow(labelledOptions(R.string.ingame_side_manage));\n"
         "    quietRed(cellAction(rowX, s(R.string.ingame_snd_clear), v -> host.importSound(0)));\n"
         "    help(R.string.ingame_snd_help);\n  }\n")
if "importSound" not in m:
    m = sub1(m, "    default void cancelLanguagePackImport() { }\n",
             "    default void cancelLanguagePackImport() { }\n"
             "    /** \"Sonidos del maletin\": the file picker for the WAV of cue `cue`, 0 = remove them all. */\n"
             "    default void importSound(int cue) { }\n", "Host.cancelLanguagePackImport")
if "private void soundPack()" in m:
    m = re.sub(r"  private void soundPack\(\) \{\n.*?\n  \}\n", lambda _: body, m, count=1, flags=re.S)
else:
    m = sub1(m, "    if (host != null && host.gameLanguages()) languagePack();\n  }\n",
             "    soundPack();\n    if (host != null && host.gameLanguages()) languagePack();\n  }\n\n"
             "  /** \"Sonidos del maletin\": the player's own WAV files replace inventory sounds (nothing is bundled). */\n"
             + body, "CoreMenu page end")
wr(JV + "CoreMenu.java", m)

a = rd(JV + "CoreActivity.java")
if "REQUEST_SOUND" not in a:
    a = sub1(a, "  private LanguagePacks.Listener languageListener;\n",
             "  private LanguagePacks.Listener languageListener;\n"
             "  // \"Sonidos del maletin\": the player's WAV files (filesDir/se/0_06.wav, 0_0A.wav; runtime/se_override.cpp)\n"
             "  private static final int REQUEST_SOUND = 9;\n  private int soundCue;\n", "languageListener field")
    a = sub1(a, "    @Override public void cancelLanguagePackImport() { languageCancel.set(true); }\n",
             "    @Override public void cancelLanguagePackImport() { languageCancel.set(true); }\n\n"
             "    @Override public void importSound(int cue) {\n"
             "      if (cue == 0) { clearSounds(); return; }\n"
             "      soundCue = cue;\n"
             "      startForResult(new Intent(Intent.ACTION_OPEN_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE).setType(\"*/*\"), REQUEST_SOUND);\n"
             "    }\n", "Host.cancelLanguagePackImport impl")
    a = sub1(a, "      } else if (request == REQUEST_IMPORT) {\n",
             "      } else if (request == REQUEST_SOUND && data.getData() != null) {\n        saveSound(data.getData());\n"
             "      } else if (request == REQUEST_IMPORT) {\n", "onActivityResult")
    a = sub1(a, "  private void importLanguage(Uri uri, boolean folder) {\n",
             "  private File soundDir() { return new File(getFilesDir(), \"se\"); }\n\n"
             "  private void clearSounds() {\n"
             "    File[] all = soundDir().listFiles();\n"
             "    if (all != null) for (File f : all) f.delete();\n"
             "    Toast.makeText(this, R.string.ingame_snd_cleared, Toast.LENGTH_SHORT).show();\n"
             "  }\n\n"
             "  /** Copies the chosen WAV (16-bit PCM) to the sound folder the core reads. */\n"
             "  private void saveSound(Uri uri) {\n"
             "    File dir = soundDir();\n    dir.mkdirs();\n"
             "    File tmp = new File(dir, \"tmp.wav\");\n"
             "    File dst = new File(dir, String.format(java.util.Locale.US, \"0_%02X.wav\", soundCue));\n"
             "    boolean ok = false;\n"
             "    try (java.io.InputStream in = getContentResolver().openInputStream(uri); FileOutputStream out = new FileOutputStream(tmp)) {\n"
             "      byte[] buf = new byte[16384];\n      long total = 0;\n      int n;\n"
             "      while (in != null && (n = in.read(buf)) > 0) { out.write(buf, 0, n); total += n; if (total > (8 << 20)) break; }\n"
             "      ok = total > 44 && total <= (8 << 20);\n"
             "    } catch (IOException | RuntimeException e) {\n      ok = false;\n    }\n"
             "    if (ok) {\n"
             "      try (java.io.RandomAccessFile r = new java.io.RandomAccessFile(tmp, \"r\")) {\n"
             "        byte[] h = new byte[36];\n        r.readFully(h);\n"
             "        ok = h[0] == 'R' && h[1] == 'I' && h[2] == 'F' && h[3] == 'F' && h[8] == 'W' && h[9] == 'A' && h[10] == 'V' && h[11] == 'E'\n"
             "            && (h[34] & 0xFF) == 16;\n"
             "      } catch (IOException | RuntimeException e) {\n        ok = false;\n      }\n    }\n"
             "    if (ok) ok = tmp.renameTo(dst);\n"
             "    if (!ok) tmp.delete();\n"
             "    Toast.makeText(this, ok ? R.string.ingame_snd_ok : R.string.ingame_snd_bad, Toast.LENGTH_LONG).show();\n"
             "  }\n\n"
             "  private void importLanguage(Uri uri, boolean folder) {\n", "importLanguage method")
    a = sub1(a, "    Log.i(TAG, LanguagePacks.reportLine(this)",
             "    if (!settings.contains(\"RE4_SE_DIR=\")) coreSettings += \";RE4_SE_DIR=\" + soundDir().getAbsolutePath();\n"
             "    Log.i(TAG, LanguagePacks.reportLine(this)", "coreSettings")
    wr(JV + "CoreActivity.java", a)

# --- textos
TXT = {
 "values": [
  ("ingame_snd_title", "Custom sounds"),
  ("ingame_snd_move", "Sound: move in the case"),
  ("ingame_snd_tab", "Sound: change case section"),
  ("ingame_snd_comb", "Sound: combine items"),
  ("ingame_snd_lift", "Sound: pick up an item"),
  ("ingame_snd_hand", "Sound: move the item in hand"),
  ("ingame_snd_rot", "Sound: rotate the item"),
  ("ingame_snd_pick", "Choose WAV file"),
  ("ingame_snd_clear", "Remove my sounds"),
  ("ingame_snd_ok", "Sound imported. It plays right away."),
  ("ingame_snd_bad", "That is not a WAV file of 16 bits."),
  ("ingame_snd_cleared", "Your sounds were removed."),
  ("ingame_snd_help", "Replace sounds of the case with WAV files of your own (16-bit PCM, mono or stereo). Nothing is included: use only files you may use. Some sounds are shared with other menus (the section sound also plays in the command menus). Without a file for moving the item in hand, it uses the section sound."),
 ],
 "values-es": [
  ("ingame_snd_title", "Sonidos personalizados"),
  ("ingame_snd_move", "Sonido: moverse en el maletin"),
  ("ingame_snd_tab", "Sonido: cambiar de apartado"),
  ("ingame_snd_comb", "Sonido: combinar objetos"),
  ("ingame_snd_lift", "Sonido: levantar un objeto"),
  ("ingame_snd_hand", "Sonido: mover el objeto en la mano"),
  ("ingame_snd_rot", "Sonido: girar el objeto"),
  ("ingame_snd_pick", "Elegir archivo WAV"),
  ("ingame_snd_clear", "Quitar mis sonidos"),
  ("ingame_snd_ok", "Sonido importado. Suena ya."),
  ("ingame_snd_bad", "Ese archivo no es un WAV de 16 bits."),
  ("ingame_snd_cleared", "Tus sonidos fueron quitados."),
  ("ingame_snd_help", "Cambia sonidos del maletin por archivos WAV tuyos (PCM de 16 bits, mono o estereo). No se incluye nada: usa solo archivos que puedas usar. Algunos sonidos se comparten con otros menus (el de apartado tambien suena en los menus de comandos). Sin archivo para mover el objeto en la mano, usa el sonido de apartado."),
 ]}
for d, items in TXT.items():
    f = APP + "res/%s/strings_ingame.xml" % d
    x = rd(f)
    x = re.sub(r'    <string name="ingame_snd_[a-z_]+">[^\n]*</string>\n', "", x)
    add = "".join('    <string name="%s">%s</string>\n' % (k, v) for k, v in items)
    i = x.rindex("</resources>")
    wr(f, x[:i] + add + x[i:])
print("Listo. Los WAV se eligen dentro del juego: Cheats & Mods -> Sonidos personalizados.")
