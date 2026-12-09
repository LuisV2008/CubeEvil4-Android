#!/usr/bin/env python3
"""Editar las descripciones de los objetos y armas (ss/<idioma>/ss_pzzl.dat = el maletin, ss_item.dat y ss_cap.dat) de tu disco europeo, sin tocar el disco.

  python editar_descripciones.py extraer [esp|eng]   -> Descargas/DESCRIPCIONES.txt (las descripciones; las editas ahi)
  python editar_descripciones.py aplicar [esp|eng]   -> Descargas/PAQUETE_DESCRIPCIONES.zip (un paquete de idioma
                                                        para importar en el juego: Paquetes de idioma)

Ejecutar dentro de ~/cube-update (usa tools/motion para leer los nombres). Necesita el .iso del disco europeo en el celular."""
import os, re, struct, sys, tempfile, zipfile

ROOT = os.getcwd()
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(ROOT, "tools", "motion"))
DL = os.path.expanduser("~/storage/downloads")
TXT = os.path.join(DL, "DESCRIPCIONES.txt")
ZIP = os.path.join(DL, "PAQUETE_DESCRIPCIONES.zip")
IDIOMAS = {"esp": ("Esp", 5), "eng": ("Eng", 1)}  # carpeta del disco, bloque de nombres en core.das
ARCHIVOS = ["ss_pzzl.dat", "ss_item.dat", "ss_cap.dat"]  # el primero es el del maletin: lo que ves en el editor

# ---- la fuente del juego: caracter -> codigo (comprobado con los textos de tu disco) ----
T2C = {' ': 0x80, '.': 0x95, ',': 0x94, '!': 0x9A, '?': 0x9B, '"': 0x9D, '-': 0x91, '/': 0x92, '(': 0x98, ')': 0x99,
       "'": 0x123, 'á': 0xEF, 'é': 0xF0, 'í': 0xF1, 'ó': 0xF2, 'ú': 0xF3, 'ñ': 0x10B, 'É': 0xF6, 'Ú': 0xF9,
       '¿': 0x121, '¡': 0x122}
for _i in range(26):
    T2C[chr(97 + _i)] = 97 + _i + 0x60
    T2C[chr(65 + _i)] = 65 + _i + 0x66
for _d in range(10):
    T2C[str(_d)] = 0x83 + _d
C2T = {v: k for k, v in T2C.items()}


def discos():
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


def leer_disco(idioma, con_core=False):
    """(disco, {archivo: bytes}, core) del primer .iso/.gcm europeo que tenga los archivos de texto."""
    paths = discos()
    if not paths:
        sys.exit("No encontre ningun .iso / .gcm en el celular. Copia el disco 1 a Descargas (vale temporalmente).")
    for p in paths:
        with open(p, "rb") as f:
            files = listar(f)
            if files is None:
                continue
            nombres_ = {n: "ss/%s/%s" % (idioma, n) for n in ARCHIVOS}
            if not all(r in files for r in nombres_.values()):
                continue
            out = {}
            for n, r in nombres_.items():
                pos, length = files[r]
                f.seek(pos)
                out[n] = f.read(length)
            core = None
            if con_core and "etc/core.das" in files:
                pos, length = files["etc/core.das"]
                f.seek(pos)
                core = f.read(length)
            return os.path.basename(p), out, core
    sys.exit("Ningun disco tiene los archivos de texto de ss/%s (necesito el disco europeo)." % idioma)


# ---- el contenedor y la tabla de textos ----
def mensajes(t, estricto=True):
    """(w0, desplazamientos, [mensajes en bytes]) de una tabla de una sola lengua."""
    if len(t) < 12:
        return None
    w0, count = struct.unpack_from(">2I", t, 0)
    if not (0 < count < 0x2000 and 8 + 4 * count <= len(t) and struct.unpack_from(">I", t, 8)[0] == 8 + 4 * count):
        if estricto:
            sys.exit("la tabla de textos no tiene el formato esperado.")
        return None
    mo = struct.unpack_from(">%dI" % count, t, 8)
    out = []
    for i in range(count):
        a = mo[i]
        b = mo[i + 1] if i + 1 < count else len(t)
        if a > len(t) or b > len(t):
            return None
        out.append(t[a:b] if a < b else b"")
    return w0, mo, out


