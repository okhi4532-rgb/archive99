# -*- coding: utf-8 -*-
"""《사업의 본질》 145쪽 온라인 책 빌드 스크립트.
shell.html(틀·CSS·JS) + content_*.py -> ../business-book/index.html
"""
import html
import importlib
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

TOTAL = 145

MODULES = [
    "content_01_front",
    "content_02_p1",
    "content_03_p2",
    "content_04_p3",
    "content_05_p4",
    "content_06_p5",
    "content_07_p6",
    "content_08_appendix",
]

PAGES = []
for m in MODULES:
    mod = importlib.import_module(m)
    PAGES.extend(mod.PAGES)

# ------------------------------------------------------------------
# 0. 검증
# ------------------------------------------------------------------
assert len(PAGES) == TOTAL, ("page count", len(PAGES))

PART_IDS = ["front", "p1", "p2", "p3", "p4", "p5", "p6", "appendix"]
PART_TITLES = {
    "front": "여는 글",
    "p1": "사업의 시작과 본질",
    "p2": "시장과 고객의 구조",
    "p3": "가격과 수익의 원리",
    "p4": "마케팅과 브랜드 구축",
    "p5": "지속 가능한 사업 운영",
    "p6": "실전 경영과 사업가의 태도",
    "appendix": "부록",
}

# 페이지 번호(1..145) 부여
for i, p in enumerate(PAGES):
    p["no"] = i + 1

# 파트별 페이지 범위
part_range = {}
for p in PAGES:
    part_range.setdefault(p["part"], [p["no"], p["no"]])
    part_range[p["part"]][1] = p["no"]

# 파트 순서 확인
seen = []
for p in PAGES:
    if not seen or seen[-1] != p["part"]:
        seen.append(p["part"])
assert seen == PART_IDS, seen

# 파트 도입 쪽/챕터 머리 쪽 확인
chapters = []   # (part, kicker, title, no)
part_openers = {}
cur_part = None
cur_chapter = None
for p in PAGES:
    lv = p.get("level")
    if lv == "part":
        assert p["part"] not in part_openers, p["part"]
        part_openers[p["part"]] = p["no"]
        cur_chapter = None
    elif lv == "chapter":
        assert p["part"] not in ("front", "appendix")
        chapters.append({"part": p["part"], "kicker": p["kicker"], "title": p["title"], "no": p["no"], "toc": p.get("toc", p["title"])})
        cur_chapter = chapters[-1]
    elif p["part"] in ("front", "appendix"):
        assert lv == "item", (p["no"], p["part"], lv)
    p["_chapter"] = cur_chapter

assert len(chapters) == 20, len(chapters)
assert [c["kicker"] for c in chapters][0] == "CHAPTER 01"
assert [c["kicker"] for c in chapters][-1] == "CHAPTER 20"
for pid in ["p1", "p2", "p3", "p4", "p5", "p6"]:
    assert pid in part_openers, pid
assert len(chapters) == len(set(c["kicker"] for c in chapters))

print("chapters:", len(chapters), "part openers:", part_openers)
print("part range:", part_range)

# 사용자 원고(서문·CHAPTER 01)가 그대로 들어갔는지 확인
_all_text = "\n".join(p.get("body", "") for p in PAGES)
MANUSCRIPT_LINES = [
    "사업은 단순히 물건을 판매하거나 서비스를 제공하고 돈을 버는 활동만을 의미하지 않는다.",
    "사업은 사람들이 필요로 하는 가치를 발견하고, 그것을 구체적인 상품이나 서비스로 만들어 시장에 제공하는 경제활동이다.",
    "이 책은 사업을 처음 접하는 사람부터 경영과 기업에 관심을 가진 사람까지 사업의 기본적인 구조와 원리를 이해할 수 있도록 기획되었다.",
    "이제 사업이라는 세계를 이해하기 위한 첫걸음을 시작해 보자.",
    "사업이란 상품이나 서비스를 생산하거나 제공하여 고객의 필요를 충족시키고, 그 대가로 수익을 창출하는 경제활동을 의미한다.",
    "고객은 어떤 문제를 해결하고 싶어 하는가?",
    "현재 시장에 존재하는 상품은 어떤 장단점을 가지고 있는가?",
    "내가 제공할 수 있는 차별화된 가치는 무엇인가?",
    "고객이 내 상품이나 서비스를 선택할 이유는 무엇인가?",
    "상품 매입비가 40만 원이고 배송비와 포장비가 10만 원, 광고비가 10만 원이라면 단순 계산상 남는 금액은 40만 원이다.",
    "사업은 시작보다 유지와 개선이 더 많은 고민을 요구하는 활동이다.",
    "지속 가능한 사업을 위해서는 운영, 재무, 고객 관리가 필요하다.",
    "합리적인 의사결정은 사업의 위험을 줄이고 발전 가능성을 높이는 데 도움을 준다.",
]
for line in MANUSCRIPT_LINES:
    assert line in _all_text, line
