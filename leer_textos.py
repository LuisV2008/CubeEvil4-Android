#!/usr/bin/env python3
# Solo LEE tu disco europeo: saca los textos del juego (etc/core.das) a Descargas/TEXTOS.txt para ver donde estan
# las descripciones de las armas. No cambia nada. Ejecutar dentro de ~/cube-update.
import os, struct, sys, tempfile

ROOT = os.getcwd()
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(ROOT, "tools", "motion"))
DL = os.path.expanduser("~/storage/downloads")
OUT = os.path.join(DL, "TEXTOS.txt")
IDIOMAS = {1: "ENG", 4: "ESP"}  # bloques de la tabla de seis idiomas: 0 jap, 1 eng, 2 ale, 3 fra, 4 esp, 5 ita


def discos():
    if len(sys.argv) > 1:
        return sys.argv[1:]
    found = []
    for root, _, files in os.walk(os.path.expanduser("~/storage/shared")):
        for n in files:
            if n.lower().endswith((".iso", ".gcm", ".rvz")):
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
    for i in range(1, count):
        w, pos, length = struct.unpack_from(">III", fst, i * 12)
        if w >> 24:
            continue
        start = names + (w & 0xFFFFFF)
        name = fst[start:fst.index(b"\0", start)].decode("ascii", "replace").lower()
        files[name] = (pos, length)
    return files


def bloque(d, o, end):
    """Los mensajes de un bloque de texto (cuenta, desplazamientos, mensajes de 16 bits)."""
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
    """{bloque: mensajes} de una entrada MDT de seis idiomas; None si no lo es."""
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
    for p in paths:
        if p.lower().endswith(".rvz"):
            print("RVZ comprimido: no lo puedo leer (" + os.path.basename(p) + ")")
            continue
        with open(p, "rb") as f:
            files = listar(f)
            if files is None or "core.das" not in files:
                print("Sin core.das: " + os.path.basename(p))
                continue
            pos, length = files["core.das"]
            f.seek(pos)
            data = f.read(length)
        tmp = tempfile.mkdtemp()
        path = os.path.join(tmp, "core.das")
        with open(path, "wb") as g:
            g.write(data)
        entradas = archive.Archive(path)._load()
        lineas = ["DISCO: " + os.path.basename(p), "core.das: %d entradas" % len(entradas), ""]
        total = 0
        for i, (tag, d, _) in enumerate(entradas):
            if tag != "MDT":
                continue
            t = tablas(d)
            if not t:
                continue
            for k, nombre in IDIOMAS.items():
                msgs = t.get(k, [])
                lineas.append("== entrada %d  %s  (%d mensajes)" % (i, nombre, len(msgs)))
                for n, m in enumerate(msgs):
                    lineas.append("%d.%s.%d: %s" % (i, nombre, n, texto(m)))
                    total += 1
        with open(OUT, "w", encoding="utf-8") as g:
            g.write("\n".join(lineas) + "\n")
        print("LISTO: %d mensajes en %s" % (total, OUT))
        return
    print("No encontre un disco europeo legible.")


main()