def partes(dat):
    """[(etiqueta, desplazamiento, vacia)] y los desplazamientos de inicio ordenados (como hace el juego al importar)."""
    count, a, b, c = struct.unpack_from(">4I", dat, 0)
    if (a, b, c) != (0, 0, 0) or not 1 <= count <= 0x1000 or 16 + 8 * count > len(dat):
        sys.exit("un archivo de texto no tiene el formato esperado.")
    ofs = struct.unpack_from(">%dI" % count, dat, 16)
    out, starts = [], []
    for i in range(count):
        tag = dat[16 + 4 * count + 4 * i:20 + 4 * count + 4 * i]
        vacia = tag == b"\0\0\0\0"
        out.append((tag.rstrip(b"\0"), ofs[i], vacia))
        if not vacia:
            starts.append(ofs[i])
    starts.append(len(dat))
    return out, sorted(set(starts))


def fin_de(starts, off, tam):
    for x in starts:
        if x > off:
            return x
    return tam


def buscar_tabla(dat):
    """(indice, inicio, fin) de la entrada MDT con las 262 descripciones de los objetos."""
    ps, starts = partes(dat)
    for i, (tag, off, vacia) in enumerate(ps):
        if vacia or tag != b"MDT" or off >= len(dat):
            continue
        fin = fin_de(starts, off, len(dat))
        r = mensajes(dat[off:fin], False)
        if r and len(r[2]) == 262 and sum(1 for m in r[2] if trozos(m)) > 100:
            return i, off, fin
    sys.exit("no encontre las descripciones en un archivo.")


