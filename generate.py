"""
The Stellar Calendar — data and wall-calendar generator.

Builds:
  web/data.js    window.STELLAR_DATA — structure, meditations, and the almanac
                 (moon phases and holidays) for the covered Gregorian span
  web/wall.html  the printable wall calendar, one page per month

The calendar itself is arithmetic and needs no data: the app computes any
Stellar year from the rules below. Only the almanac is year-specific.

Run:  python generate.py
"""

import json
import math
import os
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
TZ = ZoneInfo("America/New_York")

# ---------------------------------------------------------------- epoch

# Sirius 1 of Year 1 is December 21, 2793 BCE — the winter-solstice eclipse
# that opens the count. Dates are proleptic Gregorian in astronomical year
# numbering, where year 0 is 1 BCE, so 2793 BCE is year -2792 and
#
#     EPOCH = 1 - (-2792) = 2793
#
# Stellar year S therefore begins December 21 of Gregorian year S - EPOCH,
# and December 21, 2026 opens Year 4819.
EPOCH_YEAR_1 = -2792          # 2793 BCE, astronomical numbering
EPOCH = 1 - EPOCH_YEAR_1      # 2793

ALMANAC_FROM = date(2026, 12, 21)
ALMANAC_TO = date(2027, 12, 21)
WALL_YEAR = 4819


def greg_leap(y):
    return (y % 4 == 0 and y % 100 != 0) or y % 400 == 0


# Julian Day Numbers, so the arithmetic holds either side of the year that
# datetime cannot represent (Python's date starts at 1 CE; the count does not).

def gregorian_to_jdn(y, m, d):
    a = (14 - m) // 12
    yy = y + 4800 - a
    mm = m + 12 * a - 3
    return d + (153 * mm + 2) // 5 + 365 * yy + yy // 4 - yy // 100 + yy // 400 - 32045


