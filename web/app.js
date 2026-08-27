/* The Stellar Calendar.
   The calendar is arithmetic: any year converts without stored data. The
   almanac (moon phases, holidays) covers the span named in data.js. */
(function () {
  'use strict';

  var D = window.STELLAR_DATA;
  var EPOCH = D.epoch;
  var MONTHS = D.months;                                   // 13; last is Orion
  var LENGTHS = MONTHS.slice(0, 12).map(function (m) { return m.weeks * 9; });
  var WEEKDAYS = D.weekdays;
  var ORION = D.orionDays;
  var ALMANAC = D.almanac;

  var MOON_GLYPH = { 'new': '●', 'first-quarter': '◐', 'full': '○', 'last-quarter': '◑' };
  var MOON_NAME = { 'new': 'New Moon', 'first-quarter': 'First Quarter',
                    'full': 'Full Moon', 'last-quarter': 'Last Quarter' };
  var GWD = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'];
  var GMON = ['January', 'February', 'March', 'April', 'May', 'June', 'July',
              'August', 'September', 'October', 'November', 'December'];

  // ---- calendar arithmetic ------------------------------------------

  // Proleptic Gregorian in astronomical year numbering: year 0 is 1 BCE, so
  // the count crosses that boundary with no gap. All arithmetic is done in UTC
  // so that no local timezone rule — historical or seasonal — can shift a day.
  function isLeap(y) { return (y % 4 === 0 && y % 100 !== 0) || y % 400 === 0; }

  // setUTCFullYear keeps years below 100, and negative ones, from being remapped
  function mkDate(y, m, d) {
    var dt = new Date(Date.UTC(2000, m, d, 12, 0, 0, 0));
    dt.setUTCFullYear(y);
    return dt;
  }
  function addDays(dt, n) {
    var d = new Date(dt.getTime());
    d.setUTCDate(d.getUTCDate() + n);
    return d;
  }
  function daysBetween(a, b) { return Math.round((b - a) / 86400000); }

  // A year begins Dec 22 when it carries a leap February: the Orion before it
  // took an extra day. The alignment returns to normal on March 1.
  function yearShifted(S) { return isLeap(S - EPOCH + 1); }
  function yearStart(S) {
    var d = mkDate(S - EPOCH, 11, 21);
    return yearShifted(S) ? addDays(d, 1) : d;
  }
  function orionLen(S) { return isLeap(S - EPOCH + 2) ? 6 : 5; }
  function yearLen(S) { return 360 + orionLen(S); }
  function orionSeq(S) {
    var long = orionLen(S) === 6;
    return ORION.filter(function (o) { return long || !o.leapOnly; });
  }
  function monthLen(S, mi) { return mi === 12 ? orionLen(S) : LENGTHS[mi]; }

  function stellarFromDate(dt) {
    var S = dt.getUTCFullYear() + EPOCH - 1;
    while (dt < yearStart(S)) S--;
    while (dt >= yearStart(S + 1)) S++;
    var idx = daysBetween(yearStart(S), dt);
    if (idx >= 360) {
      var od = idx - 360;
      var o = orionSeq(S)[od];
      return { year: S, monthIndex: 12, day: od + 1, week: 1,
               weekday: o.name, dayTheme: o.theme, rest: true, star: o };
    }
    var mi = 0, rem = idx;
    while (rem >= LENGTHS[mi]) { rem -= LENGTHS[mi]; mi++; }
    var wd = WEEKDAYS[rem % 9];
    return { year: S, monthIndex: mi, day: rem + 1, week: Math.floor(rem / 9) + 1,
             weekday: wd.name, dayTheme: wd.theme, rest: wd.rest, star: null };
  }

  function dateFromStellar(S, mi, day) {
    var idx = 0;
    for (var i = 0; i < mi && i < 12; i++) idx += LENGTHS[i];
    if (mi === 12) idx = 360;
    return addDays(yearStart(S), idx + day - 1);
  }

  function meditationFor(S, mi, day) {
    if (mi === 12) {
      var o = orionSeq(S)[day - 1];
      return o ? D.meditations.Orion[o.name] : '';
    }
    var list = D.meditations[MONTHS[mi].name];
    return list ? list[day - 1] : '';
  }

  // ---- formatting ----------------------------------------------------

  function iso(dt) {
    var y = dt.getUTCFullYear();
    var sign = y < 0 ? '-' : '';
    return sign + String(Math.abs(y)).padStart(4, '0') + '-' +
      String(dt.getUTCMonth() + 1).padStart(2, '0') + '-' +
      String(dt.getUTCDate()).padStart(2, '0');
  }
  // Astronomical year 0 is 1 BCE. Early years carry an era mark so they are
  // not mistaken for a bare day number beside a BCE date.
  function gYear(y) {
    if (y <= 0) return (1 - y) + ' BCE';
    return y < 1000 ? y + ' CE' : String(y);
  }
  function fmtLong(dt) {
    return GWD[dt.getUTCDay()] + ', ' + GMON[dt.getUTCMonth()] + ' ' + dt.getUTCDate() +
      ', ' + gYear(dt.getUTCFullYear());
  }
  function fmtShort(dt) { return GMON[dt.getUTCMonth()].slice(0, 3) + ' ' + dt.getUTCDate(); }
  function fmtMed(dt) {
    return GMON[dt.getUTCMonth()] + ' ' + dt.getUTCDate() + ', ' + gYear(dt.getUTCFullYear());
  }
  function esc(s) {
    return String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
  }
  function almanacFor(dt) { return ALMANAC[iso(dt)] || null; }
  function isToday(dt) { return iso(dt) === iso(today()); }
  function today() {
    var n = new Date();
    return mkDate(n.getFullYear(), n.getMonth(), n.getDate());
  }
  function imgFor(mi) { return 'img/app/' + MONTHS[mi].slug + '.jpg'; }

  // ---- state ---------------------------------------------------------

  var view = document.getElementById('view');
  var state = { tab: 'today', focus: today(), monthCursor: null, yearCursor: null };

  function goDay(dt) { state.focus = dt; state.tab = 'today'; render(); }

  function render() {
    ({ today: renderDay, week: renderWeek, month: renderMonth, year: renderYear,
       convert: renderConvert, about: renderAbout }[state.tab])();
    document.querySelectorAll('#tabs button').forEach(function (b) {
      b.classList.toggle('active', b.dataset.tab === state.tab);
    });
    window.scrollTo(0, 0);
  }

  // ---- day -----------------------------------------------------------

  function renderDay() {
    var dt = state.focus, s = stellarFromDate(dt), m = MONTHS[s.monthIndex];
    var orion = s.monthIndex === 12;
    var alm = almanacFor(dt);

    var h = '<div class="plate hero"><img src="' + imgFor(s.monthIndex) + '" alt="' +
      esc(m.name) + '"><div class="veil"></div>' +
      '<div class="yearmark">Year ' + s.year + '</div>' +
      '<button class="daynav prev" id="prevday" aria-label="Previous day">‹</button>' +
      '<button class="daynav next" id="nextday" aria-label="Next day">›</button>' +
      '<div class="cap shadow">' +
      '<div class="kicker">' + (orion ? 'The Festival of Orion' : 'The month of ' + esc(m.theme)) + '</div>' +
      '<div class="bigday">' + s.day + '</div>' +
      '<div class="monthname">' + esc(m.name) + '</div>' +
      (orion ? '' : '<div class="monththeme">' + esc(m.theme) + '</div>') +
      '</div></div>';

    h += '<div class="daymeta"><div class="weekday">' + esc(s.weekday) +
      (orion ? '' : ' · Week ' + s.week) + '</div>' +
      '<div class="daytheme">' + (orion ? esc(s.dayTheme) : 'the day of ' + esc(s.dayTheme)) + '</div>' +
      (s.rest ? '<div><span class="rest-badge">day of rest</span></div>' : '') +
      '<div class="greg">' + fmtLong(dt) + '</div>';
    if (alm && alm.moon) {
      h += '<div class="moonline">' + MOON_GLYPH[alm.moon] + ' ' + MOON_NAME[alm.moon] + '</div>';
    }
    if (alm && alm.holidays) {
      h += '<div class="holidays">' + alm.holidays.map(function (x) {
        return '<span>' + esc(x) + '</span>';
      }).join('') + '</div>';
    }
    h += '</div>';

    var med = meditationFor(s.year, s.monthIndex, s.day);
    if (med) {
      h += '<div class="meditation"><div class="medlabel">' + esc(m.name) + ' ' + s.day + ' · ' +
        (orion ? esc(s.weekday) : esc(m.theme) + ' × ' + esc(s.dayTheme)) +
        '</div>' + esc(med) + '</div>';
    }
    if (s.star) h += '<div class="starnote">' + esc(s.star.description) + '</div>';
    if (!isToday(dt)) h += '<button class="todaybtn" id="jumptoday">Return to today</button>';

    view.innerHTML = h;
    document.getElementById('prevday').onclick = function () { goDay(addDays(dt, -1)); };
    document.getElementById('nextday').onclick = function () { goDay(addDays(dt, 1)); };
    var jt = document.getElementById('jumptoday');
    if (jt) jt.onclick = function () { goDay(today()); };
  }

  // ---- week ----------------------------------------------------------

  function weekOf(dt) {
    var s = stellarFromDate(dt);
    var firstDay = s.monthIndex === 12 ? 1 : (s.week - 1) * 9 + 1;
    var len = s.monthIndex === 12 ? orionLen(s.year) : 9;
    return { year: s.year, monthIndex: s.monthIndex, week: s.week,
             start: dateFromStellar(s.year, s.monthIndex, firstDay),
             firstDay: firstDay, len: len };
  }

  function renderWeek() {
    var w = weekOf(state.focus), m = MONTHS[w.monthIndex];
    var orion = w.monthIndex === 12;
    var last = addDays(w.start, w.len - 1);

    var h = '<div class="navrow">' +
      '<button id="prevw" aria-label="Previous week">‹</button>' +
      '<div class="navtitle"><div class="t1">' + esc(m.name) +
      (orion ? '' : ' · Week ' + w.week) + '</div>' +
      '<div class="t2">' + fmtShort(w.start) + ' – ' + fmtMed(last) + '</div></div>' +
      '<button id="nextw" aria-label="Next week">›</button></div>';

    h += '<div class="plate weekplate"><img src="' + imgFor(w.monthIndex) + '" alt=""><div class="veil"></div>' +
      '<div class="cap shadow"><div class="wname">' + esc(m.name) + '</div>' +
      '<div class="wsub">' + esc(orion ? 'God · the festival that ends the year' : m.theme) +
      ' · Year ' + w.year + '</div></div></div>';

    h += '<div class="weeklist">';
    for (var i = 0; i < w.len; i++) {
      var day = w.firstDay + i;
      var dt = dateFromStellar(w.year, w.monthIndex, day);
      var s = stellarFromDate(dt);
      var alm = almanacFor(dt);
      var med = meditationFor(w.year, w.monthIndex, day) || '';
      var snippet = med.length > 96 ? med.slice(0, 95).replace(/\s+\S*$/, '') + '…' : med;
      h += '<div class="wrow' + (s.rest ? ' rest' : '') + (isToday(dt) ? ' today' : '') +
        '" data-iso="' + iso(dt) + '">' +
        '<div class="wnum">' + day + '</div>' +
        '<div class="wbody"><div class="wday">' + esc(s.weekday) + '</div>' +
        '<div class="wtheme">' + esc(s.dayTheme) + (s.rest ? ' · rest' : '') + '</div>' +
        '<div class="wmed">' + esc(snippet) + '</div>' +
        (alm && alm.holidays ? '<div class="whol">' + esc(alm.holidays.join(' · ')) + '</div>' : '') +
        '</div>' +
        '<div class="wright">' + GWD[dt.getUTCDay()] + '<br>' + fmtShort(dt) +
        (alm && alm.moon ? '<div class="wmoon">' + MOON_GLYPH[alm.moon] + '</div>' : '') +
        '</div></div>';
    }
    h += '</div>';
    h += '<div class="legend"><span>tap a day to open it</span></div>';

    view.innerHTML = h;
    document.getElementById('prevw').onclick = function () {
      state.focus = addDays(weekOf(state.focus).start, -1); render();
    };
    document.getElementById('nextw').onclick = function () {
      var c = weekOf(state.focus); state.focus = addDays(c.start, c.len); render();
    };
    view.querySelectorAll('.wrow').forEach(function (el) {
      el.onclick = function () { goDay(parseIso(el.dataset.iso)); };
    });
  }

  function parseIso(s) {
    var neg = s[0] === '-';
    var p = (neg ? s.slice(1) : s).split('-');
    return mkDate((neg ? -1 : 1) * +p[0], +p[1] - 1, +p[2]);
  }

  // ---- month ---------------------------------------------------------

  function renderMonth() {
    if (!state.monthCursor) {
      var s = stellarFromDate(state.focus);
      state.monthCursor = { year: s.year, mi: s.monthIndex };
    }
    var c = state.monthCursor, m = MONTHS[c.mi];
    var orion = c.mi === 12;
    var len = monthLen(c.year, c.mi);
    var a = dateFromStellar(c.year, c.mi, 1), b = dateFromStellar(c.year, c.mi, len);

    var h = '<div class="plate monthplate"><img src="' + imgFor(c.mi) + '" alt="' + esc(m.name) +
      '"><div class="veil"></div><div class="yearmark">Year ' + c.year + '</div>' +
      '<button class="daynav prev" id="prevm" aria-label="Previous month">‹</button>' +
      '<button class="daynav next" id="nextm" aria-label="Next month">›</button>' +
      '<div class="cap shadow"><div class="mname">' + esc(m.name) + '</div>' +
      '<div class="mtheme">' + esc(orion ? 'God · the festival that ends the year' : m.theme) + '</div>' +
      '<div class="mdates">' + fmtShort(a) + ' – ' + fmtMed(b) + '</div></div></div>';

    if (!orion) {
      h += '<div class="weekhead">' + WEEKDAYS.map(function (w) {
        return '<div>' + esc(w.name.replace(' Day', '')) + '</div>';
      }).join('') + '</div>';
    }
    h += '<div class="monthgrid"' + (orion ? ' style="grid-template-columns:repeat(' + len + ',1fr)"' : '') + '>';
    for (var d = 1; d <= len; d++) {
      var dt = dateFromStellar(c.year, c.mi, d);
      var alm = almanacFor(dt);
      var rest = orion ? true : WEEKDAYS[(d - 1) % 9].rest;
      h += '<div class="cell' + (rest ? ' rest' : '') + (orion ? ' orion' : '') +
        (isToday(dt) ? ' today' : '') + '" data-iso="' + iso(dt) + '">' +
        (alm && alm.holidays ? '<div class="hdot"></div>' : '') +
        '<span class="d">' + d + '</span>' +
        '<span class="g">' + (dt.getUTCMonth() + 1) + '/' + dt.getUTCDate() + '</span>' +
        '<span class="m">' + (alm && alm.moon ? MOON_GLYPH[alm.moon] : '') + '</span></div>';
    }
    h += '</div>';
    h += '<div class="legend"><span>shaded · rest day</span><span>● holiday</span><span>tap a day to open it</span></div>';
    h += '<div class="monthdesc">' + esc(m.description) + '</div>';

    view.innerHTML = h;
    document.getElementById('prevm').onclick = function () { stepMonth(-1); };
    document.getElementById('nextm').onclick = function () { stepMonth(1); };
    view.querySelectorAll('.cell').forEach(function (el) {
      el.onclick = function () { goDay(parseIso(el.dataset.iso)); };
    });
  }

  function stepMonth(n) {
    var c = state.monthCursor;
    c.mi += n;
    if (c.mi < 0) { c.mi = 12; c.year--; }
    if (c.mi > 12) { c.mi = 0; c.year++; }
    state.focus = dateFromStellar(c.year, c.mi, 1);
    render();
  }

  // ---- year ----------------------------------------------------------

  function renderYear() {
    if (state.yearCursor === null) state.yearCursor = stellarFromDate(state.focus).year;
    var S = state.yearCursor;
    var cur = stellarFromDate(state.focus);
    var start = yearStart(S), end = addDays(yearStart(S + 1), -1);
    var long = orionLen(S) === 6;

    var h = '<div class="navrow">' +
      '<button id="prevy" aria-label="Previous year">‹</button>' +
      '<div class="navtitle"><div class="t1">The Stellar Year</div></div>' +
      '<button id="nexty" aria-label="Next year">›</button></div>';
    h += '<div class="yearhead"><div class="ylabel">Year</div>' +
      '<div class="ynum">' + S + '</div>' +
      '<div class="yspan">' + fmtMed(start) + ' — ' + fmtMed(end) + '</div>' +
      '<div class="ynote">' + yearLen(S) + ' days · Orion runs to ' + orionLen(S) + ' days' +
      (long ? ', the long year' : '') + '</div></div>';

    h += '<div class="yeargrid">';
    MONTHS.forEach(function (m, i) {
      var len = monthLen(S, i);
      var a = dateFromStellar(S, i, 1), b = dateFromStellar(S, i, len);
      h += '<div class="ycard' + (S === cur.year && i === cur.monthIndex ? ' current' : '') +
        '" data-mi="' + i + '"><img src="' + imgFor(i) + '" alt="">' +
        '<div class="yinner"><div class="yn">' + esc(m.name) + '</div>' +
        '<div class="yt">' + esc(i === 12 ? 'God' : m.theme) + '</div>' +
        '<div class="yr">' + fmtShort(a) + ' – ' + fmtShort(b) + ' · ' +
        (i === 12 ? len + ' days' : m.weeks + ' weeks') + '</div></div></div>';
    });
    h += '</div>';
    h += '<div class="printlink"><a href="wall.html" target="_blank" rel="noopener">Printable wall calendar ↗</a></div>';

    view.innerHTML = h;
    document.getElementById('prevy').onclick = function () { state.yearCursor--; render(); };
    document.getElementById('nexty').onclick = function () { state.yearCursor++; render(); };
    view.querySelectorAll('.ycard').forEach(function (el) {
      el.onclick = function () {
        state.monthCursor = { year: S, mi: +el.dataset.mi };
        state.tab = 'month'; render();
      };
    });
  }

  // ---- converter -----------------------------------------------------

  function renderConvert() {
    var cur = stellarFromDate(state.focus);
    var h = '<div class="navrow"><div class="navtitle"><div class="t1">Converter</div>' +
      '<div class="t2">the two calendars, either direction</div></div></div>';

    h += '<div class="convert-box"><div class="cl">Gregorian → Stellar</div>' +
      '<label for="gdate">Gregorian date</label>' +
      '<input type="date" id="gdate" value="' + iso(state.focus) + '">' +
      '<div class="convert-result" id="gres"></div></div>';

    h += '<div class="convert-box"><div class="cl">Stellar → Gregorian</div>' +
      '<div class="row3"><div class="narrow"><label for="syear">Year</label>' +
      '<input type="number" id="syear" min="1" max="9999" step="1" value="' + cur.year + '"></div>' +
      '<div><label for="smonth">Month</label><select id="smonth"></select></div>' +
      '<div class="narrow"><label for="sday">Day</label><select id="sday"></select></div></div>' +
      '<div class="convert-result" id="sres"></div></div>';
    view.innerHTML = h;

    var sm = document.getElementById('smonth'),
        sd = document.getElementById('sday'),
        sy = document.getElementById('syear'),
        gi = document.getElementById('gdate');
    MONTHS.forEach(function (m, i) {
      sm.insertAdjacentHTML('beforeend', '<option value="' + i + '">' + esc(m.name) + '</option>');
    });
    sm.value = cur.monthIndex;

    function fillDays(prefer) {
      var S = clampYear(), mi = +sm.value, len = monthLen(S, mi);
      var keep = Math.min(prefer || +sd.value || cur.day, len);
      sd.innerHTML = '';
      for (var d = 1; d <= len; d++) {
        sd.insertAdjacentHTML('beforeend',
          '<option value="' + d + '"' + (d === keep ? ' selected' : '') + '>' + d + '</option>');
      }
    }
    function clampYear() {
      var v = parseInt(sy.value, 10);
      if (!v || v < 1) v = 1;
      if (v > 9999) v = 9999;
      return v;
    }
    function showG() {
      var v = gi.value;
      if (!v) return;
      var dt = parseIso(v), s = stellarFromDate(dt), m = MONTHS[s.monthIndex];
      document.getElementById('gres').innerHTML =
        '<span class="big">' + esc(m.name) + ' ' + s.day + '</span>' +
        ' <span class="sub">Year ' + s.year + '</span><br>' +
        esc(s.weekday) + ' · the day of ' + esc(s.dayTheme) + (s.rest ? ' · rest day' : '') +
        '<br><span class="sub">' + esc(s.monthIndex === 12 ? 'the festival of Orion'
          : 'the month of ' + m.theme + ', week ' + s.week) + '</span>' +
        '<br><button class="goto" data-iso="' + iso(dt) + '">Open this day</button>';
      wire('gres');
    }
    function showS() {
      var S = clampYear(), dt = dateFromStellar(S, +sm.value, +sd.value || 1);
      document.getElementById('sres').innerHTML =
        '<span class="big">' + fmtMed(dt) + '</span><br>' +
        '<span class="sub">' + GWD[dt.getUTCDay()] + '</span>' +
        '<br><button class="goto" data-iso="' + iso(dt) + '">Open this day</button>';
      wire('sres');
    }
    function wire(id) {
      var b = document.querySelector('#' + id + ' .goto');
      if (b) b.onclick = function () { goDay(parseIso(b.dataset.iso)); };
    }
    sm.onchange = function () { fillDays(); showS(); };
    sy.oninput = function () { fillDays(); showS(); };
    sd.onchange = showS;
    gi.onchange = showG;
    fillDays(cur.day); showG(); showS();
  }

  // ---- about ---------------------------------------------------------

  function renderAbout() {
    var S = stellarFromDate(today()).year;
    var h = '<div class="plate aboutplate"><img src="img/app/sirius.jpg" alt=""><div class="veil"></div>' +
      '<div class="cap shadow"><div class="atitle">THE STELLAR CALENDAR</div>' +
      '<div class="mtheme">Year ' + S + '</div></div></div>';

    h += '<div class="about">';
    h += '<p>A calendar based on the visible stars. Twelve months, each beginning when its ' +
      'star or asterism crosses due south at midnight; nine days to the week, named for the ' +
      'Moon, the seven other planets, and the Sun. Jupiter Day, Neptune Day, and Sun Day are ' +
      'days of rest. After forty weeks comes Orion, the festival that ends the year at the ' +
      'Winter Solstice.</p>';
    h += '<p>This method of timekeeping requires only that you look up. Where traditional ' +
      'calendars and astrology alike are tied to the calculations of mathematicians, these ' +
      'are the stars we see at night, all of us, the world over. In the Southern Hemisphere ' +
      'the same stars stand at the same hours — look due north instead of due south.</p>';

    h += '<h2>The Months</h2><table><tr><th>Month</th><th>Theme</th><th>Weeks</th></tr>';
    MONTHS.forEach(function (m, i) {
      h += '<tr><td class="star">' + esc(m.name) + '</td><td>' + esc(m.theme) + '</td><td>' +
        (i === 12 ? 'festival' : m.weeks) + '</td></tr>';
    });
    h += '</table>';

    h += '<h2>The Week</h2><table><tr><th>Day</th><th>Theme</th><th></th></tr>';
    WEEKDAYS.forEach(function (w) {
      h += '<tr><td>' + esc(w.name) + '</td><td>' + esc(w.theme) + '</td><td>' +
        (w.rest ? 'rest' : '') + '</td></tr>';
    });
    h += '</table>';

    h += '<h2>The Festival of Orion</h2>';
    ORION.forEach(function (o) {
      h += '<p><span class="star" style="color:var(--gold)">' + esc(o.name) + '</span> — ' +
        esc(o.description) + '</p>';
    });

    h += '<h2>Keeping the Year</h2>';
    h += '<p class="note">Eight months run three weeks and four run four, for three hundred ' +
      'and sixty days; Orion closes the year with five more. In the long years Orion runs to ' +
      'six days, so that the Solstice keeps its place: the extra day falls in the December ' +
      'before a leap February, and the two calendars come back into step on the first of March.</p>';
    h += '<h2>The Count</h2>';
    h += '<p class="note">Sirius 1 of Year 1 is December 21, 2793 BCE — the solar eclipse ' +
      'that fell on a winter solstice. Every year since converts by arithmetic alone, ' +
      'across the turn from 1 BCE to 1 CE and up to the present: December 21, 2026 opens ' +
      'Year ' + (EPOCH + 2026) + '.</p>';
    h += '<p class="note">Moon phases are given for the eastern United States. Phases and ' +
      'holidays are listed for ' + esc(fmtMed(parseIso(D.almanacFrom))) + ' through ' +
      esc(fmtMed(parseIso(D.almanacTo))) + '; the calendar itself runs without them.</p>';
    h += '</div>';
    h += '<div class="printlink"><a href="wall.html" target="_blank" rel="noopener">Printable wall calendar ↗</a></div>';
    view.innerHTML = h;
  }

  // ---- chrome --------------------------------------------------------

  document.querySelectorAll('#tabs button').forEach(function (b) {
    b.onclick = function () {
      var t = b.dataset.tab;
      if (t === 'today' && state.tab === 'today') state.focus = today();
      if (t === 'month') state.monthCursor = null;
      if (t === 'year') state.yearCursor = null;
      state.tab = t; render();
    };
  });

  (function starfield() {
    var wrap = document.getElementById('stars'), frag = document.createDocumentFragment();
    for (var i = 0; i < 80; i++) {
      var s = document.createElement('div');
      s.className = 's';
      var sz = Math.random() < 0.85 ? 1 : 2;
      s.style.cssText = 'width:' + sz + 'px;height:' + sz + 'px;left:' +
        (Math.random() * 100).toFixed(2) + '%;top:' + (Math.random() * 100).toFixed(2) +
        '%;animation-delay:' + (Math.random() * 4).toFixed(2) + 's';
      frag.appendChild(s);
    }
    wrap.appendChild(frag);
  })();

  if ('serviceWorker' in navigator && location.protocol !== 'file:') {
    navigator.serviceWorker.register('sw.js').catch(function () {});
  }

  render();
})();