def codigos(m):
    return list(struct.unpack(">%dH" % (len(m) // 2), m[:len(m) // 2 * 2]))


def trozos(m):
    """(prefijo, texto, cola) de una descripcion: prefijo = hasta el salto de linea tras {11}{id}; cola = {08}{01}."""
    c = codigos(m)
    if 0x11 not in c:
        return None
    k = c.index(0x11)
    if k + 2 >= len(c) or c[k + 2] != 3:
        return None
    while c and c[-1] == 0:
        c.pop()
    if len(c) < 2 or c[-2:] != [0x08, 0x01]:
        return None
    return c[:k + 3], c[k + 3:-2], c[-2:]


def decodificar(cs):
    out = []
    for c in cs:
        if c == 3:
            out.append("|")
        elif c in C2T:
            out.append(C2T[c])
        elif c < 0x80:
            out.append("{%02X}" % c)
        else:
            out.append("{%04X}" % c)
    return "".join(out)


def codificar(texto):
    out = []
    i = 0
    malos = set()
    while i < len(texto):
        ch = texto[i]
        if ch == "{":
            j = texto.find("}", i)
            m = re.fullmatch(r"\{([0-9A-Fa-f]{2,4})\}", texto[i:j + 1]) if j > 0 else None
            if not m:
                malos.add("{")
                i += 1
                continue
            out.append(int(m.group(1), 16))
            i = j + 1
            continue
        if ch == "|":
            out.append(3)
        elif ch in T2C:
            out.append(T2C[ch])
        else:
            malos.add(ch)
        i += 1
    return out, malos


def nombres(core, bloque):
    """{numero: nombre} de etc/core.das (entrada 17) o {} si no se puede."""
    if not core:
        return {}
    try:
        import archive
        tmp = tempfile.mkdtemp()
        p = os.path.join(tmp, "core.das")
        open(p, "wb").write(core)
        ent = archive.Archive(p)._load()
        d = ent[17][1]
        offs = struct.unpack_from(">6I", d, 4)
        ends = sorted(set(list(offs) + [len(d)]))
        o = offs[bloque]
        fin = min(e for e in ends if e > o)
        t = d[o:fin]
        count = struct.unpack_from(">I", t, 4)[0]
        mo = struct.unpack_from(">%dI" % count, t, 8)
        res = {}
        for i in range(count):
            a = mo[i]
            b = mo[i + 1] if i + 1 < count else len(t)
            cs = codigos(t[a:b])
            while cs and cs[-1] == 0:
                cs.pop()
            cs = [c for c in cs if c >= 0x80]
            res[i] = decodificar(cs).strip()
        return res
    except Exception:
        return {}


def tabla_de(dat):
    i, ini, fin = buscar_tabla(dat)
    w0, mo, msgs = mensajes(dat[ini:fin])
    return i, ini, fin, w0, mo, msgs


def extraer(idioma):
    carpeta, bloque = IDIOMAS[idioma]
    disco, datos, core = leer_disco(idioma, True)
    msgs = tabla_de(datos[ARCHIVOS[0]])[5]
    nom = nombres(core, bloque)
    lineas = [
        "# Descripciones (%s) de tu disco: %s. Es lo que sale en el maletin." % (idioma, disco),
        "# Edita SOLO la linea de texto de debajo de cada '## numero nombre'. No cambies las lineas '##'.",
        "# '|' es un salto de linea del juego. Letras: a-z, A-Z, numeros, espacio y . , ! ? \" ' - / ( ) y las tildes",
        "# a e i o u (minusculas), E U (mayusculas), n con tilde, y los signos de apertura. Otros signos no estan permitidos.",
        "# Si dejas una linea igual, no se cambia. Las lineas con 'aaa' son objetos sin uso.",
        ""]
    n = 0
    for i, m in enumerate(msgs):
        t = trozos(m)
        if not t:
            continue
        texto = decodificar(t[1]).strip()
        if texto == "aaa":
            continue
        lineas.append("## %d  %s" % (i, nom.get(i, "")))
        lineas.append(texto)
        lineas.append("")
        n += 1
    with open(TXT, "w", encoding="utf-8") as g:
        g.write("\n".join(lineas))
    print("LISTO: %d descripciones en %s" % (n, TXT))


def reconstruir(dat, cambios):
    """El archivo con los mensajes cambiados ({numero: texto codificado})."""
    idx, ini, fin, w0, mo, msgs = tabla_de(dat)
    alin = 4 if all(o % 4 == 0 for o in mo) else 2
    count = len(msgs)
    nuevos = {}
    for n, cs in cambios.items():
        t = trozos(msgs[n])
        if not t:
            continue
        espacio = [0x80] if t[1] and t[1][-1] == 0x80 else []
        todo = t[0] + cs + espacio + t[2]
        nuevos[n] = struct.pack(">%dH" % len(todo), *todo)
    cuerpo, offs, pos = [], [], 8 + 4 * count
    for i, m in enumerate(msgs):
        b = nuevos.get(i, m)
        if i == count - 1:
            while len(b) >= 2 and b[-2:] == b"\0\0":
                b = b[:-2]
        offs.append(pos)
        pos += len(b)
        cuerpo.append(b)
        while pos % alin:
            cuerpo.append(b"\0\0")
            pos += 2
    nueva = struct.pack(">2I", w0, count) + struct.pack(">%dI" % count, *offs) + b"".join(cuerpo)
    nueva += b"\0" * (-len(nueva) % 0x20)  # la entrada ocupa un multiplo de 0x20
    ps, starts = partes(dat)
    ncount = len(ps)
    delta = len(nueva) - (fin - ini)
    nofs = [o + delta if (not v and o >= fin) else o for (_, o, v) in ps]  # lo que esta despues de la tabla se desplaza
    salida = bytearray(dat[:ini])
    salida[16:16 + 4 * ncount] = struct.pack(">%dI" % ncount, *nofs)
    salida += nueva + dat[fin:]
    salida = bytes(salida)
    if len(salida) != len(dat) + delta:
        sys.exit("ERROR interno de tamano. No se escribio nada.")
    i2, a2, b2, _, _, m3 = tabla_de(salida)
    if i2 != idx or a2 != ini:
        sys.exit("ERROR interno al releer. No se escribio nada.")
    for i in range(count):
        if m3[i].rstrip(b"\0") != (nuevos.get(i, msgs[i])).rstrip(b"\0"):
            sys.exit("ERROR interno: el mensaje %d no quedo como debia. No se escribio nada." % i)
    # todas las demas partes iguales, en su nuevo sitio; y las partes de antes de la tabla no se mueven
    ps2, starts2 = partes(salida)
    if len(ps2) != len(ps):
        sys.exit("ERROR interno: cambio el numero de partes. No se escribio nada.")
    for k in range(ncount):
        t0, o0, v0 = ps[k]
        t1, o1, v1 = ps2[k]
        if (t0, v0) != (t1, v1):
            sys.exit("ERROR interno: una parte cambio de tipo. No se escribio nada.")
        if v0 or k == idx:
            continue
        if dat[o0:fin_de(starts, o0, len(dat))] != salida[o1:fin_de(starts2, o1, len(salida))]:
            sys.exit("ERROR interno: otra parte cambio sin querer. No se escribio nada.")
    return salida


def aplicar(idioma):
    carpeta, bloque = IDIOMAS[idioma]
    if not os.path.exists(TXT):
        sys.exit("Primero ejecuta: python editar_descripciones.py extraer " + idioma)
    disco, datos, core = leer_disco(idioma)
    msgs = tabla_de(datos[ARCHIVOS[0]])[5]
    nuevo = {}
    texto = open(TXT, encoding="utf-8").read().split("\n")
    i = 0
    while i < len(texto):
        m = re.match(r"## (\d+)\b", texto[i])
        if m and i + 1 < len(texto):
            nuevo[int(m.group(1))] = texto[i + 1]
            i += 2
        else:
            i += 1
    cambios, errores = {}, []
    for n, txt in nuevo.items():
        if n >= len(msgs):
            errores.append("numero %d no existe" % n)
            continue
        t = trozos(msgs[n])
        if not t:
            continue
        if txt.strip() == decodificar(t[1]).strip():
            continue
        cs, malos = codificar(txt.strip())
        if malos:
            errores.append("%d: caracteres no permitidos: %s" % (n, " ".join(sorted(malos))))
            continue
        cambios[n] = cs
    if errores:
        print("NO SE CAMBIO NADA. Arregla esto en DESCRIPCIONES.txt:")
        for e in errores:
            print("  " + e)
        return
    if not cambios:
        print("No hay cambios: DESCRIPCIONES.txt esta igual que el disco.")
        return
    salidas = {n: reconstruir(d, cambios) for n, d in datos.items()}
    with zipfile.ZipFile(ZIP, "w", zipfile.ZIP_DEFLATED) as z:
        for n, d in salidas.items():
            z.writestr("ss/%s/%s" % (carpeta, n), d)
    print("LISTO: %d descripciones cambiadas en %d archivos. Paquete: %s" % (len(cambios), len(salidas), ZIP))
    print("En el juego: Paquetes de idioma > Borrar el anterior > Importar (ZIP) y elegirlo en Idioma del juego.")


def main():
    if len(sys.argv) < 2 or sys.argv[1] not in ("extraer", "aplicar"):
        sys.exit(__doc__)
    idioma = sys.argv[2] if len(sys.argv) > 2 else "esp"
    if idioma not in IDIOMAS:
        sys.exit("idioma: esp o eng")
    (extraer if sys.argv[1] == "extraer" else aplicar)(idioma)


if __name__ == "__main__":
    main()
