// Sonidos de sustitucion para el maletin (pedido del duenio del fork). Va en libre4_platform junto a ai.cpp.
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
