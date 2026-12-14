/* =========================================================================
   RAID SHOP®  —  app.js
   Static storefront (GitHub Pages). Orders / inquiries / limited drops are
   kept in the browser's localStorage.
   ========================================================================= */
(function () {
  'use strict';

  var D = window.RS_DATA || { brands: [], products: [] };
  var ADMIN_PW = '@123445678';
  var K = {
    cart: 'raidshop.cart.v1',
    orders: 'raidshop.orders.v1',
    inq: 'raidshop.inquiries.v1',
    limited: 'raidshop.limited.v1',
    seq: 'raidshop.seq.v1'
  };

  /* ------------------------------------------------------------ helpers */
  function $(sel, root) { return (root || document).querySelector(sel); }
  function $$(sel, root) { return Array.prototype.slice.call((root || document).querySelectorAll(sel)); }
  function esc(s) {
    return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  }
  function won(n) { return Number(n || 0).toLocaleString('ko-KR') + '원'; }
  function pad(n, w) { var s = String(n); while (s.length < w) s = '0' + s; return s; }
  function load(key, fb) {
    try { var v = JSON.parse(localStorage.getItem(key)); return v == null ? fb : v; } catch (e) { return fb; }
  }
  function save(key, val) {
    try { localStorage.setItem(key, JSON.stringify(val)); return true; }
    catch (e) { toast('저장 공간이 부족해 저장하지 못했어요.'); return false; }
  }
  function nowStamp() {
    var d = new Date();
    return d.getFullYear() + '-' + pad(d.getMonth() + 1, 2) + '-' + pad(d.getDate(), 2) + ' ' +
      pad(d.getHours(), 2) + ':' + pad(d.getMinutes(), 2);
  }
  function nextSeq() {
    var n = load(K.seq, 0) + 1;
    save(K.seq, n);
    return n;
  }
  function newNo(prefix) {
    var d = new Date();
    return prefix + pad(d.getFullYear() % 100, 2) + pad(d.getMonth() + 1, 2) + pad(d.getDate(), 2) + '-' + pad(nextSeq(), 4);
  }

  /* ------------------------------------------------------------ firebase
     Realtime Database over REST. localStorage stays as the offline cache. */
  var FB = 'https://raidshop-store-default-rtdb.firebaseio.com';
  var STATUSES = ['접수', '입금확인', '배송중', '완료', '취소'];
  var sync = { state: 'idle', at: '', err: '' };

  function fbUrl(path) { return FB + '/' + path + '.json'; }
  function fbReq(path, method, body) {
    var m = method || 'GET';
    var opts = { method: m, cache: 'no-store' };
    if (body !== undefined) {
      opts.headers = { 'Content-Type': 'application/json' };
      opts.body = JSON.stringify(body);
    }
    var url = fbUrl(path);
    if (m === 'GET') url += '?ts=' + Date.now();
    return fetch(url, opts).then(function (r) {
      if (!r.ok) throw new Error('HTTP ' + r.status);
      var t = r.text();
      return t;
    }).then(function (t) { return t ? JSON.parse(t) : null; });
  }
  function setSync(state, msg) {
    sync.state = state; sync.at = nowStamp(); sync.err = msg || '';
    var el = document.getElementById('sync-state');
    if (el) el.innerHTML = syncLabel();
  }
  function syncLabel() {
    if (sync.state === 'ok') return '<span class="sync-dot is-ok"></span>서버 동기화됨 <span class="dim">' + esc(sync.at) + '</span>';
    if (sync.state === 'saving') return '<span class="sync-dot is-saving"></span>서버에 저장 중…';
    if (sync.state === 'error') return '<span class="sync-dot is-err"></span>서버 연결 실패 · 이 브라우저에만 저장됩니다';
    return '<span class="sync-dot"></span>서버 연결 대기';
  }
  function toList(obj, key) {
    if (!obj) return [];
    if (Array.isArray(obj)) return obj;
    return Object.keys(obj).map(function (k) {
      var v = obj[k];
      if (!v || typeof v !== 'object') return null;
      if (!v.id) v.id = k;
      return v;
    }).filter(Boolean);
  }
  function byNewest(a, b) { return String(b.at || '').localeCompare(String(a.at || '')); }

  function pushOrder(order) {
    setSync('saving');
    return fbReq('orders/' + encodeURIComponent(order.id || order.no), 'PUT', order)
      .then(function () { setSync('ok'); markSynced('orders', order.id || order.no, true); })
      .catch(function (e) { setSync('error', e.message); markSynced('orders', order.id || order.no, false); });
  }
  function pushInquiry(q) {
    setSync('saving');
    return fbReq('inquiries/' + encodeURIComponent(q.id || q.no), 'PUT', q)
      .then(function () { setSync('ok'); markSynced('inquiries', q.id || q.no, true); })
      .catch(function (e) { setSync('error', e.message); });
  }
  function patchOrder(id, data) {
    setSync('saving');
    return fbReq('orders/' + encodeURIComponent(id), 'PATCH', data)
      .then(function () { setSync('ok'); })
      .catch(function (e) { setSync('error', e.message); toast('서버 반영 실패 · 이 브라우저에만 저장했어요'); });
  }
  function patchInquiry(id, data) {
    setSync('saving');
    return fbReq('inquiries/' + encodeURIComponent(id), 'PATCH', data)
      .then(function () { setSync('ok'); })
      .catch(function (e) { setSync('error', e.message); toast('서버 반영 실패 · 이 브라우저에만 저장했어요'); });
  }
  function delRemote(path) {
    setSync('saving');
    return fbReq(path, 'DELETE')
      .then(function () { setSync('ok'); })
      .catch(function (e) { setSync('error', e.message); toast('서버 삭제 실패 · 이 브라우저에서만 지웠어요'); });
  }
  function markSynced(kind, id, ok) {
    if (kind !== 'orders') return;
    var oo = orders.filter(function (x) { return (x.id || x.no) === id; })[0];
    if (oo) { oo.synced = ok; if (ok) delete oo.syncError; persist(); }
  }

  function loadLimitedRemote(silent) {
    return fbReq('limitedProducts', 'GET').then(function (obj) {
      var arr = toList(obj, 'id').filter(function (p) { return p.name && p.price; });
      arr.sort(function (a, b) { return (b.createdAt || 0) - (a.createdAt || 0); });
      var remoteIds = {};
      arr.forEach(function (p) { remoteIds[p.id] = 1; });
      var keepLocal = limited.filter(function (p) {
        return String(p.id).indexOf('limited-') === 0 && !remoteIds[p.id] && p.pending;
      });
      limited = arr.concat(keepLocal);
      persist();
      setSync('ok');
      var r = parseHash();
      if (!silent && (r.name === 'home' || r.name === 'limited') && $('#modal').hidden) render();
    }).catch(function (e) { setSync('error', e.message); });
  }
  function loadOrdersRemote() {
    return fbReq('orders', 'GET').then(function (obj) {
      var arr = toList(obj, 'id').map(function (o) { if (!o.no) o.no = o.id; return o; });
      var remote = {};
      arr.forEach(function (o) { remote[o.id || o.no] = 1; });
      var pending = orders.filter(function (o) { return !remote[o.id || o.no] && o.synced === false; });
      orders = arr.sort(byNewest).concat(pending);
      persist(); setSync('ok');
    }).catch(function (e) { setSync('error', e.message); });
  }
  function loadInquiriesRemote() {
    return fbReq('inquiries', 'GET').then(function (obj) {
      var arr = toList(obj, 'id').map(function (q) { if (!q.no) q.no = q.id; return q; });
      var remote = {};
      arr.forEach(function (q) { remote[q.id || q.no] = 1; });
      var pending = inquiries.filter(function (q) { return !remote[q.id || q.no] && q.synced === false; });
      inquiries = arr.sort(byNewest).concat(pending);
      persist(); setSync('ok');
    }).catch(function (e) { setSync('error', e.message); });
  }
  function refreshAdmin() {
    var btn = document.querySelector('[data-refresh-admin]');
    if (btn) { btn.disabled = true; btn.textContent = '불러오는 중…'; }
    return Promise.all([loadOrdersRemote(), loadInquiriesRemote(), loadLimitedRemote(true)])
      .then(function () { if (btn) { btn.disabled = false; btn.textContent = '↻ 새로고침'; } render(); toast('서버에서 최신 내역을 불러왔어요'); });
  }
  var toastTimer = null;
  function toast(msg) {
    var t = $('#toast');
    t.textContent = msg;
    t.classList.add('is-on');
    clearTimeout(toastTimer);
    toastTimer = setTimeout(function () { t.classList.remove('is-on'); }, 2200);
  }
  function copyText(text) {
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(text).then(function () { toast('복사했어요'); },
        function () { fallbackCopy(text); });
    } else { fallbackCopy(text); }
  }
  function fallbackCopy(text) {
    var ta = document.createElement('textarea');
    ta.value = text; ta.style.position = 'fixed'; ta.style.opacity = '0';
    document.body.appendChild(ta); ta.select();
    try { document.execCommand('copy'); toast('복사했어요'); } catch (e) { toast('복사에 실패했어요'); }
    document.body.removeChild(ta);
  }

  /* ------------------------------------------------------------ brand marks */
  function markBape() {
    return '<svg class="logo-bape" viewBox="0 0 120 124" aria-label="BAPE">' +
      '<g fill="currentColor">' +
      '<ellipse cx="60" cy="58" rx="42" ry="46"/>' +
      '<circle cx="9" cy="50" r="15"/><circle cx="111" cy="50" r="15"/>' +
      '</g>' +
      '<g fill="#101013">' +
      '<rect x="26" y="39" width="68" height="4.5" rx="2.2"/>' +
      '<ellipse cx="42" cy="52" rx="7.6" ry="5" transform="rotate(-8 42 52)"/>' +
      '<ellipse cx="78" cy="52" rx="7.6" ry="5" transform="rotate(8 78 52)"/>' +
      '<path d="M51 63 q9 -5 18 0 q-3 8 -9 8 q-6 0 -9 -8 z"/>' +
      '<path d="M37 77 h46 a5 5 0 0 1 5 5 v1 a5 5 0 0 1 -5 5 h-46 a5 5 0 0 1 -5 -5 v-1 a5 5 0 0 1 5 -5 z"/>' +
      '<rect x="38" y="79.5" width="44" height="7" rx="1.5" fill="currentColor"/>' +
      '<path d="M44 79.5 v7 M50 79.5 v7 M56 79.5 v7 M62 79.5 v7 M68 79.5 v7 M74 79.5 v7" stroke="#101013" stroke-width="1.9"/>' +
      '<path d="M42 101 q18 7 36 0" stroke="#101013" stroke-width="3" fill="none" stroke-linecap="round"/>' +
      '</g></svg>';
  }
  function markDenim() {
    var bolls = '';
    for (var i = 0; i < 10; i++) {
      bolls += '<g transform="rotate(' + (i * 36) + ' 60 60)">' +
        '<circle cx="60" cy="8" r="6.2"/><circle cx="60" cy="19" r="6.2"/>' +
        '<circle cx="54.2" cy="13.5" r="6.2"/><circle cx="65.8" cy="13.5" r="6.2"/>' +
        '<path d="M60 24 V37" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" fill="none"/>' +
        '<path d="M60 32 q-8 -1 -10 -8 q8 0 10 8 z"/>' +
        '<path d="M60 32 q8 -1 10 -8 q-8 0 -10 8 z"/>' +
        '</g>';
    }
    return '<svg class="logo-dt" viewBox="0 0 120 120" aria-label="Denim Tears">' +
      '<g fill="currentColor">' + bolls + '</g>' +
      '<circle cx="60" cy="60" r="26" fill="none" stroke="currentColor" stroke-width="1.4" opacity=".35"/>' +
      '</svg>';
  }
  function markChrome() {
    return '<svg class="logo-ch" viewBox="0 0 260 100" aria-label="Chrome Hearts">' +
      '<g fill="currentColor" font-family="UnifrakturMaguntia, &quot;Times New Roman&quot;, serif" text-anchor="middle">' +
      '<text x="130" y="42" font-size="37" textLength="228" lengthAdjust="spacingAndGlyphs">CHROME</text>' +
      '<text x="130" y="82" font-size="37" textLength="228" lengthAdjust="spacingAndGlyphs">HEARTS</text>' +
      '</g>' +
      '<g stroke="currentColor" stroke-width="1.8" fill="none" opacity=".9">' +
      '<path d="M9 30 v14 M2 37 h14"/><path d="M251 30 v14 M244 37 h14"/>' +
      '<path d="M12 68 l7 -7 M248 68 l-7 -7"/>' +
      '</g></svg>';
  }
  function markThom() {
    return '<svg class="logo-tb" viewBox="0 0 210 78" aria-label="Thom Browne">' +
      '<g fill="currentColor" font-family="Helvetica Neue, Arial, sans-serif" font-weight="700" text-anchor="middle">' +
      '<text x="105" y="27" font-size="23" textLength="196" lengthAdjust="spacingAndGlyphs">THOM BROWNE</text>' +
      '<text x="105" y="41" font-size="7" textLength="96" lengthAdjust="spacingAndGlyphs" opacity=".7">NEW YORK</text>' +
      '</g>' +
      '<g fill="currentColor">' +
      '<rect x="65" y="52" width="80" height="4"/>' +
      '<rect x="65" y="60" width="80" height="4"/>' +
      '<rect x="65" y="68" width="80" height="4"/>' +
      '</g></svg>';
  }
  var MARKS = { bape: markBape, denimtears: markDenim, chromehearts: markChrome, thombrowne: markThom };
  function mark(brandId, small) {
    var f = MARKS[brandId];
    return f ? f() : '';
  }

  /* ------------------------------------------------------------ state */
  var cart = load(K.cart, []);
  var orders = normalize(load(K.orders, []));
  var inquiries = normalize(load(K.inq, []));
  var limited = normalize(load(K.limited, []));

  function normalize(list) {
    return (Array.isArray(list) ? list : []).map(function (x) {
      if (!x.id) x.id = x.no || ('local-' + Math.random().toString(36).slice(2, 9));
      return x;
    });
  }
  var adminTab = 'orders';
  var orderFilter = '전체';
  var inqFilter = '전체';
  var isAdmin = sessionStorage.getItem('rs.admin') === '1';

  function persist() {
    save(K.cart, cart); save(K.orders, orders); save(K.inq, inquiries); save(K.limited, limited);
  }
  function allProducts() { return D.products.concat(limited); }
  function findProduct(id) {
    var p = D.products.filter(function (x) { return x.id === id; })[0];
    return p || limited.filter(function (x) { return x.id === id; })[0] || null;
  }
  function brandOf(p) {
    return D.brands.filter(function (b) { return b.id === p.brand; })[0] ||
      { id: p.brand, name: p.brandLabel || 'LIMITED', kr: '한정판', subs: [] };
  }
  function subOf(p) {
    var b = brandOf(p);
    return (b.subs || []).filter(function (s) { return s.id === p.sub; })[0] || null;
  }

  /* ------------------------------------------------------------ cart */
  function cartCount() { return cart.reduce(function (n, i) { return n + i.qty; }, 0); }
  function cartTotal() { return cart.reduce(function (n, i) { return n + i.price * i.qty; }, 0); }
  function addToCart(id, size, qty) {
    var p = findProduct(id);
    if (!p) return;
    if (!size) { toast('사이즈를 선택해 주세요'); return; }
    var key = id + '|' + size;
    var hit = cart.filter(function (i) { return i.key === key; })[0];
    if (hit) { hit.qty = Math.min(99, hit.qty + (qty || 1)); }
    else {
      cart.push({
        key: key, id: id, name: p.name, brand: brandOf(p).name, sub: (subOf(p) || {}).name || '',
        img: p.img, price: p.price, size: size, qty: qty || 1
      });
    }
    persist(); syncCart();
    toast(p.name + ' · ' + size + ' 장바구니에 담았어요');
  }

  function syncCart() {
    var n = cartCount();
    var badge = $('#cart-count');
    badge.textContent = n;
    badge.dataset.empty = n === 0 ? '1' : '0';
    $('#cart-drawer-count').textContent = n ? '(' + n + ')' : '';
    renderCartDrawer();
  }

  function renderCartDrawer() {
    var body = $('#cart-body'), foot = $('#cart-foot');
    if (!cart.length) {
      body.innerHTML = '<div class="empty" style="padding:40px 16px"><b>장바구니가 비어 있어요</b>원하는 색상을 골라 담아 주세요.</div>';
      foot.innerHTML = '<a class="btn btn--block" href="#/">상품 보러 가기</a>';
      return;
    }
    body.innerHTML = cart.map(function (i) {
      return '<div class="citem" data-key="' + esc(i.key) + '">' +
        '<div class="citem__img"><img src="' + esc(i.img) + '" alt="' + esc(i.name) + '" loading="lazy"></div>' +
        '<div class="citem__main">' +
        '<p class="citem__name">' + esc(i.name) + '</p>' +
        '<p class="citem__opt">' + esc(i.brand) + (i.sub ? ' · ' + esc(i.sub) : '') + ' · ' + esc(i.size) + '</p>' +
        '<div class="citem__row">' +
        '<div class="qty"><button type="button" data-qty="-1" aria-label="수량 줄이기">−</button><span>' + i.qty + '</span><button type="button" data-qty="1" aria-label="수량 늘리기">+</button></div>' +
        '<span class="citem__price">' + won(i.price * i.qty) + '</span>' +
        '</div>' +
        '<div class="citem__row"><button type="button" class="citem__del" data-del>삭제</button></div>' +
        '</div></div>';
    }).join('');
    foot.innerHTML = '<div class="drawer__sum"><span>상품 합계</span><b>' + won(cartTotal()) + '</b></div>' +
      '<a class="btn btn--acid btn--block btn--lg" href="#/checkout" data-close-drawer>주문하기</a>' +
      '<p class="field__hint" style="margin-top:10px">배송비는 주문 확인 후 안내드립니다.</p>';
  }

  /* ------------------------------------------------------------ drawer & modal */
  function openDrawer() {
    $('#cart-drawer').classList.add('is-open');
    $('#cart-drawer').setAttribute('aria-hidden', 'false');
    $('#scrim').hidden = false;
    requestAnimationFrame(function () { $('#scrim').classList.add('is-on'); });
    document.body.classList.add('no-scroll');
  }
  function closeDrawer() {
    $('#cart-drawer').classList.remove('is-open');
    $('#cart-drawer').setAttribute('aria-hidden', 'true');
    $('#scrim').classList.remove('is-on');
    setTimeout(function () { $('#scrim').hidden = true; }, 200);
    document.body.classList.remove('no-scroll');
  }
  function openModal(html, size) {
    var m = $('#modal');
    var panel = $('#modal-panel');
    panel.className = 'modal__panel' + (size ? ' modal__panel--' + size : '');
    panel.innerHTML = '<button class="modal__close" type="button" data-modal-close aria-label="닫기">✕</button>' + html;
    m.hidden = false;
    m.setAttribute('aria-hidden', 'false');
    document.body.classList.add('no-scroll');
    return panel;
  }
  function closeModal() {
    var m = $('#modal');
    m.hidden = true;
    m.setAttribute('aria-hidden', 'true');
    $('#modal-panel').innerHTML = '';
    if (!$('#cart-drawer').classList.contains('is-open')) document.body.classList.remove('no-scroll');
  }

  /* ------------------------------------------------------------ pieces */
  function brandCard(b) {
    var count = D.products.filter(function (p) { return p.brand === b.id; }).length;
    var sub = b.subs[0];
    return '<a class="brand-card" href="#/b/' + b.id + '/' + sub.id + '">' +
      '<span class="brand-card__logo">' + mark(b.id) + '</span>' +
      '<span class="brand-card__foot"><span>' +
      '<span class="brand-card__name">' + esc(b.name) + '</span>' +
      '<span class="brand-card__kr">' + esc(b.kr) + ' · ' + count + ' COLOR</span>' +
      '</span><span class="brand-card__go">→</span></span></a>';
  }

  function sizeOptions(p, selected) {
    var sizes = p.sizes || [];
    if (!sizes.length) return '<option value="">사이즈 문의</option>';
    return '<option value="">사이즈</option>' + sizes.map(function (s) {
      return '<option value="' + esc(s) + '"' + (s === selected ? ' selected' : '') + '>' + esc(s) + '</option>';
    }).join('');
  }

  function productCard(p, opts) {
    opts = opts || {};
    var b = brandOf(p);
    var s = subOf(p);
    return '<article class="pcard" data-id="' + esc(p.id) + '">' +
      '<button class="pcard__media" type="button" data-open="' + esc(p.id) + '" aria-label="' + esc(p.name) + ' 상세 보기">' +
      '<img src="' + esc(p.img) + '" alt="' + esc(p.name) + '" loading="lazy" decoding="async">' +
      '<span class="pcard__no">' + (p.no ? pad(p.no, 2) : 'DROP') + '</span>' +
      (opts.tag ? '<span class="pcard__tag">' + esc(opts.tag) + '</span>' : '') +
      '</button>' +
      '<div class="pcard__body">' +
      '<p class="pcard__brand">' + esc(b.name) + (s ? ' · ' + esc(s.name) : '') + '</p>' +
      '<h3 class="pcard__name">' + (p.no ? pad(p.no, 2) + ' ' : '') + esc(p.name) + '</h3>' +
      '<p class="pcard__price">' + won(p.price) + '<small>배송비 별도</small></p>' +
      '<div class="pcard__actions">' +
      '<select class="select" data-size aria-label="사이즈 선택">' + sizeOptions(p) + '</select>' +
      '<button class="btn btn--acid" type="button" data-add="' + esc(p.id) + '">장바구니</button>' +
      '</div>' +
      '<button class="btn btn--ghost btn--sm" type="button" data-buy="' + esc(p.id) + '">바로구매</button>' +
      '</div></article>';
  }

  /* ------------------------------------------------------------ pages */
  function pageHome() {
    var lim = limited.filter(function (p) { return p.visible !== false; });
    return '<section class="hero">' +
      '<p class="hero__eyebrow">Streetwear · Imported</p>' +
      '<h1 class="hero__title">고객님! 어떤 상품을 원하세요?</h1>' +
      '<p class="hero__sub">BAPE · DENIM TEARS · CHROME HEARTS · THOM BROWNE — 색상표의 실물 사진 그대로, 원하는 색상과 사이즈로 바로 주문하세요.</p>' +
      '<div class="hero__meta">' +
      '<span class="chip-meta"><b>' + D.products.length + '</b> COLOR</span>' +
      '<span class="chip-meta">병행수입</span>' +
      '<span class="chip-meta">정품급 퀄리티</span>' +
      '<span class="chip-meta">전 사이즈 S – 2XL</span>' +
      '</div>' +
      '</section>' +
      '<section class="section" style="padding-top:30px">' +
      '<div class="brands">' + D.brands.map(brandCard).join('') + '</div>' +
      '</section>' +
      (lim.length ? '<section class="section">' +
        '<div class="section__head"><h2 class="section__title">한정판 <span>LIMITED DROP</span></h2>' +
        '<a class="btn btn--sm" href="#/limited">전체 보기 →</a></div>' +
        '<div class="grid">' + lim.slice(0, 4).map(function (p) { return productCard(p, { tag: '한정' }); }).join('') + '</div>' +
        '</section>' : '') +
      '<section class="section">' +
      '<div class="usp">' +
      '<div class="usp__item"><p class="usp__k">PRICE</p><p class="usp__v">후드 75,000원 · 더블후드 85,000원<span>데님티어스·톰브라운 80,000원 · 반지 35,000원</span></p></div>' +
      '<div class="usp__item"><p class="usp__k">ORDER</p><p class="usp__v">이름 · 연락처 · 주소만 입력<span>확인 후 순차 연락드립니다</span></p></div>' +
      '<div class="usp__item"><p class="usp__k">CONTACT</p><p class="usp__v">궁금한 점은 문의하기로<span>전화번호만 남겨 주시면 연락드려요</span></p></div>' +
      '</div></section>';
  }

  function pageListing(brandId, subId) {
    var b = D.brands.filter(function (x) { return x.id === brandId; })[0];
    if (!b) return pageNotFound();
    var s = b.subs.filter(function (x) { return x.id === subId; })[0] || b.subs[0];
    var items = D.products.filter(function (p) { return p.brand === b.id && p.sub === s.id; });
    return '<div class="list-head">' +
      '<nav class="crumb"><a href="#/">SHOP</a><span>/</span><span>' + esc(b.name) + '</span></nav>' +
      '<div class="list-head__row">' +
      '<span class="list-head__logo">' + mark(b.id) + '</span>' +
      '<div><h1 class="list-head__title">' + esc(b.name) + ' <span class="muted" style="font-size:14px;font-weight:600">' + esc(b.kr) + '</span></h1>' +
      '<p class="list-head__desc">' + esc(s.desc) + ' · ' + won(s.price) + '</p></div>' +
      '</div></div>' +
      '<div class="toolbar">' +
      '<div class="tabs">' + b.subs.map(function (x) {
        return '<a class="tab' + (x.id === s.id ? ' is-active' : '') + '" href="#/b/' + b.id + '/' + x.id + '">' + esc(x.name) + '</a>';
      }).join('') + '</div>' +
      '<div class="toolbar__right">' +
      '<span class="toolbar__count">총 <b>' + items.length + '</b>종</span>' +
      '<button class="btn btn--sm" type="button" data-chart="' + b.id + '|' + s.id + '">색상표 한눈에 보기</button>' +
      '</div></div>' +
      '<div class="grid">' + items.map(function (p) { return productCard(p); }).join('') + '</div>';
  }

  function pageLimited() {
    var lim = limited.filter(function (p) { return p.visible !== false; });
    return '<section style="padding-top:26px"><div class="limited-hero">' +
      '<div><h1>한정판 · LIMITED DROP</h1>' +
      '<p>수량 한정으로 올라온 상품입니다. 색상·사이즈는 재고에 따라 조기 마감될 수 있어요.</p></div>' +
      '<span class="chip-meta"><b>' + lim.length + '</b> ITEM</span>' +
      '</div></section>' +
      (lim.length
        ? '<section class="section"><div class="grid">' + lim.map(function (p) { return productCard(p, { tag: '한정' }); }).join('') + '</div></section>'
        : '<section class="section"><div class="empty"><b>한정판 상품을 준비 중입니다</b>새로운 드롭이 올라오면 이곳에서 바로 주문할 수 있어요.</div></section>');
  }

  function pageInquiry() {
    return '<section class="inquiry-layout">' +
      '<div>' +
      '<p class="hero__eyebrow">Contact</p>' +
      '<h1 class="hero__title" style="font-size:clamp(26px,4vw,38px)">문의하기</h1>' +
      '<p class="hero__sub">상품·사이즈·배송·교환 무엇이든 남겨 주세요. 확인 후 남겨 주신 전화번호로 연락드립니다.</p>' +
      '<div class="inquiry-note" style="margin-top:24px">' +
      '<b>전화번호</b>와 <b>문의내용</b>만 있으면 접수됩니다.<br>' +
      '사이즈·색상 이름을 함께 적어 주시면 더 빠르게 안내드릴 수 있어요.<br>' +
      '영업시간 외 문의도 접수되며, 다음 영업일에 순차 연락드립니다.' +
      '</div>' +
      '</div>' +
      '<form class="panel form-grid" id="inquiry-form" novalidate>' +
      '<div class="field" id="f-name"><label for="inq-name">이름 <span class="field__hint">(선택)</span></label>' +
      '<input class="input" id="inq-name" name="name" autocomplete="name" placeholder="홍길동"></div>' +
      '<div class="field" id="f-phone"><label for="inq-phone">전화번호 <span class="req">*</span></label>' +
      '<input class="input" id="inq-phone" name="phone" inputmode="tel" autocomplete="tel" placeholder="010-1234-5678">' +
      '<span class="field__err">전화번호를 정확히 입력해 주세요.</span></div>' +
      '<div class="field" id="f-body"><label for="inq-body">문의내용 <span class="req">*</span></label>' +
      '<textarea class="textarea" id="inq-body" name="body" placeholder="예) 베이프 더블후드 08 아강 블랙, XL 재고 있나요?"></textarea>' +
      '<span class="field__err">문의내용을 5자 이상 적어 주세요.</span></div>' +
      '<button class="btn btn--acid btn--lg btn--block" type="submit">문의 접수하기</button>' +
      '<p class="field__hint">접수된 문의는 가게에서 확인 후 연락드립니다.</p>' +
      '</form></section>';
  }

  function pageCheckout() {
    if (!cart.length) {
      return '<section class="section"><div class="empty"><b>주문할 상품이 없습니다</b>장바구니에 상품을 담아 주세요.' +
        '<div style="margin-top:18px"><a class="btn btn--acid" href="#/">상품 보러 가기</a></div></div></section>';
    }
    var total = cartTotal();
    return '<section class="section" style="padding-top:18px">' +
      '<nav class="crumb"><a href="#/">SHOP</a><span>/</span><span>주문서</span></nav>' +
      '<h1 class="list-head__title" style="margin-top:10px">주문서</h1>' +
      '<div class="checkout">' +
      '<form class="form-grid" id="order-form" novalidate>' +
      '<div class="panel">' +
      '<h2 class="panel__title"><span>1</span>주문자 정보</h2>' +
      '<div class="form-grid">' +
      '<div class="field" id="f-name"><label for="o-name">이름 <span class="req">*</span></label>' +
      '<input class="input" id="o-name" name="name" autocomplete="name" placeholder="받으시는 분 이름">' +
      '<span class="field__err">이름을 2자 이상 입력해 주세요.</span></div>' +
      '<div class="field" id="f-phone"><label for="o-phone">전화번호 <span class="req">*</span></label>' +
      '<input class="input" id="o-phone" name="phone" inputmode="tel" autocomplete="tel" placeholder="010-1234-5678">' +
      '<span class="field__err">전화번호를 정확히 입력해 주세요. (예: 010-1234-5678)</span></div>' +
      '<div class="field" id="f-addr"><label for="o-addr">주소 <span class="req">*</span></label>' +
      '<input class="input" id="o-addr" name="addr" autocomplete="street-address" placeholder="도로명 주소 + 상세 주소">' +
      '<span class="field__err">주소를 5자 이상 입력해 주세요.</span></div>' +
      '<div class="field" id="f-memo"><label for="o-memo">요청사항 <span class="field__hint">(선택)</span></label>' +
      '<input class="input" id="o-memo" name="memo" placeholder="예) 문 앞에 놔주세요">' +
      '</div></div></div>' +
      '<div class="panel">' +
      '<h2 class="panel__title"><span>2</span>주문 상품 확인</h2>' +
      '<div class="summary-list">' + cart.map(function (i) {
        return '<div class="sitem"><div class="sitem__img"><img src="' + esc(i.img) + '" alt=""></div>' +
          '<div><p class="sitem__name">' + esc(i.name) + '</p>' +
          '<p class="sitem__opt">' + esc(i.brand) + (i.sub ? ' · ' + esc(i.sub) : '') + ' · ' + esc(i.size) + ' · ' + i.qty + '개</p></div>' +
          '<span class="sitem__price">' + won(i.price * i.qty) + '</span></div>';
      }).join('') + '</div>' +
      '<div class="summary-total">' +
      '<div class="summary-total__row"><span>상품 합계</span><b>' + won(total) + '</b></div>' +
      '<div class="summary-total__row"><span>배송비</span><b>주문 확인 후 안내</b></div>' +
      '<div class="summary-total__row summary-total__row--big"><span>총 결제금액</span><b>' + won(total) + '</b></div>' +
      '</div>' +
      '<label class="check" style="margin-top:16px"><input type="checkbox" id="o-agree">' +
      '<span>주문 내용(상품·사이즈·수량·금액)을 확인했고, 배송비는 확인 후 안내받는 것에 동의합니다.</span></label>' +
      '<p class="field__err" id="agree-err" style="margin-top:6px">주문 내용을 확인해 주세요.</p>' +
      '</div>' +
      '<button class="btn btn--acid btn--lg btn--block" type="submit">주문 완료하기</button>' +
      '</form>' +
      '<aside class="sticky-side"><div class="panel">' +
      '<h2 class="panel__title">결제 금액</h2>' +
      '<div class="summary-total" style="margin-top:0;border-top:0;padding-top:0">' +
      '<div class="summary-total__row"><span>상품 ' + cartCount() + '개</span><b>' + won(total) + '</b></div>' +
      '<div class="summary-total__row summary-total__row--big"><span>총액</span><b>' + won(total) + '</b></div>' +
      '</div>' +
      '<p class="field__hint" style="margin-top:14px">배송비는 상품 확인 후 안내드리며, 입금·결제 안내도 함께 연락드립니다.</p>' +
      '<a class="btn btn--block" href="#/" style="margin-top:12px">쇼핑 계속하기</a>' +
      '</div></aside>' +
      '</div></section>';
  }

  function pageAdmin() {
    if (!isAdmin) {
      return '<section class="section"><div class="empty"><b>관리자 전용</b>비밀번호를 입력해 주세요.' +
        '<div style="margin-top:16px"><button class="btn btn--acid" type="button" data-admin-login>비밀번호 입력</button></div></div></section>';
    }
    var pending = orders.filter(function (o) { return o.status === '접수'; }).length;
    var newInq = inquiries.filter(function (q) { return !q.done; }).length;
    return '<div class="admin-head">' +
      '<div><h1>관리자 <span class="muted" style="font-size:13px;font-weight:600">RAID SHOP®</span></h1>' +
      '<p class="sync-line" id="sync-state">' + syncLabel() + '</p></div>' +
      '<div class="row-actions">' +
      '<button class="btn btn--sm" type="button" data-refresh-admin>↻ 새로고침</button>' +
      '<a class="btn btn--sm" href="#/">사이트로</a>' +
      '<button class="btn btn--sm btn--danger" type="button" data-admin-logout>로그아웃</button></div></div>' +
      '<div class="admin-tabs">' +
      '<button class="admin-tab' + (adminTab === 'orders' ? ' is-active' : '') + '" data-atab="orders">주문 관리 <em>' + orders.length + '</em></button>' +
      '<button class="admin-tab' + (adminTab === 'inquiries' ? ' is-active' : '') + '" data-atab="inquiries">문의 내역 <em>' + newInq + '</em></button>' +
      '<button class="admin-tab' + (adminTab === 'limited' ? ' is-active' : '') + '" data-atab="limited">한정판 상품 <em>' + limited.length + '</em></button>' +
      '<button class="admin-tab' + (adminTab === 'data' ? ' is-active' : '') + '" data-atab="data">데이터</button>' +
      '</div>' +
      '<div class="admin-body">' +
      '<div class="notice"><b>실시간 저장</b> — 주문·문의·한정판 상품 데이터는 <b>Firebase Realtime Database</b>에 저장되어 다른 기기에서도 그대로 보입니다. 이 브라우저의 localStorage는 오프라인 보관용으로만 쓰입니다.<br>' +
      '<span class="dim">Firebase 콘솔에서 규칙(보안 규칙)을 테스트 모드로 둔 상태이므로, 운영 전에는 관리자만 쓰기할 수 있도록 규칙을 잠가 주세요.</span></div>' +
      '<div id="admin-pane" style="margin-top:18px">' + adminPane(pending) + '</div>' +
      '</div>';
  }

  function adminPane() {
    if (adminTab === 'inquiries') return adminInquiries();
    if (adminTab === 'limited') return adminLimited();
    if (adminTab === 'data') return adminData();
    return adminOrders();
  }

  function adminOrders() {
    var f = orderFilter;
    var list = orders.filter(function (o) { return f === '전체' || o.status === f; });
    var sum = orders.reduce(function (n, o) { return n + (o.status === '취소' ? 0 : o.total); }, 0);
    var rows = list.map(function (o) {
      return '<tr data-order="' + esc(o.no) + '">' +
        '<td><p class="td-main mono">' + esc(o.no) + '</p><p class="td-sub">' + esc(o.at) + '</p></td>' +
        '<td><p class="td-main">' + esc(o.name) + '</p><p class="td-sub">' + esc(o.phone) + '</p></td>' +
        '<td class="td-items">' + esc(o.items.map(function (i) { return i.name + ' / ' + i.size + ' / ' + i.qty + '개'; }).join('\n')) + '</td>' +
        '<td class="td-main nowrap">' + won(o.total) + '</td>' +
        '<td><select class="select status-sel" data-status="' + esc(o.no) + '">' +
        STATUSES.map(function (s) {
          return '<option' + (o.status === s ? ' selected' : '') + '>' + s + '</option>';
        }).join('') + '</select></td>' +
        '<td><div class="row-actions"><button class="btn btn--sm" data-view-order="' + esc(o.no) + '">상세</button>' +
        '<button class="btn btn--sm btn--danger" data-del-order="' + esc(o.no) + '">삭제</button></div></td>' +
        '</tr>';
    }).join('');
    return '<div class="stat-row">' +
      '<div class="stat"><p class="stat__k">전체 주문</p><p class="stat__v">' + orders.length + '</p></div>' +
      '<div class="stat"><p class="stat__k">접수 대기</p><p class="stat__v">' + orders.filter(function (o) { return o.status === '접수'; }).length + '</p></div>' +
      '<div class="stat"><p class="stat__k">배송중</p><p class="stat__v">' + orders.filter(function (o) { return o.status === '배송중'; }).length + '</p></div>' +
      '<div class="stat"><p class="stat__k">주문 금액 합계</p><p class="stat__v" style="font-size:17px">' + won(sum) + '</p></div>' +
      '</div>' +
      '<div class="admin-toolbar">' +
      ['전체'].concat(STATUSES).map(function (s) {
        return '<button class="tab' + (f === s ? ' is-active' : '') + '" data-ofilter="' + s + '" type="button">' + s + '</button>';
      }).join('') +
      '<span class="spacer"></span>' +
      '<button class="btn btn--sm" data-export-csv type="button">CSV 내보내기</button>' +
      '<button class="btn btn--sm" data-export-json type="button">JSON</button>' +
      '</div>' +
      (orders.length ? '<div class="table-wrap table-wrap--scroll"><table><thead><tr>' +
        '<th>주문번호 / 일시</th><th>주문자 / 연락처</th><th>상품</th><th>금액</th><th>상태</th><th>관리</th>' +
        '</tr></thead><tbody>' + rows + '</tbody></table></div>'
        : '<div class="empty"><b>아직 주문이 없습니다</b>고객이 주문하면 이곳에 표시됩니다.</div>') +
      '<div class="admin-toolbar" style="margin-top:22px"><span class="spacer"></span>' +
      '<button class="btn btn--sm btn--danger" data-reset-orders type="button">주문 내역 전체 초기화</button></div>';
  }

  function adminInquiries() {
    var f = inqFilter;
    var list = inquiries.filter(function (q) {
      return f === '전체' || (f === '미처리' && !q.done) || (f === '완료' && q.done);
    });
    var items = list.map(function (q) {
      return '<div class="inq-item' + (q.done ? ' is-done' : '') + '" data-inq="' + esc(q.no) + '">' +
        '<div class="inq-item__head">' +
        '<span class="inq-item__phone">' + esc(q.phone) + '</span>' +
        (q.name ? '<span class="muted" style="font-size:12.5px">' + esc(q.name) + '</span>' : '') +
        '<span class="status-badge" data-s="' + (q.done ? '완료' : '접수') + '">' + (q.done ? '처리완료' : '접수') + '</span>' +
        '<span class="inq-item__time mono">' + esc(q.no) + ' · ' + esc(q.at) + '</span>' +
        '</div>' +
        '<p class="inq-item__body">' + esc(q.body) + '</p>' +
        (q.reply ? '<p class="inq-item__reply">답변: ' + esc(q.reply) + '</p>' : '') +
        '<div class="inq-item__foot">' +
        '<label class="check"><input type="checkbox" data-inq-done="' + esc(q.no) + '"' + (q.done ? ' checked' : '') + '> 처리 완료</label>' +
        '<button class="btn btn--sm" type="button" data-inq-reply="' + esc(q.no) + '">답변 메모</button>' +
        '<button class="btn btn--sm" type="button" data-inq-call="' + esc(q.phone) + '">번호 복사</button>' +
        '<span class="spacer" style="margin-left:auto"></span>' +
        '<button class="btn btn--sm btn--danger" type="button" data-inq-del="' + esc(q.no) + '">삭제</button>' +
        '</div></div>';
    }).join('');
    return '<div class="stat-row">' +
      '<div class="stat"><p class="stat__k">전체 문의</p><p class="stat__v">' + inquiries.length + '</p></div>' +
      '<div class="stat"><p class="stat__k">미처리</p><p class="stat__v">' + inquiries.filter(function (q) { return !q.done; }).length + '</p></div>' +
      '<div class="stat"><p class="stat__k">처리 완료</p><p class="stat__v">' + inquiries.filter(function (q) { return q.done; }).length + '</p></div>' +
      '<div class="stat"><p class="stat__k">오늘 접수</p><p class="stat__v">' + inquiries.filter(function (q) { return q.at.slice(0, 10) === nowStamp().slice(0, 10); }).length + '</p></div>' +
      '</div>' +
      '<div class="admin-toolbar">' +
      ['전체', '미처리', '완료'].map(function (s) {
        return '<button class="tab' + (f === s ? ' is-active' : '') + '" data-ifilter="' + s + '" type="button">' + s + '</button>';
      }).join('') +
      '<span class="spacer"></span>' +
      '<button class="btn btn--sm btn--danger" data-reset-inq type="button">문의 전체 초기화</button>' +
      '</div>' +
      (list.length ? items : '<div class="empty"><b>접수된 문의가 없습니다</b>고객이 문의하기로 남기면 이곳에 표시됩니다.</div>');
  }

  function adminLimited() {
    var rows = limited.map(function (p) {
      return '<div class="limited-row">' +
        '<div class="limited-row__img"><img src="' + esc(p.img) + '" alt=""></div>' +
        '<div class="limited-row__main">' +
        '<p class="td-main">' + esc(p.name) + ' <span class="hidden-badge">' + esc(p.brandLabel || 'LIMITED') + '</span>' +
        (p.visible === false ? ' <span class="hidden-badge">숨김</span>' : '') + '</p>' +
        '<p class="td-sub">' + won(p.price) + ' · 사이즈 ' + esc((p.sizes || []).join('/') || '문의') + '</p>' +
        '</div>' +
        '<div class="row-actions">' +
        '<button class="btn btn--sm" data-lim-edit="' + esc(p.id) + '">수정</button>' +
        '<button class="btn btn--sm" data-lim-visible="' + esc(p.id) + '">' + (p.visible === false ? '노출' : '숨김') + '</button>' +
        '<button class="btn btn--sm btn--danger" data-lim-del="' + esc(p.id) + '">삭제</button>' +
        '</div></div>';
    }).join('');
    return '<div class="form-card">' +
      '<h2 class="panel__title"><span>+</span>한정판 상품 추가</h2>' +
      '<form class="form-grid" id="lim-form">' +
      '<div class="form-grid form-grid--2">' +
      '<div class="field"><label for="lim-name">상품명 <span class="req">*</span></label><input class="input" id="lim-name" placeholder="예) 크롬하츠 스카이블루 십자가 후드집업"></div>' +
      '<div class="field"><label for="lim-brand">브랜드 표기</label><input class="input" id="lim-brand" placeholder="예) CHROME HEARTS" value="LIMITED"></div>' +
      '<div class="field"><label for="lim-price">가격(원) <span class="req">*</span></label><input class="input" id="lim-price" inputmode="numeric" placeholder="65000"></div>' +
      '<div class="field"><label for="lim-sizes">사이즈 (콤마로 구분)</label><input class="input" id="lim-sizes" placeholder="S,M,L,XL,2XL"></div>' +
      '</div>' +
      '<div class="field"><label for="lim-desc">설명</label><input class="input" id="lim-desc" placeholder="예) 1일 한정 · 3벌만"></div>' +
      '<div class="field"><label for="lim-img">상품 사진</label>' +
      '<input class="input" id="lim-img-file" type="file" accept="image/*">' +
      '<input class="input" id="lim-img-url" placeholder="또는 이미지 주소(https://...)" style="margin-top:6px">' +
      '<span class="field__hint">사진을 올리면 자동으로 줄여서 저장합니다.</span>' +
      '<div id="lim-preview" style="margin-top:8px"></div></div>' +
      '<button class="btn btn--acid btn--block" type="submit">추가하기</button>' +
      '</form></div>' +
      '<div class="admin-toolbar"><span class="muted" style="font-size:12.5px">등록된 한정판 ' + limited.length + '개</span></div>' +
      (limited.length ? '<div class="limited-list">' + rows + '</div>' : '<div class="empty"><b>등록된 한정판이 없습니다</b>위에서 상품을 추가하면 메인과 한정판 탭에 바로 표시됩니다.</div>');
  }

  function adminData() {
    return '<div class="stat-row">' +
      '<div class="stat"><p class="stat__k">주문</p><p class="stat__v">' + orders.length + '</p></div>' +
      '<div class="stat"><p class="stat__k">문의</p><p class="stat__v">' + inquiries.length + '</p></div>' +
      '<div class="stat"><p class="stat__k">한정판</p><p class="stat__v">' + limited.length + '</p></div>' +
      '<div class="stat"><p class="stat__k">장바구니(이 브라우저)</p><p class="stat__v">' + cart.length + '</p></div>' +
      '</div>' +
      '<div class="form-card"><h2 class="panel__title">데이터 관리</h2>' +
      '<p class="field__hint" style="margin-bottom:14px">주문·문의 내역을 백업(JSON/CSV)하거나 초기화할 수 있습니다. 초기화는 되돌릴 수 없습니다.</p>' +
      '<div class="admin-toolbar" style="margin:0">' +
      '<button class="btn btn--sm" data-export-json type="button">전체 JSON 내보내기</button>' +
      '<button class="btn btn--sm" data-export-csv type="button">주문 CSV</button>' +
      '<button class="btn btn--sm" data-export-inq type="button">문의 CSV</button>' +
      '<span class="spacer"></span>' +
      '<button class="btn btn--sm btn--danger" data-reset-orders type="button">주문 초기화</button>' +
      '<button class="btn btn--sm btn--danger" data-reset-inq type="button">문의 초기화</button>' +
      '</div></div>' +
      '<div class="form-card" style="margin-top:16px"><h2 class="panel__title">주문서 미리보기</h2>' +
      '<p class="field__hint">고객 주문서에는 이름·전화번호·주소·요청사항이 들어갑니다. 배송비는 "주문 확인 후 안내"로 표시됩니다.</p></div>';
  }

  function pageNotFound() {
    return '<section class="section"><div class="empty"><b>페이지를 찾을 수 없습니다</b>' +
      '<div style="margin-top:16px"><a class="btn btn--acid" href="#/">홈으로</a></div></div></section>';
  }

  /* ------------------------------------------------------------ order flow */
  function placeOrder(form) {
    var name = form.querySelector('#o-name').value.trim();
    var phone = form.querySelector('#o-phone').value.trim();
    var addr = form.querySelector('#o-addr').value.trim();
    var memo = form.querySelector('#o-memo').value.trim();
    var ok = true;
    [['#f-name', name.length >= 2], ['#f-phone', /^0\d{1,2}-?\d{3,4}-?\d{4}$/.test(phone.replace(/\s/g, ''))],
      ['#f-addr', addr.length >= 5]].forEach(function (t) {
        var el = form.querySelector(t[0]);
        el.classList.toggle('is-error', !t[1]);
        if (!t[1]) ok = false;
      });
    var agree = form.querySelector('#o-agree').checked;
    form.querySelector('#agree-err').style.display = agree ? 'none' : 'block';
    if (!ok) { toast('입력한 정보를 다시 확인해 주세요'); return; }
    if (!agree) { toast('주문 내용 확인에 동의해 주세요'); return; }
    if (!cart.length) { toast('주문할 상품이 없습니다'); return; }

    var orderNo = newNo('RS');
    var order = {
      id: orderNo, no: orderNo, at: nowStamp(), name: name, phone: phone, addr: addr, memo: memo,
      items: cart.map(function (i) { return { name: i.name, size: i.size, qty: i.qty, price: i.price, brand: i.brand }; }),
      total: cartTotal(), status: '접수'
    };
    orders.unshift(order);
    cart = [];
    persist(); syncCart();
    showOrderDone(order);
    pushOrder(order);
  }

  function showOrderDone(order) {
    var lines = order.items.map(function (i) { return i.name + ' / ' + i.size + ' / ' + i.qty + '개'; }).join('\n');
    var text = 'RAID SHOP 주문\n주문번호: ' + order.no + '\n' + lines + '\n총액: ' + won(order.total) +
      '\n이름: ' + order.name + '\n전화번호: ' + order.phone + '\n주소: ' + order.addr + (order.memo ? '\n요청: ' + order.memo : '');
    var panel = openModal('<div class="done-box">' +
      '<div class="done-box__icon">✓</div>' +
      '<h3>주문이 접수되었습니다</h3>' +
      '<p>확인 후 <b style="color:#f4f4f5">' + esc(order.phone) + '</b> 번호로 연락드립니다.<br>배송비와 입금 안내도 함께 드려요.</p>' +
      '<div class="done-box__no mono">주문번호 ' + esc(order.no) + '</div>' +
      '<p class="field__hint" style="margin-top:14px">' + esc(lines.replace(/\n/g, ' · ')) + ' · ' + won(order.total) + '</p>' +
      '<div class="done-box__actions">' +
      '<button class="btn btn--acid" type="button" data-copy-order="' + esc(order.no) + '">주문 내용 복사</button>' +
      '<a class="btn" href="#/" data-modal-close>계속 쇼핑하기</a>' +
      '</div>' +
      '<p class="field__hint" style="margin-top:18px">복사한 주문 내용을 가게 DM으로 보내주시면 더 빠르게 확인됩니다.</p>' +
      '</div>', 'sm');
    panel.dataset.orderText = text;
    if (location.hash !== '#/') location.hash = '#/';
    else render();
  }

  function placeInquiry(form) {
    var name = form.querySelector('#inq-name').value.trim();
    var phone = form.querySelector('#inq-phone').value.trim();
    var body = form.querySelector('#inq-body').value.trim();
    var ok = true;
    [['#f-phone', /^0\d{1,2}-?\d{3,4}-?\d{4}$/.test(phone.replace(/\s/g, ''))], ['#f-body', body.length >= 5]]
      .forEach(function (t) {
        var el = form.querySelector(t[0]);
        el.classList.toggle('is-error', !t[1]);
        if (!t[1]) ok = false;
      });
    if (!ok) { toast('전화번호와 문의내용을 확인해 주세요'); return; }
    var inquiryNo = newNo('Q');
    var q = { id: inquiryNo, no: inquiryNo, at: nowStamp(), name: name, phone: phone, body: body, done: false, reply: '' };
    inquiries.unshift(q);
    persist();
    pushInquiry(q);
    openModal('<div class="done-box">' +
      '<div class="done-box__icon">✓</div>' +
      '<h3>문의가 접수되었습니다</h3>' +
      '<p>남겨 주신 <b style="color:#f4f4f5">' + esc(phone) + '</b> 번호로 확인 후 연락드립니다.</p>' +
      '<div class="done-box__no mono">접수번호 ' + esc(q.no) + '</div>' +
      '<div class="done-box__actions">' +
      '<button class="btn btn--acid" type="button" data-copy-inq="' + esc(q.no) + '">문의 내용 복사</button>' +
      '<button class="btn" type="button" data-modal-close>닫기</button>' +
      '</div></div>', 'sm');
    render();
  }

  /* ------------------------------------------------------------ product modal */
  function openProduct(id) {
    var p = findProduct(id);
    if (!p) return;
    var b = brandOf(p), s = subOf(p);
    var panel = openModal('<div class="pd">' +
      '<div class="pd__media"><img src="' + esc(p.img) + '" alt="' + esc(p.name) + '"></div>' +
      '<div class="pd__info">' +
      '<p class="pd__brand">' + esc(b.name) + (s ? ' · ' + esc(s.name) : '') + '</p>' +
      '<h3 class="pd__name">' + (p.no ? pad(p.no, 2) + ' ' : '') + esc(p.name) + '</h3>' +
      '<p class="pd__price">' + won(p.price) + '<small>배송비 별도</small></p>' +
      '<div class="pd__meta"><span class="chip-meta">' + esc(s ? s.desc : '한정판 상품') + '</span>' +
      '<span class="chip-meta">' + esc((p.sizes || []).join(' · ') || '사이즈 문의') + '</span></div>' +
      '<div class="pd__row"><span class="pd__label">사이즈</span><select class="select" id="pd-size" style="max-width:170px">' + sizeOptions(p) + '</select></div>' +
      '<div class="pd__row"><span class="pd__label">수량</span>' +
      '<div class="qty"><button type="button" data-pd-qty="-1">−</button><span id="pd-qty">1</span><button type="button" data-pd-qty="1">+</button></div></div>' +
      '<div class="pd__total"><span class="muted">합계</span><b id="pd-total">' + won(p.price) + '</b></div>' +
      '<div class="pcard__actions">' +
      '<button class="btn" type="button" data-pd-add="' + esc(p.id) + '">장바구니 담기</button>' +
      '<button class="btn btn--acid" type="button" data-pd-buy="' + esc(p.id) + '">바로 구매</button>' +
      '</div>' +
      '<p class="pd__notes">· 병행수입 상품으로 검수 후 발송됩니다.<br>· 사이즈 표기(S~2XL)는 실측 기준 ±2cm 차이가 있을 수 있어요.<br>· 교환·반품은 수령 후 7일 이내 문의해 주세요.</p>' +
      '</div></div>');
    panel.dataset.id = p.id;
    panel.dataset.price = p.price;
    panel.dataset.qty = '1';
  }

  function openChart(brandId, subId) {
    var b = D.brands.filter(function (x) { return x.id === brandId; })[0];
    if (!b) return;
    var s = b.subs.filter(function (x) { return x.id === subId; })[0] || b.subs[0];
    openModal('<div class="chart-head"><h3>' + esc(b.name) + ' · ' + esc(s.name) + ' 색상표 <span class="muted">(' + (s.names || []).length + '종)</span></h3>' +
      '<a class="btn btn--sm" href="' + esc(s.chart) + '" target="_blank" rel="noopener">원본 크게 보기</a></div>' +
      '<div class="chart-wrap"><img src="' + esc(s.chart) + '" alt="' + esc(b.name) + ' 색상표"></div>');
  }

  function openAdminLogin() {
    if (isAdmin) { location.hash = '#/admin'; return; }
    var panel = openModal('<div class="modal__pad">' +
      '<h3 class="modal__title">관리자 로그인</h3>' +
      '<p class="modal__sub">비밀번호를 입력해 주세요.</p>' +
      '<form id="admin-login-form" style="margin-top:18px">' +
      '<div class="field"><input class="input" type="password" id="admin-pw" placeholder="비밀번호" autocomplete="current-password">' +
      '<span class="field__err">비밀번호가 맞지 않습니다.</span></div>' +
      '<button class="btn btn--acid btn--block btn--lg" type="submit" style="margin-top:12px">들어가기</button>' +
      '</form></div>', 'sm');
    setTimeout(function () { var i = document.getElementById('admin-pw'); if (i) i.focus(); }, 60);
  }

  function openAdminOrder(no) {
    var o = orders.filter(function (x) { return x.no === no; })[0];
    if (!o) return;
    openModal('<div class="modal__pad">' +
      '<h3 class="modal__title mono">' + esc(o.no) + '</h3>' +
      '<p class="modal__sub">' + esc(o.at) + ' · <span class="status-badge" data-s="' + esc(o.status) + '">' + esc(o.status) + '</span></p>' +
      '<div class="summary-list" style="margin-top:18px">' + o.items.map(function (i) {
        return '<div class="sitem"><div><p class="sitem__name">' + esc(i.name) + '</p>' +
          '<p class="sitem__opt">' + esc(i.size) + ' · ' + i.qty + '개</p></div>' +
          '<span class="sitem__price">' + won(i.price * i.qty) + '</span></div>';
      }).join('') + '</div>' +
      '<div class="summary-total"><div class="summary-total__row summary-total__row--big"><span>총액</span><b>' + won(o.total) + '</b></div></div>' +
      '<div class="form-card" style="margin-top:18px">' +
      '<p class="field__hint">주문자</p><p class="td-main">' + esc(o.name) + '</p>' +
      '<p class="field__hint" style="margin-top:10px">전화번호</p><p class="td-main mono">' + esc(o.phone) + '</p>' +
      '<p class="field__hint" style="margin-top:10px">주소</p><p class="td-main">' + esc(o.addr) + '</p>' +
      (o.memo ? '<p class="field__hint" style="margin-top:10px">요청사항</p><p class="td-main">' + esc(o.memo) + '</p>' : '') +
      '</div>' +
      '<div class="done-box__actions" style="justify-content:flex-start">' +
      '<button class="btn btn--sm" data-copy-order-admin="' + esc(o.no) + '" type="button">주문 내용 복사</button>' +
      '<button class="btn btn--sm" type="button" data-modal-close>닫기</button></div>' +
      '</div>', 'md');
  }

  /* ------------------------------------------------------------ export */
  function download(name, text, type) {
    var blob = new Blob([text], { type: type || 'text/plain;charset=utf-8' });
    var a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = name;
    document.body.appendChild(a); a.click();
    setTimeout(function () { URL.revokeObjectURL(a.href); document.body.removeChild(a); }, 400);
  }
  function csvCell(v) { return '"' + String(v == null ? '' : v).replace(/"/g, '""').replace(/\n/g, ' ') + '"'; }
  function exportOrdersCsv() {
    var head = ['주문번호', '일시', '이름', '전화번호', '주소', '요청사항', '상품', '금액', '상태'];
    var rows = orders.map(function (o) {
      return [o.no, o.at, o.name, o.phone, o.addr, o.memo || '',
        o.items.map(function (i) { return i.name + '/' + i.size + 'x' + i.qty; }).join(' | '), o.total, o.status]
        .map(csvCell).join(',');
    });
    download('raidshop-orders-' + nowStamp().slice(0, 10) + '.csv', '\ufeff' + [head.map(csvCell).join(',')].concat(rows).join('\r\n'), 'text/csv;charset=utf-8');
  }
  function exportInqCsv() {
    var head = ['접수번호', '일시', '이름', '전화번호', '문의내용', '처리', '답변'];
    var rows = inquiries.map(function (q) {
      return [q.no, q.at, q.name || '', q.phone, q.body, q.done ? '완료' : '미처리', q.reply || '']
        .map(csvCell).join(',');
    });
    download('raidshop-inquiries-' + nowStamp().slice(0, 10) + '.csv', '\ufeff' + [head.map(csvCell).join(',')].concat(rows).join('\r\n'), 'text/csv;charset=utf-8');
  }

  /* ------------------------------------------------------------ render */
  function parseHash() {
    var h = location.hash.replace(/^#/, '');
    var parts = h.split('/').filter(Boolean);
    if (!parts.length) return { name: 'home' };
    if (parts[0] === 'b') return { name: 'listing', brand: parts[1], sub: parts[2] };
    return { name: parts[0] };
  }

  function render() {
    var r = parseHash();
    var view = $('#view');
    var scrollKeep = window.scrollY;
    if (r.name === 'home') view.innerHTML = pageHome();
    else if (r.name === 'listing') view.innerHTML = pageListing(r.brand, r.sub);
    else if (r.name === 'limited') view.innerHTML = pageLimited();
    else if (r.name === 'inquiry') view.innerHTML = pageInquiry();
    else if (r.name === 'checkout') view.innerHTML = pageCheckout();
    else if (r.name === 'admin') view.innerHTML = pageAdmin();
    else view.innerHTML = pageNotFound();

    $$('.nav a').forEach(function (a) {
      var nav = a.dataset.nav;
      a.classList.toggle('is-active', (nav === 'home' && r.name === 'home') ||
        (nav === 'limited' && r.name === 'limited') || (nav === 'inquiry' && r.name === 'inquiry'));
    });
    if (r.name !== 'admin') window.scrollTo(0, 0);
    else window.scrollTo(0, scrollKeep);
    syncCart();
  }

  /* ------------------------------------------------------------ events */
  document.addEventListener('click', function (e) {
    var t = e.target;
    var el;

    if ((el = t.closest('[data-modal-close]'))) { e.preventDefault(); closeModal(); if (el.getAttribute('href') === '#/') { location.hash = '#/'; } return; }
    if ((el = t.closest('[data-close-drawer]'))) { closeDrawer(); return; }
    if (t.closest('#scrim')) { closeDrawer(); return; }
    if (t.classList.contains('modal')) { closeModal(); return; }

    if ((el = t.closest('[data-open]'))) { openProduct(el.dataset.open); return; }

    if ((el = t.closest('[data-add]'))) {
      var card = el.closest('.pcard');
      var sel = card.querySelector('[data-size]');
      addToCart(el.dataset.add, sel.value);
      return;
    }
    if ((el = t.closest('[data-buy]'))) {
      var c2 = el.closest('.pcard');
      var s2 = c2.querySelector('[data-size]').value;
      if (!s2) { toast('사이즈를 선택해 주세요'); return; }
      addToCart(el.dataset.buy, s2);
      closeDrawer();
      location.hash = '#/checkout';
      return;
    }
    if ((el = t.closest('[data-chart]'))) {
      var pr = el.dataset.chart.split('|');
      openChart(pr[0], pr[1]);
      return;
    }
    if (t.closest('#btn-cart')) { openDrawer(); return; }
    if (t.closest('#btn-admin')) { openAdminLogin(); return; }

    /* cart drawer */
    var ci = t.closest('.citem');
    if (ci && (el = t.closest('[data-qty]'))) {
      var it = cart.filter(function (x) { return x.key === ci.dataset.key; })[0];
      if (it) {
        it.qty += Number(el.dataset.qty);
        if (it.qty < 1) cart = cart.filter(function (x) { return x.key !== it.key; });
        persist(); syncCart();
      }
      return;
    }
    if (ci && t.closest('[data-del]')) {
      cart = cart.filter(function (x) { return x.key !== ci.dataset.key; });
      persist(); syncCart(); toast('삭제했어요');
      return;
    }

    /* product modal quantity */
    if ((el = t.closest('[data-pd-qty]'))) {
      var panel = $('#modal-panel');
      var q = Math.max(1, Math.min(99, Number(panel.dataset.qty || 1) + Number(el.dataset.pdQty)));
      panel.dataset.qty = q;
      $('#pd-qty').textContent = q;
      $('#pd-total').textContent = won(Number(panel.dataset.price) * q);
      return;
    }
    if ((el = t.closest('[data-pd-add]'))) {
      var p1 = $('#modal-panel');
      var sz = $('#pd-size').value;
      if (!sz) { toast('사이즈를 선택해 주세요'); return; }
      addToCart(el.dataset.pdAdd, sz, Number(p1.dataset.qty || 1));
      closeModal();
      return;
    }
    if ((el = t.closest('[data-pd-buy]'))) {
      var p2 = $('#modal-panel');
      var sz2 = $('#pd-size').value;
      if (!sz2) { toast('사이즈를 선택해 주세요'); return; }
      addToCart(el.dataset.pdBuy, sz2, Number(p2.dataset.qty || 1));
      closeModal();
      location.hash = '#/checkout';
      return;
    }

    /* copy order */
    if ((el = t.closest('[data-copy-order]'))) {
      var o1 = orders.filter(function (x) { return x.no === el.dataset.copyOrder; })[0];
      if (o1) copyText(orderText(o1));
      return;
    }
    if ((el = t.closest('[data-copy-order-admin]'))) {
      var o2 = orders.filter(function (x) { return x.no === el.dataset.copyOrderAdmin; })[0];
      if (o2) copyText(orderText(o2));
      return;
    }
    if ((el = t.closest('[data-copy-inq]'))) {
      var q1 = inquiries.filter(function (x) { return x.no === el.dataset.copyInq; })[0];
      if (q1) copyText('RAID SHOP 문의\n접수번호: ' + q1.no + '\n전화번호: ' + q1.phone + '\n' + q1.body);
      return;
    }

    /* admin */
    if (t.closest('[data-admin-login]')) { openAdminLogin(); return; }
    if (t.closest('[data-refresh-admin]')) { refreshAdmin(); return; }
    if (t.closest('[data-admin-logout]')) {
      isAdmin = false; sessionStorage.removeItem('rs.admin');
      location.hash = '#/'; render(); toast('로그아웃했어요');
      return;
    }
    if ((el = t.closest('[data-atab]'))) { adminTab = el.dataset.atab; render(); return; }
    if ((el = t.closest('[data-ofilter]'))) { orderFilter = el.dataset.ofilter; render(); return; }
    if ((el = t.closest('[data-ifilter]'))) { inqFilter = el.dataset.ifilter; render(); return; }
    if ((el = t.closest('[data-view-order]'))) { openAdminOrder(el.dataset.viewOrder); return; }
    if ((el = t.closest('[data-del-order]'))) {
      if (!confirm('이 주문을 삭제할까요?')) return;
      var delId = el.dataset.delOrder;
      orders = orders.filter(function (o) { return (o.id || o.no) !== delId; });
      persist(); render(); toast('삭제했어요');
      delRemote('orders/' + encodeURIComponent(delId));
      return;
    }
    if (t.closest('[data-reset-orders]')) {
      if (!orders.length) { toast('주문 내역이 없습니다'); return; }
      if (!confirm('주문 내역 ' + orders.length + '건을 모두 삭제할까요? 되돌릴 수 없습니다.')) return;
      orders = []; persist(); render(); toast('주문 내역을 초기화했어요');
      delRemote('orders'); return;
    }
    if ((el = t.closest('[data-inq-del]'))) {
      if (!confirm('이 문의를 삭제할까요?')) return;
      var delQ = el.dataset.inqDel;
      inquiries = inquiries.filter(function (q) { return (q.id || q.no) !== delQ; });
      persist(); render(); toast('삭제했어요');
      delRemote('inquiries/' + encodeURIComponent(delQ));
      return;
    }
    if (t.closest('[data-reset-inq]')) {
      if (!inquiries.length) { toast('문의가 없습니다'); return; }
      if (!confirm('문의 ' + inquiries.length + '건을 모두 삭제할까요? 되돌릴 수 없습니다.')) return;
      inquiries = []; persist(); render(); toast('문의를 초기화했어요');
      delRemote('inquiries'); return;
    }
    if ((el = t.closest('[data-inq-call]'))) { copyText(el.dataset.inqCall); return; }
    if ((el = t.closest('[data-inq-reply]'))) {
      var qq = inquiries.filter(function (x) { return (x.id || x.no) === el.dataset.inqReply; })[0];
      if (!qq) return;
      var reply = prompt('답변 메모 (고객에게는 보이지 않습니다)', qq.reply || '');
      if (reply === null) return;
      qq.reply = reply.trim(); persist(); render();
      patchInquiry(qq.id || qq.no, { reply: qq.reply });
      return;
    }

    /* limited admin */
    if ((el = t.closest('[data-lim-del]'))) {
      if (!confirm('이 한정판 상품을 삭제할까요?')) return;
      var limId = el.dataset.limDel;
      limited = limited.filter(function (p) { return p.id !== limId; });
      persist(); render(); toast('삭제했어요');
      delRemote('limitedProducts/' + encodeURIComponent(limId));
      return;
    }
    if ((el = t.closest('[data-lim-visible]'))) {
      var lp = limited.filter(function (p) { return p.id === el.dataset.limVisible; })[0];
      if (lp) {
        lp.visible = lp.visible === false; persist(); render();
        setSync('saving');
        fbReq('limitedProducts/' + encodeURIComponent(lp.id), 'PATCH', { visible: lp.visible })
          .then(function () { setSync('ok'); })
          .catch(function (e) { setSync('error', e.message); toast('서버 반영 실패 · 이 브라우저에만 저장했어요'); });
      }
      return;
    }
    if ((el = t.closest('[data-lim-edit]'))) {
      var ep = limited.filter(function (p) { return p.id === el.dataset.limEdit; })[0];
      if (!ep) return;
      var nm = prompt('상품명', ep.name); if (nm === null) return;
      var prc = prompt('가격(원)', ep.price); if (prc === null) return;
      var szs = prompt('사이즈(콤마 구분)', (ep.sizes || []).join(',')); if (szs === null) return;
      ep.name = nm.trim() || ep.name;
      ep.price = Number(String(prc).replace(/[^0-9]/g, '')) || ep.price;
      ep.sizes = szs.split(',').map(function (s) { return s.trim(); }).filter(Boolean);
      persist(); render(); toast('수정했어요');
      setSync('saving');
      fbReq('limitedProducts/' + encodeURIComponent(ep.id), 'PATCH',
        { name: ep.name, price: ep.price, sizes: ep.sizes })
        .then(function () { setSync('ok'); })
        .catch(function (e) { setSync('error', e.message); toast('서버 반영 실패 · 이 브라우저에만 저장했어요'); });
      return;
    }

    /* export */
    if (t.closest('[data-export-csv]')) { exportOrdersCsv(); return; }
    if (t.closest('[data-export-inq]')) { exportInqCsv(); return; }
    if (t.closest('[data-export-json]')) {
      download('raidshop-data-' + nowStamp().slice(0, 10) + '.json',
        JSON.stringify({ orders: orders, inquiries: inquiries, limited: limited }, null, 2), 'application/json');
      return;
    }
  });

  function orderText(o) {
    return 'RAID SHOP 주문\n주문번호: ' + o.no + '\n' +
      o.items.map(function (i) { return i.name + ' / ' + i.size + ' / ' + i.qty + '개'; }).join('\n') +
      '\n총액: ' + won(o.total) + '\n이름: ' + o.name + '\n전화번호: ' + o.phone + '\n주소: ' + o.addr +
      (o.memo ? '\n요청: ' + o.memo : '');
  }

  document.addEventListener('change', function (e) {
    var t = e.target;
    if (t.matches('[data-status]')) {
      var o = orders.filter(function (x) { return (x.id || x.no) === t.dataset.status; })[0];
      if (o) {
        o.status = t.value; persist();
        toast('상태를 "' + t.value + '"(으)로 바꿨어요');
        render();
        patchOrder(o.id || o.no, { status: o.status });
      }
      return;
    }
    if (t.matches('[data-inq-done]')) {
      var q = inquiries.filter(function (x) { return (x.id || x.no) === t.dataset.inqDone; })[0];
      if (q) {
        q.done = t.checked; persist(); render();
        patchInquiry(q.id || q.no, { done: q.done });
      }
      return;
    }
    if (t.id === 'lim-img-file' && t.files && t.files[0]) {
      var f = t.files[0];
      var rd = new FileReader();
      rd.onload = function () {
        var img = new Image();
        img.onload = function () {
          var max = 800;
          var sc = Math.min(1, max / Math.max(img.width, img.height));
          var cv = document.createElement('canvas');
          cv.width = Math.round(img.width * sc); cv.height = Math.round(img.height * sc);
          cv.getContext('2d').drawImage(img, 0, 0, cv.width, cv.height);
          var data = cv.toDataURL('image/jpeg', 0.8);
          $('#lim-img-url').value = '';
          $('#lim-preview').dataset.data = data;
          $('#lim-preview').innerHTML = '<img src="' + data + '" style="max-width:180px;border-radius:6px;border:1px solid var(--line)">';
        };
        img.src = rd.result;
      };
      rd.readAsDataURL(f);
    }
  });

  document.addEventListener('submit', function (e) {
    var f = e.target;
    if (f.id === 'order-form') { e.preventDefault(); placeOrder(f); return; }
    if (f.id === 'inquiry-form') { e.preventDefault(); placeInquiry(f); return; }
    if (f.id === 'admin-login-form') {
      e.preventDefault();
      var pw = $('#admin-pw').value;
      if (pw === ADMIN_PW) {
        isAdmin = true; sessionStorage.setItem('rs.admin', '1');
        closeModal(); location.hash = '#/admin'; render(); toast('관리자로 들어왔어요');
        refreshAdmin();
      } else {
        var wrap = $('#admin-pw').closest('.field');
        wrap.classList.add('is-error'); toast('비밀번호가 맞지 않습니다');
      }
      return;
    }
    if (f.id === 'lim-form') {
      e.preventDefault();
      var name = $('#lim-name').value.trim();
      var price = Number($('#lim-price').value.replace(/[^0-9]/g, ''));
      var brand = $('#lim-brand').value.trim() || 'LIMITED';
      var sizes = $('#lim-sizes').value.split(',').map(function (s) { return s.trim(); }).filter(Boolean);
      var desc = $('#lim-desc').value.trim();
      var url = $('#lim-img-url').value.trim();
      var data = $('#lim-preview').dataset.data || '';
      var img = data || url;
      if (!name) { toast('상품명을 입력해 주세요'); return; }
      if (!price) { toast('가격을 입력해 주세요'); return; }
      if (!img) { toast('상품 사진을 올리거나 주소를 입력해 주세요'); return; }
      var newLim = {
        id: 'limited-' + Date.now(), brand: 'limited', brandLabel: brand, no: 0,
        name: name, price: price, sizes: sizes.length ? sizes : ['S', 'M', 'L', 'XL', '2XL'],
        desc: desc || '한정판 상품', img: img, visible: true,
        createdAt: Date.now(), at: nowStamp()
      };
      limited.unshift(newLim);
      persist(); render();
      toast('한정판 상품을 추가했어요 · 메인과 한정판 탭에 바로 반영됩니다');
      setSync('saving');
      fbReq('limitedProducts/' + encodeURIComponent(newLim.id), 'PUT', newLim)
        .then(function () { setSync('ok'); toast('서버에 저장했어요 · 다른 기기에서도 보입니다'); })
        .catch(function (e) {
          newLim.pending = true; persist(); setSync('error', e.message);
          toast('서버 저장 실패 · 이 브라우저에만 저장했어요');
        });
      return;
    }
  });

  document.addEventListener('keydown', function (e) {
    if (e.key === 'Escape') {
      if (!$('#modal').hidden) closeModal();
      else if ($('#cart-drawer').classList.contains('is-open')) closeDrawer();
    }
  });

  window.addEventListener('hashchange', render);

  /* ------------------------------------------------------------ boot */
  render();
  syncCart();
  loadLimitedRemote(false);
  if (isAdmin) refreshAdmin();
})();