print("manuscript lines ok:", len(MANUSCRIPT_LINES))

# ------------------------------------------------------------------
# 1. 본문 마크업 렌더
# ------------------------------------------------------------------
def esc(s):
    return html.escape(s, quote=False)


def inline(s):
    s = esc(s)
    s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
    return s


def render_body(text):
    lines = text.strip("\n").split("\n")
    out = []
    i = 0
    n = len(lines)
    while i < n:
        line = lines[i].rstrip()
        if not line.strip():
            i += 1
            continue
        if line.startswith("## "):
            out.append('<h3 class="sub">%s</h3>' % inline(line[3:].strip()))
            i += 1
        elif line.startswith("- "):
            items = []
            while i < n and lines[i].startswith("- "):
                items.append("  <li>%s</li>" % inline(lines[i][2:].strip()))
                i += 1
            out.append('<ul class="plain">\n' + "\n".join(items) + "\n</ul>")
        elif re.match(r"^\d+\.\s", line):
            items = []
            while i < n and re.match(r"^\d+\.\s", lines[i]):
                items.append("  <li>%s</li>" % inline(re.sub(r"^\d+\.\s+", "", lines[i]).strip()))
                i += 1
            out.append('<ol class="num">\n' + "\n".join(items) + "\n</ol>")
        elif line.startswith("> "):
            q = line[2:].strip()
            cite = ""
            if " || " in q:
                q, cite = q.split(" || ", 1)
            c = ('<cite>%s</cite>' % inline(cite.strip())) if cite else ""
            out.append("<blockquote>%s%s</blockquote>" % (inline(q.strip()), c))
            i += 1
        elif line.startswith("!"):
            content = line[1:].strip()
            label = "예시"
            if "|" in content:
                lbl, content = content.split("|", 1)
                label = lbl.strip()
                content = content.strip()
            out.append('<div class="ex"><span class="tag">%s</span><p>%s</p></div>' % (esc(label), inline(content)))
            i += 1
        elif line.startswith(": "):
            content = line[2:].strip()
            assert ":" in content, content
            term, desc = content.split(":", 1)
            out.append('<p class="term-line"><strong>%s</strong><span class="colon">:</span>%s</p>' % (esc(term.strip()), inline(desc.strip())))
            i += 1
        elif line.startswith("~ "):
            out.append('<p class="ref-item">%s</p>' % inline(line[2:].strip()))
            i += 1
        else:
            out.append("<p>%s</p>" % inline(line.strip()))
            i += 1
    return "\n        ".join(out)


# ------------------------------------------------------------------
# 2. 목차(책 앞 목차 쪽) 생성 — 3쪽
# ------------------------------------------------------------------
def book_toc_block(part_ids):
    html_parts = ['<div class="book-toc">']
    for pid in part_ids:
        title = PART_TITLES[pid]
        if pid == "front":
            html_parts.append('<p class="toc-part-line"><small>여는 글</small>서문 · 이 책을 읽는 방법 · 목차</p>')
            for p in PAGES:
                if p["part"] == "front" and p.get("level") == "item" and not p.get("toc_skip"):
                    html_parts.append(
                        '<div class="toc-row"><span class="toc-row-title">%s</span><span class="leader"></span><span class="toc-row-page">%d</span></div>'
                        % (esc(p["toc"]), p["no"])
                    )
        elif pid == "appendix":
            html_parts.append('<p class="toc-part-line"><small>부록</small>용어 사전 · 핵심 공식 · 체크리스트 · 참고 자료</p>')
            for p in PAGES:
                if p["part"] == "appendix" and p.get("level") == "item":
                    html_parts.append(
                        '<div class="toc-row"><span class="toc-row-title">%s</span><span class="leader"></span><span class="toc-row-page">%d</span></div>'
                        % (esc(p["toc"]), p["no"])
                    )
        else:
            html_parts.append(
                '<p class="toc-part-line"><small>PART %s</small>%s</p>'
                % (pid.replace("p", ""), esc(title))
            )
            for c in chapters:
                if c["part"] == pid:
                    html_parts.append(
                        '<div class="toc-row"><span class="toc-row-ch">%s</span><span class="toc-row-title">%s</span><span class="leader"></span><span class="toc-row-page">%d</span></div>'
                        % (esc(c["kicker"].replace("CHAPTER ", "CH ")), esc(c["toc"]), c["no"])
                    )
    html_parts.append("</div>")
    return "\n        ".join(html_parts)


