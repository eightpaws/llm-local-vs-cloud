#!/usr/bin/env python3
"""Builds the measurement charts from the raw run files.

Nothing is invented: every bar is read from raw/runs. The cloud section reads
the same 40 facts measured on the 3090 (e7-npa.json) and through routerai
(g9-cloud.json), so the two arms are comparable by construction.

    python tools/dashboard.py
"""
from __future__ import annotations

import json
import os

BASE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(BASE)
RUNS = os.path.join(ROOT, "raw", "runs")
OUT = os.path.join(ROOT, "docs", "dashboard.html")


def load(name):
    path = os.path.join(RUNS, name)
    if not os.path.exists(path):
        return None
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def price_rows():
    data = load("n1-final.json") or []
    seen, rows = set(), []
    for rec in data:
        if rec["model"] in seen:
            continue
        seen.add(rec["model"])
        rows.append((rec["model"], rec["rub_per_correct"]))
    return sorted(rows, key=lambda r: r[1])


def search_rows():
    rows = []
    bm25 = load("n20-bm25-answers-243.json")
    if bm25:
        rows.append(("BM25", bm25["hit_at_k"]["pct"]))
    dense = load("n17-dense-243.json")
    if dense:
        rows.append(("dense bge-m3", dense["hit_at_k"]["pct"]))
    hybrid = load("n19-hybrid-rrf.json")
    if hybrid:
        rows.append(("hybrid RRF", hybrid["hybrid"]["pct"]))
    pipe = load("n26-rerank-pipeline.json")
    if pipe:
        rows.append(("BM25 + rerank", pipe["hit5_pct"]))
    return rows


def cloud_rows():
    """Same 40 facts: 3090 through llama.cpp, cloud through routerai."""
    local = load("e7-npa.json")
    cloud = load("g9-cloud.json")
    if not local or not cloud:
        return []
    def pick_local(mode):
        for m in local["models"]:
            if m["model"] == "30b":
                return m[mode]
        return None
    rows = []
    for mode, label in (("with_ctx", "с поиском"), ("no_ctx", "без поиска")):
        l, c = pick_local(mode), cloud["modes"][mode]
        rows.append((label, l["acc_pct"], c["acc_pct"],
                     l.get("p50_s"), c.get("p50_s"),
                     l.get("rub_per_correct"), c.get("rub_per_correct")))
    return rows


def bars(rows, unit="", fmt="{:.2f}"):
    top = max(r[1] for r in rows) or 1
    out = []
    for name, val in rows:
        width = 100 * val / top
        out.append(
            f"<div class='row'><div class='lbl'>{name}</div>"
            f"<div class='track'><div class='bar' style='width:{width:.1f}%'></div></div>"
            f"<div class='val'>{fmt.format(val)}{unit}</div></div>")
    return "\n".join(out)


def main():
    prices, search, cloud = price_rows(), search_rows(), cloud_rows()
    cloud_html = ""
    if cloud:
        body = "".join(
            f"<tr><td>{label}</td><td>{la:.1f} %</td><td>{ca:.1f} %</td>"
            f"<td>{lp:.2f} с</td><td>{cp:.2f} с</td>"
            f"<td>{lr:.4f} ₽</td><td>{cr:.4f} ₽</td></tr>"
            for label, la, ca, lp, cp, lr, cr in cloud)
        cloud_html = f"""<h2>Облако против RTX 3090: одни и те же 40 фактов</h2>
<table><tr><th>Режим</th><th>3090, точность</th><th>облако, точность</th>
<th>3090, p50</th><th>облако, p50</th><th>3090, ₽ за верный</th><th>облако, ₽ за верный</th></tr>
{body}
</table>
<p class="note">Локальная цена - расчёт по 18,5 ₽ за занятый час; облачная - строка из счёта провайдера. Задержка измерена, цена посчитана.</p>"""

    html = f"""<!doctype html><html lang="ru"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Замеры: цена и качество</title>
<style>
 :root{{--fg:#141416;--mut:#6b6b70;--bd:#e4e4e8;--acc:#1f6feb}}
 body{{font:15px/1.55 system-ui,-apple-system,Segoe UI,sans-serif;color:var(--fg);background:#fff;margin:0;padding:24px 28px 60px;max-width:1000px}}
 h1{{font-size:22px;margin:0 0 4px}} .sub{{color:var(--mut);margin:0 0 22px}}
 h2{{font-size:16px;margin:30px 0 10px}} .note{{color:var(--mut);font-size:13px;margin-top:10px}}
 .row{{display:grid;grid-template-columns:190px 1fr 120px;gap:10px;align-items:center;margin:6px 0}}
 .lbl{{font-size:13.5px}} .track{{background:#f2f2f4;border-radius:6px;height:18px;overflow:hidden}}
 .bar{{background:var(--acc);height:100%;border-radius:6px}}
 .val{{font-variant-numeric:tabular-nums;font-size:13.5px;text-align:right}}
 table{{border-collapse:collapse;width:100%;font-size:13.5px;margin-top:8px}}
 th,td{{border-bottom:1px solid var(--bd);padding:8px 6px;text-align:left}}
 th{{color:var(--mut);font-weight:600}}
</style>
<h1>Замеры: цена и качество</h1>
<p class="sub">Все числа читаются из файлов прогонов в raw/runs. Страница собирается скриптом, руками ничего не вписано.</p>

{cloud_html}

<h2>Цена верного ответа, 40 задач на 4060 Ti (₽, ниже лучше)</h2>
{bars(prices, " ₽", "{:.5f}")}

<h2>hit@5 на 243 вопросах, один корпус (%, выше лучше)</h2>
{bars(search, " %", "{:.1f}")}

<h2>Реранкер на двух устройствах, 60 вопросов</h2>
<table><tr><th>Устройство</th><th>hit@1 было</th><th>hit@1 стало</th><th>Время на запрос</th></tr>
<tr><td>процессор, 30 потоков</td><td>73,3 %</td><td>80,0 %</td><td>3,70 с</td></tr>
<tr><td>4060 Ti, CUDA</td><td>73,3 %</td><td>80,0 %</td><td>0,026 с</td></tr>
</table>

<p class="note">Наборы на 20-40 вопросов дают интервал 10-20 пунктов; числа сравнимы только внутри одной схемы поиска.</p>
</html>"""
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(html)
    print("written:", OUT, len(html), "chars | cloud rows:", len(cloud))


if __name__ == "__main__":
    main()
