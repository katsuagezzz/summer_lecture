#!/usr/bin/env python3
"""基礎クイズの集計ページを作り、ポータル・総合目次・README に行を足す。

使い方: python3 tools/build_quiz_result.py <入力JSON>

入力JSON（氏名は必ずイニシャル＋仮名。実名・学籍番号を入れない）:
{
  "round": 3,
  "date": "2026-12-29",              配信日
  "title": "論点の名詞を並べた題名",   ページの <title> と h1
  "short_title": "論点の名詞を3〜5個",  ポータルのカード
  "questions": [{"no": 1, "field": "金融", "text": "問題文", "passage": "",
                 "choices": ["..", "..", "..", ".."], "correct": 2,
                 "explanation": "1行目\n2行目"}],
  "responses": [{"name": "T中", "answers": ["選んだ選択肢の文字列", ...]}],
  "notes": ["フッターに足す注記"]
}
responses は1人1件（再回答は初回だけ）に絞ってから渡す。
"""
import datetime, html, json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TEMPLATE = ROOT / "quizzes" / "quiz_result_02.html"   # <style> を借りる
COLOR = {"金融": "c1", "会計": "c2", "地政学": "c3"}
PAGES = "https://katsuagezzz.github.io/summer_lecture/"
WD = "月火水木金土日"


def esc(s):
    return html.escape(str(s), quote=False)


def build_page(d):
    qs = d["questions"]
    rs = d["responses"]
    n, full = len(rs), len(qs)
    if n == 0:
        sys.exit("回答が0件。ページを作らない。")
    rnd = int(d["round"])
    date = datetime.date.fromisoformat(d["date"])

    tpl = TEMPLATE.read_text(encoding="utf-8")
    head = tpl[: tpl.index('<header class="hero">')]
    head = re.sub(r"<title>.*?</title>",
                  lambda m: f"<title>基礎クイズ 第{rnd}回 集計｜{esc(d['title'])}</title>", head, count=1)

    # 採点
    people = []
    for r in rs:
        marks = [str(a).strip() == str(q["choices"][q["correct"] - 1]).strip()
                 for q, a in zip(qs, r["answers"])]
        people.append((r["name"], marks, sum(marks)))
    people.sort(key=lambda p: -p[2])
    correct = [sum(p[1][i] for p in people) for i in range(full)]
    avg = sum(p[2] for p in people) / n

    o = [head]
    o.append(f'''<header class="hero">
  <div class="vol">基礎クイズ 第{rnd}回 集計</div>
  <h1>{esc(d["title"])}</h1>
  <div class="meta">
    <span>対象：3年生</span>
    <span>形式：4択・全{full}問・各1点</span>
    <span>配信：{date.year}年{date.month}月{date.day}日</span>
  </div>
</header>

<div class="tiles">
  <div class="tile t1"><div class="k">回答者</div><div class="v">{n}<small>人</small></div></div>
  <div class="tile t2"><div class="k">平均点</div><div class="v">{avg:.1f}<small>/ {full}点</small></div></div>
  <div class="tile t3"><div class="k">満点</div><div class="v">{sum(p[2] == full for p in people)}<small>人</small></div></div>
  <div class="tile t4"><div class="k">全員正解の問題</div><div class="v">{sum(c == n for c in correct)}<small>/ {full}問</small></div></div>
</div>

<section class="people">
  <h2>個人別の結果</h2>
''')
    for name, marks, score in people:
        m = "".join(f'<span class="mk {"ok" if ok else "ng"}">問{i + 1} {"○" if ok else "×"}</span>'
                    for i, ok in enumerate(marks))
        o.append(f'  <div class="person">\n    <div class="nm">{esc(name)}</div>\n'
                 f'    <div class="marks">{m}</div>\n'
                 f'    <div class="sc">{score}<small> / {full}</small></div>\n  </div>\n')
    o.append(f'</section>\n\n<section class="rate">\n  <h2>問題別の正答者数（回答者{n}人）</h2>\n')
    for i, q in enumerate(qs):
        c = COLOR.get(q["field"], "c4")
        o.append(f'  <div class="bar {c}"><div class="lab">問{i + 1} {esc(q.get("label") or q["field"])}</div>'
                 f'<div class="track"><div class="fill" style="width:{correct[i] / n * 100:.4g}%"></div></div>'
                 f'<div class="num">{correct[i]} / {n}人</div></div>\n')
    o.append("</section>\n\n")

    for i, q in enumerate(qs):
        c = COLOR.get(q["field"], "c4")
        o.append(f'<section class="q {c}">\n  <div class="qhead"><span class="badge">問{i + 1} {esc(q["field"])}</span>'
                 f'<span class="rt">正答 {correct[i]} / {n}人</span></div>\n  <p class="qtext">{esc(q["text"])}</p>\n')
        if q.get("passage"):
            o.append(f'  <p class="passage">{esc(q["passage"])}</p>\n')
        o.append('  <div class="choices">\n')
        for k, ch in enumerate(q["choices"]):
            cnt = sum(str(r["answers"][i]).strip() == str(ch).strip() for r in rs)
            if k == q["correct"] - 1:
                o.append(f'    <div class="ch ans"><span>{esc(ch)}（正解）</span><span class="who">{cnt}人</span></div>\n')
            else:
                cls = "ch miss" if cnt else "ch"
                o.append(f'    <div class="{cls}"><span>{esc(ch)}</span><span class="who">{cnt}人</span></div>\n')
        lines = [x.strip() for x in str(q["explanation"]).split("\n") if x.strip()]
        o.append('  </div>\n  <div class="exp">\n    <h3>解説</h3>\n    <ul>\n')
        for j, line in enumerate(lines):
            o.append(f'      <li class="f">{esc(line)}</li>\n' if j == 0 else f'      <li>{esc(line)}</li>\n')
        o.append('    </ul>\n  </div>\n</section>\n\n')

    notes = [f"出典：Googleフォームの回答記録（スプレッドシート「ゼミ問題」シート{rnd}）",
             "集計対象：1人1回。再回答は初回の回答を採用",
             "氏名：イニシャルと仮名による表記"] + list(d.get("notes", []))
    o.append("<footer>\n  <ul>\n" + "".join(f"    <li>{esc(x)}</li>\n" for x in notes)
             + "  </ul>\n</footer>\n\n</div>\n</body>\n</html>\n")

    out = ROOT / "quizzes" / f"quiz_result_{rnd:02d}.html"
    out.write_text("".join(o), encoding="utf-8")
    return out, date


