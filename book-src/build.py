# -*- coding: utf-8 -*-
"""부를 설계하는 법 50쪽 확장판 빌드 스크립트.
orig-index.html (표지·1~5쪽·실전테스트·관리자·리뷰 흐름 원본) + content.py -> book/index.html
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from content import PAGES, QUIZ  # noqa: E402

ORIG = os.path.join(HERE, "orig-index.html")
OUT = os.path.normpath(os.path.join(HERE, "..", "book", "index.html"))

src = open(ORIG, encoding="utf-8").read()

# ------------------------------------------------------------------
# 0. 검증: 페이지 번호가 6..49 연속인지
# ------------------------------------------------------------------
nos = [p["no"] for p in PAGES]
assert nos == list(range(6, 50)), nos
assert len(QUIZ) == 10

# ------------------------------------------------------------------
# 1. 추가 CSS
# ------------------------------------------------------------------
EXTRA_CSS = r"""
/* ============================================================
   50쪽 확장판 — 부 표지 띠 · 소제목 · 예시/명언/팁 상자 · 목차
   ============================================================ */
.part-banner{
  display:flex; flex-direction:column; gap:4px;
  margin:0 0 18px; padding:13px 15px 12px;
  border-top:2px solid rgba(154,118,57,.65);
  border-bottom:1px solid rgba(154,118,57,.35);
  background:linear-gradient(180deg, rgba(200,163,91,.10), rgba(200,163,91,0));
}
.part-banner-name{
  font-family:var(--serif); font-weight:700; font-size:12px; letter-spacing:.28em; color:var(--gold-ink);
}
.part-banner-title{
  font-family:var(--serif); font-weight:600; font-size:15px; letter-spacing:.01em; line-height:1.5; color:#1a1a1a;
}
.page.sheet .sub-title{
  position:relative; margin:24px 0 10px; padding-left:14px;
  font-family:var(--serif); font-weight:700; font-size:17.5px; line-height:1.5; letter-spacing:-.005em; color:#1a1a1a;
  word-break:keep-all;
}
.page.sheet .sub-title::before{
  content:""; position:absolute; left:0; top:5px; bottom:5px; width:3px; border-radius:2px;
  background:linear-gradient(180deg,#c9a25a,#8a672e);
}
.page.sheet .points{
  list-style:none; margin:10px 0 16px; padding:0;
}
.page.sheet .points li{
  position:relative; padding:0 0 0 20px; margin:0 0 9px;
  font-size:16px; line-height:1.8; color:#1a1a1a;
}
.page.sheet .points li::before{
  content:""; position:absolute; left:3px; top:.72em; width:6px; height:6px;
  transform:rotate(45deg); background:rgba(154,118,57,.75);
}
.page.sheet .example-box{
  margin:16px 0 18px; padding:13px 14px 12px;
  border:1px solid rgba(154,118,57,.4); border-left:3px solid #b08a49;
  border-radius:0 8px 8px 0;
  background:linear-gradient(180deg,#fffef9,#faf6ea);
}
.example-label{
  display:block; margin-bottom:5px;
  font-family:var(--serif); font-weight:700; font-size:12.5px; letter-spacing:.16em; color:var(--gold-ink);
}
.page.sheet .example-box p{ margin:0; font-size:15.5px; line-height:1.8; }
.page.sheet .quote-box{
  position:relative; margin:4px 0 18px; padding:16px 18px 13px 18px;
  border-top:1px solid rgba(154,118,57,.5); border-bottom:1px solid rgba(154,118,57,.5);
  background:linear-gradient(180deg, rgba(200,163,91,.07), rgba(200,163,91,.02));
  text-align:center;
}
.page.sheet .quote-text{
  margin:0 !important;
  font-family:var(--serif); font-weight:600; font-size:16.5px; line-height:1.75; color:#1a1a1a;
  word-break:keep-all;
}
.page.sheet .quote-by{
  display:block; margin-top:7px;
  font-family:var(--serif); font-weight:500; font-size:13px; letter-spacing:.04em; color:var(--gold-ink);
}
.page.sheet .tip-box{
  margin:22px 0 0; padding:14px 16px 14px;
  border:1px solid rgba(20,40,44,.9); border-radius:8px;
  background:linear-gradient(160deg,#1b3439,#0e2226);
  color:#f1e3bd;
  box-shadow:0 12px 24px rgba(10,24,28,.18);
}
.tip-label{
  display:block; margin-bottom:5px;
  font-family:var(--serif); font-weight:700; font-size:12px; letter-spacing:.22em; color:#e2c686;
}
.page.sheet .tip-box p{ margin:0; font-size:15.5px; line-height:1.78; color:#f6ecd2; }

/* 상단 페이지 표시 = 목차 열기 버튼 */
.page-indicator{
  pointer-events:auto; cursor:pointer;
  -webkit-appearance:none; appearance:none;
  display:inline-flex; align-items:center; gap:6px; line-height:1.25;
}
.page-indicator::after{
  content:""; width:5px; height:5px; flex:none; margin-top:-3px;
  border-right:1.4px solid currentColor; border-bottom:1.4px solid currentColor;
  transform:rotate(45deg); opacity:.55;
}
.page-indicator:active{ transform:scale(.96); }
body:not(.unlocked) .page-indicator::after{ display:none; }
body.on-cover:not(.unlocked) .page-indicator{ cursor:default; }

/* 목차 오버레이 */
.toc{ position:absolute; inset:0; z-index:96; display:flex; flex-direction:column; }
.toc[hidden]{ display:none; }
.toc-backdrop{
  position:absolute; inset:0; background:rgba(4,10,12,.62);
  -webkit-backdrop-filter:blur(3px); backdrop-filter:blur(3px);
  animation:modalFade .2s ease both;
}
.toc-panel{
  position:relative; margin:calc(58px + env(safe-area-inset-top,0px)) 14px calc(16px + env(safe-area-inset-bottom,0px));
  flex:1; min-height:0; display:flex; flex-direction:column; overflow:hidden;
  background:#ffffff; border:1px solid rgba(154,118,57,.55); border-radius:10px;
  box-shadow:0 24px 60px rgba(0,0,0,.5), inset 0 0 0 3px #ffffff, inset 0 0 0 4px rgba(154,118,57,.14);
  animation:modalIn .22s cubic-bezier(.2,.8,.3,1) both;
}
.toc-head{
  flex:none; display:flex; align-items:center; justify-content:space-between; gap:10px;
  padding:13px 12px 12px 18px; border-bottom:1px solid rgba(154,118,57,.28);
  background:linear-gradient(160deg,#1b353a,#0b1c1f); color:#f0dba6;
}
.toc-head-title{ margin:0; font-family:var(--serif); font-weight:700; font-size:16.5px; letter-spacing:.12em; }
.toc-head-sub{ display:block; margin-top:2px; font-family:var(--serif); font-size:11px; letter-spacing:.04em; color:rgba(240,219,166,.72); }
.toc-close{
  flex:none; width:42px; height:42px; border-radius:50%; cursor:pointer;
  display:flex; align-items:center; justify-content:center;
  border:1px solid rgba(214,181,116,.5); background:rgba(240,219,166,.08); color:#f0dba6;
  -webkit-appearance:none; appearance:none;
}
.toc-close svg{ width:16px; height:16px; }
.toc-body{
  flex:1; min-height:0; overflow-y:auto; -webkit-overflow-scrolling:touch; overscroll-behavior:contain;
  padding:14px 14px 22px; background:#ffffff;
}
.toc-part{ margin-bottom:16px; }
.toc-part-head{
  display:flex; align-items:baseline; gap:8px;
  padding:4px 2px 8px; border-bottom:1px solid rgba(154,118,57,.35);
}
.toc-part-num{ flex:none; font-family:var(--serif); font-weight:700; font-size:13px; letter-spacing:.08em; color:var(--gold-ink); }
.toc-part-title{ flex:1; min-width:0; font-family:var(--serif); font-weight:700; font-size:14.5px; line-height:1.45; color:#1a1a1a; }
.toc-part-range{ flex:none; font-family:var(--serif); font-size:11.5px; color:#7a7a7a; }
.toc-items{ list-style:none; margin:4px 0 0; padding:0; }
.toc-item{
  display:flex; align-items:baseline; gap:10px; width:100%; padding:9px 4px; text-align:left;
  background:transparent; border:0; border-bottom:1px dashed rgba(26,26,26,.10); cursor:pointer;
  font-family:var(--serif); color:#2a2a2a; -webkit-appearance:none; appearance:none;
}
.toc-item:active{ background:rgba(200,163,91,.14); }
.toc-item-no{ flex:none; width:24px; text-align:right; font-size:13px; color:var(--gold-ink); font-variant-numeric:tabular-nums; }
.toc-item-title{ flex:1; min-width:0; font-size:14.5px; line-height:1.5; word-break:keep-all; }
.toc-item.is-current{ background:rgba(200,163,91,.18); border-radius:6px; }
.toc-item.is-current .toc-item-title{ font-weight:700; color:#1a1a1a; }
@media (prefers-reduced-motion:reduce){
  .toc-backdrop, .toc-panel{ animation:none; }
}
/* 스크롤한 본문이 상단 바 글자와 겹쳐 보이지 않도록 흰 본문 위 상단 바를 거의 불투명하게 */
body:not(.on-cover) .topbar::before{
  background:linear-gradient(to bottom, rgba(255,255,255,.995) 0%, rgba(255,255,255,.965) 68%, rgba(255,255,255,0) 100%);
}
"""
assert src.count("</style>") == 1
src = src.replace("</style>", EXTRA_CSS + "</style>")

# ------------------------------------------------------------------
# 2. 메타 설명
# ------------------------------------------------------------------
old_meta = '<meta name="description" content="부를 설계하는 법 — 제1강. 사업의 기초부터 배우기. 책장을 넘기며 읽는 온라인 책.">'
assert old_meta in src
src = src.replace(old_meta, '<meta name="description" content="부를 설계하는 법 — 제1강. 사업의 기초부터 배우기. 사업 꿀팁 15, 부자들의 조언 15, 역사 속 인물 14, 실전 테스트 10문제까지 담은 총 50쪽 온라인 책.">')

# ------------------------------------------------------------------
# 3. 상단 페이지 표시 -> 목차 버튼
# ------------------------------------------------------------------
old_ind = '<span class="page-indicator" id="indicator" aria-live="polite">표지</span>'
assert old_ind in src
src = src.replace(old_ind, '<button type="button" class="page-indicator" id="indicator" aria-live="polite" aria-label="쪽수 표시 — 누르면 목차가 열립니다">표지</button>')

# ------------------------------------------------------------------
# 4. 기존 1~5쪽 헤더 태그 갱신
# ------------------------------------------------------------------
P1_TOC = {
    1: "머리말 · 1교시 사업이란 무엇인가?",
    2: "2교시 반드시 알아야 할 경제 용어 9개",
    3: "2교시 실전 예시 — 시계 한 개 판매 계산",
    4: "3교시 사업의 종류",
    5: "4교시 사업에서 가장 중요한 5가지",
}
for n, toc in P1_TOC.items():
    old = '<section class="page sheet" id="page-%d" data-label="%d / 6"' % (n, n)
    assert old in src, old
    new = '<section class="page sheet" id="page-%d" data-label="%d / 50" data-part="p1" data-toc="%s"' % (n, n, toc)
    src = src.replace(old, new)

# ------------------------------------------------------------------
# 5. 기존 마지막 쪽(page-6) -> 50쪽 실전 테스트로 변환
# ------------------------------------------------------------------
m = re.search(r'<section class="page sheet" id="page-6".*?</section>\n', src, re.S)
assert m
p50 = m.group(0)

old_open = '<section class="page sheet" id="page-6" data-label="마지막 장" aria-label="5교시 사업가 실전 테스트">'
assert old_open in p50
p50 = p50.replace(old_open, '<section class="page sheet" id="page-50" data-label="50 / 50" data-part="p5" data-toc="5교시 · 종합 사업가 실전 테스트 (10문제)" aria-label="5교시 종합 사업가 실전 테스트">')

# 부 표지 띠를 테스트 쪽 머리 위에 추가
head_marker = '<header class="lesson-head">\n          <span class="lesson-no">5교시.</span>'
assert head_marker in p50
p50 = p50.replace(head_marker, '<div class="part-banner"><span class="part-banner-name">제5부</span><span class="part-banner-title">5교시 · 종합 사업가 실전 테스트 10문제</span></div>\n        ' + head_marker)

assert '<span class="badge">4문제</span>' in p50
p50 = p50.replace('<span class="badge">4문제</span>', '<span class="badge">10문제</span>')

old_sub = '<p class="quiz-sub">오늘 배운 내용을 바탕으로<br>시험을 풀어보겠습니다.</p>'
assert old_sub in p50
p50 = p50.replace(old_sub, '<p class="quiz-sub">지금까지 배운 내용을 바탕으로<br>실전 테스트 10문제를 풀어보겠습니다.</p>')

# 정적 4문제 목록 -> JS 렌더링용 빈 목록
m2 = re.search(r'<ol class="quiz-list">.*?</ol>', p50, re.S)
assert m2
p50 = p50.replace(m2.group(0), '<ol class="quiz-list" id="quizList"></ol>')

assert '<span class="score-total">/ 4점</span>' in p50
p50 = p50.replace('<span class="score-total">/ 4점</span>', '<span class="score-total">/ 10점</span>')

assert '<footer class="folio" aria-label="6쪽">6</footer>' in p50
p50 = p50.replace('<footer class="folio" aria-label="6쪽">6</footer>', '<footer class="folio" aria-label="50쪽">50</footer>')

# ------------------------------------------------------------------
# 6. 6~49쪽 HTML 생성
# ------------------------------------------------------------------
ORNAMENT = ('<div class="ornament-rule" aria-hidden="true">'
            '<span></span>'
            '<svg viewBox="0 0 24 12" fill="none" stroke="currentColor" stroke-width="1"><path d="M12 1.2 L18 6 L12 10.8 L6 6 Z"/><circle cx="12" cy="6" r="1.3" fill="currentColor" stroke="none"/></svg>'
            '<span></span>'
            '</div>')


def render_blocks(blocks):
    out = []
    for kind, val in blocks:
        if kind == "p":
            out.append("        <p>%s</p>" % val)
        elif kind == "h":
            out.append('        <h3 class="sub-title">%s</h3>' % val)
        elif kind == "ul":
            out.append('        <ul class="points">')
            for it in val:
                out.append("          <li>%s</li>" % it)
            out.append('        </ul>')
        elif kind == "quote":
            text, by = val
            out.append('        <blockquote class="quote-box"><p class="quote-text">“%s”</p><span class="quote-by">— %s</span></blockquote>' % (text, by))
        elif kind == "example":
            out.append('        <div class="example-box"><span class="example-label">실전 예시</span><p>%s</p></div>' % val)
        elif kind == "callout":
            out.append('        <div class="callout"><p>%s</p></div>' % val)
        else:
            raise ValueError(kind)
    return "\n".join(out)


def render_page(p):
    banner = ""
    if p.get("banner"):
        bname, btitle = p["banner"]
        banner = ('\n        <div class="part-banner"><span class="part-banner-name">%s</span>'
                  '<span class="part-banner-title">%s</span></div>' % (bname, btitle))
    body = render_blocks(p["blocks"])
    tip = ('\n        <div class="tip-box"><span class="tip-label">한 줄 실행 팁</span><p>%s</p></div>' % p["tip"]) if p.get("tip") else ""
    return (
        '    <!-- ===== %d쪽 · %s ===== -->\n'
        '    <section class="page sheet" id="page-%d" data-label="%d / 50" data-part="%s" data-toc="%s" aria-label="%d쪽 · %s">\n'
        '      <div class="page-content">%s\n'
        '        <header class="lesson-head">\n'
        '          <span class="lesson-no">%s</span>\n'
        '          <h2 class="lesson-title">%s</h2>\n'
        '        </header>\n'
        '        %s\n'
        '        <p class="lead">%s</p>\n'
        '%s%s\n'
        '        <footer class="folio" aria-label="%d쪽">%d</footer>\n'
        '      </div>\n'
        '    </section>\n'
    ) % (
        p["no"], p["title"], p["no"], p["no"], p["part"], p["toc"], p["no"], p["title"],
        banner,
        p["kicker"], p["title"], ORNAMENT, p["lead"],
        body, tip,
        p["no"], p["no"],
    )


generated = "\n".join(render_page(p) for p in PAGES) + "\n\n"
src = src.replace(m.group(0), generated + p50)

# ------------------------------------------------------------------
# 7. 스크립트 갱신
# ------------------------------------------------------------------
def rep(old, new, count=1):
    global src
    assert src.count(old) == count, (src.count(old), old[:80])
    src = src.replace(old, new)


# 7-1) BOOK_PARTS 정의 추가 (책장 넘기기 변수부)
rep(
    "  var FLIP_MS = 780;\n  var pages = $$('.page');",
    "  var FLIP_MS = 780;\n" +
    "  var BOOK_PARTS = [\n" +
    "    { id: 'p1', num: '제1부', title: '사업의 기초부터 배우기', range: '1–5쪽' },\n" +
    "    { id: 'p2', num: '제2부', title: '실전 사업가를 위한 핵심 꿀팁 15가지', range: '6–20쪽' },\n" +
    "    { id: 'p3', num: '제3부', title: '세계적인 부자들의 조언 15가지', range: '21–35쪽' },\n" +
    "    { id: 'p4', num: '제4부', title: '역사로 남은 인물들의 동기부여 14가지', range: '36–49쪽' },\n" +
    "    { id: 'p5', num: '제5부', title: '5교시 · 종합 사업가 실전 테스트', range: '50쪽' }\n" +
    "  ];\n" +
    "  var pages = $$('.page');",
)

# 7-2) 잠금 상태 표시용 body 클래스
rep(
    "  function updateChrome(){\n    var last = pages.length - 1;",
    "  function updateChrome(){\n    var last = pages.length - 1;\n    document.body.classList.toggle('unlocked', isUnlocked());",
)

# 7-3) 목차 코드 삽입 + 목차 클릭 핸들러
TOC_JS = r"""
  /* ============================================================
     목차 — 상단 페이지 표시(N / 50)를 누르면 열림 (잠금 해제 후에만)
     ============================================================ */
  var tocEl = $('#toc');
  var tocList = $('#tocList');
  var tocClose = $('#tocClose');
  var tocBackdrop = $('#tocBackdrop');
  var tocOpen = false;

  function buildToc(){
    var html = '';
    BOOK_PARTS.forEach(function(part){
      var items = [];
      for (var i = 1; i < pages.length; i++){
        if (pages[i].getAttribute('data-part') === part.id) items.push(i);
      }
      if (!items.length) return;
      html += '<div class="toc-part">' +
        '<div class="toc-part-head">' +
          '<span class="toc-part-num">' + part.num + '</span>' +
          '<span class="toc-part-title">' + part.title + '</span>' +
          '<span class="toc-part-range">' + part.range + '</span>' +
        '</div><ul class="toc-items">';
      items.forEach(function(idx){
        html += '<li><button type="button" class="toc-item" data-jump="' + idx + '">' +
          '<span class="toc-item-no">' + idx + '</span>' +
          '<span class="toc-item-title">' + (pages[idx].getAttribute('data-toc') || '') + '</span>' +
        '</button></li>';
      });
      html += '</ul></div>';
    });
    tocList.innerHTML = html;
  }

  function openToc(){
    if (!isUnlocked() || flipping) return;
    tocOpen = true;
    tocEl.hidden = false;
    $$('.toc-item', tocList).forEach(function(b){
      b.classList.toggle('is-current', parseInt(b.getAttribute('data-jump'), 10) === index);
    });
    tocList.scrollTop = 0;
    setTimeout(function(){
      var cur = $('.toc-item.is-current', tocList);
      if (cur && cur.scrollIntoView) cur.scrollIntoView({ block: 'center' });
    }, 40);
  }
  function closeToc(){
    tocOpen = false;
    tocEl.hidden = true;
  }
  function jumpTo(target){
    if (flipping) return;
    if (!isUnlocked()) return;
    if (isNaN(target) || target < 1 || target >= pages.length) return;
    closeToc();
    pages.forEach(function(p){ p.classList.remove('active', 'under', 'flip-next', 'flip-prev'); });
    var pg = pages[target];
    pg.classList.add('active');
    try { pg.scrollTop = 0; } catch(e){}
    index = target;
    updateChrome();
    savePage();
  }

  tocList.addEventListener('click', function(e){
    var btn = e.target && e.target.closest ? e.target.closest('.toc-item') : null;
    if (!btn) return;
    jumpTo(parseInt(btn.getAttribute('data-jump'), 10));
  });
  tocBackdrop.addEventListener('click', closeToc);
  tocClose.addEventListener('click', closeToc);
  indicator.addEventListener('click', function(){
    if (tocOpen) closeToc(); else openToc();
  });
  buildToc();

  document.addEventListener('keydown', function(e){"""
rep(
    "  btnNext.addEventListener('click', flipNext);\n  btnPrev.addEventListener('click', flipPrev);\n\n  document.addEventListener('keydown', function(e){",
    "  btnNext.addEventListener('click', flipNext);\n  btnPrev.addEventListener('click', flipPrev);\n" + TOC_JS,
)

# 7-4) 키보드 ESC로 목차 닫기
rep(
    "    if (!pwModal.hidden || !reviewModal.hidden || adminOpen) {\n      if (e.key === 'Escape') {\n        if (!pwModal.hidden) closePwModal();\n        else if (!reviewModal.hidden) closeReviewModal();\n      }\n      return;\n    }",
    "    if (!pwModal.hidden || !reviewModal.hidden || adminOpen || tocOpen) {\n      if (e.key === 'Escape') {\n        if (!pwModal.hidden) closePwModal();\n        else if (!reviewModal.hidden) closeReviewModal();\n        else if (tocOpen) closeToc();\n      }\n      return;\n    }",
)

# 7-5) page-6 참조 -> page-50
rep("  var page6 = $('#page-6');", "  var page50 = $('#page-50');")

# 7-6) QUIZ 배열 교체
quiz_js = "  var QUIZ = " + json.dumps(QUIZ, ensure_ascii=False, indent=2).replace("\n", "\n  ") + ";\n"
new_src, nsub = re.subn(r"  var QUIZ = \[.*?\n  \];\n", lambda _m: quiz_js, src, count=1, flags=re.S)
assert nsub == 1
src = new_src

# 7-7) answers 초기화
rep(
    "  var answers = { q1: null, q2: null, q3: null, q4: null };",
    "  var answers = {};\n  QUIZ.forEach(function(q){ answers[q.id] = null; });",
)

# 7-8) 점수 리셋 표시 + 문제 목록 렌더러
rep(
    "  var quizHint = $('#quizHint');\n  var page50 = $('#page-50');",
    "  var quizHint = $('#quizHint');\n  var page50 = $('#page-50');\n" +
    "  var scoreTotalEl = $('.score-total');\n" +
    "  if (scoreTotalEl) scoreTotalEl.textContent = '/ ' + QUIZ.length + '점';\n" +
    "  var badgeEl = $('.quiz-sheet-head .badge');\n" +
    "  if (badgeEl) badgeEl.textContent = QUIZ.length + '문제';\n" +
    "\n" +
    "  /* 문제 목록(10문제)을 데이터에서 렌더링 */\n" +
    "  function renderQuizList(){\n" +
    "    var ol = $('#quizList');\n" +
    "    if (!ol) return;\n" +
    "    ol.innerHTML = '';\n" +
    "    QUIZ.forEach(function(q, i){\n" +
    "      var li = document.createElement('li');\n" +
    "      li.className = 'q';\n" +
    "      li.setAttribute('data-q', q.id);\n" +
    "      var title = document.createElement('p');\n" +
    "      title.className = 'q-title';\n" +
    "      title.textContent = '문제 ' + (i + 1) + '. ' + q.title;\n" +
    "      li.appendChild(title);\n" +
    "      var opts = document.createElement('div');\n" +
    "      opts.className = 'opts';\n" +
    "      opts.setAttribute('role', 'radiogroup');\n" +
    "      opts.setAttribute('aria-label', '문제 ' + (i + 1) + ' 보기');\n" +
    "      q.opts.forEach(function(text, oi){\n" +
    "        var btn = document.createElement('button');\n" +
    "        btn.type = 'button';\n" +
    "        btn.className = 'opt';\n" +
    "        btn.setAttribute('role', 'radio');\n" +
    "        btn.setAttribute('aria-checked', 'false');\n" +
    "        btn.setAttribute('data-opt', String(oi));\n" +
    "        var mark = document.createElement('span');\n" +
    "        mark.className = 'opt-mark';\n" +
    "        mark.setAttribute('aria-hidden', 'true');\n" +
    "        var tx = document.createElement('span');\n" +
    "        tx.textContent = text;\n" +
    "        btn.appendChild(mark);\n" +
    "        btn.appendChild(tx);\n" +
    "        opts.appendChild(btn);\n" +
    "      });\n" +
    "      li.appendChild(opts);\n" +
    "      var fb = document.createElement('div');\n" +
    "      fb.className = 'fb';\n" +
    "      fb.hidden = true;\n" +
    "      li.appendChild(fb);\n" +
    "      ol.appendChild(li);\n" +
    "    });\n" +
    "  }\n" +
    "  renderQuizList();\n",
)

# 7-9) scoreMessage 10점 기준
new_src, nsub = re.subn(
    r"  function scoreMessage\(score\)\{.*?\n  \}\n",
    lambda _m: (
        "  function scoreMessage(score, total){\n"
        "    var t = total || QUIZ.length;\n"
        "    var rate = score / t;\n"
        "    if (score === t) return '완벽합니다! 사업의 기초부터 실전 감각까지 확실히 이해하셨네요.';\n"
        "    if (rate >= 0.8) return '훌륭합니다. 거의 다 이해하셨네요. 틀린 문제의 해설만 한 번 더 읽어보세요.';\n"
        "    if (rate >= 0.6) return '좋습니다. 핵심은 잡으셨어요. 해설을 읽고 다시 한 번 풀어보세요.';\n"
        "    if (rate >= 0.4) return '괜찮습니다. 해설을 천천히 읽고 다시 도전해 보세요.';\n"
        "    return '처음이면 누구나 그래요. 해설을 읽고 다시 한 번 풀어보세요.';\n"
        "  }\n"
    ),
    src, count=1, flags=re.S,
)
assert nsub == 1
src = new_src

# 7-10) 관리자: 저장된 total 읽기
rep(
    "              score: (v.score === null || v.score === undefined || v.score === '') ? null : Number(v.score),\n              createdAt: v.createdAt ? String(v.createdAt) : '',",
    "              score: (v.score === null || v.score === undefined || v.score === '') ? null : Number(v.score),\n              total: (v.total === null || v.total === undefined || v.total === '') ? null : Number(v.total),\n              createdAt: v.createdAt ? String(v.createdAt) : '',",
)

# 7-11) 관리자: score / total 표시 (저장된 total 없으면 이전 4문제 리뷰로 구분)
rep(
    "      score.textContent = (rv.score === null || rv.score === undefined || isNaN(rv.score)) ? '점수 없음' : rv.score + ' / 4점';",
    "      var totalQ = (rv.total !== null && rv.total !== undefined && !isNaN(rv.total) && rv.total > 0) ? rv.total : 4;\n" +
    "      score.textContent = (rv.score === null || rv.score === undefined || isNaN(rv.score)) ? '점수 없음' : rv.score + ' / ' + totalQ + '점';",
)

# 7-11b) 오래된 4문제 응시 상태가 10문제 화면에 섞이지 않도록 저장 키 버전을 올림
rep("  var PREFIX = 'wealthbook.v1.';", "  var PREFIX = 'wealthbook.v2.';")

# 7-12) 리뷰 전송 payload에 total 포함
rep(
    "    var payload = {\n      text: text,\n      author: author,\n      score: score,\n      createdAt: new Date().toISOString(),\n      createdAtMs: Date.now()\n    };",
    "    var payload = {\n      text: text,\n      author: author,\n      score: score,\n      total: QUIZ.length,\n      createdAt: new Date().toISOString(),\n      createdAtMs: Date.now()\n    };",
)

# ------------------------------------------------------------------
# 8. 목차 마크업 삽입 (비밀번호 모달 앞)
# ------------------------------------------------------------------
TOC_HTML = """  <!-- 목차 (잠금 해제 후 상단 쪽수를 누르면 열림) -->
  <div class="toc" id="toc" hidden role="dialog" aria-modal="true" aria-labelledby="tocTitle">
    <div class="toc-backdrop" id="tocBackdrop"></div>
    <div class="toc-panel" role="document">
      <div class="toc-head">
        <div>
          <h2 class="toc-head-title" id="tocTitle">목차</h2>
          <span class="toc-head-sub">부를 설계하는 법 · 전체 50쪽</span>
        </div>
        <button type="button" class="toc-close" id="tocClose" aria-label="목차 닫기">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" aria-hidden="true"><path d="M6 6l12 12M18 6L6 18"/></svg>
        </button>
      </div>
      <div class="toc-body" id="tocList"></div>
    </div>
  </div>

"""
rep("  <!-- 비밀번호 입력 모달 -->", TOC_HTML + "  <!-- 비밀번호 입력 모달 -->")

# ------------------------------------------------------------------
# 9. 저장 & 기본 검증
# ------------------------------------------------------------------
os.makedirs(os.path.dirname(OUT), exist_ok=True)
with open(OUT, "w", encoding="utf-8") as f:
    f.write(src)

print("written:", OUT, len(src), "chars")
secs = re.findall(r'<section class="page sheet" id="page-(\d+)"', src)
print("sheet pages:", len(secs), secs[:3], "...", secs[-3:])
assert len(secs) == 50 and secs == [str(i) for i in range(1, 51)]
labels = re.findall(r'data-label="([^"]+)"', src)
print("labels:", labels[:3], labels[-3:], "count:", len(labels))
assert labels[0] == "표지" and labels[1] == "1 / 50" and labels[-1] == "50 / 50"
assert len(labels) == 51
print("toc items:", len(re.findall(r'data-toc="', src)))
