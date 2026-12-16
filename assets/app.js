/* 이모딱지 — 앱 로직
   · 클릭 1번 = 클립보드에 PNG 복사 (WebP 표시 → PNG 재인코딩)
   · 즐겨찾기·최근 사용·배경·테마는 이 기기(localStorage)에만
   · 서버 전송·쿠키·분석 0 */
(function () {
  'use strict';

  var DATA = JSON.parse(document.getElementById('stk-data').textContent);
  var PACKS = [
    { key: 'reaction', name: '마음', desc: '감정을 한 장으로' },
    { key: 'cheer', name: '응원', desc: '칭찬·격려·축하' },
    { key: 'daily', name: '일상', desc: '밥·잠·커피·퇴근' },
    { key: 'work', name: '업무', desc: '확인·회의·집중' },
    { key: 'cozy', name: '데스크 버디', desc: '손그림 곰돌이 18종' },
    { key: 'mono', name: '모노 데스크', desc: '라인 스티커 18종' }
  ];
  var K = { fav: 'imoddakji:fav', recent: 'imoddakji:recent', bg: 'imoddakji:bg', theme: 'imoddakji:theme' };
  var BY_ID = {};
  DATA.forEach(function (s) { BY_ID[s.id] = s; });

  var state = {
    cat: 'all',
    q: '',
    bg: 'transparent',
    fav: load(K.fav, []),
    recent: load(K.recent, [])
  };
  if (!Array.isArray(state.fav)) state.fav = [];
  if (!Array.isArray(state.recent)) state.recent = [];

  function load(key, dflt) {
    try { var v = JSON.parse(localStorage.getItem(key)); return v == null ? dflt : v; }
    catch (e) { return dflt; }
  }
  function save(key, v) {
    try { localStorage.setItem(key, JSON.stringify(v)); } catch (e) { /* 저장 막힘: 조용히 무시 */ }
  }
  function esc(s) {
    return String(s).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  }
  function $(sel) { return document.querySelector(sel); }

  /* ── 테마 ─────────────────────────────────────────── */
  var theme = load(K.theme, 'auto');
  function applyTheme() {
    var dark = theme === 'dark' || (theme === 'auto' && matchMedia('(prefers-color-scheme: dark)').matches);
    document.documentElement.setAttribute('data-theme', dark ? 'dark' : 'light');
    var btn = $('#themeBtn');
    if (btn) btn.setAttribute('aria-label', dark ? '밝게 보기' : '어둡게 보기');
  }
  applyTheme();
  matchMedia('(prefers-color-scheme: dark)').addEventListener('change', function () {
    if (theme === 'auto') { applyTheme(); render(); }
  });
  $('#themeBtn').addEventListener('click', function () {
    var dark = document.documentElement.getAttribute('data-theme') === 'dark';
    theme = dark ? 'light' : 'dark';
    save(K.theme, theme);
    applyTheme();
    render();
  });

  /* ── 배경 모드 ─────────────────────────────────────── */
  function applyBg() {
    document.body.setAttribute('data-bg', state.bg);
    document.querySelectorAll('.bgseg').forEach(function (seg) {
      seg.querySelectorAll('button').forEach(function (b) {
        var on = b.dataset.bg === state.bg;
        b.classList.toggle('on', on);
        b.setAttribute('aria-pressed', on ? 'true' : 'false');
      });
    });
  }
  function setBg(bg) {
    if (state.bg === bg) return;
    state.bg = bg; save(K.bg, bg); applyBg(); render();
  }
  state.bg = load(K.bg, 'transparent');
  if (['transparent', 'white', 'dark'].indexOf(state.bg) < 0) state.bg = 'transparent';

  /* ── 이미지 경로(모노는 다크 변형) ─────────────────── */
  function srcFor(item) {
    var dark = document.documentElement.getAttribute('data-theme') === 'dark';
    if (item.srcDark && (state.bg === 'dark' || dark)) return item.srcDark;
    return item.src;
  }

  /* ── 렌더 ─────────────────────────────────────────── */
  var sectionsEl = $('#sections');
  var chipsEl = $('#chips');
  var emptyEl = $('#empty');

  function counts() {
    var c = { all: DATA.length };
    DATA.forEach(function (s) { c[s.pack] = (c[s.pack] || 0) + 1; });
    return c;
  }

  function renderChips() {
    var c = counts();
    var html = '<button class="chip" role="tab" data-cat="all" aria-selected="' + (state.cat === 'all') + '">전체 <em>' + c.all + '</em></button>';
    PACKS.forEach(function (p) {
      html += '<button class="chip" role="tab" data-cat="' + p.key + '" aria-selected="' + (state.cat === p.key) + '">' +
        esc(p.name) + ' <em>' + (c[p.key] || 0) + '</em></button>';
    });
    chipsEl.innerHTML = html;
  }

  // 그림 안에 이미 글자가 있는 리액션 세트는 이름을 또 쓰지 않는다(중복 방지)
  function showName(item) { return item.pack === 'cozy' || item.pack === 'mono'; }

  function card(item) {
    var s = srcFor(item);
    var fav = state.fav.indexOf(item.id) >= 0;
    return '<article class="stk' + (showName(item) ? '' : ' no-name') + '" data-id="' + item.id + '">' +
      '<button class="stk-btn" type="button" aria-label="' + esc(item.ko) + ' 복사하기">' +
      '<span class="stk-media"><img src="' + s + '" alt="' + esc(item.ko) + ' 스티커" width="480" height="480" loading="lazy" decoding="async"></span>' +
      (showName(item) ? '<span class="stk-name">' + esc(item.ko) + '</span>' : '') +
      '</button>' +
      '<button class="stk-fav" type="button" aria-pressed="' + fav + '" aria-label="' + esc(item.ko) + ' 즐겨찾기" title="즐겨찾기">' +
      '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3.6l2.6 5.5 5.9.8-4.3 4.1 1.1 5.9L12 17.1l-5.3 2.8 1.1-5.9L3.5 9.9l5.9-.8z"/></svg></button>' +
      '<button class="stk-save" type="button" aria-label="' + esc(item.ko) + ' PNG 저장" title="PNG 저장">' +
      '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 4v11M7.6 10.6L12 15l4.4-4.4M5 19h14"/></svg></button>' +
      '</article>';
  }

  function match(item) {
    if (state.cat !== 'all' && item.pack !== state.cat) return false;
    if (!state.q) return true;
    var q = state.q.toLowerCase();
    return (item.ko + ' ' + item.tags).toLowerCase().indexOf(q) >= 0;
  }

  function render() {
    renderChips();
    var list = DATA.filter(match);
    var html = '';
    if (state.q) {
      if (list.length) {
        html = '<section class="section-block"><div class="sec-top"><h3>‘' + esc(state.q) + '’ 검색 결과</h3><span>' + list.length + '종</span></div>' +
          '<div class="grid">' + list.map(card).join('') + '</div></section>';
      }
    } else {
      PACKS.forEach(function (p) {
        if (state.cat !== 'all' && state.cat !== p.key) return;
        var items = DATA.filter(function (s) { return s.pack === p.key; });
        if (!items.length) return;
        html += '<section class="section-block" id="sec-' + p.key + '"><div class="sec-top"><h3>' + esc(p.name) + '</h3>' +
          '<span>' + esc(p.desc) + ' · ' + items.length + '종</span></div>' +
          '<div class="grid">' + items.map(card).join('') + '</div></section>';
      });
    }
    sectionsEl.innerHTML = html;
    emptyEl.hidden = !(state.q && !list.length);
    renderTrays();
  }

  function miniCard(item) {
    return '<button class="mini" type="button" data-id="' + item.id + '" title="' + esc(item.ko) + ' 복사" aria-label="' + esc(item.ko) + ' 복사">' +
      '<img src="' + srcFor(item) + '" alt="" width="480" height="480" loading="lazy" decoding="async"></button>';
  }

  function renderTrays() {
    var recent = state.recent.map(function (id) { return BY_ID[id]; }).filter(Boolean).slice(0, 14);
    var favs = state.fav.map(function (id) { return BY_ID[id]; }).filter(Boolean).slice(0, 24);
    $('#recentBlock').hidden = recent.length === 0;
    $('#favBlock').hidden = favs.length === 0;
    $('#recentRow').innerHTML = recent.map(miniCard).join('');
    $('#favRow').innerHTML = favs.map(miniCard).join('');
    $('#favCount').textContent = favs.length ? favs.length + '개' : '';
    $('#tray').hidden = recent.length === 0 && favs.length === 0;
  }

  chipsEl.addEventListener('click', function (e) {
    var b = e.target.closest('.chip');
    if (!b) return;
    state.cat = b.dataset.cat;
    render();
  });

  /* ── 검색 ─────────────────────────────────────────── */
  var searchEl = $('#search');
  var t = null;
  searchEl.addEventListener('input', function () {
    clearTimeout(t);
    t = setTimeout(function () {
      state.q = searchEl.value.trim();
      render();
    }, 110);
  });
  $('#resetSearch').addEventListener('click', function () {
    searchEl.value = ''; state.q = ''; render(); searchEl.focus();
  });
  document.addEventListener('keydown', function (e) {
    if (e.key === '/' && document.activeElement !== searchEl) {
      e.preventDefault(); searchEl.focus();
    }
  });

  /* ── 복사·저장 ────────────────────────────────────── */
  function toPng(url, bg) {
    return fetch(url, { cache: 'force-cache' })
      .then(function (r) {
        if (!r.ok) throw new Error('img ' + r.status);
        return r.blob();
      })
      .then(function (blob) {
        if (window.createImageBitmap) return createImageBitmap(blob);
        return new Promise(function (res, rej) {
          var im = new Image();
          im.onload = function () { res(im); };
          im.onerror = rej;
          im.src = URL.createObjectURL(blob);
        });
      })
      .then(function (src) {
        var w = src.width || 480, h = src.height || 480;
        var c = document.createElement('canvas');
        c.width = w; c.height = h;
        var ctx = c.getContext('2d');
        ctx.imageSmoothingQuality = 'high';
        if (bg === 'white') { ctx.fillStyle = '#FFFFFF'; ctx.fillRect(0, 0, w, h); }
        else if (bg === 'dark') { ctx.fillStyle = '#14100C'; ctx.fillRect(0, 0, w, h); }
        ctx.drawImage(src, 0, 0, w, h);
        return new Promise(function (res, rej) {
          c.toBlob(function (b) { b ? res(b) : rej(new Error('encode')); }, 'image/png');
        });
      });
  }

  function supportsClipboardImage() {
    return !!(navigator.clipboard && navigator.clipboard.write && window.ClipboardItem && window.isSecureContext);
  }

  function copyItem(item) {
    var url = srcFor(item);
    if (!supportsClipboardImage()) {
      saveItem(item, true);
      return;
    }
    try {
      var png = toPng(url, 'transparent');
      var ci = new ClipboardItem({ 'image/png': png });
      navigator.clipboard.write([ci]).then(function () {
        pushRecent(item.id);
        toast('복사했어요 — <b>' + esc(item.ko) + '</b> · 카톡에 붙여넣기(Ctrl+V)', [
          { label: '저장', fn: function () { saveItem(item); } },
          { label: '크게 보기', fn: function () { openDetail(item, 'copy'); } }
        ]);
      }).catch(function () {
        saveItem(item, true);
      });
    } catch (err) {
      saveItem(item, true);
    }
  }

  function saveItem(item, fallbackNote) {
    var bg = state.bg;
    toastShow('<span class="spin"></span>PNG 만드는 중…', [], 2600);
    toPng(srcFor(item), bg).then(function (blob) {
      var name = '이모딱지-' + item.ko.replace(/[\\/:*?"<>|]/g, '') + '.png';
      var a = document.createElement('a');
      a.href = URL.createObjectURL(blob);
      a.download = name;
      document.body.appendChild(a);
      a.click();
      a.remove();
      setTimeout(function () { URL.revokeObjectURL(a.href); }, 4000);
      pushRecent(item.id);
      toast('PNG로 저장했어요 — <b>' + esc(item.ko) + '</b>' +
        (fallbackNote ? ' · 이 브라우저는 그림 복사를 막아 두었어요' : ''));
    }).catch(function () {
      toast('저장에 실패했어요. 잠시 뒤 다시 눌러 주세요.');
    });
  }

  function pushRecent(id) {
    state.recent = [id].concat(state.recent.filter(function (x) { return x !== id; })).slice(0, 24);
    save(K.recent, state.recent);
    renderTrays();
  }

  function toggleFav(id) {
    var i = state.fav.indexOf(id);
    if (i >= 0) state.fav.splice(i, 1);
    else state.fav.unshift(id);
    save(K.fav, state.fav);
    var item = BY_ID[id];
    document.querySelectorAll('.stk[data-id="' + id + '"] .stk-fav').forEach(function (b) {
      b.setAttribute('aria-pressed', i >= 0 ? 'false' : 'true');
    });
    renderTrays();
    if (item) toast(i >= 0 ? '<b>' + esc(item.ko) + '</b> 즐겨찾기에서 뺐어요' : '<b>' + esc(item.ko) + '</b> 즐겨찾기에 담았어요');
  }

  /* ── 토스트 ───────────────────────────────────────── */
  var toastEl = $('#toast'), toastTxt = $('#toastTxt'), toastActs = $('#toastActs'), toastIco = $('#toastIco');
  var toastTimer = null;
  function toast(html, acts, ms) {
    toastShow(html, acts || [], ms || 4200);
  }
  function toastShow(html, acts, ms) {
    toastTxt.innerHTML = html;
    toastIco.innerHTML = '✓';
    toastActs.innerHTML = '';
    (acts || []).forEach(function (a) {
      var b = document.createElement('button');
      b.type = 'button';
      b.textContent = a.label;
      b.addEventListener('click', function () { hideToast(); a.fn(); });
      toastActs.appendChild(b);
    });
    toastEl.hidden = false;
    requestAnimationFrame(function () { toastEl.classList.add('show'); });
    clearTimeout(toastTimer);
    toastTimer = setTimeout(hideToast, ms);
  }
  function hideToast() {
    toastEl.classList.remove('show');
    clearTimeout(toastTimer);
    setTimeout(function () { toastEl.hidden = true; }, 280);
  }

  /* ── 카드 상호작용 ─────────────────────────────────── */
  var pressTimer = null, pressMoved = false, suppressClick = false;

  function bindPress(root) {
    root.addEventListener('pointerdown', function (e) {
      var cardEl = e.target.closest('.stk, .mini');
      if (!cardEl || e.target.closest('.stk-fav, .stk-save')) return;
      pressMoved = false; suppressClick = false;
      pressTimer = setTimeout(function () {
        suppressClick = true;
        openDetail(BY_ID[cardEl.dataset.id], 'press');
      }, 480);
    });
    ['pointermove', 'pointercancel', 'pointerup', 'pointerleave'].forEach(function (ev) {
      root.addEventListener(ev, function (e) {
        if (ev === 'pointermove') {
          pressMoved = true;
          if (pressMoved) { clearTimeout(pressTimer); }
        } else {
          clearTimeout(pressTimer);
        }
      });
    });
  }
  bindPress(sectionsEl);
  bindPress($('#tray'));

  function handleCardClick(e) {
    var favBtn = e.target.closest('.stk-fav');
    if (favBtn) {
      var host = favBtn.closest('.stk');
      toggleFav(host.dataset.id);
      return;
    }
    var saveBtn = e.target.closest('.stk-save');
    if (saveBtn) {
      saveItem(BY_ID[saveBtn.closest('.stk').dataset.id]);
      return;
    }
    var mini = e.target.closest('.mini');
    if (mini) { copyItem(BY_ID[mini.dataset.id]); return; }
    var btn = e.target.closest('.stk-btn');
    if (btn) {
      if (suppressClick) { suppressClick = false; return; }
      copyItem(BY_ID[btn.closest('.stk').dataset.id]);
    }
  }
  sectionsEl.addEventListener('click', handleCardClick);
  $('#tray').addEventListener('click', handleCardClick);

  $('#clearRecent').addEventListener('click', function () {
    state.recent = []; save(K.recent, state.recent); renderTrays();
    toast('최근 쓴 스티커를 지웠어요');
  });

  /* ── 상세 보기 ────────────────────────────────────── */
  var dlg = $('#detail');
  var detailItem = null;
  var detailOpenedAt = 0;
  function openDetail(item, from) {
    if (!item || !dlg) return;
    detailItem = item;
    $('#detailImg').src = srcFor(item);
    $('#detailImg').alt = item.ko + ' 스티커';
    $('#detailName').textContent = item.ko;
    var tags = item.tags.split(' ').slice(0, 5).filter(function (t) { return t.length > 1; });
    $('#detailTags').innerHTML = tags.map(function (x) { return '<span>' + esc(x) + '</span>'; }).join('');
    var fav = state.fav.indexOf(item.id) >= 0;
    var fb = $('#detailFav');
    fb.setAttribute('aria-pressed', fav ? 'true' : 'false');
    fb.textContent = fav ? '즐겨찾기 해제' : '즐겨찾기';
    detailOpenedAt = Date.now();
    if (typeof dlg.showModal === 'function') dlg.showModal();
    else dlg.setAttribute('open', '');
  }
  function closeDetail() {
    if (typeof dlg.close === 'function') dlg.close();
    else dlg.removeAttribute('open');
  }
  if (dlg) {
    $('#detailClose').addEventListener('click', closeDetail);
    dlg.addEventListener('click', function (e) {
      // 길게 눌러 열자마자 손을 떼면 배경 클릭으로 잡혀 닫히므로 0.4초는 무시한다
      if (e.target === dlg && Date.now() - detailOpenedAt > 400) closeDetail();
    });
    $('#detailCopy').addEventListener('click', function () { if (detailItem) copyItem(detailItem); });
    $('#detailSave').addEventListener('click', function () { if (detailItem) saveItem(detailItem); });
    $('#detailFav').addEventListener('click', function () {
      if (!detailItem) return;
      toggleFav(detailItem.id);
      var fav = state.fav.indexOf(detailItem.id) >= 0;
      this.setAttribute('aria-pressed', fav ? 'true' : 'false');
      this.textContent = fav ? '즐겨찾기 해제' : '즐겨찾기';
    });
    dlg.querySelectorAll('.bgseg button').forEach(function (b) {
      b.addEventListener('click', function () { setBg(b.dataset.bg); });
    });
  }
  document.querySelectorAll('.bar .bgseg button').forEach(function (b) {
    b.addEventListener('click', function () { setBg(b.dataset.bg); });
  });

  /* ── 설치 · 서비스워커 ────────────────────────────── */
  var installEvt = null;
  var installBtn = $('#installBtn');
  window.addEventListener('beforeinstallprompt', function (e) {
    e.preventDefault();
    installEvt = e;
    if (installBtn) installBtn.hidden = false;
  });
  if (installBtn) {
    installBtn.addEventListener('click', function () {
      if (!installEvt) return;
      installEvt.prompt();
      installEvt.userChoice.then(function () { installEvt = null; installBtn.hidden = true; });
    });
  }
  window.addEventListener('appinstalled', function () { if (installBtn) installBtn.hidden = true; });

  if ('serviceWorker' in navigator) {
    window.addEventListener('load', function () {
      navigator.serviceWorker.register('sw.js').catch(function () { /* 오프라인 캐시 없이도 동작 */ });
    });
  }

  /* ── 스티키 바 그림자 ─────────────────────────────── */
  var bar = document.querySelector('.bar');
  if (bar && 'IntersectionObserver' in window) {
    var sentinel = document.createElement('div');
    bar.parentNode.insertBefore(sentinel, bar);
    new IntersectionObserver(function (es) {
      bar.classList.toggle('is-stuck', !es[0].isIntersecting);
    }, { rootMargin: '-70px 0px 0px 0px' }).observe(sentinel);
  }

  applyBg();
  render();
  window.__imo = { state: state, data: DATA, copyItem: copyItem, saveItem: saveItem, openDetail: openDetail };
})();
