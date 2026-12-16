/* 이모딱지 서비스 워커 — 앱 화면과 스티커 그림을 기기에 저장해 오프라인에서도 연다.
   기록(즐겨찾기·최근 사용)은 localStorage에만 있고, 이 워커는 그것을 읽거나 보내지 않는다. */
const CACHE = 'imo-ddakji-20261216a';
const CORE = ["./", "./index.html", "./manifest.webmanifest", "./assets/app.css?v=20261216a", "./assets/app.js?v=20261216a", "./assets/favicon.svg", "./assets/icon-192.png", "./assets/icon-512.png", "./assets/apple-touch-icon.png", "./assets/og.png", "./assets/fonts/pretendard-400.woff2", "./assets/fonts/pretendard-600.woff2"];
const STICKERS = ["./assets/fonts/pretendard-800.woff2", "./assets/stickers/gomawo.webp", "./assets/stickers/saranghae.webp", "./assets/stickers/mianhae.webp", "./assets/stickers/joa.webp", "./assets/stickers/silheo.webp", "./assets/stickers/seulpeo.webp", "./assets/stickers/hwana.webp", "./assets/stickers/jollyeo.webp", "./assets/stickers/unggyeo.webp", "./assets/stickers/gamdong.webp", "./assets/stickers/bukkeo.webp", "./assets/stickers/simsim.webp", "./assets/stickers/hwaiting.webp", "./assets/stickers/ungwonhae.webp", "./assets/stickers/choegoya.webp", "./assets/stickers/chukhahae.webp", "./assets/stickers/sugohesseo.webp", "./assets/stickers/jalhaesseo.webp", "./assets/stickers/himnae.webp", "./assets/stickers/jjang.webp", "./assets/stickers/bapmeokja.webp", "./assets/stickers/baegopa.webp", "./assets/stickers/coffee.webp", "./assets/stickers/jalja.webp", "./assets/stickers/achim.webp", "./assets/stickers/toegeun.webp", "./assets/stickers/jumal.webp", "./assets/stickers/saengil.webp", "./assets/stickers/hwagin.webp", "./assets/stickers/wallyo.webp", "./assets/stickers/hoeuijung.webp", "./assets/stickers/jipjung.webp", "./assets/stickers/geuphae.webp", "./assets/stickers/yageun.webp", "./assets/stickers/kaltoe.webp", "./assets/stickers/jamkkanman.webp", "./assets/stickers/c_good_morning.webp", "./assets/stickers/c_coffee_first.webp", "./assets/stickers/c_plan_today.webp", "./assets/stickers/c_focus.webp", "./assets/stickers/c_deadline.webp", "./assets/stickers/c_inbox_zero.webp", "./assets/stickers/c_shipped.webp", "./assets/stickers/c_coffee_break.webp", "./assets/stickers/c_lunch.webp", "./assets/stickers/c_nap.webp", "./assets/stickers/c_walk.webp", "./assets/stickers/c_done.webp", "./assets/stickers/c_minute.webp", "./assets/stickers/c_nope.webp", "./assets/stickers/c_yes.webp", "./assets/stickers/c_thanks.webp", "./assets/stickers/c_sorry.webp", "./assets/stickers/c_goodnight.webp", "./assets/stickers/m_i01_calendar.webp", "./assets/stickers/m_i01_calendar_d.webp", "./assets/stickers/m_i02_clock.webp", "./assets/stickers/m_i02_clock_d.webp", "./assets/stickers/m_i04_checklist.webp", "./assets/stickers/m_i04_checklist_d.webp", "./assets/stickers/m_i05_notepad.webp", "./assets/stickers/m_i05_notepad_d.webp", "./assets/stickers/m_i06_pencil.webp", "./assets/stickers/m_i06_pencil_d.webp", "./assets/stickers/m_i09_inbox.webp", "./assets/stickers/m_i09_inbox_d.webp", "./assets/stickers/m_i14_coffee.webp", "./assets/stickers/m_i14_coffee_d.webp", "./assets/stickers/m_i15_plant.webp", "./assets/stickers/m_i15_plant_d.webp", "./assets/stickers/m_i19_chart.webp", "./assets/stickers/m_i19_chart_d.webp", "./assets/stickers/m_w01_to_do.webp", "./assets/stickers/m_w01_to_do_d.webp", "./assets/stickers/m_w02_done.webp", "./assets/stickers/m_w02_done_d.webp", "./assets/stickers/m_w03_focus.webp", "./assets/stickers/m_w03_focus_d.webp", "./assets/stickers/m_w05_payday.webp", "./assets/stickers/m_w05_payday_d.webp", "./assets/stickers/m_w06_deadline.webp", "./assets/stickers/m_w06_deadline_d.webp", "./assets/stickers/m_w07_deep_work.webp", "./assets/stickers/m_w07_deep_work_d.webp", "./assets/stickers/m_m01_check.webp", "./assets/stickers/m_m01_check_d.webp", "./assets/stickers/m_m02_double_check.webp", "./assets/stickers/m_m02_double_check_d.webp", "./assets/stickers/m_m07_asterisk.webp", "./assets/stickers/m_m07_asterisk_d.webp"];

self.addEventListener('install', e => {
  e.waitUntil((async () => {
    const c = await caches.open(CACHE);
    await Promise.all(CORE.map(u => c.add(u).catch(() => {})));
    // 스티커는 8장씩 끊어 담는다(한 번에 다 받으면 실패 지점이 커진다)
    for (let i = 0; i < STICKERS.length; i += 8) {
      await Promise.all(STICKERS.slice(i, i + 8).map(u => c.add(u).catch(() => {})));
    }
    await self.skipWaiting();
  })());
});

self.addEventListener('activate', e => {
  e.waitUntil(
    caches.keys()
      .then(keys => Promise.all(keys
        .filter(k => k !== CACHE && k.indexOf('imo-ddakji') === 0)
        .map(k => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

self.addEventListener('fetch', e => {
  const req = e.request;
  if (req.method !== 'GET') return;
  const url = new URL(req.url);
  if (url.origin !== location.origin) return;   // 외부 요청은 건드리지 않는다
  if (req.mode === 'navigate') {
    e.respondWith(
      fetch(req).then(r => {
        if (r && r.ok && r.type === 'basic') {
          const copy = r.clone();
          caches.open(CACHE).then(c => c.put('./index.html', copy)).catch(() => {});
        }
        return r;
      }).catch(() => caches.match('./index.html').then(r => r || caches.match('./')))
    );
    return;
  }
  e.respondWith(
    caches.match(req, { ignoreSearch: true }).then(hit => hit || fetch(req).then(r => {
      if (r && r.status === 200 && r.type === 'basic') {
        const copy = r.clone();
        caches.open(CACHE).then(c => c.put(req, copy)).catch(() => {});
      }
      return r;
    }).catch(() => hit))
  );
});

self.addEventListener('message', e => {
  if (e.data === 'skipWaiting') self.skipWaiting();
});