TOC_PAGE_PARTS = [
    ["front", "p1", "p2"],
    ["p3", "p4"],
    ["p5", "p6", "appendix"],
]
toc_seen = 0
for p in PAGES:
    if p.get("type") == "toc":
        idx = p.get("toc_index", 0)
        assert 1 <= idx <= 3
        p["_toc_html"] = book_toc_block(TOC_PAGE_PARTS[idx - 1])
        toc_seen += 1
assert toc_seen == 3, toc_seen

# ------------------------------------------------------------------
# 3. 페이지 HTML 렌더
# ------------------------------------------------------------------
def render_page(p):
    no = p["no"]
    label = "%d / %d" % (no, TOTAL)
    part = p["part"]
    lv = p.get("level")
    aria = "%d쪽" % no
    attrs = ['class="page sheet"', 'id="page-%d"' % no, 'data-label="%s"' % label, 'data-part="%s"' % part]

    if lv in ("item", "part", "chapter"):
        attrs.append('data-toc-level="%s"' % lv)
        toc_label = p.get("toc") or p.get("title") or ""
        if lv == "part":
            toc_label = "PART %s · %s" % (part.replace("p", ""), p["title"])
        attrs.append('data-toc="%s"' % esc(toc_label).replace('"', "&quot;"))

    if p.get("type") == "toc":
        kicker = p.get("kicker", "목차")
        title = p["title"]
        body_html = p["_toc_html"]
        head = (
            '        <p class="kicker">%s</p>\n'
            '        <h2 class="page-title">%s</h2>\n'
            '        <div class="title-rule" aria-hidden="true"></div>\n'
            '        %s'
        ) % (esc(kicker), esc(title), body_html)
        aria = "%d쪽 · %s" % (no, title)
    elif lv == "part":
        chs = [c for c in chapters if c["part"] == part]
        ch_html = "\n".join(
            '            <li><span class="ch-no">%s</span><span class="ch-name">%s</span></li>' % (esc(c["kicker"]), esc(c["title"]))
            for c in chs
        )
        body = render_body(p["body"])
        head = (
            '        <div class="part-page">\n'
            '          <p class="part-no">%s</p>\n'
            '          <h2 class="part-title">%s</h2>\n'
            '          <div class="title-rule center" aria-hidden="true"></div>\n'
            '          <div class="part-lead">\n        %s\n          </div>\n'
            '          <ul class="part-chapters">\n%s\n          </ul>\n'
            '        </div>'
        ) % (esc(p["part_no"]), esc(p["title"]), body, ch_html)
        aria = "%d쪽 · %s %s" % (no, p["part_no"], p["title"])
    elif lv in ("chapter", "item"):
        kicker = p.get("kicker", "")
        title = p["title"]
        body = render_body(p["body"])
        head = (
            '        <p class="kicker">%s</p>\n'
            '        <h2 class="page-title">%s</h2>\n'
            '        <div class="title-rule" aria-hidden="true"></div>\n'
            '        %s'
        ) % (esc(kicker), esc(title), body)
        aria = "%d쪽 · %s" % (no, title)
    else:
        ch = p.get("_chapter")
        running = ""
        if ch:
            running = '        <p class="running">%s · %s</p>\n' % (esc(ch["kicker"]), esc(ch["title"]))
        body = render_body(p["body"])
        head = running + "        " + body

    extra = ""
    if p.get("ending"):
        extra = ('\n        <div class="end-mark" aria-hidden="true"></div>\n'
                 '        <button type="button" class="review-open" id="btnOpenReview">독자 리뷰 남기기</button>\n'
                 '        <p class="review-thanks" id="reviewThanks" hidden>소중한 리뷰가 전송되었어요. 감사합니다.</p>')

    return (
        '    <!-- ===== %d쪽 ===== -->\n'
        '    <section %s aria-label="%s">\n'
        '      <div class="page-content">\n'
        '%s%s\n'
        '        <footer class="folio" aria-label="%d쪽">%d</footer>\n'
        '      </div>\n'
        '    </section>'
    ) % (no, " ".join(attrs), esc(aria), head, extra, no, no)


pages_html = "\n\n".join(render_page(p) for p in PAGES)