def jdn_to_gregorian(j):
    a = j + 32044
    b, c = divmod(4 * a + 3, 146097)
    d_ = c // 4
    e, f = divmod(4 * d_ + 3, 1461)
    g = f // 4
    h, i = divmod(5 * g + 2, 153)
    return (100 * b + e - 4800 + (h + 2) // 12, (h + 2) % 12 + 1, i // 5 + 1)


def year_is_shifted(S):
    """True when year S begins Dec 22 rather than Dec 21: it carries a leap
    February, so the Orion that closed the previous year took an extra day."""
    return greg_leap(S - EPOCH + 1)


def orion_length(S):
    """Orion gains a sixth day when the February that follows it is a leap
    February, keeping the Stellar year in step with the seasons."""
    return 6 if greg_leap(S - EPOCH + 2) else 5


def year_length(S):
    return 360 + orion_length(S)


def year_start_jdn(S):
    j = gregorian_to_jdn(S - EPOCH, 12, 21)
    return j + 1 if year_is_shifted(S) else j


def year_start(S):
    """Gregorian date of Sirius 1. Valid for years the calendar module can
    represent (S >= EPOCH + 1); use year_start_jdn for anything older."""
    y, m, d = jdn_to_gregorian(year_start_jdn(S))
    return date(y, m, d)


# ---------------------------------------------------------------- structure

MONTHS = [
    ("Sirius",      "Intention",            3),
    ("Gemini",      "Learning",             4),
    ("Leo",         "Work & Success",       3),
    ("Spica",       "Health",               4),
    ("Arcturus",    "Reliance on Others",   4),
    ("Scorpio",     "Style & Aesthetics",   3),
    ("Sagittarius", "Mind & Spirit",        3),
    ("Altair",      "Play & Leisure",       4),
    ("Aquarius",    "Self-Reliance",        3),
    ("Pegasus",     "Creativity",           3),
    ("Aries",       "Action",               3),
    ("Pleiades",    "Love & Relationships", 3),
]
LENGTHS = [w * 9 for _, _, w in MONTHS]

MONTH_DESCRIPTIONS = {
    "Sirius": "Sirius is the brightest star in the sky, the “scorcher” that burns away the past. Reflect this month on your goals, and sow within yourself the seed of intention.",
    "Gemini": "The Gemini, Castor and Pollux, are the Twins in the sky, one of the most recognizable shapes. This is a month to reflect on the exchange of goods, ideas, and cultures, and to commit ourselves to the importance of learning and experiencing new ideas, new skills, and greater knowledge over the course of the year.",
    "Leo": "Leo the Lion is a dominant shape that hangs in the sky for much of the first half of the year. This is a month where our professional potential comes into focus, and we consider what we have earned, and wish to earn, through our work.",
    "Spica": "Spica symbolizes an ear of grain, and the constellation Virgo is associated with food. This is the season when the world comes back to life, and this month is an opportunity to reflect on our nutritional health, as well as our overall physical health.",
    "Arcturus": "Arcturus is one of the most recognizable and dependable stars in the sky, and it is also one of the nearest the end of its life. During Arcturus we think about our need to rely on others, and that others rely on us, with the spirit of helping one another, and accepting help, central to this month.",
    "Scorpio": "Scorpio is perhaps the most vivid of all shapes in the sky. This month, which contains the Summer Solstice, is meant to be the most decadent and self-indulgent, where you and your own pleasure, and especially your sense of style, presentation, and aesthetics, should be central to your thinking. Scorpio 1 and the old “June 1” are the same day, so this month mirrors the Gregorian Calendar throughout.",
    "Sagittarius": "Sagittarius is one of the more spiritual symbols in the sky, and has long encouraged meditation on the dual natures of humankind: the animal and divine. We are encouraged to acknowledge and sometimes indulge our more base instincts, but still to seek a higher purpose in our ability to harness our true natures.",
    "Altair": "Altair is the brightest star in the constellation of Aquila, the Eagle, which hangs high in the sky, pointing down. This is the final month of the summer, when we are to indulge our need for play, entertainment, and leisure. Altair Moon Days should be, as much as possible, days off.",
    "Aquarius": "Aquarius is a symbol of self-reliance, and in some ways is the counterpart to Arcturus; this month, we focus on ourselves. This coincides with the traditions of Ramadan (Islam), Yom Kippur (Judaism), and the end of Vassa (Buddhism), all of which deal with fasting, sacrifice, and reflection. Aquarius can be a very private and spiritual time, as we get back into work and school after the hedonistic months of summer.",
    "Pegasus": "Pegasus is one of the most evocative of the constellations, rising huge and high in the sky, and encouraging the mind to wander. As we wrap up our introspections from Aquarius, we are encouraged in this month to be creative, and to push the limits of our imaginations.",
    "Aries": "Aries is three stars in a direct and powerful line. It reminds us of the intention we set at the start of the year, and encourages us to push forward with action. After the purifying and exploratory months, and as the weather darkens again, it is time to see our plans through to fruition.",
    "Pleiades": "The Pleiades, the Seven Sisters, are a family of stars that have always been seen together, and to us they represent love, the final dimension we explore each year. Our relationships with our families and friends, however they have evolved over the year, now take center stage, and as the year closes, this is the month to appreciate the power of loving and of being loved.",
    "Orion": "Orion is the festival that ends the year, as the mighty hunter rises high into the sky to our shared awe and delight. May these days be the closest you come to God.",
}

WEEKDAYS = [
    ("Moon Day",    "Body"),
    ("Mercury Day", "Mind"),
    ("Venus Day",   "Love"),
    ("Mars Day",    "Action"),
    ("Jupiter Day", "Earning"),
    ("Saturn Day",  "Learning"),
    ("Uranus Day",  "Play"),
    ("Neptune Day", "Creation"),
    ("Sun Day",     "Style"),
]
REST_DAYS = {"Jupiter Day", "Neptune Day", "Sun Day"}

# Meissa appears only in the long years; the others run every year in order.
ORION_DAYS = [
    ("Rigel", "Strength", False,
     "Rigel is the brightest star in Orion, and as the leg of the great hunter, stands for Strength. On Rigel, we participate in feats of strength: parades, athletics, challenges of endurance."),
    ("Betelgeuse", "Ambition", False,
     "Betelgeuse, the second-brightest star, is the masculine star of Orion. It traditionally represents a double-edged sword — on the one hand fame and success, and on the other, the darker side of ambition. It is a day to celebrate celebrity, but in the evening, we are to be only with our immediate family or closest friends."),
    ("Bellatrix", "Beauty", False,
     "Bellatrix, the feminine star of Orion, symbolizes beauty, and this day is to be devoted to the more aesthetic pleasures. Demonstrations of artistic or personal beauty, grace, dignity, and sensuality are central to this day."),
    ("Saiph", "Solitude", False,
     "Saiph is one of the lesser-known stars of Orion, and mythologically is connected to the image of an independent traveler, without piety or patience, often a woman, but always a loner. Saiph is a day to be spent alone, or doing something extremely personal."),
    ("Meissa", "Vision", True,
     "Meissa is the faint star at the hunter's head, and it is given a day only in the long years, when Orion runs to six days to keep the calendar true to the seasons. Meissa is the face turned toward what is coming: a day outside the ordinary count, spent looking forward."),
    ("Orion's Belt", "Revelry", False,
     "Orion's Belt, perhaps the most recognizable of all shapes in the sky, is our cue to celebrate with a tremendous public feast, and drinking and reveling late into the night, as the Solstice is upon us."),
]


def orion_sequence(S):
    long_year = orion_length(S) == 6
    return [o for o in ORION_DAYS if long_year or not o[2]]


def stellar_to_date(S, month_index, day):
    idx = sum(LENGTHS[:month_index]) + (day - 1) if month_index < 12 else 360 + (day - 1)
    return year_start(S) + timedelta(days=idx)


# ------------------------------------------------------------ moon phases
# Meeus, Astronomical Algorithms (2nd ed.), chapter 49.

def _phase_jde(k):
    T = k / 1236.85
    rad = math.radians
    jde = (2451550.09766 + 29.530588861 * k
           + 0.00015437 * T**2 - 0.000000150 * T**3 + 0.00000000073 * T**4)
    E = 1 - 0.002516 * T - 0.0000074 * T**2
    M = rad(2.5534 + 29.10535670 * k - 0.0000014 * T**2 - 0.00000011 * T**3)
    Mp = rad(201.5643 + 385.81693528 * k + 0.0107582 * T**2
             + 0.00001238 * T**3 - 0.000000058 * T**4)
    F = rad(160.7108 + 390.67050284 * k - 0.0016118 * T**2
            - 0.00000227 * T**3 + 0.000000011 * T**4)
    Om = rad(124.7746 - 1.56375588 * k + 0.0020672 * T**2 + 0.00000215 * T**3)
    s = math.sin
    frac = k % 1
    if frac in (0.0, 0.5):
        corr = (-0.40720 * s(Mp) + 0.17241 * E * s(M) + 0.01608 * s(2*Mp)
                + 0.01039 * s(2*F) + 0.00739 * E * s(Mp - M)
                - 0.00514 * E * s(Mp + M) + 0.00208 * E*E * s(2*M)
                - 0.00111 * s(Mp - 2*F) - 0.00057 * s(Mp + 2*F)
                + 0.00056 * E * s(2*Mp + M) - 0.00042 * s(3*Mp)
                + 0.00042 * E * s(M + 2*F) + 0.00038 * E * s(M - 2*F)
                - 0.00024 * E * s(2*Mp - M) - 0.00017 * s(Om)
                - 0.00007 * s(Mp + 2*M) + 0.00004 * s(2*Mp - 2*F)
                + 0.00004 * s(3*M) + 0.00003 * s(Mp + M - 2*F)
                + 0.00003 * s(2*Mp + 2*F) - 0.00003 * s(Mp + M + 2*F)
                + 0.00003 * s(Mp - M + 2*F) - 0.00002 * s(Mp - M - 2*F)
                - 0.00002 * s(3*Mp + M) + 0.00002 * s(4*Mp))
        if frac == 0.5:
            corr += 0.00106 * s(Mp) + 0.00061 * E * s(M) + 0.00006 * s(2*Mp)
            corr -= 0.00108 * s(Mp) + 0.00062 * E * s(M) + 0.00006 * s(2*Mp)
    else:
        corr = (-0.62801 * s(Mp) + 0.17172 * E * s(M) - 0.01183 * E * s(Mp + M)
                + 0.00862 * s(2*Mp) + 0.00804 * s(2*F) + 0.00454 * E * s(Mp - M)
                + 0.00204 * E*E * s(2*M) - 0.00180 * s(Mp - 2*F)
                - 0.00070 * s(Mp + 2*F) - 0.00040 * s(3*Mp)
                - 0.00034 * E * s(2*Mp - M) + 0.00032 * E * s(M + 2*F)
                + 0.00032 * E * s(M - 2*F) - 0.00028 * E*E * s(Mp + 2*M)
                + 0.00027 * E * s(2*Mp + M) - 0.00017 * s(Om)
                - 0.00005 * s(Mp - M - 2*F) + 0.00004 * s(2*Mp + 2*F)
                - 0.00004 * s(Mp + M + 2*F) + 0.00004 * s(Mp - 2*M)
                + 0.00003 * s(Mp + M - 2*F) + 0.00003 * s(3*M)
                + 0.00002 * s(2*Mp - 2*F) + 0.00002 * s(Mp - M + 2*F)
                - 0.00002 * s(3*Mp + M))
        W = (0.00306 - 0.00038 * E * math.cos(M) + 0.00026 * math.cos(Mp)
             - 0.00002 * math.cos(Mp - M) + 0.00002 * math.cos(Mp + M)
             + 0.00002 * math.cos(2*F))
        corr += W if frac == 0.25 else -W
    A = [
        (0.000325, 299.77 + 0.107408 * k - 0.009173 * T**2),
        (0.000165, 251.88 + 0.016321 * k),
        (0.000164, 251.83 + 26.651886 * k),
        (0.000126, 349.42 + 36.412478 * k),
        (0.000110, 84.66 + 18.206239 * k),
        (0.000062, 141.74 + 53.303771 * k),
        (0.000060, 207.14 + 2.453732 * k),
        (0.000056, 154.84 + 7.306860 * k),
        (0.000047, 34.52 + 27.261239 * k),
        (0.000042, 207.19 + 0.121824 * k),
        (0.000040, 291.34 + 1.844379 * k),
        (0.000037, 161.72 + 24.198154 * k),
        (0.000035, 239.56 + 25.513099 * k),
        (0.000023, 331.55 + 3.592518 * k),
    ]
    corr += sum(c * math.sin(rad(a)) for c, a in A)
    return jde + corr


def _jde_to_local(jde):
    jd_ut = jde - 72.0 / 86400.0
    unix = (jd_ut - 2440587.5) * 86400.0
    return datetime.fromtimestamp(unix, tz=timezone.utc).astimezone(TZ)


PHASE_NAMES = {0.0: "new", 0.25: "first-quarter", 0.5: "full", 0.75: "last-quarter"}


def moon_phases(d0, d1):
    out = {}
    k = float(math.floor((d0.year + (d0.timetuple().tm_yday / 365.25) - 2000) * 12.3685) - 2)
    while True:
        for frac in (0.0, 0.25, 0.5, 0.75):
            dt = _jde_to_local(_phase_jde(k + frac)).date()
            if d0 <= dt <= d1:
                out[dt.isoformat()] = PHASE_NAMES[frac]
        if _jde_to_local(_phase_jde(k)).date() > d1:
            break
        k += 1
    return out


# --------------------------------------------------------------- holidays

def easter(year):
    a = year % 19
    b, c = divmod(year, 100)
    d, e = divmod(b, 4)
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, kk = divmod(c, 4)
    l = (32 + 2 * e + 2 * i - h - kk) % 7
    m = (a + 11 * h + 22 * l) // 451
    month, day = divmod(h + l - 7 * m + 114, 31)
    return date(year, month, day + 1)


def nth_weekday(year, month, weekday, n):
    if n > 0:
        d = date(year, month, 1)
        d += timedelta((weekday - d.weekday()) % 7)
        return d + timedelta(weeks=n - 1)
    d = date(year, month + 1, 1) - timedelta(1) if month < 12 else date(year, 12, 31)
    return d - timedelta((d.weekday() - weekday) % 7)


def computed_holidays():
    h = {}

    def add(d, name):
        h.setdefault(d.isoformat(), []).append(name)

    e = easter(2027)
    add(e, "Easter Sunday")
    add(e - timedelta(2), "Good Friday")
    add(e - timedelta(7), "Palm Sunday")
    add(e - timedelta(46), "Ash Wednesday")
    add(e - timedelta(47), "Mardi Gras")

    add(date(2026, 12, 21), "Winter Solstice")
    add(date(2026, 12, 25), "Christmas Day")
    add(date(2026, 12, 31), "New Year's Eve")
    add(date(2027, 1, 1), "New Year's Day")
    add(date(2027, 1, 6), "Epiphany")
    add(nth_weekday(2027, 1, 0, 3), "Martin Luther King, Jr. Day (US)")
    add(date(2027, 2, 2), "Groundhog Day (US)")
    add(date(2027, 2, 14), "Valentine's Day")
    add(nth_weekday(2027, 2, 0, 3), "Presidents' Day (US)")
    add(date(2027, 3, 17), "St. Patrick's Day")
    add(date(2027, 3, 20), "Spring Equinox")
    add(date(2027, 4, 22), "Earth Day")
    add(date(2027, 5, 5), "Cinco de Mayo")
    add(nth_weekday(2027, 5, 6, 2), "Mother's Day (US)")
    add(nth_weekday(2027, 5, 0, -1), "Memorial Day (US)")
    add(date(2027, 6, 19), "Juneteenth (US)")
    add(nth_weekday(2027, 6, 6, 3), "Father's Day (US)")
    add(date(2027, 6, 21), "Summer Solstice")
    add(date(2027, 7, 4), "Independence Day (US)")
    add(date(2027, 7, 14), "Bastille Day (Fr.)")
    add(nth_weekday(2027, 9, 0, 1), "Labor Day (US)")
    add(date(2027, 9, 22), "Autumn Equinox")
    add(nth_weekday(2027, 10, 0, 2), "Indigenous Peoples' Day (US) · Thanksgiving (Can.)")
    add(date(2027, 10, 31), "Halloween")
    add(date(2027, 11, 1), "All Saints' Day · Día de los Muertos")
    add(date(2027, 11, 2), "Election Day (US)")
    add(date(2027, 11, 11), "Veterans Day (US)")
    add(nth_weekday(2027, 11, 3, 4), "Thanksgiving (US)")
    add(date(2027, 12, 21), "Winter Solstice")
    return h


# Lunisolar and observation-based holidays for the covered span.
CURATED_HOLIDAYS = {
    "2026-12-25": ["Hanukkah continues"],
    "2027-01-04": ["Hanukkah ends"],
    "2027-02-06": ["Lunar New Year (Year of the Goat)"],
    "2027-02-08": ["Ramadan begins"],
    "2027-03-09": ["Eid al-Fitr"],
    "2027-03-21": ["Nowruz"],
    "2027-03-22": ["Holi"],
    "2027-03-23": ["Purim"],
    "2027-04-14": ["Vaisakhi"],
    "2027-04-21": ["Passover begins at sundown"],
    "2027-04-29": ["Passover ends"],
    "2027-05-02": ["Orthodox Easter"],
    "2027-05-16": ["Eid al-Adha"],
    "2027-05-20": ["Vesak (Buddha Day)"],
    "2027-06-11": ["Shavuot"],
    "2027-08-14": ["Mawlid al-Nabi"],
    "2027-10-02": ["Rosh Hashanah"],
    "2027-10-11": ["Yom Kippur"],
    "2027-10-16": ["Sukkot begins"],
    "2027-10-24": ["Simchat Torah"],
    "2027-10-29": ["Diwali"],
    "2027-12-08": ["Bodhi Day"],
    "2027-12-24": ["Hanukkah begins at sundown"],
}


# ---------------------------------------------------------------- build

def load_meditations():
    med = {}
    for name, _, weeks in MONTHS:
        with open(os.path.join(HERE, "meditations", f"{name.lower()}.json"), encoding="utf-8") as f:
            entries = json.load(f)
        if len(entries) != weeks * 9:
            raise SystemExit(f"{name}: expected {weeks * 9} meditations, got {len(entries)}")
        med[name] = entries
    with open(os.path.join(HERE, "meditations", "orion.json"), encoding="utf-8") as f:
        orion = json.load(f)
    for name, _, _, _ in ORION_DAYS:
        if name not in orion:
            raise SystemExit(f"orion.json missing an entry for {name}")
    med["Orion"] = orion
    return med


def build_data():
    phases = moon_phases(ALMANAC_FROM - timedelta(3), ALMANAC_TO + timedelta(3))
    holidays = computed_holidays()
    for iso, names in CURATED_HOLIDAYS.items():
        holidays.setdefault(iso, []).extend(names)

    almanac = {}
    d = ALMANAC_FROM
    while d <= ALMANAC_TO:
        iso = d.isoformat()
        entry = {}
        if iso in phases:
            entry["moon"] = phases[iso]
        if iso in holidays:
            entry["holidays"] = holidays[iso]
        if entry:
            almanac[iso] = entry
        d += timedelta(days=1)

    return {
        "epoch": EPOCH,
        "months": [
            {"name": n, "theme": t, "weeks": w, "slug": n.lower(),
             "description": MONTH_DESCRIPTIONS[n]}
            for n, t, w in MONTHS
        ] + [{"name": "Orion", "theme": "God", "weeks": 0, "slug": "orion",
              "description": MONTH_DESCRIPTIONS["Orion"]}],
        "weekdays": [{"name": n, "theme": t, "rest": n in REST_DAYS} for n, t in WEEKDAYS],
        "orionDays": [{"name": n, "theme": t, "leapOnly": lo, "description": d}
                      for n, t, lo, d in ORION_DAYS],
        "meditations": load_meditations(),
        "almanac": almanac,
        "almanacFrom": ALMANAC_FROM.isoformat(),
        "almanacTo": ALMANAC_TO.isoformat(),
    }


def write_data(data):
    out = os.path.join(HERE, "web", "data.js")
    with open(out, "w", encoding="utf-8") as f:
        f.write("window.STELLAR_DATA = ")
        json.dump(data, f, ensure_ascii=False, separators=(",", ":"))
        f.write(";\n")
    print("wrote", out, f"{os.path.getsize(out)/1024:.0f} KB")


# ------------------------------------------------------------ wall calendar

MOON_GLYPH = {"new": "●", "first-quarter": "◐", "full": "○", "last-quarter": "◑"}
MOON_LABEL = {"new": "New", "first-quarter": "First Qtr",
              "full": "Full", "last-quarter": "Last Qtr"}
GWD = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]


