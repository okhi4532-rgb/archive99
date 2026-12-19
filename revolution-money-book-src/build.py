# -*- coding: utf-8 -*-
"""《돈을 혁명적으로 사용하는법》 150쪽 온라인 책 빌드 스크립트.
shell.html(틀·CSS·JS) + content_*.py -> ../revolution-money-book/index.html
"""
import html
import importlib
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

TOTAL = 150

MODULES = [
    "content_01_front",
    "content_02_p1a",
    "content_03_p1b",
    "content_04_p2a",
    "content_05_p2b",
    "content_06_p3a",
    "content_07_p3b",
    "content_08_p4a",
    "content_09_p4b",
    "content_10_p5a",
    "content_11_p5b",
    "content_12_p6a",
    "content_13_p6b",
    "content_14_appendix",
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
    "p1": "돈 관리의 기초",
    "p2": "돈을 사용하는 기술",
    "p3": "돈을 모으는 기술",
    "p4": "돈을 늘리는 기술",
    "p5": "사업 자금 관리",
    "p6": "경제적 독립을 위한 관리",
    "appendix": "부록",
}

# 페이지 번호(1..150) 부여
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

assert len(chapters) == 24, len(chapters)
assert [c["kicker"] for c in chapters][:3] == ["CHAPTER 01", "CHAPTER 02", "CHAPTER 03"]
assert chapters[-1]["kicker"] == "CHAPTER 24"
for pid in ["p1", "p2", "p3", "p4", "p5", "p6"]:
    assert pid in part_openers, pid
assert len(chapters) == len(set(c["kicker"] for c in chapters))

print("chapters:", len(chapters), "part openers:", part_openers)
print("part range:", part_range)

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
            html_parts.append('<p class="toc-part-line"><small>여는 글</small>도서 소개 · 서문 · 이 책을 읽는 방법 · 목차</p>')
            for p in PAGES:
                if p["part"] == "front" and p.get("level") == "item" and p["no"] <= 3:
                    html_parts.append(
                        '<div class="toc-row"><span class="toc-row-title">%s</span><span class="leader"></span><span class="toc-row-page">%d</span></div>'
                        % (esc(p["toc"]), p["no"])
                    )
        elif pid == "appendix":
            html_parts.append('<p class="toc-part-line"><small>부록</small>용어 사전 · 월간 자산관리표 · 계산 공식 · 참고 기준 · 마치며</p>')
            for p in PAGES:
                if p["part"] == "appendix" and p.get("level") == "item":
                    html_parts.append(
                        '<div class="toc-row"><span class="toc-row-title">%s</span><span class="leader"></span><span class="toc-row-page">%d</span></div>'
                        % (esc(p["toc"]), p["no"])
                    )
        else:
            pno = part_openers[pid]
            weight = {"p1": "제1부", "p2": "제2부", "p3": "제3부", "p4": "제4부", "p5": "제5부", "p6": "제6부"}[pid]
            html_parts.append(
                '<p class="toc-part-line"><small>%s</small>%s</p>'
                % (pid.replace("p", "PART "), esc(title))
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
                 '        <button type="button" class="review-open" id="btnOpenReview">완독 리뷰 남기기</button>\n'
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
# 여는 글
front_items = [p for p in PAGES if p["part"] == "front" and p.get("level") == "item"]
toc_parts.append('<div class="toc-group">')
toc_parts.append('  <button type="button" class="toc-group-head" data-jump="%d"><small>여는 글</small><b>도서 소개 · 서문 · 이 책을 읽는 방법</b></button>' % front_items[0]["no"])
for p in front_items:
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
toc_parts.append('  <button type="button" class="toc-group-head" data-jump="%d"><small>부록</small><b>용어 사전 · 월간 자산관리표 · 계산 공식 · 참고 기준</b></button>' % appx_items[0]["no"])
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

OUT = os.path.normpath(os.path.join(HERE, "..", "revolution-money-book", "index.html"))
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
assert "var bookPw = '@09019';" in out
assert "var FB_PATH = '/revolutionMoneyBookReviews';" in out
print("sheet pages:", len(secs), "labels ok:", len(labels))
toc_items = len(re.findall(r'class="toc-item"', out))
toc_heads = len(re.findall(r'class="toc-group-head"', out))
print("toc items:", toc_items, "toc groups:", toc_heads)
assert toc_items == 6 + 24 + 12, toc_items
terms = len(re.findall(r'class="term-line"', out))
print("glossary term lines:", terms)
print("empty paragraphs:", out.count("<p></p>"))
