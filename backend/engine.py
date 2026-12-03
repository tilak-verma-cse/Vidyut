#!/usr/bin/env python3
"""Universal Best-Combo Hybrid Astrology Engine.

Computes a complete, multi-lineage astrological dossier for any birth profile
using Swiss Ephemeris (.ephe), integrating the empirically top-performing
systems:
  1. Vedic Parashari (D1, D9, Panchanga, Yogas, SAV, Vimshottari & Ashtottari)
  2. Bhrigu Nandi Nadi (Directional Trikonas & 12/30-yr Progressions)
  3. Chinese BaZi (Solar Terms, True Solar Time, 4 Pillars, Elements, Shen Sha, Da Yun)
  4. Hellenistic (Sect, Whole Sign, 7 Lots, Profections, Zodiacal Releasing)
  5. Human Design (88-deg Design Epoch, 64 Gates, 36 Channels, 9 Centers, Type/Auth/Cross)
  6. KP Krishnamurti Paddhati (249-Sub Table, Placidus Cusps, Ruling Planets, Significators)
  7. Lal Kitab (Kaal Purush Teva, Rina, Age-21 Varshaphal)
  8. Supporting Calibrated Systems (Jaimini Karakas/AL/Swamsha, Javanese Weton,
     Tibetan Mewa, Vietnamese Kua, Western Tropical Natal Aspects)

Plus live `analyze_date(chart, "YYYY-MM-DD")` and `synthesize_best_combo(chart, date_info)`.
"""
import os
import sys
import copy
import math
import datetime
import functools
import itertools
from collections import defaultdict
import swisseph as swe

THIS_DIR = os.path.dirname(os.path.abspath(__file__))
EPHE_DIR = os.environ.get("EPHE_DIR", os.path.join(THIS_DIR, "ephe"))
swe.set_ephe_path(EPHE_DIR)

SIGNS = ["Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo",
         "Libra", "Scorpio", "Sagittarius", "Capricorn", "Aquarius", "Pisces"]
SIGN_SHORT = ["Ari", "Tau", "Gem", "Can", "Leo", "Vir", "Lib", "Sco", "Sag", "Cap", "Aqu", "Pis"]
SIGN_ELEMENT = ["Fire", "Earth", "Air", "Water"] * 3
SIGN_MODALITY = ["Cardinal", "Fixed", "Mutable"] * 4
SIGN_LORD = ["Mars", "Venus", "Mercury", "Moon", "Sun", "Mercury",
             "Venus", "Mars", "Jupiter", "Saturn", "Saturn", "Jupiter"]

PLANETS_7 = ["Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn"]
PLANETS_9 = PLANETS_7 + ["Rahu", "Ketu"]
WESTERN_10 = [
    ("Sun", swe.SUN), ("Moon", swe.MOON), ("Mercury", swe.MERCURY),
    ("Venus", swe.VENUS), ("Mars", swe.MARS), ("Jupiter", swe.JUPITER),
    ("Saturn", swe.SATURN), ("Uranus", swe.URANUS), ("Neptune", swe.NEPTUNE),
    ("Pluto", swe.PLUTO),
]
YEAR_DAYS = 365.242199

SAMPLE_PROFILE = {
    "name": "Sample Native",
    "year": 2000, "month": 1, "day": 1,
    "hour": 12, "minute": 0, "second": 0,
    "tz": 5.5, "lat": 28.6139, "lon": 77.2090, "alt": 216.0,
    "gender": "male",
    "place": "New Delhi, India",
    "birth_precision": "exact",
}


def norm360(x):
    return x % 360.0


def ang_sep(a, b):
    d = abs(norm360(a) - norm360(b)) % 360.0
    return 360.0 - d if d > 180.0 else d