def esc(s):
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


MONTH_NAMES = ["January", "February", "March", "April", "May", "June", "July",
               "August", "September", "October", "November", "December"]


def fmt(d, with_year=True):
    """'March 7, 2027' — portable (strftime('%-d') is not available on Windows)."""
    s = f"{MONTH_NAMES[d.month - 1]} {d.day}"
    return f"{s}, {d.year}" if with_year else s


def fmt_short(d, with_year=True):
    s = f"{MONTH_NAMES[d.month - 1][:3]} {d.day}"
    return f"{s}, {d.year}" if with_year else s


WALL_CSS = """
@page { size: letter portrait; margin: 0.4in; }
* { margin:0; padding:0; box-sizing:border-box; }
html { -webkit-print-color-adjust: exact; print-color-adjust: exact; }
body { font-family: Georgia,'Times New Roman',serif; color:#12162b; background:#fff; }
.page { page-break-after: always; width: 7.7in; height: 10.2in; margin: 0 auto;
        display: flex; flex-direction: column; overflow: hidden; }
.page:last-child { page-break-after: auto; }

.plate { position: relative; width: 100%; height: 4.15in; overflow: hidden;
         background:#0b1026; flex: none; }
.plate img { width: 100%; height: 100%; object-fit: cover; display: block; }
.plate .veil { position:absolute; left:0; right:0; bottom:0; height:2.1in;
   background: linear-gradient(to bottom, rgba(8,12,32,0) 0%, rgba(8,12,32,.55) 45%, rgba(8,12,32,.93) 100%); }
.plate .caption { position:absolute; left:0; right:0; bottom:.2in; text-align:center; color:#fff; }
.plate .mname { font-size: 40pt; letter-spacing:.14em; line-height:1;
                text-shadow: 0 2px 10px rgba(0,0,0,.85); }
.plate .mtheme { font-size: 12pt; font-style:italic; color:#f0c96b; margin-top:5px;
                 letter-spacing:.05em; text-shadow: 0 1px 6px rgba(0,0,0,.9); }
.plate .mdates { font-size: 8.5pt; color:#cdd5f5; margin-top:3px; letter-spacing:.09em;
                 text-transform: uppercase; text-shadow: 0 1px 6px rgba(0,0,0,.9); }
.plate .yearmark { position:absolute; top:.16in; right:.2in; color:#f0c96b;
   font-size:8pt; letter-spacing:.22em; text-transform:uppercase;
   text-shadow: 0 1px 6px rgba(0,0,0,.9); }

.blurb { font-size: 7.4pt; line-height:1.42; color:#3c4260; text-align:justify;
         padding: 7px 2px 6px; border-bottom: 1.5px solid #12162b; flex: none; }

table.cal { width:100%; border-collapse:collapse; table-layout:fixed; flex: 1 1 auto; }
table.cal th { border:1px solid #12162b; background:#12162b; color:#fff;
               padding:3px 1px; font-size:7pt; font-weight:normal; letter-spacing:.02em; }
table.cal th .dt { display:block; font-size:5.6pt; font-style:italic; color:#b9c1e6; }
table.cal td { border:1px solid #7b81a0; vertical-align:top; padding:2px 3px; }
td.rest { background:#eceffa; }
.dnum { font-size:14pt; line-height:1; }
.greg { float:right; font-size:6pt; color:#5b6180; text-align:right; line-height:1.15; padding-top:2px; }
.moon { font-size:6.2pt; color:#12162b; padding-top:2px; }
.hol { font-size:5.6pt; color:#8a2020; line-height:1.2; padding-top:1px; }
.foot { flex:none; text-align:center; font-size:6.4pt; color:#6b7190;
        padding-top:5px; letter-spacing:.05em; }

/* cover */
.cover { position:relative; height:10.2in; background:#0b1026; color:#fff; overflow:hidden; }
.cover img { position:absolute; inset:0; width:100%; height:100%; object-fit:cover; opacity:.62; }
.cover .inner { position:relative; height:100%; display:flex; flex-direction:column;
                justify-content:center; align-items:center; text-align:center; padding:0 .7in; }
.cover h1 { font-size:40pt; letter-spacing:.17em; line-height:1.12;
            text-shadow:0 2px 14px rgba(0,0,0,.9); }
.cover .rule { width:2.3in; height:1px; background:#f0c96b; margin:.22in 0; }
.cover .yr { font-size:19pt; color:#f0c96b; letter-spacing:.2em; }
.cover .span { font-size:10.5pt; color:#cdd5f5; margin-top:7px; letter-spacing:.06em; }
.cover .intro { font-size:9pt; line-height:1.62; margin-top:.34in; max-width:5.5in;
                color:#e4e9ff; text-align:center; }
.cover .foot2 { position:absolute; bottom:.34in; left:0; right:0; text-align:center;
                font-size:7.5pt; color:#9aa4d6; letter-spacing:.1em; }

/* index page */
.idx { padding-top:.15in; }
.idx h2 { text-align:center; font-size:19pt; letter-spacing:.13em; font-weight:normal;
          padding-bottom:8px; border-bottom:2px solid #12162b; }
.idx table { width:100%; border-collapse:collapse; margin-top:11px; font-size:8.2pt; }
.idx td, .idx th { border-bottom:1px solid #c3c8dd; padding:4.5px 5px; text-align:left; }
.idx th { background:#12162b; color:#fff; font-weight:normal; border-bottom:0; }
.idx .nm { font-size:10pt; }
.idx .th2 { font-style:italic; color:#3c4260; }
.idx h3 { font-size:11pt; font-weight:normal; letter-spacing:.1em; margin-top:15px;
          padding-bottom:4px; border-bottom:1px solid #12162b; }
.idx p.note { font-size:7.8pt; line-height:1.5; color:#3c4260; margin-top:8px; text-align:justify; }

/* orion page */
.orion-list { padding-top:9px; }
.orion-day { border-bottom:1px solid #a9aec6; padding:8px 3px; }
.orion-day .og { float:right; font-size:7.6pt; color:#5b6180; text-align:right; line-height:1.3; }
.orion-day .oname { font-size:13.5pt; }
.orion-day .oth { font-style:italic; color:#3c4260; font-size:8.5pt; }
.orion-day .od { font-size:7.8pt; margin-top:3px; line-height:1.42; color:#3c4260; clear:both; }

@media screen {
  body { background:#6f7488; padding:16px 0; }
  .page { background:#fff; margin:0 auto 18px; box-shadow:0 3px 16px rgba(0,0,0,.45); }
}
"""


