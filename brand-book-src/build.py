# -*- coding: utf-8 -*-
"""《브랜드의 탄생》 150쪽 온라인 책 빌드 스크립트.
shell.html(틀·CSS·JS) + content_*.py -> ../brand-book/index.html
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
    "content_02_p1",
    "content_03_p2",
    "content_04_p3",
    "content_05_p4",
    "content_06_back",
]

PAGES = []
for m in MODULES:
    mod = importlib.import_module(m)
    PAGES.extend(mod.PAGES)

# ------------------------------------------------------------------
# 0. 검증
# ------------------------------------------------------------------
assert len(PAGES) == TOTAL, ("page count", len(PAGES))

PART_IDS = ["front", "p1", "p2", "p3", "p4", "epilogue", "appendix"]
PART_TITLES = {
    "front": "여는 글",
    "p1": "브랜드의 시작",
    "p2": "브랜드의 가치",
    "p3": "시장을 움직이는 전략",
    "p4": "브랜드 경영",
    "epilogue": "에필로그",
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
cur_part_seen = None
cur_chapter = None
for p in PAGES:
    if p["part"] != cur_part_seen:
        cur_part_seen = p["part"]
        cur_chapter = None
    lv = p.get("level")
    if lv == "part":
        assert p["part"] not in part_openers, p["part"]
        part_openers[p["part"]] = p["no"]
    elif lv == "chapter":
        assert p["part"] not in ("front", "epilogue", "appendix")
        chapters.append({"part": p["part"], "kicker": p["kicker"], "title": p["title"], "no": p["no"], "toc": p.get("toc", p["title"])})
        cur_chapter = chapters[-1]
    elif p["part"] in ("front", "epilogue", "appendix"):
        assert lv == "item", (p["no"], p["part"], lv)
    p["_chapter"] = cur_chapter

assert len(chapters) == 15, len(chapters)
assert [c["kicker"] for c in chapters] == ["CHAPTER %02d" % i for i in range(1, 16)]
for pid in ["p1", "p2", "p3", "p4"]:
    assert pid in part_openers, pid
assert len(chapters) == len(set(c["kicker"] for c in chapters))
assert part_range["epilogue"] == [138, 139], part_range["epilogue"]
assert part_range["appendix"] == [140, 150], part_range["appendix"]

print("chapters:", len(chapters), "part openers:", part_openers)
print("part range:", part_range)

# 사용자 원고(출판 정보·목차·출판사의 머리말·프롤로그·제1장)가 그대로 들어갔는지 확인
_all_text = "\n".join(p.get("body", "") for p in PAGES)
MANUSCRIPT_LINES = [
    "도서명: 브랜드의 탄생",
    "제1장. 브랜드란 무엇인가",
    "영문명: The Birth of a Brand",
    "출판사: BOOKMONT",
    "분야: 경영 · 경제 · 브랜드 전략",
    "기획 및 집필: BOOKMONT",
    "우리가 살아가는 세상에는 수많은 브랜드가 존재한다.",
    "브랜드는 단순히 상품에 붙이는 이름이 아니다.",
    "이 책은 브랜드의 기본 개념부터 기업의 전략, 소비자의 심리, 시장에서의 경쟁, 장기적인 브랜드 경영까지 폭넓게 살펴본다.",
    "브랜드를 처음 공부하는 독자부터 자신의 사업을 준비하는 사람까지, 이 책을 통해 브랜드를 바라보는 새로운 관점을 얻기를 바란다.",
    "하나의 기업이 세상에 등장하는 순간을 생각해 보자.",
    "브랜드의 탄생은 이름을 정하는 순간이 아니라, 사람들이 그 이름에 의미를 부여하기 시작하는 순간부터 본격적으로 이루어진다.",
    "이것이 브랜드가 중요한 이유다.",
    "중요한 것은 단기간에 유명해지는 것이 아니라 사람들이 다시 선택할 이유를 만드는 것이다.",
    "이 책에서는 그 이유를 하나씩 살펴보고자 한다.",
    "브랜드라는 단어는 일상생활에서 매우 자주 사용된다.",
    "브랜드는 기업이나 제품을 다른 경쟁자와 구별하도록 만드는 이름, 상징, 디자인, 이미지, 경험 및 소비자의 인식이 결합된 개념이다.",
    "결국 브랜드는 말보다 경험으로 증명된다.",
    "상표는 상품이나 서비스를 다른 사업자의 것과 구별하기 위해 사용하는 표장이다.",
    "이러한 요소들이 서로 연결되면서 하나의 브랜드가 형성된다.",
    "만약 고객이 기업을 구별할 수 있는 기준이 없다면 제품을 선택하는 과정은 매우 복잡해질 것이다.",
    "브랜드의 가치는 실제 제품과 서비스가 뒷받침할 때 지속될 수 있다.",
    "신뢰는 하루아침에 만들어지지 않는다.",
    "브랜드는 기업이 고객에게 지속적으로 보여 주어야 하는 행동과 태도의 집합이기도 하다.",
    "‘우리 기업은 고객에게 어떤 가치를 제공하는가?’",
    "브랜드는 바로 이러한 차이에서 시작된다.",
    "1. 브랜드는 이름이나 로고만을 의미하지 않는다.",
    "3. 상표는 법적 식별표지와 관련된 개념이며 브랜드보다 범위가 좁다.",
    "당신이 기억하는 가장 인상 깊은 브랜드는 무엇인가?",
    "그 브랜드를 기억하게 된 이유는 무엇인가?",
    "만약 당신이 새로운 기업을 만든다면 고객에게 어떤 가치를 전달하고 싶은가?",
    "브랜드의 이름은 어떻게 만들어지는가? 좋은 이름은 어떤 특징을 가지고 있으며, 기업의 정체성과 어떤 관계를 형성하는가?",
    "다음 장에서는 브랜드 네이밍의 원리와 기업 이름이 시장에서 갖는 의미를 살펴본다.",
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
# 2. 목차(책 앞 목차 쪽) 생성 — 2쪽
# ------------------------------------------------------------------
def book_toc_block(part_ids):
    html_parts = ['<div class="book-toc">']
    for pid in part_ids:
        title = PART_TITLES[pid]
        if pid == "front":
            html_parts.append('<p class="toc-part-line"><small>여는 글</small>출판 정보 · 출판사의 머리말 · 프롤로그 · 목차</p>')
            for p in PAGES:
                if p["part"] == "front" and p.get("level") == "item" and not p.get("toc_skip"):
                    html_parts.append(
                        '<div class="toc-row"><span class="toc-row-title">%s</span><span class="leader"></span><span class="toc-row-page">%d</span></div>'
                        % (esc(p["toc"]), p["no"])
                    )
        elif pid == "epilogue":
            html_parts.append('<p class="toc-part-line"><small>에필로그</small>브랜드는 결국 사람의 기억에 남는다</p>')
            for p in PAGES:
                if p["part"] == "epilogue" and p.get("level") == "item" and not p.get("toc_skip"):
                    html_parts.append(
                        '<div class="toc-row"><span class="toc-row-title">%s</span><span class="leader"></span><span class="toc-row-page">%d</span></div>'
                        % (esc(p["toc"]), p["no"])
                    )
        elif pid == "appendix":
            html_parts.append('<p class="toc-part-line"><small>부록</small>용어 사전 · 체크리스트 · 참고 자료 · 완독</p>')
            for p in PAGES:
                if p["part"] == "appendix" and p.get("level") == "item" and not p.get("toc_skip"):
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
    ["p3", "p4", "epilogue", "appendix"],
]
toc_seen = 0
for p in PAGES:
    if p.get("type") == "toc":
        idx = p.get("toc_index", 0)
        assert 1 <= idx <= 2
        p["_toc_html"] = book_toc_block(TOC_PAGE_PARTS[idx - 1])
        toc_seen += 1
assert toc_seen == 2, toc_seen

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
toc_parts.append('  <button type="button" class="toc-group-head" data-jump="%d"><small>여는 글</small><b>출판 정보 · 머리말 · 프롤로그 · 목차</b></button>' % front_toc_items[0]["no"])
for p in front_toc_items:
    toc_parts.append('  <button type="button" class="toc-item" data-jump="%d"><span class="toc-item-kicker">%s</span><span class="toc-item-title">%s</span><span class="toc-item-page">%d</span></button>'
                     % (p["no"], esc(p.get("kicker", "")), esc(p["toc"]), p["no"]))
toc_parts.append('</div>')

for pid in ["p1", "p2", "p3", "p4"]:
    pno = part_openers[pid]
    ptitle = PART_TITLES[pid]
    toc_parts.append('<div class="toc-group">')
    toc_parts.append('  <button type="button" class="toc-group-head" data-jump="%d"><small>PART %s</small><b>%s</b></button>' % (pno, pid.replace("p", ""), esc(ptitle)))
    for c in chapters:
        if c["part"] == pid:
            toc_parts.append('  <button type="button" class="toc-item" data-jump="%d"><span class="toc-item-kicker">%s</span><span class="toc-item-title">%s</span><span class="toc-item-page">%d</span></button>'
                             % (c["no"], esc(c["kicker"].replace("CHAPTER ", "CH ")), esc(c["toc"]), c["no"]))
    toc_parts.append('</div>')

epi_items = [p for p in PAGES if p["part"] == "epilogue" and p.get("level") == "item" and not p.get("toc_skip")]
toc_parts.append('<div class="toc-group">')
toc_parts.append('  <button type="button" class="toc-group-head" data-jump="%d"><small>EPILOGUE</small><b>브랜드는 결국 사람의 기억에 남는다</b></button>' % epi_items[0]["no"])
for p in epi_items:
    toc_parts.append('  <button type="button" class="toc-item" data-jump="%d"><span class="toc-item-kicker">%s</span><span class="toc-item-title">%s</span><span class="toc-item-page">%d</span></button>'
                     % (p["no"], esc(p.get("kicker", "")), esc(p["toc"]), p["no"]))
toc_parts.append('</div>')

appx_items = [p for p in PAGES if p["part"] == "appendix" and p.get("level") == "item" and not p.get("toc_skip")]
toc_parts.append('<div class="toc-group">')
toc_parts.append('  <button type="button" class="toc-group-head" data-jump="%d"><small>부록</small><b>용어 사전 · 체크리스트 · 참고 자료 · 완독</b></button>' % appx_items[0]["no"])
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

OUT = os.path.normpath(os.path.join(HERE, "..", "brand-book", "index.html"))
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
assert "var bookPw = '@89765';" in out
assert "var FB_PATH = '/brandBookReviews';" in out
assert "var adminPw = 'opk1234';" in out
assert "localStorage.setItem" not in out and "sessionStorage.setItem" not in out
print("sheet pages:", len(secs), "labels ok:", len(labels))
toc_items = len(re.findall(r'class="toc-item"', out))
toc_heads = len(re.findall(r'class="toc-group-head"', out))
print("toc items:", toc_items, "toc groups:", toc_heads)
assert toc_items == 6 + 15 + 1 + 11, toc_items
assert toc_heads == 1 + 4 + 1 + 1, toc_heads
terms = len(re.findall(r'class="term-line"', out))
print("glossary term lines:", terms)
assert terms >= 80, terms
exs = len(re.findall(r'class="ex"', out))
print("example boxes:", exs)
assert exs >= 8, exs
print("empty paragraphs:", out.count("<p></p>"))
assert out.count("<p></p>") == 0
print("ALL OK")
