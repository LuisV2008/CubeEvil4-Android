#!/usr/bin/env python3
"""Resuelve las marcas de conflicto que quedaron en los textos (strings_ingame.xml) y en cualquier otro archivo.
Uso (en ~/cube-update): python arreglar_xml.py"""
import os, re, sys, subprocess
from xml.dom import minidom
if not os.path.isdir("port"): sys.exit("Ejecuta esto dentro de ~/cube-update")
EXT = (".xml", ".java", ".cpp", ".h", ".py", ".md", ".gradle", ".sh", ".patch", ".txt")
MARK = re.compile(r"^(<<<<<<< |=======$|>>>>>>> )", re.M)
files = subprocess.run(["git", "ls-files"], capture_output=True, text=True).stdout.split("\n")
fixed = []
for f in files:
    if not f.endswith(EXT) or f.endswith(".patch") or not os.path.isfile(f): continue
    try: s = open(f, encoding="utf-8").read()
    except Exception: continue
    if not re.search(r"^<<<<<<< ", s, re.M): continue
    out, side = [], 0
    for l in s.split("\n"):
        if l.startswith("<<<<<<< "): side = 1; continue
        if l.startswith("=======") and side == 1: side = 2; continue
        if l.startswith(">>>>>>> ") and side == 2: side = 0; continue
        out.append(l)
    open(f, "w", encoding="utf-8", newline="\n").write("\n".join(out))
    fixed.append(f)
print("Archivos con conflictos resueltos (se conservan los dos lados):")
for f in fixed: print("  ", f)
ok = True
for f in fixed:
    if f.endswith(".xml"):
        try:
            d = minidom.parse(f)
        except Exception as e:
            print("XML MAL en", f, e); ok = False; continue
        names = [n.getAttribute("name") for n in d.getElementsByTagName("string")]
        dup = sorted({n for n in names if names.count(n) > 1})
        if dup:
            print("TEXTOS REPETIDOS en", f, ":", dup); ok = False
print("LISTO" if ok else "REVISAR lo de arriba y pegamelo")
