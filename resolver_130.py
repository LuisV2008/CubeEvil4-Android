#!/usr/bin/env python3
"""Resuelve los conflictos del merge con upstream 1.3.0 (se queda con lo tuyo y con lo nuevo de Andiweli).
Uso (en ~/cube-update, con el merge a medias): python resolver_130.py"""
import re, sys, os, subprocess
from xml.dom import minidom
if not os.path.isdir("port"): sys.exit("Ejecuta esto dentro de ~/cube-update")
names = subprocess.run(["git", "diff", "--name-only", "--diff-filter=U"], capture_output=True, text=True).stdout.split()
if not names: sys.exit("No hay archivos en conflicto (el merge no esta a medias).")

NAME = re.compile(r'<string name="([^"]+)"')

def rule(path, mine, theirs):
    base = os.path.basename(path)
    if base == "core_mode.cpp" and theirs and theirs[0].startswith("  const re4mm::Rect shown"):
        # el sitio del minimapa es el nuevo de upstream; se mantiene tu desplazamiento (gMapDx / gMapDy)
        keep = [l for l in mine if "at.x = std::max" in l or "at.y = std::max" in l]
        return theirs + keep, "minimapa: lo nuevo de upstream + tu desplazamiento (%d lineas)" % len(keep)
    if base == "CoreMenu.java" and any("colourLabels" in l for l in mine):
        # estructura nueva de upstream (grupo 'colours') con tu lista de 8 filtros
        head = [l for l in theirs if "colourLabels" not in l]
        labels = [l for l in mine if "colourRow" not in l]
        return head + labels, "filtros de color: estructura de upstream + tus 8 filtros"
    if base == "CMakeLists.txt" and any("first_person.cpp" in l for l in mine):
        out = list(mine)
        out[-1] = out[-1].rstrip().rstrip(")").rstrip() + " runtime/achievements.cpp)"
        return out, "CMake: tus archivos + achievements.cpp de upstream"
    if base.endswith(".xml"):
        have = {m.group(1) for l in mine for m in [NAME.search(l)] if m}
        extra = []
        for l in theirs:
            m = NAME.search(l)
            if m and m.group(1) in have:
                continue  # el mismo texto: se queda el tuyo
            extra.append(l)
        return mine + extra, "textos: los tuyos + los nuevos de upstream"
    return mine + theirs, "los dos lados"

for path in names:
    lines = open(path, encoding="utf-8").read().split("\n")
    out, i, n = [], 0, 0
    while i < len(lines):
        if not lines[i].startswith("<<<<<<< "):
            out.append(lines[i]); i += 1; continue
        j = i + 1; mine = []
        while not lines[j].startswith("======="): mine.append(lines[j]); j += 1
        j += 1; theirs = []
        while not lines[j].startswith(">>>>>>> "): theirs.append(lines[j]); j += 1
        res, why = rule(path, mine, theirs)
        out += res; n += 1
        print("  %s #%d: %s" % (os.path.basename(path), n, why))
        i = j + 1
    open(path, "w", encoding="utf-8", newline="\n").write("\n".join(out))

ok = True
for path in names:
    s = open(path, encoding="utf-8").read()
    if re.search(r"^(<<<<<<< |=======$|>>>>>>> )", s, re.M):
        print("TODAVIA HAY MARCAS en", path); ok = False
    if path.endswith(".xml"):
        try:
            d = minidom.parseString(s.encode("utf-8"))
        except Exception as e:
            print("XML MAL en", path, e); ok = False; continue
        nm = [x.getAttribute("name") for x in d.getElementsByTagName("string")]
        dup = sorted({x for x in nm if nm.count(x) > 1})
        if dup: print("TEXTOS REPETIDOS en", path, dup); ok = False
print("LISTO: conflictos resueltos (aun sin commit)" if ok else "REVISAR lo de arriba y pegamelo")
