#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Одноразове виправлення бази після прогону --rescan 07.12.2026.

Прогін --rescan перечитав усі архіви ФДМУ і, крім записів на вулицях, які раніше
відкидав фільтр за назвою вулиці (Чуднівська, Старочуднівська, Велика/Мала
Бердичівська тощо), додав ще ~8 тис. записів, що є повторами наявних (інші дати
чи статуси того самого звіту в різних архівах).

Цей скрипт бере базу до прогону (коміт BASE) і додає до неї ЛИШЕ записи на вулицях
з такими назвами, яких у базі ще немає (ключ: дата, площа до 0,1 м², вартість).
Потім перераховує аналітику тими самими функціями, що й fdmu_autoupdate.py.
"""
import json, re, subprocess, sys, hashlib
from collections import Counter
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import fdmu_autoupdate as U

BASE = "f526a083553437fa83089f9c3be795eb8e3a2c41"   # база до --rescan
TOK = re.compile("ЧУДН|БЕРДИЧ|КОРОСТ|МАЛИН|ОВРУЧ|РАДОМИШЛ|НОВОГРАД|ЗВЯГ|АНДРУШ")

def k(r):
    return (r.get("дата"), round(float(r.get("пл") or 0), 1), round(float(r.get("в") or 0)))

old = json.loads(subprocess.check_output(["git", "show", f"{BASE}:calc_data.json"], cwd=ROOT))
cur = json.loads(U.CALC.read_text(encoding="utf-8"))
have = Counter(k(r) for r in old["records"])
add, seen = [], set()
for r in cur["records"]:
    kk = k(r)
    if have[kk] > 0:
        have[kk] -= 1
        continue
    if not TOK.search(str(r.get("ад", "")).upper()):
        continue
    if kk in seen:
        continue
    seen.add(kk)
    add.append(r)

d = old
d["records"] = old["records"] + add
U.recalc(d)
d["auto_update"] = {"last_archive": "fix_street_backfill", "added": len(add),
                    "ran": cur.get("auto_update", {}).get("ran")}
blob = json.dumps(d, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
U.CALC.write_bytes(blob)
U.ARCHIVE.write_bytes(blob)
assert hashlib.md5(U.CALC.read_bytes()).digest() == hashlib.md5(U.ARCHIVE.read_bytes()).digest()
proc = json.loads(U.PROCESSED.read_text(encoding="utf-8"))
U.write_readme(d, proc["processed"])
print(f"Було до --rescan: {len(old['records']) - len(add)}; додано записів на вулицях: {len(add)}; стало: {d['count']}")
