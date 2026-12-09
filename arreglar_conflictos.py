#!/usr/bin/env python3
"""Resuelve las marcas de conflicto que dejo el merge de la 1.2.9. Uso (en ~/cube-update): python arreglar_conflictos.py"""
import re, sys, os
FILES = ["port/whole/host/coreproc.cpp", "port/whole/runtime/re4_core.h",
         "port/whole/runtime/re4_core_ipc.h", "port/whole/runtime/laser_colour.cpp"]
if not os.path.isfile(FILES[0]): sys.exit("Ejecuta esto dentro de ~/cube-update")

def resolve(path):
    lines = open(path, encoding="utf-8").read().split("\n")
    out, i, k = [], 0, 0
    while i < len(lines):
        if not lines[i].startswith("<<<<<<< "):
            out.append(lines[i]); i += 1; continue
        j = i + 1; mine = []
        while not lines[j].startswith("======="): mine.append(lines[j]); j += 1
        j += 1; theirs = []
        while not lines[j].startswith(">>>>>>> "): theirs.append(lines[j]); j += 1
        k += 1
        if path.endswith("laser_colour.cpp"):
            # mio: mira Requiem y dinamica; de upstream: la mira normal nueva (en vez de mi version vieja de la normal)
            cut = next(n for n, l in enumerate(mine) if l.startswith("    const f32 arm = 5.0f"))
            out += mine[:cut] + theirs
        elif path.endswith("coreproc.cpp") and any("core.setReqHud(h.a);" in l for l in mine):
            out += mine + ["            break;"] + theirs
        else:
            out += mine + theirs
        i = j + 1
    open(path, "w", encoding="utf-8", newline="\n").write("\n".join(out))
    return k

for f in FILES:
    print(f, "-> conflictos resueltos:", resolve(f))
for f in FILES:
    if re.search(r"^(<<<<<<<|=======|>>>>>>>)", open(f, encoding="utf-8").read(), re.M):
        sys.exit("TODAVIA HAY MARCAS en " + f)
# numeros repetidos en el IPC
s = open(FILES[2], encoding="utf-8").read()
nums = re.findall(r"^\s*k\w+\s*=\s*(\d+)", s, re.M)
dup = sorted({n for n in nums if nums.count(n) > 1}, key=int)
print("Numeros IPC repetidos:", dup if dup else "ninguno")
print("LISTO")
