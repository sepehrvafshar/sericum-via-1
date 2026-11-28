/* The Sericum Via I: trailer theme + timeline (seconds). Every click hits the real game. */
(() => {
const A = '../site/assets/';
const QUESTS = ['Choose a climate and season', 'Buy food for the road', 'Pick your route', 'Trade with the locals', 'Cross the river', 'Deliver the silk'];
const STATS = [['coins', '🪙', 'COINS', 1000], ['food', '🍞', 'FOOD', 20], ['health', '❤️', 'HEALTH', 100], ['days', '⏳', 'DAYS', 65], ['saffron', '🌼', 'SAFFRON', 3]];
const STOPS = [0, .3, .55, .85, 1];
const el = (h) => { const d = document.createElement('div'); d.innerHTML = h.trim(); return d.firstChild; };

const T = window.THEME = {
  accent: '#1f6f8b',
  cursorSvg: '<path d="M3 2 L3 21 L8 16 L11.5 23.5 L15 22 L11.6 14.6 L18.5 14.6 Z" fill="#fff" stroke="#1c2b4a" stroke-width="2.2" stroke-linejoin="miter" shape-rendering="crispEdges"/>',
  build() {
    const side = document.getElementById('side');
    side.innerHTML = `<div class="card" style="top:0;height:212px"><div class="h"><span>PLAYER 1</span><span>LV.HARD</span></div>
      ${STATS.map(([k, ic, nm]) => `<div class="row" id="st-${k}"><span class="ic">${ic}</span><span class="nm">${nm}</span><span class="val">-</span><div class="meter"><i style="width:0"></i></div></div>`).join('')}</div>
      <div class="card" style="top:232px;height:308px"><div class="h"><span>QUESTS</span><span id="qn">0/${QUESTS.length}</span></div>
      ${QUESTS.map((q, i) => `<div class="q" id="q${i}"><b></b><span>${q}</span></div>`).join('')}</div>`;
    document.querySelector('#side .h span:last-child').style.visibility = 'hidden';
    const bar = document.getElementById('bar');
    bar.innerHTML = `<div class="lab">JOURNEY</div><div class="track"><div class="fill"></div>${STOPS.map((s, i) => `<div class="stop" id="stop${i}" style="left:${s * 100}%"></div>`).join('')}<div class="camel" style="left:0"></div></div><div class="end">TURKEY</div>`;
    T.introCard();
  },
  headline(label, big) {
    const top = document.getElementById('top');
    [...top.children].forEach(c => { c.classList.add('out'); setTimeout(() => c.remove(), 260); });
    setTimeout(() => {
      const a = el(`<div class="lab in">▶ ${label}</div>`), b = el(`<div class="big in" style="animation-delay:.12s">${big}</div>`);
      top.append(a, b);
    }, 200);
  },
  toast(title, sub, icon) {
    const t = el(`<div class="toast"><div class="ti">${icon || '🏆'}</div><div><div class="k">ACHIEVEMENT UNLOCKED</div><div class="t">${title}</div>${sub ? `<div class="s">${sub}</div>` : ''}</div></div>`);
    document.getElementById('toasts').appendChild(t);
    setTimeout(() => t.classList.add('bye'), 2300); setTimeout(() => t.remove(), 2700);
  },
  floatStyle(f, color) { f.style.background = color || '#b5651d'; },
  progress(p) {
    const bar = document.getElementById('bar'), cam = bar.querySelector('.camel');
    bar.querySelector('.fill').style.width = (p * 100) + '%'; cam.style.left = (p * 100) + '%';
    cam.classList.add('walk'); setTimeout(() => cam.classList.remove('walk'), 1000);
    STOPS.forEach((s, i) => { if (p >= s - 1e-6) setTimeout(() => document.getElementById('stop' + i).classList.add('reached'), 900); });
  },
  quest(i, state) {
    const q = document.getElementById('q' + i); if (!q) return;
    q.classList.remove('active'); q.classList.add(state);
    const done = document.querySelectorAll('#side .q.done').length, n = document.getElementById('qn');
    n.style.visibility = 'visible'; n.textContent = done + '/' + QUESTS.length;
  },
  parseStats(t) {
    const g = (...res) => { for (const r of res) { const m = t.match(r); if (m) return +m[1]; } };
    const s = { coins: g(/(\d+) coins \|/, /Coin: (\d+)/, /have (\d+) coins/), food: g(/(\d+) food packages/, /Food: (\d+)/),
      health: g(/(\d+) health/), days: g(/(\d+) days left/, /have (\d+) days/), saffron: g(/(\d+) saffron packages/, /Saffron: (\d+)/) };
    for (const k in s) if (s[k] === undefined) delete s[k];
    return s;
  },
  stat(k, v, prev) {
    const row = document.getElementById('st-' + k); if (!row) return;
    const val = row.querySelector('.val'); val.textContent = v;
    const max = STATS.find(s => s[0] === k)[3]; row.querySelector('.meter i').style.width = Math.min(100, v / max * 100) + '%';
    if (prev !== undefined && prev !== v) {
      val.classList.remove('flash'); void val.offsetWidth; val.classList.add('flash');
      const d = v - prev, chip = el(`<div class="delta" style="background:${d > 0 ? '#1f6f8b' : '#b5651d'}">${d > 0 ? '+' : ''}${d}</div>`);
      row.appendChild(chip); setTimeout(() => chip.remove(), 1150);
      window.ev('stat', { k, d });
    }
  },
  scoreShow(v) {
    const s = el(`<div class="score"><div class="k">★ FINAL SCORE ★</div><div class="n">0</div><div class="f">FOOD + COINS + 300×SAFFRON + HEALTH + 10×DAYS</div><div class="stars">★★★</div></div>`);
    document.getElementById('stage').appendChild(s); T._score = s.querySelector('.n');
  },
  scoreSet(v) { T._score.textContent = v; },
  introCard() {
    const t = 'THE SERICUM VIA I';
    document.getElementById('card').innerHTML = `<div class="c iris">
      <div class="pre">SEPEHR VAEZ AFSHAR &amp; SARVIN ESHAGHI PRESENT</div>
      <div class="ttl">${[...t].map(ch => `<span>${ch === ' ' ? '&nbsp;' : ch}</span>`).join('')}</div>
      <div class="sub">IRAN · 1700 AD · THE SILK ROAD</div>
      <div class="ground"></div>
      <img class="spr" id="spr-cam" src="${A}man-cammel.png" style="left:-260px;width:212px;height:218px">
      <img class="spr" src="${A}Farmer-pxl3.png" style="left:870px;top:420px;width:125px;height:123px;opacity:0" id="spr-f">
      <img class="spr" src="${A}chef210.png" style="left:1010px;top:438px;width:64px;height:105px;opacity:0" id="spr-c">
      <div class="press">PRESS START</div></div>`;
  },
  outroCard() {
    document.getElementById('card').innerHTML = `<div class="c iris closed">
      <div class="pre">A SERIOUS GAME ABOUT THE SAFAVID CARAVANSERAIS OF IRAN</div>
      <div class="ttl" style="top:150px">THE SERICUM VIA I</div>
      <div class="award">🏆 BEST PRESENTATION AWARD · ASCAAD 2021</div>
      <div class="play">PLAY FREE IN YOUR BROWSER</div>
      <div class="url"><b>sericumvia1.sepafshar.com</b><br>sepehrvafshar.itch.io/the-sericum-via-1</div>
      <img class="spr" src="${A}man-cammel.png" style="left:84px;top:430px;width:159px;height:164px">
      <img class="spr" src="${A}Merchant-pxl2.png" style="left:1080px;top:452px;width:84px;height:148px">
      <div class="next">NEXT: <b>THE SERICUM VIA II · THE ANATOLIAN JOURNEY</b></div></div>`;
    document.querySelectorAll('#card .ttl').forEach(n => n.style.opacity = 1);
  },
};

const S = window; // stage helpers are globals: click, aim, headline, toast, quest, setProgress, countScore, ev, glide, ripple
const typeTitle = async () => {
  const spans = document.querySelectorAll('#card .ttl span');
  for (const s of spans) { s.classList.add('on'); if (s.textContent.trim()) S.ev('blip'); await new Promise(r => setTimeout(r, 75)); }
};
const walkIn = () => {
  const c = document.getElementById('spr-cam');
  c.animate([{ left: '-260px' }, { left: '260px' }], { duration: 2600, easing: 'steps(26)', fill: 'forwards' });
  c.animate([{ transform: 'translateY(0)' }, { transform: 'translateY(-6px)' }, { transform: 'translateY(0)' }], { duration: 240, iterations: 11, easing: 'steps(2)' });
  ['spr-f', 'spr-c'].forEach((id, i) => setTimeout(() => document.getElementById(id).animate([{ opacity: 0, transform: 'translateY(20px)' }, { opacity: 1, transform: 'none' }], { duration: 300, easing: 'steps(4)', fill: 'forwards' }), 1600 + i * 250));
};
const iris = (close) => { const c = document.querySelector('#card .c'); c.classList.toggle('closed', close); };

T.timeline = [
  [0.0, () => { walkIn(); }],
  [0.6, typeTitle],
  [2.3, () => { document.querySelector('#card .sub').classList.add('on'); S.ev('sub'); }],
  [3.0, () => { document.getElementById('game').src = '../site/index.html'; }],
  [3.6, () => { document.querySelector('#card .press').classList.add('on'); }],
  [4.9, () => S.glide(640, 620, 550)],
  [5.6, () => { S.ripple(640, 620); S.ev('start'); document.querySelector('#card .press').style.animation = 'blink .12s steps(1) infinite'; }],
  [6.0, () => { iris(true); S.ev('wipe'); }],
  [6.8, () => { document.getElementById('card').style.display = 'none'; const b = document.getElementById('game').contentDocument.querySelector('#sv-boot:not(.sv-done)'); if (b) return S.click('$#sv-boot'); }],
  [7.2, () => { S.headline('THE SILK ROAD · 1700 AD', "A MERCHANT'S JOURNEY ACROSS IRAN"); document.getElementById('q0').classList.add('active'); }],
  [8.8, () => S.click('Travel the Sericum Via')],
  [10.6, () => S.click('Continue')],
  [12.0, () => S.click('Continue')],
  [12.5, () => S.headline('QUEST 1', 'CHOOSE YOUR CLIMATE ZONE')],
  [13.3, () => S.aim('4.Hot')],
  [13.9, () => S.aim('3.Warm')],
  [14.5, () => S.aim('2.Mild')],
  [15.2, () => S.click('1.Cold')],
  [16.0, () => S.headline('SEASONS', 'EVERY SEASON CHANGES THE DIFFICULTY')],
  [17.4, () => S.click('2.Fall')],
  [18.0, () => { S.toast('HARD MODE', 'Fall in the cold mountains', '🔥'); S.quest(0, 'done'); }],
  [19.4, () => S.click('Continue...')],
  [20.5, () => S.click('1.Turkey')],
  [20.9, () => { S.headline('THE DEADLINE', '65 DAYS TO DELIVER YOUR SILK'); document.getElementById('q1').classList.add('active'); }],
  [22.2, () => S.click("Check the current")],
  [22.6, () => S.headline('REAL HISTORY', '104 SAFAVID CARAVANSERAIS IN GIS')],
  [24.6, () => S.click('Back')],
  [25.6, () => S.click('Continue')],
  [26.6, () => S.click('Go to store')],
  [27.0, () => S.headline('QUEST 2', 'STOCK UP FOR THE ROAD')],
  [28.0, () => S.click('5 food')],
  [29.0, () => S.click('5 food')],
  [30.2, () => S.click('Checkout')],
  [30.5, () => { S.quest(1, 'done'); document.getElementById('q2').classList.add('active'); S.setProgress(.08); }],
  [31.3, () => S.click('Continue')],
  [32.3, () => S.click('Choose your route')],
  [32.7, () => S.headline('QUEST 3', 'PICK YOUR ROUTE ON A REAL MAP')],
  [33.9, () => S.aim('Blue')],
  [34.8, () => S.click('Green')],
  [35.1, () => { S.quest(2, 'done'); document.getElementById('q3').classList.add('active'); S.setProgress(.3); }],
  [35.8, () => S.headline('ON THE ROAD', 'MEET THE PEOPLE OF THE SILK ROAD')],
  [36.6, () => S.click('Trade with local people')],
  [38.0, () => S.click('Yes, sure')],
  [39.1, () => S.click('1 saffron')],
  [39.5, () => { S.toast('SAFFRON TRADER', 'Worth its weight in gold', '🌼'); S.quest(3, 'done'); document.getElementById('q4').classList.add('active'); }],
  [40.8, () => S.click('Checkout')],
  [41.6, () => S.headline('SURVIVE', 'WATCH YOUR FOOD, HEALTH AND DAYS')],
  [42.6, () => S.click('Continue on journey')],
  [42.9, () => S.setProgress(.45)],
  [43.8, () => S.click('Continue')],
  [45.0, () => S.click('Yes')],
  [46.2, () => S.click("Let's drink")],
  [47.2, () => S.click('Look at map')],
  [47.5, () => { S.headline('TRACK YOUR JOURNEY', 'THE YELLOW POINT IS YOUR CARAVAN'); S.setProgress(.55); }],
  [49.6, () => S.click('Back')],
  [50.6, () => S.click('Continue on journey')],
  [51.0, () => S.headline('CHOOSE WISELY', 'SWIM THE RIVER OR PAY FOR A BOAT?')],
  [52.3, () => S.aim('Cross the river')],
  [52.9, () => S.click('Rent a boat')],
  [53.2, () => { S.toast('RIVER CROSSED', 'The Fariman River, by boat', '⛵'); S.quest(4, 'done'); document.getElementById('q5').classList.add('active'); S.setProgress(.85); }],
  [54.2, () => S.click('Continue')],
  [54.6, () => S.headline('QUEST 4', 'REACH THE CARAVANSERAI')],
  [55.6, () => S.click('Continue')],
  [56.4, () => S.click('Skip')],
  [57.2, () => S.click('Order delivery')],
  [57.5, () => { S.toast('SILK DELIVERED', 'You made it to Turkey', '📦'); S.quest(5, 'done'); S.setProgress(1); }],
  [58.4, () => S.click('Check your score')],
  [58.8, () => S.headline('HIGH SCORE', 'CAN YOU BEAT IT?')],
  [59.0, () => S.countScore(/Score:\s*(\d+)/)],
  [61.8, () => { const c = document.getElementById('card'); c.style.display = 'block'; T.outroCard(); S.ev('outro'); requestAnimationFrame(() => requestAnimationFrame(() => iris(false))); }],
  [62.6, () => S.glide(1300, 760, 600)],
  [68.0, () => S.ev('end')],
];
})();
