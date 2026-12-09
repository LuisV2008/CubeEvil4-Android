#!/usr/bin/env python3
# Solo LEE tu disco europeo: busca en que archivo estan las descripciones de las armas y las saca a
# Descargas/TEXTOS2.txt. No cambia nada. Ejecutar dentro de ~/cube-update.
import os, struct, sys, tempfile

ROOT = os.getcwd()
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(ROOT, "tools", "motion"))
DL = os.path.expanduser("~/storage/downloads")
OUT = os.path.join(DL, "TEXTOS2.txt")
CLAVES = ["andgun", "hotgun", "agnum", "unisher", "riker", "ifle", "lacktail", "ine hrower", "itual"]  # minusculas leen bien, capitales no
CARPETAS = ("etc/", "ss/", "op/")


def discos():
    if len(sys.argv) > 1:
        return sys.argv[1:]
    found = []
    for root, _, files in os.walk(os.path.expanduser("~/storage/shared")):
        for n in files:
            if n.lower().endswith((".iso", ".gcm")):
                found.append(os.path.join(root, n))
    return found


def listar(f):
    f.seek(0x1C)
    if f.read(4) != b"\xc2\x33\x9f\x3d":
        return None
    f.seek(0x424)
    off, size = struct.unpack(">II", f.read(8))
    f.seek(off)
    fst = f.read(size)
    count, = struct.unpack_from(">I", fst, 8)
    names = count * 12
    files = {}
    # ruta completa: pila de carpetas
    stack = [(count, "")]
    for i in range(1, count):
        while stack and i >= stack[-1][0] and len(stack) > 1:
            stack.pop()
        w, pos, length = struct.unpack_from(">III", fst, i * 12)
        start = names + (w & 0xFFFFFF)
        name = fst[start:fst.index(b"\0", start)].decode("ascii", "replace").lower()
        if w >> 24:
            stack.append((length, stack[-1][1] + name + "/"))
        else:
            files[stack[-1][1] + name] = (pos, length)
    return files


def bloque(d, o, end):
    if o + 8 > len(d):
        return []
    count = struct.unpack_from(">I", d, o + 4)[0]
    if count > 20000 or o + 8 + 4 * count > end:
        return []
    mo = struct.unpack_from(">%dI" % count, d, o + 8)
    out = []
    for i in range(count):
        a = o + mo[i]
        b = min(o + mo[i + 1] if i + 1 < count else end, end)
        out.append(d[a:b] if a < b else b"")
    return out


def tablas(d):
    """{nombre: mensajes}: seis idiomas (bloques 0 jap, 1 ENG, 2, 3, 4 ITA, 5 ESP) o una sola lengua."""
    if len(d) < 16:
        return None
    w0, w1 = struct.unpack_from(">2I", d, 0)
    if w0 == 6 and w1 == 0x1C:
        offs = list(struct.unpack_from(">6I", d, 4))
        ends = sorted(set(offs + [len(d)]))
        res = {}
        for k, o in enumerate(offs):
            fin = min([e for e in ends if e > o] or [len(d)])
            res[k] = bloque(d, o, fin)
        return res
    if 0 < w1 < 0x2000 and len(d) >= 8 + 4 * w1 and struct.unpack_from(">I", d, 8)[0] == 8 + 4 * w1:
        return {"solo": bloque(d, 0, len(d))}
    return None


def texto(m):
    codes = struct.unpack(">%dH" % (len(m) // 2), m[:len(m) // 2 * 2])
    s = []
    for c in codes:
        if c >= 0x80:
            s.append(chr(c - 0x80 + 0x20))
        elif c == 3:
            s.append("|")
        else:
            s.append("{%02X}" % c)
    return "".join(s)


def main():
    import archive
    paths = discos()
    if not paths:
        print("No encontre ningun .iso / .gcm en el celular.")
        return
    p = paths[0]
    resumen, detalle = [], []
    with open(p, "rb") as f:
        files = listar(f)
        if files is None:
            print("No es un disco de GameCube.")
            return
        lista = sorted(n for n in files if n.endswith((".das", ".dat")) and n.startswith(CARPETAS))
        resumen.append("DISCO: " + os.path.basename(p))
        resumen.append("archivos revisados: %d" % len(lista))
        tmp = tempfile.mkdtemp()
        for name in lista:
            pos, length = files[name]
            f.seek(pos)
            data = f.read(length)
            path = os.path.join(tmp, name.replace("/", "_"))
            with open(path, "wb") as g:
                g.write(data)
            try:
                entradas = archive.Archive(path)._load()
            except Exception as e:
                resumen.append("%s: no se pudo abrir (%s)" % (name, type(e).__name__))
                continue
            for i, (tag, d, _) in enumerate(entradas):
                if tag != "MDT":
                    continue
                t = tablas(d)
                if not t:
                    continue
                cuenta = {k: len(v) for k, v in t.items()}
                resumen.append("%s #%d: %s" % (name, i, cuenta))
                golpes = 0
                for k, msgs in t.items():
                    for n, m in enumerate(msgs):
                        s = texto(m).lower()
                        if any(c in s for c in CLAVES):
                            golpes += 1
                if golpes:
                    resumen.append("   -> %d mensajes con nombres de armas" % golpes)
                    for k in (1, 5, "solo"):
                        if k in t:
                            detalle.append("== %s #%d bloque %s (%d mensajes)" % (name, i, k, len(t[k])))
                            for n, m in enumerate(t[k]):
                                detalle.append("%d.%s.%d: %s" % (i, k, n, texto(m)))
    with open(OUT, "w", encoding="utf-8") as g:
        g.write("\n".join(resumen + [""] + detalle) + "\n")
    print("LISTO: " + OUT)


main()