def build_wall(data, S=WALL_YEAR):
    med = data["meditations"]
    phases = {k: v.get("moon") for k, v in data["almanac"].items() if v.get("moon")}
    hols = {k: v.get("holidays", []) for k, v in data["almanac"].items() if v.get("holidays")}
    start, end = year_start(S), year_start(S) + timedelta(days=year_length(S) - 1)
    olen = orion_length(S)
    oseq = [o for o in data["orionDays"] if olen == 6 or not o["leapOnly"]]

    P = []
    A = P.append
    A("<!DOCTYPE html><html lang='en'><head><meta charset='utf-8'>"
      f"<title>The Stellar Calendar — Year {S}</title>"
      f"<style>{WALL_CSS}</style></head><body>")

    # ---- cover
    A(f"<div class='page cover'><img src='img/wall/orion.jpg' alt=''>"
      "<div class='inner'><h1>THE<br>STELLAR<br>CALENDAR</h1>"
      f"<div class='rule'></div><div class='yr'>YEAR {S}</div>"
      f"<div class='span'>{fmt(start)} — {fmt(end)}</div>"
      "<div class='intro'>Twelve months, each beginning when its star or asterism "
      "crosses due south at midnight. Nine days to the week, named for the Moon, the "
      "seven other planets, and the Sun. Forty weeks, and then Orion — the festival "
      "that ends the year at the Winter Solstice.</div></div>"
      "<div class='foot2'>LOOK UP</div></div>")

    # ---- index page
    A("<div class='page idx'><h2>THE YEAR AT A GLANCE</h2>"
      "<table><tr><th>Month</th><th>Theme</th><th>Days</th><th>Gregorian</th></tr>")
    for mi, m in enumerate(data["months"]):
        n = LENGTHS[mi] if mi < 12 else olen
        a = stellar_to_date(S, mi, 1)
        b = stellar_to_date(S, mi, n)
        A(f"<tr><td class='nm'>{esc(m['name'])}</td><td class='th2'>{esc(m['theme'])}</td>"
          f"<td>{n}</td><td>{fmt_short(a, False)} – {fmt_short(b)}</td></tr>")
    A("</table>")

    A("<h3>THE NINE-DAY WEEK</h3><table>")
    for i, w in enumerate(data["weekdays"]):
        A(f"<tr><td style='width:14%'>{i+1}</td><td class='nm' style='width:30%'>{esc(w['name'])}</td>"
          f"<td class='th2'>{esc(w['theme'])}</td>"
          f"<td style='width:22%'>{'day of rest' if w['rest'] else ''}</td></tr>")
    A("</table>")

    A("<h3>HOW THE YEAR IS KEPT</h3>"
      "<p class='note'>Eight months run three weeks and four run four, for three hundred "
      "and sixty days; Orion closes the year with five more. In the long years Orion runs "
      "to six days, so that the Solstice keeps its place — the extra day falls in the December "
      f"before a leap February. Year {S} is "
      + ("a long year, and Orion runs to six days." if olen == 6 else
         "an ordinary year, and Orion runs to five days.") +
      "</p><p class='note'>Jupiter Day, Neptune Day, and Sun Day are days of rest, shaded on "
      "the pages that follow. Gregorian dates appear in small print in each corner. Moon "
      "phases are given for the eastern United States. In the Southern Hemisphere the same "
      "stars stand at the same hours — look due north instead of due south.</p></div>")

    # ---- month pages
    for mi, m in enumerate(data["months"][:12]):
        weeks = m["weeks"]
        a = stellar_to_date(S, mi, 1)
        b = stellar_to_date(S, mi, weeks * 9)
        A(f"<div class='page'><div class='plate'>"
          f"<img src='img/wall/{m['slug']}.jpg' alt='{esc(m['name'])}'>"
          f"<div class='veil'></div><div class='yearmark'>Year {S}</div>"
          f"<div class='caption'><div class='mname'>{esc(m['name'].upper())}</div>"
          f"<div class='mtheme'>{esc(m['theme'])}</div>"
          f"<div class='mdates'>{fmt(a, False)} – {fmt(b)}</div>"
          f"</div></div>"
          f"<div class='blurb'>{esc(m['description'])}</div>"
          "<table class='cal'><tr>")
        for w in data["weekdays"]:
            A(f"<th>{esc(w['name'].replace(' Day',''))}<span class='dt'>{esc(w['theme'])}"
              f"{' · rest' if w['rest'] else ''}</span></th>")
        A("</tr>")
        for wk in range(weeks):
            A(f"<tr style='height:{(4.0/weeks):.2f}in'>")
            for i in range(9):
                day = wk * 9 + i + 1
                gd = stellar_to_date(S, mi, day)
                iso = gd.isoformat()
                wd = data["weekdays"][i]
                A(f"<td{' class=rest' if wd['rest'] else ''}>"
                  f"<span class='greg'>{GWD[gd.weekday()]}<br>{gd.month}/{gd.day:02d}</span>"
                  f"<span class='dnum'>{day}</span>")
                if iso in phases:
                    A(f"<div class='moon'>{MOON_GLYPH[phases[iso]]} {MOON_LABEL[phases[iso]]}</div>")
                if iso in hols:
                    A("<div class='hol'>" + "<br>".join(esc(h) for h in hols[iso]) + "</div>")
                A("</td>")
            A("</tr>")
        A("</table><div class='foot'>THE STELLAR CALENDAR &nbsp;·&nbsp; "
          f"{esc(m['name'].upper())} &nbsp;·&nbsp; YEAR {S}</div></div>")

    # ---- Orion page
    oa = stellar_to_date(S, 12, 1)
    ob = stellar_to_date(S, 12, olen)
    A("<div class='page'><div class='plate'>"
      "<img src='img/wall/orion.jpg' alt='Orion'><div class='veil'></div>"
      f"<div class='yearmark'>Year {S}</div>"
      "<div class='caption'><div class='mname'>ORION</div>"
      f"<div class='mtheme'>God · the festival that ends the year</div>"
      f"<div class='mdates'>{fmt(oa, False)} – {fmt(ob)}</div>"
      "</div></div>"
      f"<div class='blurb'>{esc(data['months'][12]['description'])}</div>"
      "<div class='orion-list'>")
    for i, o in enumerate(oseq):
        gd = stellar_to_date(S, 12, i + 1)
        iso = gd.isoformat()
        extra = ""
        if iso in phases:
            extra += f"<br>{MOON_GLYPH[phases[iso]]} {MOON_LABEL[phases[iso]]} Moon"
        if iso in hols:
            extra += "<br>" + esc("; ".join(hols[iso]))
        A(f"<div class='orion-day'>"
          f"<span class='og'>{GWD[gd.weekday()]}, {fmt(gd)}{extra}</span>"
          f"<div class='oname'>Orion {i+1} · {esc(o['name'])} "
          f"<span class='oth'>— {esc(o['theme'])}</span></div>"
          f"<div class='od'>{esc(o['description'])}</div></div>")
    nxt = year_start(S + 1)
    A(f"</div><div class='foot'>YEAR {S+1} BEGINS {fmt(nxt).upper()}, "
      "WITH THE RISING OF SIRIUS</div></div>")

    A("</body></html>")
    out = os.path.join(HERE, "web", "wall.html")
    with open(out, "w", encoding="utf-8") as f:
        f.write("".join(P))
    print("wrote", out, f"{os.path.getsize(out)/1024:.0f} KB")