def sign_of(lon):
    return int(norm360(lon) // 30.0)


def dms_str(lon, with_sign=True):
    lon = norm360(lon) if with_sign else lon
    if with_sign:
        s = int(lon // 30.0)
        d = lon - 30.0 * s
    else:
        d = abs(lon)
    D = int(d)
    m = (d - D) * 60.0
    M = int(m)
    S = int(round((m - M) * 60.0))
    if S == 60:
        S = 0; M += 1
    if M == 60:
        M = 0; D += 1
    if with_sign and D == 30:
        D = 0; s = (s + 1) % 12
    txt = f"{D:02d}°{M:02d}'{S:02d}\""
    if with_sign:
        return f"{txt} {SIGNS[s]}"
    return ("-" if lon < 0 else "") + txt


def jd_to_date_str(jd, tz_hours=5.5):
    y, m, d, _ = swe.revjul(jd + tz_hours / 24.0, swe.GREG_CAL)
    return f"{y:04d}-{m:02d}-{d:02d}"


def jd_to_datetime_str(jd, tz_hours=5.5):
    y, m, d, h = swe.revjul(jd + tz_hours / 24.0, swe.GREG_CAL)
    H = int(h)
    rem = (h - H) * 60.0
    M = int(rem)
    S = int(round((rem - M) * 60.0))
    if S == 60:
        S = 0; M += 1
    if M == 60:
        M = 0; H += 1
    return f"{y:04d}-{m:02d}-{d:02d} {H:02d}:{M:02d}:{S:02d}"


def hfmt(h):
    h %= 24.0
    H = int(h)
    m = (h - H) * 60.0
    M = int(m)
    S = int(round((m - M) * 60.0))
    if S == 60:
        S = 0; M += 1
    if M == 60:
        M = 0; H = (H + 1) % 24
    return f"{H:02d}:{M:02d}:{S:02d}"


# ----------------------------------------------------------------------
# 1. Astronomical Foundation
# ----------------------------------------------------------------------

def calc_positions(jd, sidereal=False, mode=swe.SIDM_LAHIRI, include_outer=True, use_true_node=False):
    flags = swe.FLG_SWIEPH | swe.FLG_SPEED
    if sidereal:
        swe.set_sid_mode(mode)
        flags |= swe.FLG_SIDEREAL
    bodies = WESTERN_10 if include_outer else WESTERN_10[:7]
    out = {}
    for name, bid in bodies:
        r, _ = swe.calc_ut(jd, bid, flags)
        out[name] = {
            "lon": r[0] % 360.0,
            "lat": r[1],
            "dist": r[2],
            "speed": r[3],
            "retro": r[3] < 0.0,
            "sign": sign_of(r[0]),
            "sign_name": SIGNS[sign_of(r[0])],
            "deg_in_sign": r[0] % 30.0,
            "dms": dms_str(r[0], True),
        }
    node_bid = swe.TRUE_NODE if use_true_node else swe.MEAN_NODE
    rn, _ = swe.calc_ut(jd, node_bid, flags)
    rahu_lon = rn[0] % 360.0
    ketu_lon = (rahu_lon + 180.0) % 360.0
    out["Rahu"] = {
        "lon": rahu_lon, "lat": 0.0, "dist": 0.0, "speed": rn[3], "retro": True,
        "sign": sign_of(rahu_lon), "sign_name": SIGNS[sign_of(rahu_lon)],
        "deg_in_sign": rahu_lon % 30.0, "dms": dms_str(rahu_lon, True),
    }
    out["Ketu"] = {
        "lon": ketu_lon, "lat": 0.0, "dist": 0.0, "speed": rn[3], "retro": True,
        "sign": sign_of(ketu_lon), "sign_name": SIGNS[sign_of(ketu_lon)],
        "deg_in_sign": ketu_lon % 30.0, "dms": dms_str(ketu_lon, True),
    }
    if not use_true_node:
        rt, _ = swe.calc_ut(jd, swe.TRUE_NODE, flags)
        out["True Node"] = {
            "lon": rt[0] % 360.0, "speed": rt[3], "retro": rt[3] < 0.0,
            "sign": sign_of(rt[0]), "sign_name": SIGNS[sign_of(rt[0])],
            "deg_in_sign": rt[0] % 30.0, "dms": dms_str(rt[0], True),
        }
    return out


def calc_houses(jd, lat, lon, hsys=b"P", sidereal=False, mode=swe.SIDM_LAHIRI):
    if abs(lat) > 66.0 and hsys == b"P":
        hsys = b"O"  # Porphyry fallback above polar circles
    if sidereal:
        swe.set_sid_mode(mode)
        cusps, ascmc = swe.houses_ex(jd, lat, lon, hsys, swe.FLG_SIDEREAL)
    else:
        cusps, ascmc = swe.houses_ex(jd, lat, lon, hsys)
    return [c % 360.0 for c in cusps], {
        "Asc": ascmc[0] % 360.0,
        "MC": ascmc[1] % 360.0,
        "ARMC": ascmc[2] % 360.0,
        "Vertex": ascmc[3] % 360.0,
    }


def find_crossing(jd_a, jd_b, target_deg, fn):
    def diff(j):
        d = (fn(j) - target_deg) % 360.0
        return d - 360.0 if d > 180.0 else d
    a, b = jd_a, jd_b
    fa = diff(a)
    for _ in range(45):
        m = 0.5 * (a + b)
        fm = diff(m)
        if (fa <= 0.0 <= fm) or (fm <= 0.0 <= fa):
            b = m
        else:
            a, fa = m, fm
    return 0.5 * (a + b)


# ----------------------------------------------------------------------
# 2. Vedic Parashari + SAV + Dashas + Jaimini + KP + Lal Kitab + Nadi
# ----------------------------------------------------------------------

NAKSHATRAS = [
    ("Ashwini", "Ketu", ("Chu", "Che", "Cho", "La")),
    ("Bharani", "Venus", ("Li", "Lu", "Le", "Lo")),
    ("Krittika", "Sun", ("A", "I", "U", "E")),
    ("Rohini", "Moon", ("O", "Va", "Vi", "Vu")),
    ("Mrigashira", "Mars", ("Ve", "Vo", "Ka", "Ki")),
    ("Ardra", "Rahu", ("Ku", "Gha", "Nga", "Chha")),
    ("Punarvasu", "Jupiter", ("Ke", "Ko", "Ha", "Hi")),
    ("Pushya", "Saturn", ("Hu", "He", "Ho", "Da")),
    ("Ashlesha", "Mercury", ("Di", "Du", "De", "Do")),
    ("Magha", "Ketu", ("Ma", "Mi", "Mu", "Me")),
    ("Purva Phalguni", "Venus", ("Mo", "Ta", "Ti", "Tu")),
    ("Uttara Phalguni", "Sun", ("Te", "To", "Pa", "Pi")),
    ("Hasta", "Moon", ("Pu", "Sha", "Na", "Tha")),
    ("Chitra", "Mars", ("Pe", "Po", "Ra", "Ri")),
    ("Swati", "Rahu", ("Ru", "Re", "Ro", "Ta")),
    ("Vishakha", "Jupiter", ("Ti", "Tu", "Te", "To")),
    ("Anuradha", "Saturn", ("Na", "Ni", "Nu", "Ne")),
    ("Jyeshtha", "Mercury", ("No", "Ya", "Yi", "Yu")),
    ("Mula", "Ketu", ("Ye", "Yo", "Bha", "Bhi")),
    ("Purva Ashadha", "Venus", ("Bhu", "Dha", "Pha", "Dha")),
    ("Uttara Ashadha", "Sun", ("Bhe", "Bho", "Ja", "Ji")),
    ("Shravana", "Moon", ("Khi", "Khu", "Khe", "Kho")),
    ("Dhanishta", "Mars", ("Ga", "Gi", "Gu", "Ge")),
    ("Shatabhisha", "Rahu", ("Go", "Sa", "Si", "Su")),
    ("Purva Bhadrapada", "Jupiter", ("Se", "So", "Da", "Di")),
    ("Uttara Bhadrapada", "Saturn", ("Du", "Tha", "Jha", "Da")),
    ("Revati", "Mercury", ("De", "Do", "Cha", "Chi")),
]

VIM_ORDER = [
    ("Ketu", 7), ("Venus", 20), ("Sun", 6), ("Moon", 10), ("Mars", 7),
    ("Rahu", 18), ("Jupiter", 16), ("Saturn", 19), ("Mercury", 17),
]
VIM_NAMES = [x[0] for x in VIM_ORDER]
VIM_YEARS = dict(VIM_ORDER)

ASHT_ORDER = [
    ("Sun", 6), ("Moon", 15), ("Mars", 8), ("Mercury", 17),
    ("Saturn", 10), ("Jupiter", 19), ("Rahu", 12), ("Venus", 21),
]
ASHT_SEQ_NAKS = [
    (5, "Sun"), (6, "Sun"), (7, "Sun"), (8, "Sun"),
    (9, "Moon"), (10, "Moon"), (11, "Moon"),
    (12, "Mars"), (13, "Mars"), (14, "Mars"), (15, "Mars"),
    (16, "Mercury"), (17, "Mercury"), (18, "Mercury"),
    (19, "Saturn"), (20, "Saturn"), (21, "Saturn"),
    (22, "Jupiter"), (23, "Jupiter"), (24, "Jupiter"), (25, "Jupiter"),
    (26, "Rahu"), (0, "Rahu"), (1, "Rahu"),
    (2, "Venus"), (3, "Venus"), (4, "Venus"),
]

TITHI_NAMES = [
    "Pratipada", "Dwitiya", "Tritiya", "Chaturthi", "Panchami",
    "Shashthi", "Saptami", "Ashtami", "Navami", "Dashami",
    "Ekadashi", "Dwadashi", "Trayodashi", "Chaturdashi", "Purnima",
    "Pratipada", "Dwitiya", "Tritiya", "Chaturthi", "Panchami",
    "Shashthi", "Saptami", "Ashtami", "Navami", "Dashami",
    "Ekadashi", "Dwadashi", "Trayodashi", "Chaturdashi", "Amavasya",
]
YOGA_NAMES = [
    "Vishkumbha", "Priti", "Ayushman", "Saubhagya", "Shobhana", "Atiganda",
    "Sukarma", "Dhriti", "Shula", "Ganda", "Vriddhi", "Dhruva", "Vyaghata",
    "Harshana", "Vajra", "Siddhi", "Vyatipata", "Variyan", "Parigha", "Shiva",
    "Siddha", "Sadhya", "Shubha", "Shukla", "Brahma", "Indra", "Vaidhriti",
]
MOVABLE_KARANAS = ["Bava", "Balava", "Kaulava", "Taitila", "Garaja", "Vanija", "Vishti"]
FIXED_KARANAS = {0: "Kimstughna", 57: "Shakuni", 58: "Chatushpada", 59: "Nagava"}
WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
VARA_LORDS = ["Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Sun"]

EXALT_SIGN = {"Sun": 0, "Moon": 1, "Mars": 9, "Mercury": 5, "Jupiter": 3, "Venus": 11, "Saturn": 6, "Rahu": 1, "Ketu": 7}
OWN_SIGNS = {
    "Sun": [4], "Moon": [3], "Mars": [0, 7], "Mercury": [2, 5],
    "Jupiter": [8, 11], "Venus": [1, 6], "Saturn": [9, 10], "Rahu": [10], "Ketu": [7],
}
NAT_FRIENDS = {
    "Sun": {"Moon", "Mars", "Jupiter"}, "Moon": {"Sun", "Mercury"},
    "Mars": {"Sun", "Moon", "Jupiter"}, "Mercury": {"Sun", "Venus"},
    "Jupiter": {"Sun", "Moon", "Mars"}, "Venus": {"Mercury", "Saturn"},
    "Saturn": {"Mercury", "Venus"}, "Rahu": {"Mercury", "Venus", "Saturn"}, "Ketu": {"Mars", "Venus", "Saturn"},
}
NAT_ENEMIES = {
    "Sun": {"Venus", "Saturn"}, "Moon": set(),
    "Mars": {"Mercury"}, "Mercury": {"Moon"},
    "Jupiter": {"Mercury", "Venus"}, "Venus": {"Sun", "Moon"},
    "Saturn": {"Sun", "Moon", "Mars"}, "Rahu": {"Sun", "Moon", "Mars"}, "Ketu": {"Sun", "Moon"},
}

AV_RULES = {
    "Sun": {
        "Sun": [1, 2, 4, 7, 8, 9, 10, 11], "Moon": [3, 6, 10, 11], "Mars": [1, 2, 4, 7, 8, 9, 10, 11],
        "Mercury": [3, 5, 6, 9, 10, 11, 12], "Jupiter": [5, 6, 9, 11], "Venus": [6, 7, 12],
        "Saturn": [1, 2, 4, 7, 8, 9, 10, 11], "Lagna": [3, 4, 6, 10, 11, 12],
    },
    "Moon": {
        "Sun": [3, 6, 7, 8, 10, 11], "Moon": [1, 3, 6, 7, 10, 11], "Mars": [2, 3, 5, 6, 9, 10, 11],
        "Mercury": [1, 3, 4, 5, 7, 8, 10, 11], "Jupiter": [1, 4, 7, 8, 10, 11, 12],
        "Venus": [3, 4, 5, 7, 9, 10, 11], "Saturn": [3, 5, 6, 11], "Lagna": [3, 6, 10, 11],
    },
    "Mars": {
        "Sun": [3, 5, 6, 10, 11], "Moon": [3, 6, 11], "Mars": [1, 2, 4, 7, 8, 10, 11],
        "Mercury": [3, 5, 6, 11], "Jupiter": [6, 10, 11, 12], "Venus": [6, 8, 11, 12],
        "Saturn": [1, 4, 7, 8, 9, 10, 11], "Lagna": [1, 3, 6, 10, 11],
    },
    "Mercury": {
        "Sun": [5, 6, 9, 11, 12], "Moon": [2, 4, 6, 8, 10, 11], "Mars": [1, 2, 4, 7, 8, 9, 10, 11],
        "Mercury": [1, 3, 5, 6, 9, 10, 11, 12], "Jupiter": [6, 8, 11, 12],
        "Venus": [1, 2, 3, 4, 5, 8, 9, 11], "Saturn": [1, 2, 4, 7, 8, 9, 10, 11],
        "Lagna": [1, 2, 4, 6, 8, 10, 11],
    },
    "Jupiter": {
        "Sun": [1, 2, 3, 4, 7, 8, 9, 10, 11], "Moon": [2, 5, 7, 9, 11], "Mars": [1, 2, 4, 7, 8, 10, 11],
        "Mercury": [1, 2, 4, 5, 6, 9, 10, 11], "Jupiter": [1, 2, 3, 4, 7, 8, 10, 11],
        "Venus": [2, 5, 6, 9, 10, 11], "Saturn": [3, 5, 6, 12], "Lagna": [1, 2, 4, 5, 6, 7, 9, 10, 11],
    },
    "Venus": {
        "Sun": [8, 11, 12], "Moon": [1, 2, 3, 4, 5, 8, 9, 11, 12], "Mars": [3, 5, 6, 9, 11, 12],
        "Mercury": [3, 5, 6, 9, 11], "Jupiter": [5, 8, 9, 10, 11],
        "Venus": [1, 2, 3, 4, 5, 8, 9, 10, 11], "Saturn": [3, 4, 5, 8, 9, 10, 11],
        "Lagna": [1, 2, 3, 4, 5, 8, 9, 11],
    },
    "Saturn": {
        "Sun": [1, 2, 4, 7, 8, 10, 11], "Moon": [3, 6, 11], "Mars": [3, 5, 6, 10, 11, 12],
        "Mercury": [6, 8, 9, 10, 11, 12], "Jupiter": [5, 6, 11, 12], "Venus": [6, 11, 12],
        "Saturn": [3, 5, 6, 11], "Lagna": [1, 3, 4, 6, 10, 11],
    },
}


def nak_info(lon):
    lon = norm360(lon)
    span = 360.0 / 27.0
    idx = int(lon // span)
    rem = lon - idx * span
    pada = int(rem // (span / 4.0)) + 1
    name, lord, charans = NAKSHATRAS[idx]
    return {"num": idx + 1, "name": name, "lord": lord, "pada": pada, "charan": charans[pada - 1]}


def navamsha_sign(lon):
    s = sign_of(lon)
    d = norm360(lon) % 30.0
    pada = int(d // (30.0 / 9.0))
    start = {0: 0, 1: 9, 2: 6, 3: 3}[s % 4]
    return (start + pada) % 12


def planetary_dignity(p, sign):
    if sign == EXALT_SIGN.get(p):
        return "Exalted"
    if sign == (EXALT_SIGN.get(p, -10) + 6) % 12:
        return "Debilitated"
    if sign in OWN_SIGNS.get(p, []):
        return "Own Sign"
    lord = SIGN_LORD[sign]
    if lord == p:
        return "Own Sign"
    if lord in NAT_FRIENDS.get(p, set()):
        return "Friend"
    if lord in NAT_ENEMIES.get(p, set()):
        return "Enemy"
    return "Neutral"


COMBUST_ORB = {"Moon": 12.0, "Mars": 17.0, "Mercury": 14.0, "Jupiter": 11.0, "Venus": 10.0, "Saturn": 15.0}


def dashamsha_sign(lon):
    s = sign_of(lon)
    part = int((norm360(lon) % 30.0) // 3.0)
    return (s + part) % 12 if s % 2 == 0 else (s + 8 + part) % 12


def vedic_aspects(planet, from_sign):
    if planet == "Saturn":
        offs = (2, 6, 9)
    elif planet in ("Jupiter", "Rahu", "Ketu"):
        offs = (4, 6, 8)
    elif planet == "Mars":
        offs = (3, 6, 7)
    else:
        offs = (6,)
    return [(from_sign + o) % 12 for o in offs]


def vedic_aspected_houses(planet, from_house):
    if planet == "Saturn":
        offs = (2, 6, 9)
    elif planet in ("Jupiter", "Rahu", "Ketu"):
        offs = (4, 6, 8)
    elif planet == "Mars":
        offs = (3, 6, 7)
    else:
        offs = (6,)
    return {from_house} | {((from_house - 1 + o) % 12) + 1 for o in offs}


def lagna_functional_role(lagna_sign, planet):
    if planet in ("Rahu", "Ketu"):
        return "Karmic Amplifier", []
    owns = [h for h in range(1, 13) if SIGN_LORD[(lagna_sign + h - 1) % 12] == planet]
    has_kendra = any(h in (1, 4, 7, 10) for h in owns)
    has_trikona = any(h in (1, 5, 9) for h in owns)
    has_dusthana = any(h in (6, 8, 12) for h in owns)
    if has_kendra and has_trikona and 1 not in owns:
        return "Yogakaraka", owns
    if has_trikona and not has_dusthana:
        return "Core Benefic", owns
    if has_dusthana and not has_trikona and not any(h in (4, 7, 10) for h in owns):
        return "Testing / Karmic", owns
    return "Growth / Mixed", owns


def compute_parashari(jd, lat, lon, alt, tz):
    sid = calc_positions(jd, sidereal=True, mode=swe.SIDM_LAHIRI, include_outer=False, use_true_node=False)
    _, sid_ang = calc_houses(jd, lat, lon, b"P", sidereal=True, mode=swe.SIDM_LAHIRI)
    lagna_lon = sid_ang["Asc"]
    lagna_sign = sign_of(lagna_lon)
    lagna_nak = nak_info(lagna_lon)

    # Sunrise / sunset (polar-safe fallback)
    y, m, d, _ = swe.revjul(jd + tz / 24.0, swe.GREG_CAL)
    day0 = swe.julday(y, m, d, 0.0 - tz, swe.GREG_CAL)
    geo = (lon, lat, alt)
    try:
        r_rise = swe.rise_trans(day0, swe.SUN, swe.CALC_RISE, geo)
        r_set = swe.rise_trans(day0, swe.SUN, swe.CALC_SET, geo)
        sunrise = r_rise[1][0] if r_rise[0] >= 0 else day0 + 0.25
        sunset = r_set[1][0] if r_set[0] >= 0 else day0 + 0.75
    except Exception:
        sunrise, sunset = day0 + 0.25, day0 + 0.75
    dow = swe.day_of_week(sunrise + tz / 24.0)
    is_daytime = sunrise <= jd <= sunset

    # Panchanga
    sun_l = sid["Sun"]["lon"]
    moon_l = sid["Moon"]["lon"]
    diff = (moon_l - sun_l) % 360.0
    tithi_idx = int(diff // 12.0)
    paksha = "Shukla" if tithi_idx < 15 else "Krishna"
    tithi_str = f"{paksha} {TITHI_NAMES[tithi_idx]} (#{tithi_idx + 1})"
    moon_nak = nak_info(moon_l)
    yoga_idx = int(((sun_l + moon_l) % 360.0) // (360.0 / 27.0))
    karana_idx = int(diff // 6.0)
    karana = FIXED_KARANAS[karana_idx] if karana_idx in FIXED_KARANAS else MOVABLE_KARANAS[(karana_idx - 1) % 7]

    # D1 / D9 / D10 table + Strength Factors
    d9_lagna_sign = navamsha_sign(lagna_lon)
    d10_lagna_sign = dashamsha_sign(lagna_lon)
    grahas = {}
    pos_signs = {"Lagna": lagna_sign}
    for p in PLANETS_9:
        info = sid[p]
        h = ((info["sign"] - lagna_sign) % 12) + 1
        d9_s = navamsha_sign(info["lon"])
        d9_h = ((d9_s - d9_lagna_sign) % 12) + 1
        d10_s = dashamsha_sign(info["lon"])
        d10_h = ((d10_s - d10_lagna_sign) % 12) + 1
        nk = nak_info(info["lon"])
        dig = planetary_dignity(p, info["sign"])
        d9_dig = planetary_dignity(p, d9_s)
        d10_dig = planetary_dignity(p, d10_s)
        vargottama = (d9_s == info["sign"])
        sandhi = (info["deg_in_sign"] < 1.0 or info["deg_in_sign"] > 29.0)
        gandanta = any(ang_sep(info["lon"], jdeg) <= 3.33 for jdeg in (0.0, 120.0, 240.0))
        combust = False
        if p in COMBUST_ORB:
            orb = 12.0 if (p == "Mercury" and info["retro"]) else (8.0 if (p == "Venus" and info["retro"]) else COMBUST_ORB[p])
            combust = ang_sep(info["lon"], sun_l) <= orb
        grahas[p] = {
            **info,
            "house": h,
            "nakshatra": nk["name"],
            "nak_lord": nk["lord"],
            "pada": nk["pada"],
            "charan": nk["charan"],
            "d9_sign": d9_s,
            "d9_sign_name": SIGNS[d9_s],
            "d9_house": d9_h,
            "d9_dignity": d9_dig,
            "d10_sign": d10_s,
            "d10_sign_name": SIGNS[d10_s],
            "d10_house": d10_h,
            "d10_dignity": d10_dig,
            "dignity": dig,
            "vargottama": vargottama,
            "combust": combust,
            "sandhi": sandhi,
            "gandanta": gandanta,
            "neecha_bhanga": False,
        }
        pos_signs[p] = info["sign"]

    # Ashtakavarga (SAV)
    bav = {}
    for p in PLANETS_7:
        counts = [0] * 12
        for ref, hs in AV_RULES[p].items():
            rs = pos_signs[ref]
            for h_off in hs:
                counts[(rs + h_off - 1) % 12] += 1
        bav[p] = counts
    sav = [sum(bav[p][s] for p in PLANETS_7) for s in range(12)]
    assert sum(sav) == 337, f"SAV invariant failed: {sum(sav)}"
    sav_by_house = {h: sav[(lagna_sign + h - 1) % 12] for h in range(1, 13)}

    # Neecha Bhanga + Composite Planetary Strength (15..98)
    moon_sign_natal = grahas["Moon"]["sign"]
    dig_pts = {"Exalted": 22, "Own Sign": 16, "Friend": 7, "Neutral": 0, "Enemy": -9, "Debilitated": -20}
    for p in PLANETS_9:
        g = grahas[p]
        nb = False
        if g["dignity"] == "Debilitated":
            disp = SIGN_LORD[g["sign"]]
            ex_lord = next((k for k, v in EXALT_SIGN.items() if v == g["sign"] and k in PLANETS_7), None)
            disp_h_lag = grahas[disp]["house"]
            disp_h_moon = ((grahas[disp]["sign"] - moon_sign_natal) % 12) + 1
            ex_kendra = ex_lord is not None and (
                grahas[ex_lord]["house"] in (1, 4, 7, 10)
                or (((grahas[ex_lord]["sign"] - moon_sign_natal) % 12) + 1) in (1, 4, 7, 10)
            )
            nb = (
                disp_h_lag in (1, 4, 7, 10)
                or disp_h_moon in (1, 4, 7, 10)
                or ex_kendra
                or g["d9_dignity"] in ("Exalted", "Own Sign")
                or g["sign"] in vedic_aspects(disp, grahas[disp]["sign"])
            )
        g["neecha_bhanga"] = nb
        bav_n = bav[p][g["sign"]] if p in PLANETS_7 else 4
        g["bav_natal"] = bav_n
        sc = 55 + dig_pts.get(g["dignity"], 0)
        if nb:
            sc += 14
        if g["vargottama"]:
            sc += 9
        if g["d9_dignity"] in ("Exalted", "Own Sign"):
            sc += 8
        elif g["d9_dignity"] == "Debilitated":
            sc -= 7
        if g["combust"]:
            sc -= 5 if p == "Mercury" else 12
        if g["sandhi"]:
            sc -= 6
        if g["gandanta"]:
            sc -= 5
        if g["retro"] and p in ("Mars", "Mercury", "Jupiter", "Venus", "Saturn"):
            sc += 4
        if p in PLANETS_7:
            sc += (bav_n - 4) * 3
        sc = max(15, min(98, sc))
        g["strength_score"] = sc
        g["strength_label"] = "Strong" if sc >= 68 else ("Steady" if sc >= 46 else "Strained")

    # Key Pattern Boosters
    yogas = []
    if ((grahas["Jupiter"]["sign"] - grahas["Moon"]["sign"]) % 12) in (0, 3, 6, 9):
        yogas.append("Mind-Wisdom Sync (Jupiter anchored to Moon)")
    if grahas["Sun"]["sign"] == grahas["Mercury"]["sign"]:
        yogas.append("Sharp Intellect Merge (Sun + Mercury aligned)")
    # Bounceback / Turning-Point Strengths
    lord6 = SIGN_LORD[(lagna_sign + 5) % 12]
    lord8 = SIGN_LORD[(lagna_sign + 7) % 12]
    lord12 = SIGN_LORD[(lagna_sign + 11) % 12]
    if grahas[lord8]["house"] in (6, 8, 12):
        yogas.append(f"Phoenix Bounceback (Sector 8 guide {lord8} in Sector {grahas[lord8]['house']})")
    if grahas[lord12]["house"] in (6, 8, 12):
        yogas.append(f"Resilience Flip (Sector 12 guide {lord12} in Sector {grahas[lord12]['house']})")
    # Key Catalyst Planet
    kendra_lords = {SIGN_LORD[(lagna_sign + k) % 12] for k in (0, 3, 6, 9)}
    trikona_lords = {SIGN_LORD[(lagna_sign + t) % 12] for t in (0, 4, 8)}
    for p in (kendra_lords & trikona_lords):
        if p != SIGN_LORD[lagna_sign]:
            yogas.append(f"Key Catalyst {p} in Sector {grahas[p]['house']} ({grahas[p]['sign_name']})")
    # Kaal Sarp check
    r_lon, k_lon = grahas["Rahu"]["lon"], grahas["Ketu"]["lon"]
    rk = sum(1 for p in PLANETS_7 if 0 < (grahas[p]["lon"] - r_lon) % 360.0 < (k_lon - r_lon) % 360.0)
    kaal_sarp = (rk == 0 or rk == 7)

    # Vimshottari Mahadasha + Antardasha + Pratyantardasha
    nak_span = 360.0 / 27.0
    rem_frac = 1.0 - ((moon_l % nak_span) / nak_span)
    start_lord = moon_nak["lord"]
    idx0 = VIM_NAMES.index(start_lord)
    vim_md = []
    cur = jd
    for k in range(9):
        md_lord = VIM_NAMES[(idx0 + k) % 9]
        yrs = VIM_YEARS[md_lord] * (rem_frac if k == 0 else 1.0)
        end = cur + yrs * YEAR_DAYS
        # Build ADs
        ads = []
        if k == 0:
            # Find offset within partial MD
            full_yrs = VIM_YEARS[md_lord]
            elapsed_frac = 1.0 - rem_frac
            ad_cur_full = cur - elapsed_frac * full_yrs * YEAR_DAYS
            ad_idx0 = VIM_NAMES.index(md_lord)
            c2 = ad_cur_full
            for j in range(9):
                ad_lord = VIM_NAMES[(ad_idx0 + j) % 9]
                ad_dur = full_yrs * (VIM_YEARS[ad_lord] / 120.0) * YEAR_DAYS
                ad_end = c2 + ad_dur
                if ad_end > cur:
                    ads.append({"lord": ad_lord, "start_jd": max(cur, c2), "end_jd": ad_end,
                                "start": jd_to_date_str(max(cur, c2), tz), "end": jd_to_date_str(ad_end, tz),
                                "full_start_jd": c2, "full_dur": ad_dur})
                c2 = ad_end
        else:
            ad_idx0 = VIM_NAMES.index(md_lord)
            c2 = cur
            for j in range(9):
                ad_lord = VIM_NAMES[(ad_idx0 + j) % 9]
                ad_dur = yrs * (VIM_YEARS[ad_lord] / 120.0) * YEAR_DAYS
                ad_end = c2 + ad_dur
                ads.append({"lord": ad_lord, "start_jd": c2, "end_jd": ad_end,
                            "start": jd_to_date_str(c2, tz), "end": jd_to_date_str(ad_end, tz),
                            "full_start_jd": c2, "full_dur": ad_dur})
                c2 = ad_end
        vim_md.append({"lord": md_lord, "years": round(yrs, 3), "start_jd": cur, "end_jd": end,
                       "start": jd_to_date_str(cur, tz), "end": jd_to_date_str(end, tz), "ads": ads})
        cur = end

    # Ashtottari Dasha
    asht_map = {n: l for n, l in ASHT_SEQ_NAKS}
    m_n0 = moon_nak["num"] - 1
    asht_lord = asht_map[m_n0]
    pos_in_group = [n for n, l in ASHT_SEQ_NAKS if l == asht_lord]
    span_len = len(pos_in_group)
    # Handle Rahu wrap-around (26, 0, 1)
    if asht_lord == "Rahu":
        ordered_r = [26, 0, 1]
        pos_idx = ordered_r.index(m_n0)
    else:
        pos_idx = pos_in_group.index(m_n0)
    frac_elapsed = (pos_idx + (1.0 - rem_frac)) / span_len
    asht_names = [x[0] for x in ASHT_ORDER]
    asht_yrs = dict(ASHT_ORDER)
    a0 = asht_names.index(asht_lord)
    asht_md = []
    cur_a = jd
    for k in range(8):
        al = asht_names[(a0 + k) % 8]
        ay = asht_yrs[al] * ((1.0 - frac_elapsed) if k == 0 else 1.0)
        a_end = cur_a + ay * YEAR_DAYS
        asht_md.append({"lord": al, "years": round(ay, 3), "start_jd": cur_a, "end_jd": a_end,
                        "start": jd_to_date_str(cur_a, tz), "end": jd_to_date_str(a_end, tz)})
        cur_a = a_end

    # Jaimini Chara Karakas (7) & Arudha Lagna
    ck_titles = ["Atmakaraka (AK)", "Amatyakaraka (AmK)", "Bhratrukaraka (BK)",
                 "Matrukaraka (MK)", "Putrakaraka (PK)", "Gnatikaraka (GK)", "Darakaraka (DK)"]
    sorted_7 = sorted(PLANETS_7, key=lambda p: -(grahas[p]["deg_in_sign"]))
    chara_karakas = {ck_titles[i]: {"planet": sorted_7[i], "deg": round(grahas[sorted_7[i]]["deg_in_sign"], 3),
                                    "sign": grahas[sorted_7[i]]["sign_name"]} for i in range(7)}

    def arudha(h_sign, lord_sign):
        d_s = (lord_sign - h_sign) % 12
        raw = (lord_sign + d_s) % 12
        if raw == h_sign or raw == (h_sign + 6) % 12:
            return (raw + 9) % 12
        return raw

    al_sign = arudha(lagna_sign, grahas[SIGN_LORD[lagna_sign]]["sign"])
    h12_sign = (lagna_sign + 11) % 12
    ul_sign = arudha(h12_sign, grahas[SIGN_LORD[h12_sign]]["sign"])
    ak_planet = chara_karakas["Atmakaraka (AK)"]["planet"]
    karakamsha_sign = grahas[ak_planet]["d9_sign"]

    return {
        "ayanamsa": dms_str(swe.get_ayanamsa_ut(jd), False),
        "sunrise": jd_to_datetime_str(sunrise, tz),
        "sunset": jd_to_datetime_str(sunset, tz),
        "is_daytime": is_daytime,
        "weekday": WEEKDAYS[dow],
        "vara_lord": VARA_LORDS[dow],
        "panchanga": {"tithi": tithi_str, "nakshatra": f"{moon_nak['name']} Pada {moon_nak['pada']} ('{moon_nak['charan']}')",
                      "nak_lord": moon_nak["lord"], "yoga": YOGA_NAMES[yoga_idx], "karana": karana},
        "lagna": {"lon": lagna_lon, "sign": lagna_sign, "sign_name": SIGNS[lagna_sign],
                  "dms": dms_str(lagna_lon, True), "nak": f"{lagna_nak['name']} P{lagna_nak['pada']}"},
        "d9_lagna_sign": d9_lagna_sign,
        "d10_lagna_sign": d10_lagna_sign,
        "rashi": {"sign": grahas["Moon"]["sign"], "sign_name": grahas["Moon"]["sign_name"],
                  "nakshatra": f"{moon_nak['name']} P{moon_nak['pada']}"},
        "grahas": grahas,
        "bav": bav,
        "sav": sav,
        "sav_sum": sum(sav),
        "sav_by_house": sav_by_house,
        "yogas": yogas,
        "kaal_sarp": kaal_sarp,
        "vimshottari": vim_md,
        "ashtottari": asht_md,
        "jaimini": {
            "chara_karakas": chara_karakas,
            "arudha_lagna": SIGNS[al_sign],
            "upapada_lagna": SIGNS[ul_sign],
            "karakamsha": SIGNS[karakamsha_sign],
        },
        "sid_positions_raw": sid,
    }


def active_vimshottari(parashari, target_jd, tz=5.5):
    for md in parashari["vimshottari"]:
        if md["start_jd"] <= target_jd < md["end_jd"]:
            for ad in md["ads"]:
                if ad["start_jd"] <= target_jd < ad["end_jd"]:
                    # Compute Pratyantardasha inside full AD
                    idx0 = VIM_NAMES.index(ad["lord"])
                    c3 = ad["full_start_jd"]
                    for k in range(9):
                        pd_lord = VIM_NAMES[(idx0 + k) % 9]
                        pd_dur = ad["full_dur"] * (VIM_YEARS[pd_lord] / 120.0)
                        pd_end = c3 + pd_dur
                        if c3 <= target_jd < pd_end or k == 8:
                            return {
                                "md": md["lord"], "md_range": f"{md['start']} to {md['end']}",
                                "ad": ad["lord"], "ad_range": f"{jd_to_date_str(ad['start_jd'], tz)} to {jd_to_date_str(ad['end_jd'], tz)}",
                                "pd": pd_lord, "pd_range": f"{jd_to_date_str(c3, tz)} to {jd_to_date_str(pd_end, tz)}",
                            }
                        c3 = pd_end
    return {"md": "N/A", "ad": "N/A", "pd": "N/A"}


def active_ashtottari(parashari, target_jd):
    for md in parashari["ashtottari"]:
        if md["start_jd"] <= target_jd < md["end_jd"]:
            return {"md": md["lord"], "range": f"{md['start']} to {md['end']}"}
    return {"md": "N/A", "range": ""}


def compute_bnn(parashari):
    """Bhrigu Nandi Nadi directional trikonas."""
    dirs = {
        "East (Fire: Ari/Leo/Sag)": [0, 4, 8],
        "South (Earth: Tau/Vir/Cap)": [1, 5, 9],
        "West (Air: Gem/Lib/Aqu)": [2, 6, 10],
        "North (Water: Can/Sco/Pis)": [3, 7, 11],
    }
    trikonas = {}
    for dname, signs in dirs.items():
        items = []
        for p in PLANETS_9:
            g = parashari["grahas"][p]
            if g["sign"] in signs:
                items.append((g["deg_in_sign"], p, g["sign_name"], g["dms"]))
        items.sort()
        trikonas[dname] = [{"planet": x[1], "sign": x[2], "deg": round(x[0], 2), "dms": x[3]} for x in items]
    return {"trikonas": trikonas}


# ----------------------------------------------------------------------
# 3. KP Krishnamurti Paddhati (249-Sub)
# ----------------------------------------------------------------------

def build_249_table():
    nak_span = 360.0 / 27.0
    raw = []
    for n_idx in range(27):
        star_lord = VIM_NAMES[n_idx % 9]
        start_idx = VIM_NAMES.index(star_lord)
        cur = n_idx * nak_span
        for k in range(9):
            sub_lord = VIM_NAMES[(start_idx + k) % 9]
            sub_span = nak_span * (VIM_YEARS[sub_lord] / 120.0)
            nxt = cur + sub_span
            s1, s2 = int(cur // 30.0), int((nxt - 1e-9) // 30.0)
            if s1 == s2:
                raw.append((cur, nxt, s1, star_lord, sub_lord))
            else:
                b = (s1 + 1) * 30.0
                raw.append((cur, b, s1, star_lord, sub_lord))
                raw.append((b, nxt, s2, star_lord, sub_lord))
            cur = nxt
    assert len(raw) == 249
    return [{"num": i, "start": a, "end": b, "sign": s, "star": st, "sub": sb} for i, (a, b, s, st, sb) in enumerate(raw, 1)]


TABLE_249 = build_249_table()


def kp_sub_lookup(lon):
    lon = norm360(lon)
    nak_span = 360.0 / 27.0
    n_idx = int(lon // nak_span)
    star_lord = VIM_NAMES[n_idx % 9]
    sign_lord = SIGN_LORD[sign_of(lon)]
    rem = lon - n_idx * nak_span
    s_i = VIM_NAMES.index(star_lord)
    acc = 0.0
    sub_lord = star_lord
    for k in range(9):
        sl = VIM_NAMES[(s_i + k) % 9]
        sp = nak_span * (VIM_YEARS[sl] / 120.0)
        if rem < acc + sp or k == 8:
            sub_lord = sl
            break
        acc += sp
    return {"sign_lord": sign_lord, "star_lord": star_lord, "sub_lord": sub_lord}


def compute_kp(jd, lat, lon, vara_lord):
    kp_pos = calc_positions(jd, sidereal=True, mode=swe.SIDM_KRISHNAMURTI, include_outer=False, use_true_node=True)
    cusps, kp_ang = calc_houses(jd, lat, lon, b"P", sidereal=True, mode=swe.SIDM_KRISHNAMURTI)

    def phouse(L):
        L = norm360(L)
        for i in range(12):
            c1, c2 = cusps[i], cusps[(i + 1) % 12]
            if (L - c1) % 360.0 < (c2 - c1) % 360.0:
                return i + 1
        return 12

    planets = {}
    for p in PLANETS_9:
        L = kp_pos[p]["lon"]
        h = kp_sub_lookup(L)
        planets[p] = {"dms": dms_str(L, True), "house": phouse(L), **h}
    cusp_list = []
    cusp_lords = {}
    for i, c in enumerate(cusps, 1):
        h = kp_sub_lookup(c)
        cusp_list.append({"cusp": i, "dms": dms_str(c, True), **h})
        cusp_lords.setdefault(h["sign_lord"], []).append(i)

    occ_by_house = {i: [] for i in range(1, 13)}
    for p, pd in planets.items():
        occ_by_house[pd["house"]].append(p)

    # 4-Level KP Significators for each planet (Star Lord Occ -> Planet Occ -> Star Lord Houses -> Planet Houses)
    significators = {}
    for p, pd in planets.items():
        sl = pd["star_lord"]
        significators[p] = {
            "L1_star_occupant": [planets[sl]["house"]],
            "L2_occupant": [pd["house"]],
            "L3_star_lordship": cusp_lords.get(sl, []),
            "L4_lordship": cusp_lords.get(p, []),
            "sub_lord": pd["sub_lord"],
        }

    rp = {
        "day_lord": vara_lord,
        "moon_sign": planets["Moon"]["sign_lord"],
        "moon_star": planets["Moon"]["star_lord"],
        "moon_sub": planets["Moon"]["sub_lord"],
        "lagna_sign": cusp_list[0]["sign_lord"],
        "lagna_star": cusp_list[0]["star_lord"],
        "lagna_sub": cusp_list[0]["sub_lord"],
    }
    return {
        "ayanamsa": dms_str(swe.get_ayanamsa_ut(jd), False),
        "planets": planets,
        "cusps": cusp_list,
        "ruling_planets": rp,
        "significators": significators,
    }


# ----------------------------------------------------------------------
# 4. Lal Kitab (Kaal Purush + Drishti + Rina + Universal Varshaphal)
# ----------------------------------------------------------------------

LK_PAKKA = {"Sun": [1], "Moon": [4], "Mars": [3, 8], "Mercury": [7], "Jupiter": [2, 5, 9, 12],
            "Venus": [7], "Saturn": [8, 10, 11], "Rahu": [12], "Ketu": [6]}
LK_UCHCHA = {"Sun": [1], "Moon": [2], "Mars": [10], "Mercury": [6], "Jupiter": [4],
             "Venus": [12], "Saturn": [7], "Rahu": [3, 6], "Ketu": [6, 9]}
LK_NEECHA = {"Sun": [7], "Moon": [8], "Mars": [4], "Mercury": [12], "Jupiter": [10],
             "Venus": [6], "Saturn": [1], "Rahu": [8, 9, 12], "Ketu": [3, 12]}

# Standard 12-Year Lal Kitab Varshaphal Rotation Rows (cycle year 1..12: natal house 1..12 -> annual house)
LK_VARSHAPHAL_12 = {
    1:  {1: 1, 2: 9, 3: 10, 4: 3, 5: 5, 6: 2, 7: 11, 8: 7, 9: 6, 10: 12, 11: 4, 12: 8},
    2:  {1: 4, 2: 1, 3: 12, 4: 9, 5: 3, 6: 7, 7: 5, 8: 6, 9: 2, 10: 8, 11: 10, 12: 11},
    3:  {1: 9, 2: 4, 3: 1, 4: 2, 5: 8, 6: 3, 7: 10, 8: 5, 9: 7, 10: 11, 11: 12, 12: 6},
    4:  {1: 3, 2: 8, 3: 4, 4: 1, 5: 10, 6: 9, 7: 6, 8: 11, 9: 5, 10: 7, 11: 2, 12: 12},
    5:  {1: 11, 2: 3, 3: 8, 4: 4, 5: 1, 6: 5, 7: 9, 8: 2, 9: 12, 10: 6, 11: 7, 12: 10},
    6:  {1: 5, 2: 12, 3: 3, 4: 8, 5: 4, 6: 11, 7: 2, 8: 9, 9: 1, 10: 10, 11: 6, 12: 7},
    7:  {1: 7, 2: 6, 3: 9, 4: 5, 5: 12, 6: 4, 7: 1, 8: 10, 9: 11, 10: 2, 11: 8, 12: 3},
    8:  {1: 2, 2: 7, 3: 6, 4: 12, 5: 9, 6: 10, 7: 3, 8: 1, 9: 8, 10: 5, 11: 11, 12: 4},
    9:  {1: 12, 2: 2, 3: 7, 4: 6, 5: 11, 6: 1, 7: 8, 8: 4, 9: 10, 10: 3, 11: 5, 12: 9},
    10: {1: 10, 2: 11, 3: 2, 4: 7, 5: 6, 6: 12, 7: 4, 8: 8, 9: 3, 10: 1, 11: 9, 12: 5},
    11: {1: 8, 2: 5, 3: 11, 4: 10, 5: 7, 6: 6, 7: 12, 8: 3, 9: 9, 10: 4, 11: 1, 12: 2},
    12: {1: 6, 2: 10, 3: 5, 4: 11, 5: 2, 6: 8, 7: 7, 8: 12, 9: 4, 10: 9, 11: 3, 12: 1},
}
# Exact 1952 Arun Samhita Year 21 matrix
LK_VARSHAPHAL_21 = {1: 12, 2: 2, 3: 8, 4: 5, 5: 10, 6: 3, 7: 9, 8: 4, 9: 1, 10: 11, 11: 7, 12: 6}


def lal_kitab_varshaphal(natal_houses, running_age):
    age = max(1, int(running_age))
    matrix = LK_VARSHAPHAL_21 if age == 21 else LK_VARSHAPHAL_12[((age - 1) % 12) + 1]
    annual = {p: matrix[h] for p, h in natal_houses.items()}
    pakka_active = [p for p, h in annual.items() if h in LK_PAKKA.get(p, [])]
    uchcha_active = [p for p, h in annual.items() if h in LK_UCHCHA.get(p, [])]
    neecha_active = [p for p, h in annual.items() if h in LK_NEECHA.get(p, [])]
    summary = ", ".join(f"{p}->Sector {annual[p]}" for p in ("Saturn", "Jupiter", "Rahu", "Ketu", "Sun", "Moon"))
    return {
        "running_age": age,
        "completed_age": age - 1,
        "houses": annual,
        "pakka_active": pakka_active,
        "uchcha_active": uchcha_active,
        "neecha_active": neecha_active,
        "summary": f"Age {age} Orbit Shift: {summary}",
    }


def compute_lal_kitab(parashari, current_year=None, birth_year=None):
    natal_h = {p: parashari["grahas"][p]["house"] for p in PLANETS_9}
    rinas = []
    if any(natal_h[p] in (2, 5, 9, 12) for p in ("Venus", "Saturn", "Rahu")):
        rinas.append("Legacy & Mentors Lesson (Guidance Focus)")
    if any(natal_h[p] in (1, 8) for p in ("Mercury", "Ketu")):
        rinas.append("Peers & Promises Lesson (Teamwork Focus)")
    if natal_h["Ketu"] == 4:
        rinas.append("Home & Roots Lesson (Grounding Focus)")
    if any(natal_h[p] == 5 for p in ("Venus", "Saturn", "Rahu", "Ketu")):
        rinas.append("Self-Trust Lesson (Personal Initiative)")

    pakka_natal = [p for p, h in natal_h.items() if h in LK_PAKKA.get(p, [])]
    running_age = max(1, (current_year - birth_year + 1) if (current_year and birth_year) else 1)
    cur_vp = lal_kitab_varshaphal(natal_h, running_age)
    return {
        "natal_houses": natal_h,
        "pakka_natal": pakka_natal,
        "rinas": rinas,
        "current_varshaphal": cur_vp,
    }


# ----------------------------------------------------------------------
# 5. Chinese BaZi (Four Pillars, Solar Terms, Ten Gods, Elements, Da Yun)
# ----------------------------------------------------------------------

STEMS_ZH = list("甲乙丙丁戊己庚辛壬癸")
STEMS_PY = ["Jia", "Yi", "Bing", "Ding", "Wu", "Ji", "Geng", "Xin", "Ren", "Gui"]
STEM_ELEM = ["Wood", "Wood", "Fire", "Fire", "Earth", "Earth", "Metal", "Metal", "Water", "Water"]
BRANCHES_ZH = list("子丑寅卯辰巳午未申酉戌亥")
BRANCHES_PY = ["Zi", "Chou", "Yin", "Mao", "Chen", "Si", "Wu", "Wei", "Shen", "You", "Xu", "Hai"]
ANIMALS = ["Rat", "Ox", "Tiger", "Rabbit", "Dragon", "Snake", "Horse", "Goat", "Monkey", "Rooster", "Dog", "Pig"]
BRANCH_ELEM = ["Water", "Earth", "Wood", "Wood", "Earth", "Fire", "Fire", "Earth", "Metal", "Metal", "Earth", "Water"]
HIDDEN_STEMS = {
    0: [(9, 1.0)], 1: [(5, 0.6), (9, 0.3), (7, 0.1)], 2: [(0, 0.6), (2, 0.3), (4, 0.1)],
    3: [(1, 1.0)], 4: [(4, 0.6), (1, 0.3), (9, 0.1)], 5: [(2, 0.6), (6, 0.3), (4, 0.1)],
    6: [(3, 0.7), (5, 0.3)], 7: [(5, 0.6), (3, 0.3), (1, 0.1)], 8: [(6, 0.6), (8, 0.3), (4, 0.1)],
    9: [(7, 1.0)], 10: [(4, 0.6), (7, 0.3), (3, 0.1)], 11: [(8, 0.7), (0, 0.3)],
}
NAYIN = [
    "Sea Metal", "Furnace Fire", "Great Forest Wood", "Roadside Earth", "Sword-Edge Metal", "Mountain-Top Fire",
    "Brook Water", "City-Wall Earth", "White Wax Metal", "Willow Wood", "Spring Water", "Rooftop Earth",
    "Thunderbolt Fire", "Pine & Cypress Wood", "Long-Flowing Water", "Sand Metal", "Mountain-Foot Fire",
    "Flatland Wood", "Wall Earth", "Gold Foil Metal", "Lamp Fire", "Heavenly River Water", "Great Highway Earth",
    "Hairpin Metal", "Mulberry Wood", "Great Stream Water", "Sand Earth", "Heavenly Fire", "Pomegranate Wood",
    "Great Ocean Water",
]
ELEM_ORDER = ["Wood", "Fire", "Earth", "Metal", "Water"]
TEN_GODS = {
    (0, True): "Equal Ally", (0, False): "Bold Challenger",
    (1, True): "Creative Spark", (1, False): "Sharp Rebel",
    (2, True): "Windfall Drive", (2, False): "Steady Builder",
    (3, True): "Pressure Catalyst", (3, False): "Structured Authority",
    (4, True): "Intuitive Insight", (4, False): "Deep Support",
}
JIE_DEFS = [
    (315, "Lichun", 2), (345, "Jingzhe", 3), (15, "Qingming", 4), (45, "Lixia", 5),
    (75, "Mangzhong", 6), (105, "Xiaoshu", 7), (135, "Liqiu", 8), (165, "Bailu", 9),
    (195, "Hanlu", 10), (225, "Lidong", 11), (255, "Daxue", 0), (285, "Xiaohan", 1),
]


def sun_trp(jd):
    return swe.calc_ut(jd, swe.SUN, swe.FLG_SWIEPH)[0][0] % 360.0


def find_jie_jd(year_approx, target_lon):
    days_from_ve = (target_lon % 360.0) / 360.0 * 365.2422
    jd = swe.julday(year_approx, 3, 21, 0.0, swe.GREG_CAL) + days_from_ve
    if target_lon >= 270:
        jd -= 365.2422
    for _ in range(30):
        diff = (target_lon - sun_trp(jd) + 180.0) % 360.0 - 180.0
        jd += diff / 0.985647
        if abs(diff) < 1e-8:
            break
    return jd


def gz_label(s, b):
    idx = next(k for k in range(60) if k % 10 == s and k % 12 == b)
    return {
        "idx": idx, "stem": s, "branch": b,
        "zh": f"{STEMS_ZH[s]}{BRANCHES_ZH[b]}",
        "py": f"{STEMS_PY[s]}-{BRANCHES_PY[b]}",
        "animal": ANIMALS[b],
        "stem_elem": STEM_ELEM[s],
        "branch_elem": BRANCH_ELEM[b],
        "nayin": NAYIN[idx // 2],
    }


def bazi_month_branch_for_jd(jd):
    s = sun_trp(jd)
    # 315..345=2 (Yin), 345..15=3 (Mao), ..., 285..315=1 (Chou)
    shifted = (s - 315.0) % 360.0
    m_off = int(shifted // 30.0)
    return (2 + m_off) % 12


def bazi_year_for_jd(jd):
    y, m, d, _ = swe.revjul(jd, swe.GREG_CAL)
    lichun = find_jie_jd(y, 315.0)
    return y if jd >= lichun else y - 1


def compute_bazi(jd, year, month, day, hour, minute, second, tz, lon, gender):
    bazi_yr = bazi_year_for_jd(jd)
    y_idx = (bazi_yr - 4) % 60
    ys, yb = y_idx % 10, y_idx % 12

    mb = bazi_month_branch_for_jd(jd)
    yin_stem = ((ys % 5) * 2 + 2) % 10
    ms = (yin_stem + ((mb - 2) % 12)) % 10

    # Day pillar using True Solar Time calendar date (handles midnight longitude/EoT rollover)
    lmt_raw = hour + minute / 60.0 + second / 3600.0 - tz + lon / 15.0
    eot = swe.time_equ(jd) * 24.0 * 60.0
    tst_raw = lmt_raw + eot / 60.0
    day_shift = int(math.floor(tst_raw / 24.0))
    tst_h = tst_raw % 24.0
    jdn = int(swe.julday(year, month, day, 12.0, swe.GREG_CAL)) + day_shift
    d_idx = (jdn + 49) % 60
    ds, db = d_idx % 10, d_idx % 12

    # Hour pillar (23:00-01:00 = Zi=0, ..., 13:00-15:00 = Wei=7)
    hr_b = int(((tst_h + 1.0) % 24.0) // 2.0)
    zi_stem = (ds % 5) * 2
    hr_s = (zi_stem + hr_b) % 10

    pillars = [("Year", gz_label(ys, yb)), ("Month", gz_label(ms, mb)),
               ("Day", gz_label(ds, db)), ("Hour", gz_label(hr_s, hr_b))]

    def ten_god(other_s):
        d_el = ELEM_ORDER.index(STEM_ELEM[ds])
        o_el = ELEM_ORDER.index(STEM_ELEM[other_s])
        return TEN_GODS[((o_el - d_el) % 5, (ds % 2) == (other_s % 2))]

    # Element weights
    w_counts = {e: 0.0 for e in ELEM_ORDER}
    for pname, gz in pillars:
        w_counts[STEM_ELEM[gz["stem"]]] += 1.0
        mult = 1.5 if pname == "Month" else 1.0
        for hs, w in HIDDEN_STEMS[gz["branch"]]:
            w_counts[STEM_ELEM[hs]] += w * mult
    tot_w = sum(w_counts.values())
    elem_pct = {e: round(w_counts[e] / tot_w * 100.0, 1) for e in ELEM_ORDER}

    # Day Master strength (Resource + Companion % vs Output + Wealth + Officer %)
    dm_el_i = ELEM_ORDER.index(STEM_ELEM[ds])
    res_el = ELEM_ORDER[(dm_el_i - 1) % 5]
    dm_el = ELEM_ORDER[dm_el_i]
    support_pct = elem_pct[dm_el] + elem_pct[res_el]
    dm_strong = support_pct >= 48.0
    off_el = ELEM_ORDER[(dm_el_i + 3) % 5]
    wea_el = ELEM_ORDER[(dm_el_i + 2) % 5]
    out_el = ELEM_ORDER[(dm_el_i + 1) % 5]
    useful = [off_el, wea_el, out_el] if dm_strong else [res_el, dm_el]

    # Da Yun
    yang_year = (ys % 2 == 0)
    is_male = (gender.lower() == "male")
    forward = (yang_year == is_male)
    # Build surrounding Jie terms
    jies = []
    for yy in (bazi_yr - 1, bazi_yr, bazi_yr + 1):
        for deg, nm, br in JIE_DEFS:
            jies.append((find_jie_jd(yy, deg), nm, br))
    jies.sort()
    if forward:
        target_jie = next(j for j in jies if j[0] > jd)
        days_diff = target_jie[0] - jd
    else:
        target_jie = [j for j in jies if j[0] <= jd][-1]
        days_diff = jd - target_jie[0]
    start_age = days_diff / 3.0
    m_idx = pillars[1][1]["idx"]
    da_yun = []
    for k in range(1, 10):
        lp_idx = (m_idx + (k if forward else -k)) % 60
        lps, lpb = lp_idx % 10, lp_idx % 12
        a0 = round(start_age + (k - 1) * 10, 1)
        y0 = year + int(round(start_age)) + (k - 1) * 10
        da_yun.append({
            "step": k, "age_start": a0, "years": f"{y0}-{y0+9}",
            "pillar": gz_label(lps, lpb), "ten_god": ten_god(lps),
        })

    # Key Shen Sha
    branches_map = defaultdict(list)
    for pname, gz in pillars:
        branches_map[gz["branch"]].append(pname)
    hua_gai_target = {2: 10, 6: 10, 10: 10, 8: 4, 0: 4, 4: 4, 5: 1, 9: 1, 1: 1, 11: 7, 3: 7, 7: 7}
    hg_hits = branches_map.get(hua_gai_target[db], []) + (branches_map.get(hua_gai_target[yb], []) if hua_gai_target[yb] != hua_gai_target[db] else [])
    # Kong Wang (Void) from Day pillar
    xun_start_branch = (db - ds) % 12
    kw_branches = [(xun_start_branch - 2) % 12, (xun_start_branch - 1) % 12]

    return {
        "pillars": [{"name": n, **gz, "ten_god": "Day Master" if n == "Day" else ten_god(gz["stem"])} for n, gz in pillars],
        "day_master": f"{STEMS_ZH[ds]} {STEMS_PY[ds]} ({STEM_ELEM[ds]})",
        "dm_strong": dm_strong,
        "support_pct": round(support_pct, 1),
        "elem_pct": elem_pct,
        "useful_gods": useful,
        "tst": hfmt(tst_h),
        "da_yun_start_age": round(start_age, 3),
        "da_yun_onset": jd_to_date_str(jd + start_age * YEAR_DAYS, tz),
        "da_yun": da_yun,
        "hua_gai_pillars": hg_hits,
        "kong_wang_branches": [BRANCHES_PY[b] for b in kw_branches],
        "day_stem": ds, "day_branch": db, "year_branch": yb,
    }


# ----------------------------------------------------------------------
# 6. Hellenistic (Sect, Whole Sign, Lots, Profections, Zodiacal Releasing)
# ----------------------------------------------------------------------

TRAD_RULER = ["Mars", "Venus", "Mercury", "Moon", "Sun", "Mercury", "Venus",
              "Mars", "Jupiter", "Saturn", "Saturn", "Jupiter"]
ZR_YEARS = [15, 8, 20, 25, 19, 20, 8, 15, 12, 27, 30, 12]


def compute_hellenistic(jd, lat, lon, is_daytime, tz):
    trp = calc_positions(jd, sidereal=False, include_outer=True, use_true_node=True)
    _, trp_ang = calc_houses(jd, lat, lon, b"P", sidereal=False)
    asc_lon = trp_ang["Asc"]
    asc_sign = sign_of(asc_lon)
    sun_lon = trp["Sun"]["lon"]
    moon_lon = trp["Moon"]["lon"]

    # Paulus Hermetic Lots
    if is_daytime:
        fortune = (asc_lon + moon_lon - sun_lon) % 360.0
        spirit = (asc_lon + sun_lon - moon_lon) % 360.0
    else:
        fortune = (asc_lon + sun_lon - moon_lon) % 360.0
        spirit = (asc_lon + moon_lon - sun_lon) % 360.0

    ws_planets = {}
    for p, info in trp.items():
        if p in ("Rahu", "Ketu", "True Node"):
            continue
        ws_h = ((info["sign"] - asc_sign) % 12) + 1
        ws_planets[p] = {**info, "ws_house": ws_h}

    def zr(start_s):
        l1s = []
        cur = jd
        idx = start_s
        limit = jd + 70 * 365.2422
        while cur < limit:
            yrs = ZR_YEARS[idx]
            nxt = cur + yrs * 360.0
            l2s = []
            sub_j = cur
            sub_i = idx
            step = 0
            while sub_j < nxt - 1e-6:
                lb = (step == 12)
                if lb:
                    sub_i = (idx + 6) % 12
                s_end = min(sub_j + ZR_YEARS[sub_i] * 30.0, nxt)
                l2s.append({
                    "sign": sub_i, "sign_name": SIGNS[sub_i], "ruler": TRAD_RULER[sub_i],
                    "start_jd": sub_j, "end_jd": s_end,
                    "start": jd_to_date_str(sub_j, tz), "end": jd_to_date_str(s_end, tz),
                    "lb": lb,
                    "fortune_peak": ((sub_i - sign_of(fortune)) % 3 == 0),
                })
                sub_j = s_end
                sub_i = (sub_i + 1) % 12
                step += 1
            l1s.append({
                "sign": idx, "sign_name": SIGNS[idx], "ruler": TRAD_RULER[idx],
                "years": yrs, "start_jd": cur, "end_jd": nxt,
                "start": jd_to_date_str(cur, tz), "end": jd_to_date_str(nxt, tz),
                "l2": l2s,
            })
            cur = nxt
            idx = (idx + 1) % 12
        return l1s

    return {
        "sect": "Daytime" if is_daytime else "Nighttime",
        "asc": dms_str(asc_lon, True),
        "asc_sign": asc_sign,
        "asc_sign_name": SIGNS[asc_sign],
        "mc": dms_str(trp_ang["MC"], True),
        "lot_of_fortune": {"lon": fortune, "sign": sign_of(fortune), "dms": dms_str(fortune, True)},
        "lot_of_spirit": {"lon": spirit, "sign": sign_of(spirit), "dms": dms_str(spirit, True)},
        "ws_planets": ws_planets,
        "zr_spirit": zr(sign_of(spirit)),
        "zr_fortune": zr(sign_of(fortune)),
        "trp_positions_raw": trp,
    }


def active_hellenistic_for_date(hell, birth_year, birth_month, birth_day, target_date_str, target_jd):
    y, m, d = [int(x) for x in target_date_str.split("-")]
    age = y - birth_year - (1 if (m, d) < (birth_month, birth_day) else 0)
    age = max(0, age)
    prof_house = (age % 12) + 1
    prof_sign = (hell["asc_sign"] + age) % 12
    prof_lord = TRAD_RULER[prof_sign]

    def find_zr(tree):
        for l1 in tree:
            if l1["start_jd"] <= target_jd < l1["end_jd"]:
                for l2 in l1["l2"]:
                    if l2["start_jd"] <= target_jd < l2["end_jd"]:
                        return {"l1": l1["sign_name"], "l1_range": f"{l1['start']} to {l1['end']}",
                                "l2": l2["sign_name"], "l2_ruler": l2["ruler"],
                                "l2_range": f"{l2['start']} to {l2['end']}",
                                "fortune_peak": l2["fortune_peak"], "lb": l2["lb"]}
        return {}

    return {
        "completed_age": age,
        "profection_house": prof_house,
        "profection_sign": SIGNS[prof_sign],
        "lord_of_year": prof_lord,
        "zr_spirit": find_zr(hell["zr_spirit"]),
        "zr_fortune": find_zr(hell["zr_fortune"]),
    }


# ----------------------------------------------------------------------
# 7. Human Design (88-deg Design Epoch, 64 Gates, 36 Channels, 9 Centers)
# ----------------------------------------------------------------------

MANDALA_GATES = [
    41, 19, 13, 49, 30, 55, 37, 63, 22, 36, 25, 17, 21, 51, 42, 3,
    27, 24, 2, 23, 8, 20, 16, 35, 45, 12, 15, 52, 39, 53, 62, 56,
    31, 33, 7, 4, 29, 59, 40, 64, 47, 6, 46, 18, 48, 57, 32, 50,
    28, 44, 1, 43, 14, 34, 9, 5, 26, 11, 10, 58, 38, 54, 61, 60,
]
GATE_NAMES = {
    1: "Self-Expression", 2: "Direction of Self", 3: "Ordering", 4: "Formulization",
    5: "Fixed Rhythms", 6: "Friction", 7: "Role of Self", 8: "Contribution",
    9: "Focus", 10: "Behavior of Self", 11: "Ideas", 12: "Caution",
    13: "The Listener", 14: "Power Skills", 15: "Extremes", 16: "Skills",
    17: "Opinions", 18: "Correction", 19: "Wanting", 20: "The Now",
    21: "Hunter/Huntress", 22: "Openness", 23: "Assimilation", 24: "Rationalization",
    25: "Innocence / Spirit of Self", 26: "The Egoist", 27: "Caring", 28: "Game Player",
    29: "Perseverance", 30: "Feelings", 31: "Leading", 32: "Continuity",
    33: "Privacy", 34: "Power", 35: "Change", 36: "Crisis",
    37: "Friendship", 38: "The Fighter", 39: "Provocation", 40: "Aloneness",
    41: "Contraction", 42: "Growth", 43: "Insight", 44: "Alertness",
    45: "Gatherer", 46: "Determination of Self", 47: "Realizing", 48: "Depth",
    49: "Principles", 50: "Values", 51: "Shock", 52: "Stillness",
    53: "Beginnings", 54: "Ambition", 55: "Spirit", 56: "Stimulation",
    57: "Intuitive Clarity", 58: "Vitality", 59: "Sexuality", 60: "Acceptance",
    61: "Mystery", 62: "Details", 63: "Doubt", 64: "Confusion",
}
CHANNELS = [
    (64, 47, "Head", "Ajna", "Abstraction"), (61, 24, "Head", "Ajna", "Awareness"),
    (63, 4, "Head", "Ajna", "Logic"), (17, 62, "Ajna", "Throat", "Acceptance"),
    (43, 23, "Ajna", "Throat", "Structuring"), (11, 56, "Ajna", "Throat", "Curiosity"),
    (31, 7, "Throat", "G", "The Alpha"), (8, 1, "Throat", "G", "Inspiration"),
    (33, 13, "Throat", "G", "The Prodigal"), (20, 10, "Throat", "G", "Awakening"),
    (20, 57, "Throat", "Spleen", "The Brainwave"), (20, 34, "Throat", "Sacral", "Charisma"),
    (16, 48, "Throat", "Spleen", "Wavelength"), (35, 36, "Throat", "Solar Plexus", "Transitoriness"),
    (12, 22, "Throat", "Solar Plexus", "Openness"), (45, 21, "Throat", "Heart", "Money Line"),
    (10, 57, "G", "Spleen", "Perfected Form"), (10, 34, "G", "Sacral", "Exploration"),
    (15, 5, "G", "Sacral", "Rhythm"), (2, 14, "G", "Sacral", "The Beat"),
    (46, 29, "G", "Sacral", "Discovery"), (25, 51, "G", "Heart", "Initiation"),
    (26, 44, "Heart", "Spleen", "Surrender"), (40, 37, "Heart", "Solar Plexus", "Community"),
    (57, 34, "Spleen", "Sacral", "Power"), (50, 27, "Spleen", "Sacral", "Preservation"),
    (32, 54, "Spleen", "Root", "Transformation"), (28, 38, "Spleen", "Root", "Struggle"),
    (18, 58, "Spleen", "Root", "Judgment"), (59, 6, "Sacral", "Solar Plexus", "Mating"),
    (42, 53, "Sacral", "Root", "Maturation"), (3, 60, "Sacral", "Root", "Mutation"),
    (9, 52, "Sacral", "Root", "Concentration"), (55, 39, "Solar Plexus", "Root", "Emoting"),
    (30, 41, "Solar Plexus", "Root", "Recognition"), (49, 19, "Solar Plexus", "Root", "Synthesis"),
]
ALL_CENTERS = ["Head", "Ajna", "Throat", "G", "Heart", "Spleen", "Sacral", "Solar Plexus", "Root"]
MOTORS = {"Heart", "Sacral", "Solar Plexus", "Root"}


def hd_gate_line(lon):
    offset = (lon - 302.0) % 360.0
    g_span = 360.0 / 64.0
    g_idx = int(offset // g_span)
    line = int((offset - g_idx * g_span) // (g_span / 6.0)) + 1
    gate = MANDALA_GATES[g_idx]
    return gate, line, GATE_NAMES[gate]


def compute_human_design(jd, tz):
    p_sun = sun_trp(jd)
    d_target = (p_sun - 88.0) % 360.0
    design_jd = find_crossing(jd - 95.0, jd - 80.0, d_target, sun_trp)

    def map_13(j):
        pos = calc_positions(j, sidereal=False, include_outer=True, use_true_node=True)
        out = {}
        order = ["Sun", "Earth", "Moon", "North Node", "South Node",
                 "Mercury", "Venus", "Mars", "Jupiter", "Saturn", "Uranus", "Neptune", "Pluto"]
        for nm in order:
            if nm == "Earth":
                lon = (pos["Sun"]["lon"] + 180.0) % 360.0
            elif nm == "North Node":
                lon = pos["Rahu"]["lon"]
            elif nm == "South Node":
                lon = pos["Ketu"]["lon"]
            else:
                lon = pos[nm]["lon"]
            g, l, gname = hd_gate_line(lon)
            out[nm] = {"lon": lon, "dms": dms_str(lon, True), "gate": g, "line": l, "label": f"{g}.{l}", "name": gname}
        return out

    pers = map_13(jd)
    des = map_13(design_jd)
    active_gates = {v["gate"] for v in pers.values()} | {v["gate"] for v in des.values()}

    def_channels = []
    adj = defaultdict(set)
    for g1, g2, c1, c2, cname in CHANNELS:
        if g1 in active_gates and g2 in active_gates:
            def_channels.append({"channel": f"{g1}-{g2}", "name": cname, "centers": f"{c1} <-> {c2}"})
            adj[c1].add(c2); adj[c2].add(c1)

    def_centers = sorted(adj.keys())
    open_centers = [c for c in ALL_CENTERS if c not in adj]

    # Connected components for Definition + Motor-to-Throat check
    seen = set()
    comps = []
    for c in def_centers:
        if c not in seen:
            q = [c]; seen.add(c); comp = set()
            while q:
                cur = q.pop(); comp.add(cur)
                for nxt in adj[cur]:
                    if nxt not in seen:
                        seen.add(nxt); q.append(nxt)
            comps.append(comp)
    def_type = {0: "No Definition", 1: "Single Definition", 2: "Split Definition", 3: "Triple Split"}.get(len(comps), "Quadruple Split")

    throat_comp = next((c for c in comps if "Throat" in c), set())
    motor_to_throat = bool(throat_comp & MOTORS)
    has_sacral = "Sacral" in def_centers
    if not def_centers:
        hd_type, strategy = "Reflector", "Wait a Lunar Cycle (28 days)"
    elif has_sacral:
        if motor_to_throat:
            hd_type, strategy = "Manifesting Generator", "To Respond (and Inform before acting)"
        else:
            hd_type, strategy = "Generator", "To Respond"
    elif motor_to_throat:
        hd_type, strategy = "Manifestor", "To Inform"
    else:
        hd_type, strategy = "Projector", "Wait for the Invitation"

    if "Solar Plexus" in def_centers:
        auth = "Emotional (Solar Plexus)"
    elif has_sacral:
        auth = "Sacral (Instant Gut Response)"
    elif "Spleen" in def_centers:
        auth = "Splenic"
    elif "Heart" in def_centers:
        auth = "Ego"
    elif "G" in def_centers:
        auth = "Self-Projected"
    else:
        auth = "Mental / Lunar"

    profile = f"{pers['Sun']['line']}/{des['Sun']['line']}"
    cross = f"({pers['Sun']['gate']}/{pers['Earth']['gate']} | {des['Sun']['gate']}/{des['Earth']['gate']})"

    return {
        "type": hd_type, "strategy": strategy, "authority": auth,
        "profile": profile, "definition": def_type, "incarnation_cross": cross,
        "design_datetime": jd_to_datetime_str(design_jd, tz),
        "defined_centers": def_centers, "open_centers": open_centers,
        "defined_channels": def_channels,
        "active_gates": sorted(active_gates),
        "personality": pers, "design": des,
    }


# ----------------------------------------------------------------------
# 8. Supporting Systems: Javanese Weton, Tibetan Mewa, Vietnamese Kua
# ----------------------------------------------------------------------

PASARAN = ["Legi", "Pahing", "Pon", "Wage", "Kliwon"]
PASARAN_NEPTU = {"Legi": 5, "Pahing": 9, "Pon": 7, "Wage": 4, "Kliwon": 8}
JAV_DAYS = [("Senin", 4), ("Selasa", 3), ("Rabu", 7), ("Kamis", 8), ("Jumat", 6), ("Sabtu", 9), ("Minggu", 5)]
LAKU_MAP = {
    7: "Lakuning Bumi", 8: "Lakuning Geni", 9: "Lakuning Angin", 10: "Pandita Mbangun Teki",
    11: "Lakuning Setan", 12: "Lakuning Kembang", 13: "Lakuning Lintang (Way of the Star)",
    14: "Lakuning Rembulan", 15: "Lakuning Srengenge", 16: "Lakuning Bumi",
    17: "Lakuning Gunung", 18: "Lakuning Paripurna",
}


def compute_supporting(year, month, day, gender):
    jdn = int(swe.julday(year, month, day, 12.0, swe.GREG_CAL))
    dow = swe.day_of_week(jdn)  # 0=Mon..6=Sun
    jday_name, jday_neptu = JAV_DAYS[dow]
    # Anchor: 1945-08-17 (JDN 2431685) = Jumat Legi (pasaran idx 0)
    jdn_1945 = int(swe.julday(1945, 8, 17, 12.0, swe.GREG_CAL))
    pas_idx = (jdn - jdn_1945) % 5
    pas_name = PASARAN[pas_idx]
    neptu = jday_neptu + PASARAN_NEPTU[pas_name]

    # Tibetan Mewa (anchor 2000 = 9, decreasing by 1 mod 9 -> 2006 = 3)
    mewa_num = ((9 - (year - 2000) - 1) % 9) + 1
    mewa_names = {1: "1 White (Iron)", 2: "2 Black (Water)", 3: "3 Dark Blue (Water)",
                  4: "4 Green (Wood)", 5: "5 Yellow (Earth)", 6: "6 White (Iron)",
                  7: "7 Red (Fire)", 8: "8 White (Earth)", 9: "9 Maroon (Fire)"}

    # Vietnamese Kua (universal 4-digit formula: 1984->7, 1999->1, 2000->9, 2006->3)
    s_yr = sum(int(c) for c in str(year))
    while s_yr > 9:
        s_yr = sum(int(c) for c in str(s_yr))
    if gender.lower() == "male":
        raw_kua = 11 - s_yr
        kua = ((raw_kua - 1) % 9) + 1
        if kua == 5: kua = 2
    else:
        raw_kua = s_yr + 4
        kua = ((raw_kua - 1) % 9) + 1
        if kua == 5: kua = 8
    east_group = kua in (1, 3, 4, 9)
    dirs = ["South", "North", "Southeast", "East"] if east_group else ["West", "Northeast", "Southwest", "Northwest"]

    return {
        "javanese_weton": f"{jday_name} {pas_name}",
        "neptu": neptu,
        "lakuning": LAKU_MAP.get(neptu, f"Neptu {neptu}"),
        "tibetan_mewa": mewa_names[mewa_num],
        "vietnamese_kua": kua,
        "kua_group": "East Group (Dong Tu Menh)" if east_group else "West Group (Tay Tu Menh)",
        "favorable_directions": dirs,
    }


# ----------------------------------------------------------------------
# 9. Master Chart Computation + Live Date Analyzer + Best-Combo Synthesis
# ----------------------------------------------------------------------

@functools.lru_cache(maxsize=256)
def _compute_chart_cached(name, yr, mo, dy, hr, mn, sc, tz, lat, lon, alt, gender, place, birth_precision="exact"):
    h_ut = hr + mn / 60.0 + sc / 3600.0 - tz
    jd = swe.julday(yr, mo, dy, h_ut, swe.GREG_CAL)
    lmt_h = (hr + mn / 60.0 + sc / 3600.0 - tz + lon / 15.0) % 24.0
    eot = swe.time_equ(jd) * 24.0 * 60.0
    tst_h = (lmt_h + eot / 60.0) % 24.0

    parashari = compute_parashari(jd, lat, lon, alt, tz)
    bnn = compute_bnn(parashari)
    kp = compute_kp(jd, lat, lon, parashari["vara_lord"])
    lal_kitab = compute_lal_kitab(parashari, datetime.date.today().year, yr)
    bazi = compute_bazi(jd, yr, mo, dy, hr, mn, sc, tz, lon, gender)
    hellenistic = compute_hellenistic(jd, lat, lon, parashari["is_daytime"], tz)
    hd = compute_human_design(jd, tz)
    supporting = compute_supporting(yr, mo, dy, gender)

    trp_raw = hellenistic.pop("trp_positions_raw")
    parashari.pop("sid_positions_raw")

    w_aspects = []
    names10 = [x[0] for x in WESTERN_10]
    for a, b in itertools.combinations(names10, 2):
        d = ang_sep(trp_raw[a]["lon"], trp_raw[b]["lon"])
        for aname, ang in [("Conjunction", 0), ("Sextile", 60), ("Square", 90), ("Trine", 120), ("Opposition", 180)]:
            orb = abs(d - ang)
            if orb <= 4.0:
                w_aspects.append({"a": a, "aspect": aname, "b": b, "orb": round(orb, 2)})

    return {
        "profile": {
            "name": name, "dob": f"{yr:04d}-{mo:02d}-{dy:02d}",
            "time": f"{hr:02d}:{mn:02d}:{sc:02d}", "tz": tz,
            "lat": lat, "lon": lon, "alt": alt, "gender": gender,
            "place": place,
            "birth_precision": birth_precision,
            "jd_ut": round(jd, 6), "lmt": hfmt(lmt_h), "eot_min": round(eot, 2), "tst": hfmt(tst_h),
        },
        "parashari": parashari,
        "bnn": bnn,
        "kp": kp,
        "lal_kitab": lal_kitab,
        "bazi": bazi,
        "hellenistic": hellenistic,
        "human_design": hd,
        "supporting": supporting,
        "western_aspects": sorted(w_aspects, key=lambda x: x["orb"]),
    }


def compute_chart(profile=None):
    p = profile or SAMPLE_PROFILE
    yr, mo, dy = int(p["year"]), int(p["month"]), int(p["day"])
    hr, mn = int(p["hour"]), int(p["minute"])
    sc = int(p.get("second", 0))
    tz = round(float(p["tz"]), 4)
    lat = round(float(p["lat"]), 5)
    lon = round(float(p["lon"]), 5)
    alt = round(float(p.get("alt", 300.0)), 1)
    gender = str(p.get("gender", "male"))
    place = str(p.get("place", f"{lat:.4f}N, {lon:.4f}E"))
    birth_precision = str(p.get("birth_precision", "exact"))
    res = _compute_chart_cached(str(p["name"]), yr, mo, dy, hr, mn, sc, tz, lat, lon, alt, gender, place, birth_precision)
    return copy.deepcopy(res)


def analyze_date(chart, target_date_str):
    """Analyze ANY date (YYYY-MM-DD) across the winning Best-Combo timing clocks."""
    prof = chart["profile"]
    by, bm, bd = [int(x) for x in prof["dob"].split("-")]
    ty, tm, td = [int(x) for x in target_date_str.split("-")]
    tz = prof["tz"]
    t_jd = swe.julday(ty, tm, td, 12.0 - tz, swe.GREG_CAL)

    vim = active_vimshottari(chart["parashari"], t_jd, tz)
    asht = active_ashtottari(chart["parashari"], t_jd)
    hell_now = active_hellenistic_for_date(chart["hellenistic"], by, bm, bd, target_date_str, t_jd)
    lk_vp = lal_kitab_varshaphal(chart["lal_kitab"]["natal_houses"], hell_now["completed_age"] + 1)

    # BaZi Annual & Solar-Month Pillar + Clashes/Combinations with natal chart
    bazi_yr = bazi_year_for_jd(t_jd)
    ay_idx = (bazi_yr - 4) % 60
    ay_gz = gz_label(ay_idx % 10, ay_idx % 12)
    mb = bazi_month_branch_for_jd(t_jd)
    yin_s = ((ay_gz["stem"] % 5) * 2 + 2) % 10
    ms = (yin_s + ((mb - 2) % 12)) % 10
    am_gz = gz_label(ms, mb)

    # Check active Da Yun
    dy_active = None
    for lp in chart["bazi"]["da_yun"]:
        y0, y1 = [int(x) for x in lp["years"].split("-")]
        if y0 <= ty <= y1:
            dy_active = lp
            break

    # Check BaZi natal branch clashes (diff == 6) & Fu Yin (identical branch)
    natal_branches = {p["name"]: p["branch"] for p in chart["bazi"]["pillars"]}
    bazi_hits = []
    for cyc_name, cyc_gz in [("Annual", ay_gz), ("Month", am_gz)]:
        for n_name, nb in natal_branches.items():
            if (cyc_gz["branch"] - nb) % 12 == 6:
                bazi_hits.append(f"{cyc_name} {cyc_gz['py']} TENSION SHIFT vs natal {n_name} ({BRANCHES_PY[nb]})")
            elif cyc_gz["branch"] == nb:
                bazi_hits.append(f"{cyc_name} {cyc_gz['py']} DOUBLE ECHO on natal {n_name} ({BRANCHES_PY[nb]})")

    # Transits on target date (Sidereal & Tropical)
    trp_t = calc_positions(t_jd, sidereal=False, include_outer=True, use_true_node=True)
    sid_t = calc_positions(t_jd, sidereal=True, mode=swe.SIDM_LAHIRI, include_outer=False, use_true_node=False)

    # Tight transits to natal Sidereal grahas (Saturn, Jupiter, Mars, Rahu within 3.5 deg)
    natal_sid = chart["parashari"]["grahas"]
    sid_hits = []
    for tp in ("Saturn", "Jupiter", "Mars", "Rahu"):
        t_lon = sid_t[tp]["lon"]
        t_h = ((sid_t[tp]["sign"] - chart["parashari"]["lagna"]["sign"]) % 12) + 1
        for np_name in PLANETS_9:
            d = ang_sep(t_lon, natal_sid[np_name]["lon"])
            if d <= 3.5:
                sid_hits.append(f"Sky {tp} (Sector {t_h} {sid_t[tp]['sign_name']}) aligns with birth {np_name} ({d:.2f} deg)")

    # Tight Tropical outer-planet aspects to natal Tropical planets
    natal_trp = chart["hellenistic"]["ws_planets"]
    trp_hits = []
    for tp in ("Saturn", "Uranus", "Neptune", "Pluto", "Jupiter"):
        t_lon = trp_t[tp]["lon"]
        for np_name in ("Sun", "Moon", "Mercury", "Venus", "Mars"):
            d = ang_sep(t_lon, natal_trp[np_name]["lon"])
            for aname, ang in [("align", 0), ("friction (90 deg)", 90), ("tension (180 deg)", 180), ("flow (120 deg)", 120)]:
                if abs(d - ang) <= 2.5:
                    trp_hits.append(f"Orbit {tp} ({trp_t[tp]['sign_name']}) {aname} birth {np_name} ({abs(d-ang):.2f} deg)")

    return {
        "date": target_date_str,
        "vimshottari": vim,
        "ashtottari": asht,
        "hellenistic": hell_now,
        "lal_kitab": lk_vp,
        "bazi": {
            "annual_pillar": ay_gz,
            "month_pillar": am_gz,
            "da_yun": dy_active,
            "interactions": bazi_hits,
        },
        "sidereal_transits": {p: {"dms": sid_t[p]["dms"], "house": ((sid_t[p]["sign"] - chart["parashari"]["lagna"]["sign"]) % 12) + 1,
                                  "retro": sid_t[p]["retro"]} for p in PLANETS_9},
        "sidereal_hits": sid_hits,
        "tropical_hits": trp_hits,
    }


def synthesize_best_combo(chart, today_info):
    """Produce dynamic Best-Combo synthesis panels in plain Vidyut Observatory terminology."""
    para = chart["parashari"]
    bazi = chart["bazi"]
    hd = chart["human_design"]
    hell = chart["hellenistic"]
    kp = chart["kp"]
    sup = chart["supporting"]
    g = para["grahas"]

    # Module 1: Macro Timing & Mood
    v = today_info["vimshottari"]
    hz = today_info["hellenistic"]["zr_spirit"]
    bz_dy = today_info["bazi"]["da_yun"]["pillar"]["py"] if today_info["bazi"]["da_yun"] else "N/A"
    m1 = (
        f"Active Chapter: {v['md']}–{v['ad']}–{v['pd']} ({v['pd_range']}); "
        f"Alt Clock: {today_info['ashtottari']['md']}. "
        f"Year Element {today_info['bazi']['annual_pillar']['py']} ({today_info['bazi']['annual_pillar']['nayin']}) "
        f"inside 10-Year Wind {bz_dy}. "
        f"Annual Spotlight Age {today_info['hellenistic']['completed_age']}: "
        f"Sector {today_info['hellenistic']['profection_house']} {today_info['hellenistic']['profection_sign']} "
        f"(Guide: {today_info['hellenistic']['lord_of_year']}); "
        f"Drive Tide: {hz.get('l1','?')} / {hz.get('l2','?')} ({hz.get('l2_range','')})."
    )

    # Module 2: Decisions & Mind
    m2 = (
        f"Circuit Type: {hd['type']} | Decision Compass: {hd['authority']} | Archetype {hd['profile']} | "
        f"Core Sun Code {hd['personality']['Sun']['label']} ({hd['personality']['Sun']['name']}). "
        f"Mind Planet Mercury in Sector {g['Mercury']['house']} ({g['Mercury']['sign_name']}{' R' if g['Mercury']['retro'] else ''}); "
        f"Precision Mind Trigger = {kp['ruling_planets']['lagna_star']}/{kp['ruling_planets']['lagna_sub']}."
    )

    # Module 3: Bonds & Loyalty
    m3 = (
        f"Partner Sector 7 guide {SIGN_LORD[(para['lagna']['sign']+6)%12]} with Venus in Sector {g['Venus']['house']} ({g['Venus']['sign_name']}), "
        f"Social Sector 11 Battery = {para['sav_by_house'][11]} pts. "
        f"Solar-Grid Sector 7 = {SIGNS[(hell['asc_sign']+6)%12]} (Guide: {TRAD_RULER[(hell['asc_sign']+6)%12]}). "
        f"Birth-Day Tune: {sup['javanese_weton']} (Score {sup['neptu']} — {sup['lakuning']})."
    )

    # Module 4: Energy, Environment & Health
    water_pct = bazi["elem_pct"]["Water"]
    m4 = (
        f"Core Element {bazi['day_master']} ({'Strong' if bazi['dm_strong'] else 'Balanced'}, "
        f"support {bazi['support_pct']}%, Water {water_pct}%) -> Balancing Elements: {', '.join(bazi['useful_gods'])}. "
        f"Circuit Map: {len(hd['defined_centers'])} Active / {len(hd['open_centers'])} Receptive Hubs "
        f"({', '.join(hd['open_centers'][:4])}...). Harmony Number: {sup['tibetan_mewa']}."
    )

    # Module 5: Career & Spatial Alignment
    m5 = (
        f"Soul Driver = {para['jaimini']['chara_karakas']['Atmakaraka (AK)']['planet']}, "
        f"Career Compass = {para['jaimini']['chara_karakas']['Amatyakaraka (AmK)']['planet']}, "
        f"Public Mirror = {para['jaimini']['arudha_lagna']}, Core Calling = {para['jaimini']['karakamsha']}. "
        f"Career Trigger = {kp['cusps'][9]['sub_lord']}, Income Trigger = {kp['cusps'][1]['sub_lord']}. "
        f"Power Compass (#{sup['vietnamese_kua']} · {sup['kua_group']}): best directions {', '.join(sup['favorable_directions'])}."
    )

    return [
        {"title": "1. Macro Chapters & Turning Points", "combo": "Life Chapters (35%) + Element Winds (25%) + Annual Shift (20%) + Orbit Clock (20%)", "summary": m1},
        {"title": "2. Decisions & Mind Wiring", "combo": "Circuit Map (45%) + Orbit Links (30%) + Precision Mind (25%)", "summary": m2},
        {"title": "3. Relationships, Loyalty & Circle", "combo": "Sector Sky (30%) + Solar Grid (25%) + Birth-Day Tune (25%) + Circuit Hubs (20%)", "summary": m3},
        {"title": "4. Energy, Health & Recharge", "combo": "5-Element Balance (45%) + Circuit Hubs (30%) + Harmony Number (25%)", "summary": m4},
        {"title": "5. Career, Purpose & Spatial Flow", "combo": "Soul Compass + Precision Triggers + Element Core + Power Compass", "summary": m5},
    ]