def insert_after(path, anchor_re, block, marker):
    """marker が無ければ、anchor_re の直後に block を入れる。"""
    s = path.read_text(encoding="utf-8")
    if marker in s:
        return s
    m = re.search(anchor_re, s)
    if not m:
        sys.exit(f"{path.name}: 挿入位置が見つからない")
    s = s[: m.end()] + block + s[m.end():]
    path.write_text(s, encoding="utf-8")
    return s


def update_indexes(d, date):
    rnd = int(d["round"])
    href = f"quizzes/quiz_result_{rnd:02d}.html"
    short = esc(d["short_title"])
    wd = WD[date.weekday()]

    insert_after(ROOT / "seminar.html", r'<h2 class="term" id="quiz">[^\n]*\n\s*<div class="grid">\n', f'''<a class="issue" href="{href}">
  <div class="row">
    <span class="vol">第{rnd}回・集計</span>
    <span class="date">{date.year}年{date.month}月{date.day}日（{wd}）配信</span>
  </div>
  <div class="ttl">{short}</div>
</a>

''', href)

    s = insert_after(ROOT / "all.html", r'<h2 class="term" id="quiz">[^\n]*\n\s*<div class="grid">\n', f'''<a class="issue" href="{href}">
  <div class="row">
    <span class="vol">第{rnd}回・集計</span>
    <span class="date">{date.month}/{date.day}</span>
  </div>
  <div class="ttl">{short}</div>
</a>
''', href)
    cnt = len(set(re.findall(r'href="(quizzes/(?:quiz_result|word_quiz)_\d+\.html)"', s)))
    s = re.sub(r'(<h2 class="term" id="quiz">[^<]*<span class="cnt">)\d+本', rf"\g<1>{cnt}本", s)
    (ROOT / "all.html").write_text(s, encoding="utf-8")

    insert_after(ROOT / "README.md", r"### 基礎クイズ（3年生）\n\n\|[^\n]*\n\|[-|]*\n",
                 f"| 第{rnd}回・集計 | {date.isoformat()} | {esc(d['title'])} | [HTML]({href}) ・ [Pages]({PAGES}{href}) |\n",
                 f"]({href})")


if __name__ == "__main__":
    data = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    page, when = build_page(data)
    update_indexes(data, when)
    print(page.relative_to(ROOT))
