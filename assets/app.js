/* 이모딱지 — 앱 로직
   · 클릭 1번 = 클립보드에 PNG 복사(항상 투명) / 저장은 PNG 파일
   · 즐겨찾기·최근 사용·배경·테마는 이 기기(localStorage)에만
   · 스티커 기록을 서버로 보내지 않는다(호스팅 정책상 접속 기록은 남을 수 있음) */
(function () {
  'use strict';

  var DATA = JSON.parse(document.getElementById('stk-data').textContent);
  var PACKS = [
    { key: 'reaction', name: '마음', desc: '감정을 한 장으로' },
    { key: 'cheer', name: '응원', desc: '칭찬·격려·축하' },
    { key: 'daily', name: '일상', desc: '밥·잠·커피·퇴근' },
    { key: 'work', name: '업무', desc: '확인·회의·집중' },
    { key: 'cozy', name: '데스크 버디', desc: '손그림 곰돌이' },
    { key: 'mono', name: '모노 데스크', desc: '라인 스티커' }
  ];
  var K = { fav: 'imoddakji:fav', recent: 'imoddakji:recent', bg: 'imoddakji:bg', theme: 'imoddakji:theme' };
  var BY_ID = {};
  DATA.forEach(function (s) { BY_ID[s.id] = s; });

  var state = {
    cat: 'all',
    q: '',
    bg: 'transparent',
    fav: load(K.fav, []),
    recent: load(K.recent, []),
    storeOK: true
  };
  if (!Array.isArray(state.fav)) state.fav = [];
  if (!Array.isArray(state.recent)) state.recent = [];

  function load(key, dflt) {
    try { var v = JSON.parse(localStorage.getItem(key)); return v == null ? dflt : v; }
    catch (e) { return dflt; }
  }
  function save(key, v) {
    try { localStorage.setItem(key, JSON.stringify(v)); return true; }
    catch (e) {
      if (state.storeOK) {
        state.storeOK = false;
        toast('이 브라우저가 기기 저장을 막고 있어요 — 즐겨찾기는 이번 접속에서만 유지돼요.');
      }
      return false;
    }
  }
  function esc(s) {
    return String(s).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  }
  function $(sel) { return document.querySelector(sel); }

  /* ── 테마 ─────────────────────────────────────────── */
  var theme = load(K.theme, 'auto');
  function systemDark() { return matchMedia('(prefers-color-scheme: dark)').matches; }
  function isDark() {
    return document.documentElement.getAttribute('data-theme') === 'dark';
  }
  function applyTheme() {
    var dark = theme === 'dark' || (theme === 'auto' && systemDark());
    document.documentElement.setAttribute('data-theme', dark ? 'dark' : 'light');
    var btn = $('#themeBtn');
    if (btn) btn.setAttribute('aria-label', dark ? '밝게 보기' : '어둡게 보기');
  }
  applyTheme();
  matchMedia('(prefers-color-scheme: dark)').addEventListener('change', function () {
    if (theme === 'auto') { applyTheme(); refresh(); }
  });
  $('#themeBtn').addEventListener('click', function () {
    theme = isDark() ? 'light' : 'dark';
    save(K.theme, theme);
    applyTheme();
    refresh();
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
    state.bg = bg; save(K.bg, bg); applyBg(); refresh();
    if (detailItem) syncDetailImage();   // 상세 창 이미지도 함께 바꾼다
  }
  state.bg = load(K.bg, 'transparent');
  if (['transparent', 'white', 'dark'].indexOf(state.bg) < 0) state.bg = 'transparent';

  /* ── 이미지 경로 ──────────────────────────────────── */
  // 화면 표시용: 실제로 보이는 미리보기 배경의 밝기에 맞춰 모노 세트의 선 색을 고른다.
  //   흰색 → 검정 선(원본), 짙은 → 흰 선(_d), 투명 → 라이트 테마는 검정 선 / 다크 테마는 흰 선
  //   (투명 체크보드도 테마를 따라 밝게/어둡게 바뀐다: 라이트 #ffffff/#ece8e1, 다크 #1e2430/#28303f)
  function bgIsDark() {
    if (state.bg === 'white') return false;
    if (state.bg === 'dark') return true;
    return isDark();
  }
  function srcFor(item) {
    if (item.srcDark && bgIsDark()) return item.srcDark;
    return item.src;
  }
  // 복사·저장용: 붙여넣을 곳(카톡·노션)이 밝은 화면인 경우가 많아 항상 어두운 선 원본을 쓴다.
  function flatSrc(item) { return item.src; }

  /* ── 칩 ───────────────────────────────────────────── */
  var chipsEl = $('#chips');
  function buildChips() {
    var c = { all: DATA.length };
    DATA.forEach(function (s) { c[s.pack] = (c[s.pack] || 0) + 1; });
    var html = '<button class="chip" role="tab" id="chip-all" data-cat="all" aria-controls="sections" aria-selected="false" tabindex="-1">전체 <em>' + c.all + '</em></button>';
    PACKS.forEach(function (p, i) {
      html += '<button class="chip" role="tab" id="chip-' + p.key + '" data-cat="' + p.key + '" aria-controls="sections" aria-selected="false" tabindex="-1">' +
        esc(p.name) + ' <em>' + (c[p.key] || 0) + '</em></button>';
    });
    chipsEl.innerHTML = html;
  }
  function syncChips() {
    chipsEl.querySelectorAll('.chip').forEach(function (b) {
      var on = b.dataset.cat === state.cat;
      b.setAttribute('aria-selected', on ? 'true' : 'false');
      b.setAttribute('tabindex', on ? '0' : '-1');
      if (on && chipsEl.scrollWidth > chipsEl.clientWidth + 1) {
        // 칩이 한 줄에 다 들어가지 못해 가로 스크롤되는 경우에만 칩 줄을 가로로 움직인다
        var target = b.offsetLeft - (chipsEl.clientWidth - b.offsetWidth) / 2;
        if (chipsEl.scrollTo) chipsEl.scrollTo({ left: Math.max(0, target), behavior: 'smooth' });
        else chipsEl.scrollLeft = Math.max(0, target);
      }
    });
  }
  buildChips();

  chipsEl.addEventListener('click', function (e) {
    var b = e.target.closest('.chip');
    if (!b) return;
    state.cat = b.dataset.cat;
    syncChips();
    render();
  });
  chipsEl.addEventListener('keydown', function (e) {
    var keys = { ArrowRight: 1, ArrowLeft: -1, Home: 'h', End: 'e' };
    if (!(e.key in keys)) return;
    var list = Array.prototype.slice.call(chipsEl.querySelectorAll('.chip'));
    var i = list.indexOf(document.activeElement);
    if (i < 0) return;
    var n = keys[e.key];
    var j = n === 'h' ? 0 : n === 'e' ? list.length - 1 : (i + n + list.length) % list.length;
    e.preventDefault();
    list[j].focus();
    state.cat = list[j].dataset.cat;
    syncChips();
    render();
  });

  /* ── 렌더 ─────────────────────────────────────────── */
  var sectionsEl = $('#sections');
  var emptyEl = $('#empty');

  function showName(item) { return item.pack === 'cozy' || item.pack === 'mono'; }

  function packName(key) {
    for (var i = 0; i < PACKS.length; i++) if (PACKS[i].key === key) return PACKS[i].name;
    return '';
  }
  function card(item) {
    var s = srcFor(item);
    var fav = state.fav.indexOf(item.id) >= 0;
    var label = item.ko + (dupeNames[item.ko] ? ' · ' + packName(item.pack) : '');
    return '<article class="stk' + (showName(item) ? '' : ' no-name') + '" data-id="' + item.id + '">' +
      '<button class="stk-btn" type="button" aria-label="' + esc(label) + ' 복사하기">' +
      '<span class="stk-media"><img src="' + s + '" alt="' + esc(label) + ' 스티커" width="480" height="480" loading="lazy" decoding="async" draggable="false"></span>' +
      (showName(item) ? '<span class="stk-name">' + esc(item.ko) + '</span>' : '') +
      '</button>' +
      '<div class="stk-foot">' +
      '<button class="stk-fav" type="button" aria-pressed="' + fav + '" aria-label="' + esc(item.ko) + ' 즐겨찾기" title="즐겨찾기">' +
      '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3.6l2.6 5.5 5.9.8-4.3 4.1 1.1 5.9L12 17.1l-5.3 2.8 1.1-5.9L3.5 9.9l5.9-.8z"/></svg></button>' +
      '<button class="stk-save" type="button" aria-label="' + esc(item.ko) + ' PNG 저장" title="PNG 저장">' +
      '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 4v11M7.6 10.6L12 15l4.4-4.4M5 19h14"/></svg></button>' +
      '<button class="stk-share" type="button" hidden aria-label="' + esc(item.ko) + ' 카톡·앱으로 보내기" title="카톡·앱으로 보내기">' +
      '<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="18" cy="5.5" r="2.4"/><circle cx="6" cy="12" r="2.4"/><circle cx="18" cy="18.5" r="2.4"/><path d="M8.2 10.8l7.6-4.2M8.2 13.2l7.6 4.2"/></svg></button>' +
      '</div>' +
      '</article>';
  }

  var dupeNames = {};
  DATA.forEach(function (s) { dupeNames[s.ko] = (dupeNames[s.ko] || 0) + 1; });

  function match(item) {
    if (state.cat !== 'all' && item.pack !== state.cat) return false;
    if (!state.q) return true;
    var q = state.q.toLowerCase();
    return (item.ko + ' ' + item.tags).toLowerCase().indexOf(q) >= 0;
  }

  function render() {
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
    syncShareButtons();
  }

  // 테마·배경이 바뀌면 그림 경로만 다시 계산한다(포커스·스크롤 유지)
  function refresh() {
    document.querySelectorAll('.stk').forEach(function (el) {
      var item = BY_ID[el.dataset.id];
      var img = el.querySelector('img');
      if (item && img) {
        var s = srcFor(item);
        if (img.getAttribute('src') !== s) img.setAttribute('src', s);
      }
    });
    document.querySelectorAll('#tray .mini').forEach(function (el) {
      var item = BY_ID[el.dataset.id];
      var img = el.querySelector('img');
      if (item && img) {
        var s = srcFor(item);
        if (img.getAttribute('src') !== s) img.setAttribute('src', s);
      }
    });
    if (detailItem) syncDetailImage();
  }

  function miniCard(item) {
    return '<button class="mini" type="button" data-id="' + item.id + '" title="' + esc(item.ko) + ' 복사" aria-label="' + esc(item.ko) + ' 복사">' +
      '<img src="' + srcFor(item) + '" alt="" width="480" height="480" loading="lazy" decoding="async" draggable="false"></button>';
  }

  function renderTrays() {
    var recent = state.recent.map(function (id) { return BY_ID[id]; }).filter(Boolean).slice(0, 14);
    var favs = state.fav.map(function (id) { return BY_ID[id]; }).filter(Boolean);
    $('#recentBlock').hidden = recent.length === 0;
    $('#favBlock').hidden = favs.length === 0;
    $('#recentRow').innerHTML = recent.map(miniCard).join('');
    $('#favRow').innerHTML = favs.map(miniCard).join('');
    $('#favCount').textContent = favs.length ? favs.length + '개' : '';
    $('#tray').hidden = recent.length === 0 && favs.length === 0;
  }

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
    searchEl.value = ''; state.q = ''; state.cat = 'all';
    syncChips(); render(); searchEl.focus();
  });
  document.addEventListener('keydown', function (e) {
    if (e.key === '/' && document.activeElement !== searchEl) {
      e.preventDefault(); searchEl.focus();
    }
  });

  /* ── PNG 만들기 ───────────────────────────────────── */
  function toPng(url, bg) {
    var bitmap = null, objUrl = null;
    return fetch(url, { cache: 'force-cache' })
      .then(function (r) {
        if (!r.ok) throw new Error('img ' + r.status);
        return r.blob();
      })
      .then(function (blob) {
        if (window.createImageBitmap) {
          return createImageBitmap(blob).then(function (b) { bitmap = b; return b; });
        }
        return new Promise(function (res, rej) {
          var im = new Image();
          im.onload = function () { bitmap = im; res(im); };
          im.onerror = rej;
          objUrl = URL.createObjectURL(blob);
          im.src = objUrl;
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
          c.toBlob(function (b) {
            if (bitmap && bitmap.close) { try { bitmap.close(); } catch (e2) {} }
            if (objUrl) URL.revokeObjectURL(objUrl);
            b ? res(b) : rej(new Error('encode'));
          }, 'image/png');
        });
      });
  }

  function inApp() {
    var ua = navigator.userAgent || '';
    return /KAKAOTALK|NAVER\(inapp|Instagram|FBAN|FBAV|Line\//i.test(ua);
  }

  function isMobile() {
    var ua = navigator.userAgent || '';
    return /Android|iPhone|iPad|iPod/i.test(ua) || (navigator.maxTouchPoints > 1 && /Mobile/i.test(ua));
  }

  function supportsClipboardImage() {
    return !!(navigator.clipboard && navigator.clipboard.write && window.ClipboardItem && window.isSecureContext);
  }

  /* ── 카톡·앱으로 보내기 (파일 공유) ─────────────────── */
  // navigator.canShare는 실제 File 객체가 필요하므로 작은 진짜 PNG로 지원 여부를 먼저 확인한다.
  function shareProbeFile() {
    if (shareProbeFile.file) return shareProbeFile.file;
    try {
      var b64 = 'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII=';
      var raw = atob(b64), bytes = new Uint8Array(raw.length);
      for (var i = 0; i < raw.length; i++) bytes[i] = raw.charCodeAt(i);
      shareProbeFile.file = new File([bytes], '이모딱지.png', { type: 'image/png' });
      return shareProbeFile.file;
    } catch (e) { return null; }
  }

  function supportsFileShare() {
    if (!navigator.share || !navigator.canShare || typeof File !== 'function') return false;
    var f = shareProbeFile();
    if (!f) return false;
    try { return !!navigator.canShare({ files: [f] }); } catch (e) { return false; }
  }

  function offerShare() { return isMobile() || supportsFileShare(); }

  function syncShareButtons() {
    var show = offerShare();
    document.querySelectorAll('.stk-share').forEach(function (b) { b.hidden = !show; });
    var ds = $('#detailShare');
    if (ds) ds.hidden = !show;
  }

  function fileName(item) {
    return '이모딱지-' + item.ko.replace(/[\\/:*?"<>|]/g, '') + '.png';
  }

  function openImage(blob) {
    var url = URL.createObjectURL(blob);
    var w = window.open(url, '_blank', 'noopener');
    if (!w) {
      // 팝업이 막히면 같은 창에서 연다
      location.href = url;
    }
    setTimeout(function () { URL.revokeObjectURL(url); }, 60000);
  }

  /* ── 복사 ─────────────────────────────────────────── */
  function copyActions(item) {
    var acts = [];
    if (offerShare()) acts.push({ label: '카톡·앱으로 보내기', fn: function () { shareItem(item); } });
    acts.push({ label: 'PNG 저장', fn: function () { saveItem(item); } });
    return acts;
  }

  function copyDone(item) {
    pushRecent(item.id);
    var mobile = isMobile();
    var msg = mobile
      ? '복사했어요 — 카톡은 <b>카톡·앱으로 보내기</b> 또는 <b>키보드 클립보드</b>를 쓰세요'
      : '복사했어요 — <b>' + esc(item.ko) + '</b> · 이제 붙여넣기만 하세요';
    say(msg, copyActions(item), mobile ? 8000 : 5200, 'ok');
  }

  function copyItem(item) {
    if (!supportsClipboardImage()) {
      saveItem(item, true);
      return;
    }
    try {
      var png = toPng(flatSrc(item), 'transparent');
      var ci = new ClipboardItem({ 'image/png': png });
      navigator.clipboard.write([ci]).then(function () {
        copyDone(item);
      }).catch(function (err) {
        // 권한·일시 실패는 한 번 더 기회를 주고, 그 밖의 실패는 저장으로 안내한다
        if (err && (err.name === 'NotAllowedError' || err.name === 'SecurityError')) {
          say('브라우저가 복사를 막았어요. 카톡·앱으로 보내거나 PNG로 저장할까요?', copyActions(item), 9000, 'warn');
        } else {
          saveItem(item, true);
        }
      });
    } catch (err) {
      saveItem(item, true);
    }
  }

  /* ── 카톡·앱으로 보내기 ─────────────────────────────── */
  function shareFallback(item) {
    saveItem(item, '이 브라우저는 카톡·앱으로 바로 보내기를 지원하지 않아 PNG로 준비했어요. ');
  }

  function shareError(err, item) {
    if (err && err.name === 'AbortError') return;   // 공유창을 닫은 것뿐이므로 안내하지 않는다
    shareFallback(item);
  }

  function shareItem(item) {
    if (!item) return;
    if (typeof File !== 'function' || !navigator.share) { shareFallback(item); return; }
    toPng(flatSrc(item), 'transparent').then(function (blob) {
      var file;
      try { file = new File([blob], fileName(item), { type: 'image/png' }); }
      catch (e) { shareFallback(item); return; }
      if (navigator.canShare) {
        var can = false;
        try { can = navigator.canShare({ files: [file] }); } catch (e2) { can = false; }
        if (!can) { shareFallback(item); return; }
      }
      pushRecent(item.id);
      var p;
      try { p = navigator.share({ files: [file] }); }
      catch (err) { shareError(err, item); return; }
      if (p && typeof p.then === 'function') {
        p.then(function () {
          say('공유할 앱으로 보냈어요 — 카톡을 골랐다면 대화방에 보내 주세요. ', [
            { label: 'PNG 저장', fn: function () { saveItem(item); } }
          ], 5200, 'ok');
        }).catch(function (err) { shareError(err, item); });
      }
    }).catch(function () {
      say('보낼 그림을 만들지 못했어요. 잠시 뒤 다시 눌러 주세요.', [], 5000, 'warn');
    });
  }

  /* ── 저장 ─────────────────────────────────────────── */
  // withBg: 상세 창의 ‘배경 포함’을 켰을 때만 true. 기본은 항상 투명 PNG.
  // 브라우저는 다운로드 완료 여부를 알려주지 않으므로 “저장했다”고 단정하지 않고
  // “다운로드를 시작했다”고 알린 뒤, 막히는 환경을 위해 ‘이미지 열기’를 함께 준다.
  function saveItem(item, fallbackNote, withBg) {
    var bg = withBg ? state.bg : 'transparent';
    var name = fileName(item);
    toPng(flatSrc(item), bg).then(function (blob) {
      downloadBlob(blob, name);
      pushRecent(item.id);
      var note = typeof fallbackNote === 'string' ? fallbackNote
        : (fallbackNote ? '그림 복사가 안 되는 환경이라 PNG로 준비했어요. ' : '');
      say(note +
        'PNG 다운로드를 시작했어요 — 파일이 안 보이면 오른쪽 버튼을 눌러 주세요' +
        (inApp() ? ' (지금은 앱 안 브라우저예요. 저장이 막히면 오른쪽 위 메뉴에서 ‘다른 브라우저로 열기’)' : ''), [
          { label: '이미지 열기', fn: function () { openImage(blob); } }
        ], 11000, 'ok');
    }).catch(function () {
      say('PNG를 만들지 못했어요. 잠시 뒤 다시 눌러 주세요.');
    });
  }

  function downloadBlob(blob, name) {
    var a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = name;
    a.rel = 'noopener';
    document.body.appendChild(a);
    a.click();
    a.remove();
    setTimeout(function () { URL.revokeObjectURL(a.href); }, 20000);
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
    if (item) say(i >= 0 ? '<b>' + esc(item.ko) + '</b> 즐겨찾기에서 뺐어요' : '<b>' + esc(item.ko) + '</b> 즐겨찾기에 담았어요');
    if (detailItem && detailItem.id === id) syncDetailFav();
  }

  /* ── 알림: 상세 창이 열려 있으면 그 안에, 아니면 토스트 ── */
  var toastEl = $('#toast'), toastTxt = $('#toastTxt'), toastActs = $('#toastActs'), toastIco = $('#toastIco');
  var toastTimer = null;
  function say(html, acts, ms, kind) {
    if (dlg && dlg.open) {
      detailSay(html, kind);
      return;
    }
    toastShow(html, acts || [], ms || 4200, kind);
  }
  function toastShow(html, acts, ms, kind) {
    toastTxt.innerHTML = html;
    var warn = kind === 'warn';
    toastIco.innerHTML = warn ? '!' : '✓';
    toastIco.className = 'toast-ico' + (warn ? ' is-warn' : '');
    toastEl.setAttribute('role', warn ? 'alert' : 'status');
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
  function detailSay(html, kind) {
    var el = $('#detailStatus');
    if (!el) return;
    el.dataset.kind = kind === 'warn' ? 'warn' : 'ok';
    el.innerHTML = html;
    el.hidden = false;
    clearTimeout(detailSay._t);
    detailSay._t = setTimeout(function () { el.hidden = true; }, 6000);
  }

  /* ── 카드 상호작용 ─────────────────────────────────── */
  var press = { timer: null, x: 0, y: 0, suppress: false };

  function bindPress(root) {
    root.addEventListener('pointerdown', function (e) {
      var cardEl = e.target.closest('.stk, .mini');
      if (!cardEl || e.target.closest('.stk-fav, .stk-save, .stk-share')) return;
      if (e.pointerType === 'mouse' && e.button !== 0) return;
      press.suppress = false;
      press.x = e.clientX; press.y = e.clientY;
      clearTimeout(press.timer);
      press.timer = setTimeout(function () {
        press.suppress = true;
        openDetail(BY_ID[cardEl.dataset.id]);
      }, 480);
    });
    root.addEventListener('pointermove', function (e) {
      // 손가락이 10px 넘게 움직이면 스크롤로 보고 취소한다
      if (press.timer && Math.hypot(e.clientX - press.x, e.clientY - press.y) > 10) {
        clearTimeout(press.timer); press.timer = null;
      }
    });
    ['pointerup', 'pointercancel', 'pointerleave'].forEach(function (ev) {
      root.addEventListener(ev, function () { clearTimeout(press.timer); press.timer = null; });
    });
    root.addEventListener('contextmenu', function (e) {
      // 길게 누르기로 상세가 열린 직후의 브라우저 메뉴는 막는다(이미지 저장은 우리 버튼으로)
      if (press.suppress) e.preventDefault();
    });
  }
  bindPress(sectionsEl);
  bindPress($('#tray'));

  function handleCardClick(e) {
    var favBtn = e.target.closest('.stk-fav');
    if (favBtn) { toggleFav(favBtn.closest('.stk').dataset.id); return; }
    var saveBtn = e.target.closest('.stk-save');
    if (saveBtn) { saveItem(BY_ID[saveBtn.closest('.stk').dataset.id]); return; }
    var shareBtn = e.target.closest('.stk-share');
    if (shareBtn) { shareItem(BY_ID[shareBtn.closest('.stk').dataset.id]); return; }
    var mini = e.target.closest('.mini');
    if (mini) {
      if (press.suppress) { press.suppress = false; return; }
      copyItem(BY_ID[mini.dataset.id]); return;
    }
    var btn = e.target.closest('.stk-btn');
    if (btn) {
      if (press.suppress) { press.suppress = false; return; }
      copyItem(BY_ID[btn.closest('.stk').dataset.id]);
    }
  }
  sectionsEl.addEventListener('click', handleCardClick);
  $('#tray').addEventListener('click', handleCardClick);
  // PC: 카드를 두 번 누르면 크게 보기
  sectionsEl.addEventListener('dblclick', function (e) {
    var c = e.target.closest('.stk');
    if (c) { e.preventDefault(); openDetail(BY_ID[c.dataset.id]); }
  });

  $('#clearRecent').addEventListener('click', function () {
    state.recent = []; save(K.recent, state.recent); renderTrays();
    say('최근 쓴 스티커를 지웠어요');
  });

  /* ── 상세 보기 ────────────────────────────────────── */
  var dlg = $('#detail');
  var detailItem = null;
  var detailOpenedAt = 0;

  function syncDetailImage() {
    if (!detailItem) return;
    var img = $('#detailImg');
    var s = srcFor(detailItem) + (detailItem.srcDark && srcFor(detailItem) === detailItem.srcDark ? '' : '');
    img.src = srcFor(detailItem);
    img.alt = detailItem.ko + ' 스티커';
    void s;
  }
  function syncDetailFav() {
    if (!detailItem) return;
    var fav = state.fav.indexOf(detailItem.id) >= 0;
    var fb = $('#detailFav');
    fb.setAttribute('aria-pressed', fav ? 'true' : 'false');
    fb.textContent = fav ? '즐겨찾기 해제' : '즐겨찾기';
  }

  function openDetail(item) {
    if (!item || !dlg) return;
    detailItem = item;
    syncDetailImage();
    $('#detailName').textContent = item.ko;
    var tags = item.tags.split(' ').filter(function (x) { return x.length > 1 && !/[a-z]/i.test(x); }).slice(0, 4);
    $('#detailTags').innerHTML = tags.map(function (x) { return '<span>' + esc(x) + '</span>'; }).join('');
    syncDetailFav();
    $('#detailStatus').hidden = true;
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
      if (e.target === dlg && Date.now() - detailOpenedAt > 400) closeDetail();
    });
    dlg.addEventListener('close', function () {
      detailItem = null;
      press.suppress = false;
    });
    $('#detailCopy').addEventListener('click', function () { if (detailItem) copyItem(detailItem); });
    var detailShare = $('#detailShare');
    if (detailShare) detailShare.addEventListener('click', function () { if (detailItem) shareItem(detailItem); });
    $('#detailSave').addEventListener('click', function () {
      if (detailItem) saveItem(detailItem, false, $('#detailBg').checked);
    });
    $('#detailFav').addEventListener('click', function () { if (detailItem) toggleFav(detailItem.id); });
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

  var offlineEl = $('#offlineState');
  function setOfflineState(text, ok) {
    if (!offlineEl) return;
    offlineEl.textContent = text;
    offlineEl.dataset.ok = ok ? '1' : '0';
  }
  if ('serviceWorker' in navigator) {
    window.addEventListener('load', function () {
      navigator.serviceWorker.register('sw.js').then(function () {
        if (!offlineEl) return;
        setOfflineState('오프라인 준비 중…', false);
        var ch = navigator.serviceWorker.addEventListener ? null : null;
        void ch;
        setTimeout(askCache, 2500);
      }).catch(function () {
        setOfflineState('오프라인 저장 불가', false);
      });
    });
    navigator.serviceWorker && navigator.serviceWorker.addEventListener &&
      navigator.serviceWorker.addEventListener('message', function (ev) {
        var d = ev.data || {};
        if (d.type === 'cached') {
          setOfflineState(d.stickers >= d.total ? '오프라인 준비 완료' : '오프라인 ' + d.stickers + '/' + d.total, d.stickers >= d.total);
        }
      });
  }
  function askCache() {
    var c = navigator.serviceWorker && navigator.serviceWorker.controller;
    if (c) c.postMessage('status');
  }

  /* 위치 표시(스티키 바) */
  var bar = document.querySelector('.bar');
  if (bar && 'IntersectionObserver' in window) {
    var sentinel = document.createElement('div');
    bar.parentNode.insertBefore(sentinel, bar);
    new IntersectionObserver(function (es) {
      bar.classList.toggle('is-stuck', !es[0].isIntersecting);
    }, { rootMargin: '-70px 0px 0px 0px' }).observe(sentinel);
  }

  applyBg();
  syncChips();
  render();
  syncShareButtons();
  window.__imo = { state: state, data: DATA, copyItem: copyItem, saveItem: saveItem,
    shareItem: shareItem, supportsFileShare: supportsFileShare, openDetail: openDetail, setBg: setBg };
})();
