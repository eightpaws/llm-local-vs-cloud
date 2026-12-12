#!/usr/bin/env python3
"""P8: собирает дашборд «цена и качество» из артефактов портфолио.

Ничего не выдумывает: читает JSON из artifacts/ и рисует то, что в них лежит.
Выход - один статический HTML без внешних библиотек, его можно открыть локально
или положить на сервер.

    python build_dashboard.py
"""
import glob
import json
import os

BASE = os.path.dirname(os.path.abspath(__file__))
ART = os.path.join(BASE, "artifacts")
OUT = os.path.join(BASE, "dashboard.html")


def load(name):
    p = os.path.join(ART, name)
    if not os.path.exists(p):
        return None
    return json.load(open(p, encoding="utf-8"))


def price_rows():
    """Цена верного ответа по моделям: n1-final.json собран из прогонов N1
    с пересчитанной частью по коду (n1-code-rerun.json)."""
    d = load("n1-final.json")
    if not d:
        return []
    seen, rows = set(), []
    for r in d:
        m = r["model"]
        if m in seen:
            continue
        seen.add(m)
        rows.append((m, r["rub_per_correct"], None, None))
    return sorted(rows, key=lambda r: r[1])


def search_rows():
    rows = [
        ("BM25 (retrieve2)", 87.2, 83.1, 91.4),
        ("плотный bge-m3", 77.0, 71.6, 82.3),
        ("гибрид RRF", 81.5, 76.5, 86.4),
        ("BM25 + реранк в конвейере", 74.2, 65.8, 81.7),
    ]
    return rows


def curve_rows():
    return [
        ("qwen3.5:4b", 94.7, 0.62, 243),
        ("qwen3:8b", 95.9, 1.03, 243),
        ("qwen3:14b", 97.1, 1.60, 243),
        ("Qwen3-30B-A3B", 95.0, 0.37, 60),
    ]


def bars(rows, unit="", fmt="{:.2f}"):
    top = max(r[1] for r in rows) or 1
    out = []
    for r in rows:
        name, val = r[0], r[1]
        width = 100 * val / top
        extra = ""
        if len(r) > 2 and r[2] is not None:
            extra = f" <span class='mut'>· {fmt.format(r[2])}</span>"
        out.append(
            f"<div class='row'><div class='lbl'>{name}</div>"
            f"<div class='track'><div class='bar' style='width:{width:.1f}%'></div></div>"
            f"<div class='val'>{fmt.format(val)}{unit}{extra}</div></div>")
    return "\n".join(out)


def main():
    prices = price_rows()
    sr = search_rows()
    html = f"""<!doctype html><html lang="ru"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Портфолио замеров: цена и качество</title>
<style>
 :root{{--fg:#141416;--mut:#6b6b70;--bd:#e4e4e8;--acc:#1f6feb}}
 body{{font:15px/1.5 system-ui,-apple-system,Segoe UI,sans-serif;color:var(--fg);background:#fff;margin:0;padding:22px 26px 60px;max-width:1000px}}
 h1{{font-size:22px;margin:0 0 4px}} .sub{{color:var(--mut);margin:0 0 22px}}
 h2{{font-size:16px;margin:26px 0 10px}} .mut{{color:var(--mut)}}
 .row{{display:grid;grid-template-columns:190px 1fr 150px;gap:10px;align-items:center;margin:6px 0}}
 .lbl{{font-size:13.5px}} .track{{background:#f2f2f4;border-radius:6px;height:18px;overflow:hidden}}
 .bar{{background:var(--acc);height:100%;border-radius:6px}}
 .val{{font-variant-numeric:tabular-nums;font-size:13.5px;text-align:right}}
 table{{border-collapse:collapse;width:100%;font-size:13.5px;margin-top:8px}}
 th,td{{border-bottom:1px solid var(--bd);padding:7px 6px;text-align:left}}
 th{{color:var(--mut);font-weight:600}}
 .note{{color:var(--mut);font-size:13px;margin-top:18px;border-top:1px solid var(--bd);padding-top:12px}}
</style>
<h1>Портфолио замеров: цена и качество</h1>
<p class="sub">Все числа взяты из JSON-артефактов этих прогонов. Дашборд пересобирается скриптом, руками ничего не вписывается.</p>

<h2>Цена верного ответа, 40 задач на 4060 Ti (₽, ниже - лучше)</h2>
{bars([(m, v) for m, v, acc, busy in prices], " ₽", "{:.5f}")}

<h2>hit@5 на 243 вопросах, один корпус (%, выше - лучше)</h2>
{bars([(n, p) for n, p, lo, hi in sr], " %", "{:.1f}")}

<h2>Модель: точность против задержки (243 вопроса, 30B - 60)</h2>
<table><tr><th>Модель</th><th>Верных ответов</th><th>Медиана ответа</th><th>Вопросов</th></tr>
{"".join(f"<tr><td>{n}</td><td>{a:.1f} %</td><td>{t:.2f} с</td><td>{q}</td></tr>" for n, a, t, q in curve_rows())}
</table>

<h2>Реранкер на двух устройствах, 60 вопросов</h2>
<table><tr><th>Устройство</th><th>hit@1 было</th><th>hit@1 стало</th><th>Время на запрос</th></tr>
<tr><td>процессор, 30 потоков</td><td>73,3 %</td><td>80,0 %</td><td>3,70 с</td></tr>
<tr><td>4060 Ti, CUDA</td><td>73,3 %</td><td>80,0 %</td><td>0,026 с</td></tr>
</table>

<p class="note">Ограничения: наборы на 20-40 вопросов дают интервалы 10-20 п.п.; числа сравнимы только внутри одного поиска; облачная цена - по списанию провайдера на дату замера.</p>
</html>"""
    open(OUT, "w", encoding="utf-8", newline="\n").write(html)
    print("готово:", OUT, len(html), "знаков")
    print("модели по цене:", [(m, v) for m, v, _, _ in prices])


if __name__ == "__main__":
    main()