# ------------------------------------------------------------------ checks

def self_check():
    # the Julian Day Number helpers must round-trip, negative years included
    for probe in [(-2792, 12, 21), (0, 12, 21), (1, 1, 1), (1582, 10, 15),
                  (2026, 12, 21), (2027, 12, 21), (2028, 2, 29)]:
        assert jdn_to_gregorian(gregorian_to_jdn(*probe)) == probe, probe
    assert gregorian_to_jdn(2000, 1, 1) == 2451545, "JDN calibration"

    # the epoch: Sirius 1 of Year 1 is December 21, 2793 BCE
    assert jdn_to_gregorian(year_start_jdn(1)) == (EPOCH_YEAR_1, 12, 21), \
        jdn_to_gregorian(year_start_jdn(1))
    assert EPOCH_YEAR_1 == -2792 and 1 - EPOCH_YEAR_1 == 2793

    # and the modern anchor that follows from it
    assert year_start(4819) == date(2026, 12, 21), year_start(4819)

    # years tile without gap or overlap, across the whole span of the count
    for S in range(1, 5200):
        assert year_start_jdn(S) + year_length(S) == year_start_jdn(S + 1), S

    # the 1 BCE -> 1 CE transition. Astronomical numbering has a year 0
    # (= 1 BCE) and proleptic Gregorian makes it a leap year, so the count
    # crosses the boundary with no gap and no duplicated year.
    S_bce = EPOCH + 0          # the year that opens Dec 21 of year 0 (1 BCE)
    S_ce = EPOCH + 1           # the year that opens Dec 21 of year 1 (1 CE)
    assert jdn_to_gregorian(year_start_jdn(S_bce)) == (0, 12, 21)
    assert jdn_to_gregorian(year_start_jdn(S_ce)) == (1, 12, 21)
    assert year_start_jdn(S_ce) - year_start_jdn(S_bce) == year_length(S_bce)
    assert greg_leap(0) and not greg_leap(1)
    # Feb of year 0 is the leap February, so the year carrying it starts Dec 22
    assert year_is_shifted(EPOCH - 1) and orion_length(EPOCH - 2) == 6
    # New Year's Day of 1 CE falls on a real, single Stellar day
    j = gregorian_to_jdn(1, 1, 1)
    assert year_start_jdn(S_bce) <= j < year_start_jdn(S_ce)

    # the leap rule and its consequences
    assert orion_length(4819) == 6, "Orion of Dec 2027 is a six-day festival"
    assert stellar_to_date(4819, 12, 6) == date(2027, 12, 21), "long-year feast on the solstice"
    assert year_start(4820) == date(2027, 12, 22), "the next year begins a day late"
    assert orion_length(4791) == 6 and orion_length(4691) == 5, "century rule"
    # one day apart through February, back in step on March 1
    assert stellar_to_date(4820, 2, 12) == stellar_to_date(4821, 2, 12) - timedelta(365)

    print(f"self-check ok — Year 1 opens {1 - EPOCH_YEAR_1} BCE Dec 21; "
          f"Year {WALL_YEAR} opens {year_start(WALL_YEAR)}")


if __name__ == "__main__":
    self_check()
    data = build_data()
    write_data(data)
    build_wall(data)