# ------------------------------------------------------------------
# 4. 목차 서랍 HTML
# ------------------------------------------------------------------
toc_parts = []
front_items = [p for p in PAGES if p["part"] == "front" and p.get("level") == "item"]
front_toc_items = [p for p in front_items if not p.get("toc_skip")]
toc_parts.append('<div class="toc-group">')
toc_parts.append('  <button type="button" class="toc-group-head" data-jump="%d"><small>여는 글</small><b>서문 · 이 책을 읽는 방법</b></button>' % front_toc_items[0]["no"])
for p in front_toc_items:
    toc_parts.append('  <button type="button" class="toc-item" data-jump="%d"><span class="toc-item-kicker">%s</span><span class="toc-item-title">%s</span><span class="toc-item-page">%d</span></button>'
                     % (p["no"], esc(p.get("kicker", "")), esc(p["toc"]), p["no"]))
toc_parts.append('</div>')

for pid in ["p1", "p2", "p3", "p4", "p5", "p6"]:
    pno = part_openers[pid]
    ptitle = PART_TITLES[pid]
    toc_parts.append('<div class="toc-group">')
    toc_parts.append('  <button type="button" class="toc-group-head" data-jump="%d"><small>PART %s</small><b>%s</b></button>' % (pno, pid.replace("p", ""), esc(ptitle)))
    for c in chapters:
        if c["part"] == pid:
            toc_parts.append('  <button type="button" class="toc-item" data-jump="%d"><span class="toc-item-kicker">%s</span><span class="toc-item-title">%s</span><span class="toc-item-page">%d</span></button>'
                             % (c["no"], esc(c["kicker"].replace("CHAPTER ", "CH ")), esc(c["toc"]), c["no"]))
    toc_parts.append('</div>')

appx_items = [p for p in PAGES if p["part"] == "appendix" and p.get("level") == "item"]
toc_parts.append('<div class="toc-group">')
toc_parts.append('  <button type="button" class="toc-group-head" data-jump="%d"><small>부록</small><b>용어 사전 · 핵심 공식 · 참고 자료</b></button>' % appx_items[0]["no"])
for p in appx_items:
    toc_parts.append('  <button type="button" class="toc-item" data-jump="%d"><span class="toc-item-kicker">%s</span><span class="toc-item-title">%s</span><span class="toc-item-page">%d</span></button>'
                     % (p["no"], esc(p.get("kicker", "")), esc(p["toc"]), p["no"]))
toc_parts.append('</div>')

toc_html = "\n".join(toc_parts)

# ------------------------------------------------------------------
# 5. 조립·저장
# ------------------------------------------------------------------
shell = open(os.path.join(HERE, "shell.html"), encoding="utf-8").read()
assert shell.count("{{PAGES}}") == 1 and shell.count("{{TOC}}") == 1
out = shell.replace("{{PAGES}}", pages_html).replace("{{TOC}}", toc_html)

OUT = os.path.normpath(os.path.join(HERE, "..", "business-book", "index.html"))
with open(OUT, "w", encoding="utf-8") as f:
    f.write(out)

print("written:", OUT, len(out), "chars")

# ------------------------------------------------------------------
# 6. 결과 검증
# ------------------------------------------------------------------
secs = re.findall(r'<section class="page sheet" id="page-(\d+)"', out)
assert len(secs) == TOTAL and secs == [str(i) for i in range(1, TOTAL + 1)], (len(secs), secs[:3], secs[-3:])
labels = re.findall(r'data-label="([^"]+)"', out)
assert labels == ["표지"] + ["%d / %d" % (i, TOTAL) for i in range(1, TOTAL + 1)], (labels[:3], labels[-3:], len(labels))
cover_sec = re.search(r'<section class="page cover active" id="page-cover"', out)
assert cover_sec
assert 'src="cover.jpg"' in out
assert "var bookPw = '@47890';" in out
assert "var FB_PATH = '/businessBookReviews';" in out
assert "var adminPw = 'opk1234';" in out
print("sheet pages:", len(secs), "labels ok:", len(labels))
toc_items = len(re.findall(r'class="toc-item"', out))
toc_heads = len(re.findall(r'class="toc-group-head"', out))
print("toc items:", toc_items, "toc groups:", toc_heads)
assert toc_items == 5 + 20 + 13, toc_items
terms = len(re.findall(r'class="term-line"', out))
print("glossary term lines:", terms)
exs = len(re.findall(r'class="ex"', out))
print("example boxes:", exs)
print("empty paragraphs:", out.count("<p></p>"))
