#!/usr/bin/env python3
"""Обезличивание клиентских данных в артефактах замеров.

Правило: ни домена магазина, ни адресов почты клиента в публичном репозитории.
Замена идёт без учёта регистра (встречается и BeautyFlora, и beautyflora),
числа и структура JSON не меняются.

Запуск: python tools/anonymize.py [--dry]
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
# порядок важен: сперва адреса целиком, потом домены
RULES = [
    (r"[a-z0-9._%-]+@(?:test\.)?beautyflora\.ru", "owner@example.ru"),
    (r"[a-z0-9._%-]+@flora-shop\.ru", "owner@example.ru"),
    (r"[a-z0-9._%-]+@zelenyj-magazin\.ru", "owner@example.ru"),
    (r"(?:test\.)?beautyflora\.ru", "example.ru"),
    (r"flora-shop\.ru", "example.ru"),
    (r"zelenyj-magazin\.ru", "example.ru"),
    (r"бьютифлора|бьютифлор", "магазин"),
    (r"beautyflora", "example"),
    (r"flora-shop", "example"),
    (r"zelenyj-magazin", "example"),
    (r"зел[её]ный магазин", "магазин"),
    (r"флора-шоп", "магазин"),
]
CHECKS = [r"beautyflora", r"flora-shop", r"zelenyj", r"бьютифлор", r"зел[её]ный магазин",
          r"флора-шоп", r"[a-z0-9._%-]+@(?![a-z0-9.-]*example)[a-z0-9.-]+\.ru"]


def scrub_text(text: str) -> tuple[str, int]:
    hits = 0
    for pat, repl in RULES:
        text, n = re.subn(pat, repl, text, flags=re.IGNORECASE)
        hits += n
    return text, hits


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry", action="store_true")
    a = ap.parse_args()
    changed = {}
    targets = sorted(ROOT.glob("artifacts/*.json")) + sorted(ROOT.glob("*.md"))
    for path in targets:
        text = path.read_text(encoding="utf-8")
        new, hits = scrub_text(text)
        if not hits:
            continue
        if not a.dry:
            if path.suffix == ".json":
                json.loads(new)
            path.write_text(new, encoding="utf-8")
        changed[path.name] = hits
    print("файлов изменено:", len(changed), "замен:", sum(changed.values()))
    for name, n in sorted(changed.items(), key=lambda x: -x[1]):
        print(f"   {n:4d}  {name}")
    left = 0
    print("\nосталось найти:")
    for path in sorted(ROOT.rglob("*")):
        if path.is_dir() or "tools" in path.parts:
            continue
        if path.suffix not in {".md", ".json", ".html", ".py", ".txt"}:
            continue
        body = path.read_text(encoding="utf-8", errors="replace")
        for pat in CHECKS:
            for m in re.finditer(pat, body, re.I):
                left += 1
                print(f"   {path.relative_to(ROOT).as_posix()}: {m.group(0)}")
    print("совпадений осталось:", left)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
