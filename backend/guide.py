"""Vidyut plain-language layer: Luck of the Day + Compatibility (Match).

Everything here is derived from the already-computed chart/horizons data.
Scores are indicative guidance for reflection, not guarantees.
"""

SIGNS = ["Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo", "Libra",
         "Scorpio", "Sagittarius", "Capricorn", "Aquarius", "Pisces"]
ELEM_OF_SIGN = ["Fire", "Earth", "Air", "Water"] * 3

# ---------------------------------------------------------------- Luck of the Day
CATEGORIES = ["overall", "love", "money", "career", "health", "travel", "study"]

# Bonus/penalty from where today's Moon sits relative to your rising sign (house 1-12)
HOUSE_BONUS = {
    "overall": {},
    "love":   {5: 6, 7: 7, 11: 5, 1: 3, 8: -6, 12: -6, 6: -4},
    "money":  {2: 7, 11: 7, 9: 4, 5: 3, 8: -5, 12: -7, 6: -3},
    "career": {10: 7, 11: 5, 6: 4, 1: 4, 3: 3, 12: -5, 8: -6, 4: -2},
    "health": {1: 6, 6: 3, 3: 3, 8: -7, 12: -6, 5: -2},
    "travel": {3: 6, 9: 7, 12: 3, 11: 3, 4: -4, 8: -6, 6: -3},
    "study":  {4: 5, 5: 7, 9: 6, 2: 3, 3: 3, 8: -5, 12: -5},
}
CAT_LABEL = {"overall": "Overall", "love": "Love & Relationships", "money": "Money",
             "career": "Career & Work", "health": "Health & Energy", "travel": "Travel",
             "study": "Study & Learning"}
# Best planetary hour (hora) per focus area
HORA_PREF = {
    "overall": ["Jupiter", "Venus", "Mercury", "Moon", "Sun"],
    "love": ["Venus", "Moon", "Jupiter"],
    "money": ["Jupiter", "Venus", "Mercury"],
    "career": ["Sun", "Jupiter", "Mercury"],
    "health": ["Sun", "Moon", "Jupiter"],
    "travel": ["Mercury", "Moon", "Jupiter"],
    "study": ["Mercury", "Jupiter", "Moon"],
}
DAY_COLOR = {"Sun": "Orange or gold", "Moon": "White or silver", "Mars": "Red or coral",
             "Mercury": "Green", "Jupiter": "Yellow or saffron", "Venus": "Pink or white",
             "Saturn": "Dark blue or black"}
DAY_NUMBER = {"Sun": 1, "Moon": 2, "Jupiter": 3, "Mercury": 5, "Venus": 6, "Saturn": 8, "Mars": 9}

DRIVER_TEXT = {
    "tarabala": ("Your birth star vs today's star", "Today's star is friendly to your birth star",
                 "Today's star is out of step with your birth star"),
    "chandrabala": ("Moon position vs your Moon", "The Moon sits in a supportive spot for you",
                    "The Moon sits in a tricky spot for you"),
    "moon_bav": ("Moon's personal sign strength", "Today's Moon sign is personally strong for you",
                 "Today's Moon sign is a low-energy zone for you"),
    "sav": ("Strength of the zone the Moon is in", "The sky zone active today is well-charged for you",
            "The sky zone active today is low on charge for you"),
    "bazi": ("Today's element vs your element", "Today's element supports yours",
             "Today's element pulls against yours"),
    "officer": ("Type of day (Chinese day officer)", "Today is a naturally productive type of day",
                "Today is a type of day better for waiting and finishing things"),
    "transits": ("Planets moving overhead", "Planets in motion are lining up in your favour",
                 "Moving planets are adding some friction"),
    "climate": ("Active life chapter & slow transits", "Your current Dasha chapter & slow transits back momentum",
                "Your current Dasha/slow transits ask for extra patience"),
}


def _clamp(v, lo=5, hi=99):
    return max(lo, min(hi, int(round(v))))


def _tier(score):
    if score >= 85:
        return "Excellent day", "A rare high. Go for the thing you've been putting off."
    if score >= 74:
        return "Very lucky day", "Good flow all around. Make important moves and conversations today."
    if score >= 60:
        return "Good day", "Mostly smooth. Normal plans work well; small risks are fine."
    if score >= 50:
        return "Average day", "Neither lucky nor unlucky. Steady routine is the best play."
    if score >= 40:
        return "Slow day", "Things may feel a bit stuck. Avoid big decisions, handle basics."
    return "Low-luck day", "Play safe: double-check details, avoid gambles, rest and recharge."


def cat_score(day, cat):
    base = day.get("score", 55)
    h_ref = day.get("chandrabala_house") if day.get("precision_mode") == "moon_first" else day.get("moon_house_lagna")
    return _clamp(base + HOUSE_BONUS.get(cat, {}).get(h_ref, 0), 12, 96)


def luck_of_day(chart, hor, category="overall"):
    if category not in CATEGORIES:
        category = "overall"
    d = hor["daily"]
    score = cat_score(d, category)
    headline, advice = _tier(score)

    bt = _best_time(d, category)
    lucky_time = f"{bt['window']} ({bt['planet']} hour)" if bt.get("planet") else bt.get("window")

    br = d.get("score_breakdown", {}) or {}
    drivers = []
    for k, v in sorted(br.items(), key=lambda kv: -abs(kv[1])):
        if k in DRIVER_TEXT and v != 0:
            name, up, down = DRIVER_TEXT[k]
            drivers.append({"label": name, "effect": v, "text": up if v > 0 else down})
    drivers = drivers[:4]

    areas = {c: cat_score(d, c) for c in CATEGORIES if c != "overall"}
    best_area = max(areas, key=areas.get)
    worst_area = min(areas, key=areas.get)

    lord = d.get("vara_lord", "Sun")
    kua_dirs = (chart.get("supporting") or {}).get("favorable_directions") or ["East"]
    week = [{"date": x["date"], "weekday": x["weekday"], "score": cat_score(x, category)}
            for x in hor["weekly"]["days"]]

    return {
        "date": d["date"], "weekday": d["weekday"], "category": category,
        "category_label": CAT_LABEL[category],
        "score": score, "stars": max(1, min(5, round(score / 20))),
        "headline": headline, "advice": advice,
        "areas": [{"key": c, "label": CAT_LABEL[c], "score": s} for c, s in areas.items()],
        "best_area": CAT_LABEL[best_area], "worst_area": CAT_LABEL[worst_area],
        "lucky": {
            "time": lucky_time,
            "avoid_time": d.get("rahu_kalam"),
            "color": DAY_COLOR.get(lord, "White"),
            "number": DAY_NUMBER.get(lord, 5),
            "direction": kua_dirs[0],
        },
        "do": d.get("dos", [])[:3],
        "watch_out": d.get("watch_outs", [])[:3],
        "drivers": drivers,
        "week": week,
        "habits": habits(chart, d, areas),
        "confidence": confidence(chart),
        "disclaimer": "Luck scores are indicative guidance built from traditional astrology rules. Use them as a mood-and-timing compass, not as a prediction.",
    }


# ---------------------------------------------------------------- Compatibility
NAKS = ["Ashwini", "Bharani", "Krittika", "Rohini", "Mrigashira", "Ardra", "Punarvasu", "Pushya",
        "Ashlesha", "Magha", "Purva Phalguni", "Uttara Phalguni", "Hasta", "Chitra", "Swati",
        "Vishakha", "Anuradha", "Jyeshtha", "Mula", "Purva Ashadha", "Uttara Ashadha", "Shravana",
        "Dhanishta", "Shatabhisha", "Purva Bhadrapada", "Uttara Bhadrapada", "Revati"]
YONI = ["Horse", "Elephant", "Sheep", "Serpent", "Serpent", "Dog", "Cat", "Sheep", "Cat", "Rat", "Rat",
        "Cow", "Buffalo", "Tiger", "Buffalo", "Tiger", "Deer", "Deer", "Dog", "Monkey", "Mongoose",
        "Monkey", "Lion", "Horse", "Lion", "Cow", "Elephant"]
YONI_NAMES = ["Horse", "Elephant", "Sheep", "Serpent", "Dog", "Cat", "Rat",
              "Cow", "Buffalo", "Tiger", "Deer", "Monkey", "Mongoose", "Lion"]
# Full 14x14 classical Yoni compatibility matrix (4=same, 3=friendly, 2=neutral, 1=unfriendly, 0=enemy)
YONI_MAT = [
    [4, 2, 2, 3, 2, 2, 2, 1, 0, 1, 3, 2, 2, 1],  # Horse
    [2, 4, 3, 3, 2, 2, 2, 2, 3, 1, 2, 3, 2, 0],  # Elephant
    [2, 3, 4, 2, 1, 2, 1, 3, 3, 1, 2, 0, 3, 1],  # Sheep
    [3, 3, 2, 4, 2, 1, 1, 1, 1, 2, 2, 2, 0, 2],  # Serpent
    [2, 2, 1, 2, 4, 2, 1, 2, 2, 1, 0, 2, 1, 1],  # Dog
    [2, 2, 2, 1, 2, 4, 0, 2, 2, 1, 3, 3, 2, 1],  # Cat
    [2, 2, 1, 1, 1, 0, 4, 2, 2, 2, 2, 2, 1, 2],  # Rat
    [1, 2, 3, 1, 2, 2, 2, 4, 3, 0, 3, 2, 2, 1],  # Cow
    [0, 3, 3, 1, 2, 2, 2, 3, 4, 1, 2, 2, 2, 1],  # Buffalo
    [1, 1, 1, 2, 1, 1, 2, 0, 1, 4, 1, 1, 2, 1],  # Tiger
    [3, 2, 2, 2, 0, 3, 2, 3, 2, 1, 4, 2, 2, 1],  # Deer
    [2, 3, 0, 2, 2, 3, 2, 2, 2, 1, 2, 4, 3, 2],  # Monkey
    [2, 2, 3, 0, 1, 2, 1, 2, 2, 2, 2, 3, 4, 2],  # Mongoose
    [1, 0, 1, 2, 1, 1, 2, 1, 1, 1, 1, 2, 2, 4],  # Lion
]
YONI_IDX = {n: i for i, n in enumerate(YONI_NAMES)}
DEVA = {0, 4, 6, 7, 12, 16, 21, 26}
RAKSHASA = {2, 8, 9, 13, 15, 17, 18, 22, 23}
NADI = {}
for i in (0, 5, 6, 11, 12, 17, 18, 23, 24):
    NADI[i] = "Adi"
for i in (1, 4, 7, 10, 13, 16, 19, 22, 25):
    NADI[i] = "Madhya"
for i in (2, 3, 8, 9, 14, 15, 20, 21, 26):
    NADI[i] = "Antya"

SIGN_LORD = ["Mars", "Venus", "Mercury", "Moon", "Sun", "Mercury", "Venus", "Mars", "Jupiter",
             "Saturn", "Saturn", "Jupiter"]
FRIENDS = {"Sun": {"Moon", "Mars", "Jupiter"}, "Moon": {"Sun", "Mercury"},
           "Mars": {"Sun", "Moon", "Jupiter"}, "Mercury": {"Sun", "Venus"},
           "Jupiter": {"Sun", "Moon", "Mars"}, "Venus": {"Mercury", "Saturn"},
           "Saturn": {"Mercury", "Venus"}}
ENEMIES = {"Sun": {"Venus", "Saturn"}, "Moon": set(), "Mars": {"Mercury"},
           "Mercury": {"Moon"}, "Jupiter": {"Mercury", "Venus"}, "Venus": {"Sun", "Moon"},
           "Saturn": {"Sun", "Moon", "Mars"}}
VASHYA_OF_SIGN = [0, 0, 1, 2, 3, 1, 1, 4, 1, 0, 1, 2]  # 0 quadruped,1 human,2 water,3 wild,4 insect
VASHYA_M = [[2, 1, 1, .5, 1], [1, 2, .5, 0, 1], [1, .5, 2, 1, 1], [0, 0, 0, 2, 0], [1, 1, 1, 0, 2]]
VARNA_OF_SIGN = [2, 1, 0, 3, 2, 1, 0, 3, 2, 1, 0, 3]

BRANCH_NAMES = ["Rat", "Ox", "Tiger", "Rabbit", "Dragon", "Snake", "Horse", "Goat", "Monkey",
                "Rooster", "Dog", "Pig"]
SIX_HARMONY = {frozenset(p) for p in [(0, 1), (2, 11), (3, 10), (4, 9), (5, 8), (6, 7)]}
TRINES = [{0, 4, 8}, {2, 6, 10}, {3, 7, 11}, {5, 9, 1}]
STEM_ELEM = ["Wood", "Fire", "Earth", "Metal", "Water"]
PRODUCES = {"Wood": "Fire", "Fire": "Earth", "Earth": "Metal", "Metal": "Water", "Water": "Wood"}
CONTROLS = {"Wood": "Earth", "Earth": "Water", "Water": "Fire", "Fire": "Metal", "Metal": "Wood"}

WEIGHTS = {  # area -> relation-specific weights
    "romantic": {"emotional": 0.30, "mind": 0.15, "chemistry": 0.25, "stability": 0.20, "daily": 0.10},
    "friend":   {"emotional": 0.25, "mind": 0.30, "chemistry": 0.15, "stability": 0.10, "daily": 0.20},
    "business": {"emotional": 0.10, "mind": 0.35, "chemistry": 0.10, "stability": 0.30, "daily": 0.15},
    "family":   {"emotional": 0.30, "mind": 0.20, "chemistry": 0.10, "stability": 0.20, "daily": 0.20},
}
AREA_LABEL = {"emotional": "Emotional bond", "mind": "Mind & communication",
              "chemistry": "Chemistry & energy", "stability": "Long-term stability",
              "daily": "Day-to-day harmony"}


def _moon_info(chart):
    m = chart["parashari"]["grahas"]["Moon"]
    lon = m["lon"] % 360
    nak = int(lon // (360 / 27)) % 27
    pada = int((lon % (360 / 27)) // (360 / 108)) + 1
    sign = int(lon // 30) % 12
    deg = lon % 30
    return {"nak": nak, "pada": pada, "sign": sign, "deg": deg, "nak_name": NAKS[nak], "sign_name": SIGNS[sign]}


def _vashya_cat(sign, deg):
    if sign == 8:  # Sagittarius: 0-15 Human, 15-30 Quadruped
        return 1 if deg < 15.0 else 0
    if sign == 9:  # Capricorn: 0-15 Quadruped, 15-30 Water
        return 0 if deg < 15.0 else 2
    return VASHYA_OF_SIGN[sign]


def _maitri(la, lb):
    if la == lb:
        return 5
    def rel(a, b):
        return "f" if b in FRIENDS[a] else ("e" if b in ENEMIES[a] else "n")
    r = {rel(la, lb), rel(lb, la)}
    ra, rb = rel(la, lb), rel(lb, la)
    if ra == rb == "f":
        return 5
    if r == {"f", "n"}:
        return 4
    if ra == rb == "n":
        return 3
    if r == {"f", "e"}:
        return 1
    if r == {"n", "e"}:
        return .5
    return 0


def ashtakoota(ca, cb):
    a, b = _moon_info(ca), _moon_info(cb)
    rows = []

    va, vb = VARNA_OF_SIGN[a["sign"]], VARNA_OF_SIGN[b["sign"]]
    rows.append(("Varna", "Work-style & ego fit", 1, 1 if va == vb else .5, ""))

    vca, vcb = _vashya_cat(a["sign"], a["deg"]), _vashya_cat(b["sign"], b["deg"])
    vs = (VASHYA_M[vca][vcb] + VASHYA_M[vcb][vca]) / 2
    rows.append(("Vashya", "Who leads, who follows", 2, vs, ""))

    def good(x, y):
        return (((y - x) % 27) + 1) % 9 not in (3, 5, 7)
    tara = 1.5 * good(a["nak"], b["nak"]) + 1.5 * good(b["nak"], a["nak"])
    rows.append(("Tara", "Luck & health of the pairing", 3, tara, ""))

    ya, yb = YONI[a["nak"]], YONI[b["nak"]]
    ys = YONI_MAT[YONI_IDX[ya]][YONI_IDX[yb]]
    rows.append(("Yoni", "Physical & instinctive chemistry", 4, ys, f"{ya} & {yb}"))

    maitri_pts = _maitri(SIGN_LORD[a["sign"]], SIGN_LORD[b["sign"]])
    rows.append(("Graha Maitri", "Mental friendship", 5, maitri_pts, ""))

    ga = "Deva" if a["nak"] in DEVA else ("Rakshasa" if a["nak"] in RAKSHASA else "Manushya")
    gb = "Deva" if b["nak"] in DEVA else ("Rakshasa" if b["nak"] in RAKSHASA else "Manushya")
    gs = 6 if ga == gb else (5 if {ga, gb} == {"Deva", "Manushya"} else (1 if {ga, gb} == {"Manushya", "Rakshasa"} else 0))
    rows.append(("Gana", "Temperament match", 6, gs, f"{ga} & {gb}"))

    d = ((b["sign"] - a["sign"]) % 12) + 1
    bad_bhakoot = (d in (2, 12, 5, 9, 6, 8))
    bhakoot_cancelled = bad_bhakoot and maitri_pts >= 4
    bhakoot_pts = 7 if not bad_bhakoot else (3.5 if bhakoot_cancelled else 0)
    bhakoot_note = "Cancelled by friendly sign lords" if bhakoot_cancelled else ""
    rows.append(("Bhakoot", "Emotional flow, family & money together", 7, bhakoot_pts, bhakoot_note))

    same_nadi = (NADI[a["nak"]] == NADI[b["nak"]])
    nadi_cancelled = same_nadi and (
        (a["sign"] == b["sign"] and a["nak"] != b["nak"]) or
        (a["nak"] == b["nak"] and (a["sign"] != b["sign"] or a["pada"] != b["pada"]))
    )
    nadi_pts = 8 if not same_nadi else (4 if nadi_cancelled else 0)
    nadi_note = "Cancelled (different Nakshatra/Pada/Sign)" if nadi_cancelled else ""
    rows.append(("Nadi", "Health & genetic fit", 8, nadi_pts, nadi_note))

    total = sum(r[3] for r in rows)
    table = [{"name": n, "meaning": m, "max": mx, "got": round(g, 1), "note": nt} for n, m, mx, g, nt in rows]
    return {"total": round(total, 1), "max": 36, "table": table, "a": a, "b": b,
            "yoni": (ya, yb), "gana": (ga, gb),
            "bhakoot_cancelled": bhakoot_cancelled, "nadi_cancelled": nadi_cancelled}


def _bazi_score(ca, cb):
    A, B = ca["bazi"], cb["bazi"]
    def pair(x, y):
        if x == y:
            return 70, "same animal"
        if frozenset((x, y)) in SIX_HARMONY:
            return 95, "secret-friend pair"
        if any({x, y} <= t for t in TRINES):
            return 88, "same-team pair"
        if (x - y) % 12 == 6:
            return 30, "opposite-sign clash"
        return 62, "neutral"
    s_day, w_day = pair(A["day_branch"], B["day_branch"])
    s_yr, w_yr = pair(A["year_branch"], B["year_branch"])
    ea = STEM_ELEM[(A["day_stem"] // 2) % 5]
    eb = STEM_ELEM[(B["day_stem"] // 2) % 5]
    if ea == eb:
        s_el, w_el = 75, f"both {ea} - similar nature"
    elif PRODUCES[ea] == eb or PRODUCES[eb] == ea:
        s_el, w_el = 92, f"{ea} and {eb} nourish each other"
    elif CONTROLS[ea] == eb or CONTROLS[eb] == ea:
        s_el, w_el = 45, f"{ea} and {eb} pressure each other"
    else:
        s_el, w_el = 62, f"{ea} and {eb} are neutral"
    return {"day": (s_day, w_day, BRANCH_NAMES[A["day_branch"]], BRANCH_NAMES[B["day_branch"]]),
            "year": (s_yr, w_yr, BRANCH_NAMES[A["year_branch"]], BRANCH_NAMES[B["year_branch"]]),
            "element": (s_el, w_el, ea, eb)}


def _manglik_single(chart):
    g = chart["parashari"]["grahas"]
    mars, jup, moon = g["Mars"], g["Jupiter"], g["Moon"]
    h_lagna = mars["house"]
    h_moon = ((mars["sign"] - moon["sign"]) % 12) + 1
    active = (h_lagna in (1, 2, 4, 7, 8, 12)) or (h_moon in (1, 4, 7, 8, 12))
    if not active:
        return {"status": "No", "cancelled": False, "reason": "Mars is in a calm house"}
    if mars["sign"] in (0, 7, 9):
        return {"status": "Cancelled", "cancelled": True, "reason": f"Mars is strong in {mars['sign_name']} ({mars['dignity']})"}
    jup_sep = ((jup["sign"] - mars["sign"]) % 12) + 1
    if jup_sep in (1, 5, 7, 9):
        return {"status": "Cancelled", "cancelled": True, "reason": "Jupiter aspects or joins Mars, softening the intensity"}
    mild = (h_lagna == 2 and h_moon not in (1, 4, 7, 8, 12))
    return {"status": "Mild" if mild else "Yes", "cancelled": False, "reason": f"Mars in house {h_lagna} from rising sign"}


def _manglik_check(ca, cb):
    ma, mb = _manglik_single(ca), _manglik_single(cb)
    a_act = ma["status"] in ("Yes", "Mild")
    b_act = mb["status"] in ("Yes", "Mild")
    if a_act and b_act:
        return {"a": ma, "b": mb, "verdict": "Mutually Balanced", "cancelled": True,
                "note": "Both charts have active Mars placement — traditionally this cancels out and balances energy."}
    if not a_act and not b_act:
        return {"a": ma, "b": mb, "verdict": "Clear", "cancelled": False,
                "note": "No active Manglik (Kuja Dosha) friction on either side."}
    who = ca["profile"]["name"] if a_act else cb["profile"]["name"]
    other = cb["profile"]["name"] if a_act else ca["profile"]["name"]
    return {"a": ma, "b": mb, "verdict": "Note", "cancelled": False,
            "note": f"{who} has an active Mars drive placement while {other} doesn't — patience with temper and shared decisions helps."}


def _west_score(ca, cb):
    pa, pb = ca["hellenistic"]["ws_planets"], cb["hellenistic"]["ws_planets"]
    def el(lon):
        return ELEM_OF_SIGN[int(lon // 30) % 12]
    def ok(x, y):
        if x == y:
            return 90
        if {x, y} in ({"Fire", "Air"}, {"Earth", "Water"}):
            return 80
        if {x, y} in ({"Fire", "Water"}, {"Air", "Earth"}):
            return 42
        return 60
    sun = ok(el(pa["Sun"]["lon"]), el(pb["Sun"]["lon"]))
    moon = ok(el(pa["Moon"]["lon"]), el(pb["Moon"]["lon"]))
    cross = (ok(el(pa["Sun"]["lon"]), el(pb["Moon"]["lon"])) + ok(el(pa["Moon"]["lon"]), el(pb["Sun"]["lon"]))) / 2

    chem_bonus, stab_bonus, mind_bonus = 0, 0, 0
    highlights = []
    pairs = [
        ("Venus", "Mars", "chemistry", "Attraction & spark"),
        ("Mars", "Venus", "chemistry", "Attraction & spark"),
        ("Venus", "Venus", "chemistry", "Shared affection"),
        ("Sun", "Venus", "chemistry", "Warmth & appreciation"),
        ("Saturn", "Sun", "stability", "Long-term commitment"),
        ("Saturn", "Moon", "stability", "Emotional steadiness"),
        ("Jupiter", "Sun", "stability", "Growth & optimism"),
        ("Jupiter", "Moon", "stability", "Emotional generosity"),
        ("Mercury", "Mercury", "mind", "Easy communication"),
        ("Sun", "Mercury", "mind", "Mental understanding"),
    ]
    for p1, p2, kind, desc in pairs:
        if p1 not in pa or p2 not in pb:
            continue
        sep = _en.ang_sep(pa[p1]["lon"], pb[p2]["lon"])
        for aname, ang, pts in [("aligns with", 0, 8), ("flows with", 120, 7), ("sparks", 60, 5), ("clashes with", 90, -6), ("opposes", 180, -5)]:
            if abs(sep - ang) <= 6.0:
                if kind == "chemistry":
                    chem_bonus += pts
                elif kind == "stability":
                    stab_bonus += pts
                else:
                    mind_bonus += pts
                highlights.append(f"{p1} {aname} {p2} ({desc})")
                break

    return {"sun": sun, "moon": moon, "cross": cross,
            "chem_bonus": max(-12, min(16, chem_bonus)),
            "stab_bonus": max(-12, min(16, stab_bonus)),
            "mind_bonus": max(-10, min(14, mind_bonus)),
            "highlights": highlights[:4],
            "names": (SIGNS[int(pa["Sun"]["lon"] // 30) % 12], SIGNS[int(pb["Sun"]["lon"] // 30) % 12],
                      SIGNS[int(pa["Moon"]["lon"] // 30) % 12], SIGNS[int(pb["Moon"]["lon"] // 30) % 12])}


def _verdict(p):
    if p >= 82:
        return "Excellent match", "Rare natural harmony. Differences exist but the foundation is strong."
    if p >= 70:
        return "Strong match", "A comfortable, supportive pairing with a few things to work on."
    if p >= 58:
        return "Workable match", "Good potential if you communicate openly and respect each other's pace."
    if p >= 45:
        return "Mixed match", "Some real friction points. Awareness and patience matter a lot here."
    return "Challenging match", "Very different wiring. Possible, but it takes deliberate effort from both sides."


def _shared_days(ca, cb, relation="romantic", ref_date=None):
    start = _dt.date.fromisoformat(ref_date) if ref_date else _dt.date.today()
    cat = "love" if relation == "romantic" else ("career" if relation == "business" else "overall")
    rows = []
    for i in range(21):
        dt = start + _dt.timedelta(days=i)
        da, db = _day(ca, dt), _day(cb, dt)
        sa, sb = cat_score(da, cat), cat_score(db, cat)
        comb = round((sa + sb) / 2.0 - abs(sa - sb) * 0.2)
        bt = _best_time(da, cat)
        rows.append((comb, {
            "date": dt.isoformat(),
            "weekday": da["weekday"],
            "score": _clamp(comb, 10, 96),
            "a_score": sa,
            "b_score": sb,
            "best_time": f"{bt['window']} ({bt['planet']})",
            "avoid": da.get("rahu_kalam"),
        }))
    rows.sort(key=lambda x: -x[0])
    return [r[1] for r in rows[:5]]


def compatibility(ca, cb, relation="romantic", ref_date=None):
    if relation not in WEIGHTS:
        relation = "romantic"
    ak = ashtakoota(ca, cb)
    bz = _bazi_score(ca, cb)
    ws = _west_score(ca, cb)
    mg = _manglik_check(ca, cb)
    kua_same = (ca["supporting"]["kua_group"] == cb["supporting"]["kua_group"])
    T = {r["name"]: r["got"] / r["max"] * 100 for r in ak["table"]}

    areas = {
        "emotional": .45 * T["Bhakoot"] + .25 * T["Graha Maitri"] + .30 * ws["moon"],
        "mind": .35 * T["Graha Maitri"] + .25 * T["Gana"] + .20 * ws["sun"] + .20 * ws["cross"] + ws["mind_bonus"],
        "chemistry": .40 * T["Yoni"] + .30 * T["Tara"] + .15 * bz["day"][0] + .15 * ws["cross"] + ws["chem_bonus"],
        "stability": .30 * T["Nadi"] + .25 * T["Bhakoot"] + .25 * bz["year"][0] + .20 * bz["element"][0] + ws["stab_bonus"],
        "daily": .30 * (80 if kua_same else 55) + .30 * bz["element"][0] + .20 * T["Vashya"] + .20 * T["Varna"],
    }
    areas = {k: _clamp(v, 5, 98) for k, v in areas.items()}
    w = WEIGHTS[relation]
    overall = _clamp(sum(areas[k] * w[k] for k in areas), 5, 98)
    head, summ = _verdict(overall)

    def lvl(v):
        return "strong" if v >= 70 else ("okay" if v >= 52 else "needs care")
    notes = {
        "emotional": {
            "strong": "You feel safe with each other. Emotions flow in the same direction.",
            "okay": "You usually understand each other's feelings, with occasional mismatches in mood timing.",
            "needs care": "You may process feelings very differently. Say what you feel out loud instead of expecting the other to guess."}[lvl(areas["emotional"])],
        "mind": {
            "strong": "Easy conversations, similar thinking style, you tend to finish each other's ideas.",
            "okay": "You can talk well, but sometimes you look at the same thing from different angles.",
            "needs care": "Different thinking styles. Slow down, check you've understood each other, and avoid assumptions."}[lvl(areas["mind"])],
        "chemistry": {
            "strong": "Strong natural pull and good shared energy and timing.",
            "okay": "Decent spark that grows with shared time and effort.",
            "needs care": "Spark may be quiet or uneven. Build it through shared activities, not pressure."}[lvl(areas["chemistry"])],
        "stability": {
            "strong": "Good long-run foundations: values, family flow and staying power line up.",
            "okay": "Stable if you plan together and agree on the big things early.",
            "needs care": "Long-run planning needs real discussion: money, family and life direction."}[lvl(areas["stability"])],
        "daily": {
            "strong": "Everyday life together feels easy: habits, space and routines mesh well.",
            "okay": "Day-to-day life works with some compromise about routines.",
            "needs care": "Routines and personal space may clash. Agree on house rules early."}[lvl(areas["daily"])],
    }

    strengths = sorted(areas.items(), key=lambda kv: -kv[1])
    tips = [f"Your biggest strength together is {AREA_LABEL[strengths[0][0]].lower()}.",
            f"Pay most attention to {AREA_LABEL[strengths[-1][0]].lower()}."]
    flags = []
    if next(r for r in ak["table"] if r["name"] == "Nadi")["got"] == 0:
        flags.append("Both share the same Nadi (health-type). Traditional texts flag this; it is a caution, not a verdict.")
    if next(r for r in ak["table"] if r["name"] == "Bhakoot")["got"] == 0:
        flags.append("Moon signs sit in a tense position (Bhakoot). Watch money and family decisions together.")
    if bz["day"][0] <= 30:
        flags.append("Your inner-self animals clash in the Chinese system. Give each other space when tension rises.")
    if mg["verdict"] == "Note":
        flags.append(mg["note"])

    return {
        "relation": relation, "overall": overall, "headline": head, "summary": summ,
        "areas": [{"key": k, "label": AREA_LABEL[k], "score": v, "note": notes[k]} for k, v in areas.items()],
        "tips": tips, "flags": flags,
        "manglik": mg,
        "shared_days": _shared_days(ca, cb, relation, ref_date=ref_date),
        "systems": {
            "ashtakoota": {"score": ak["total"], "out_of": 36, "table": ak["table"],
                           "bhakoot_cancelled": ak["bhakoot_cancelled"],
                           "nadi_cancelled": ak["nadi_cancelled"],
                           "moons": [ak["a"]["nak_name"] + " / " + ak["a"]["sign_name"],
                                     ak["b"]["nak_name"] + " / " + ak["b"]["sign_name"]]},
            "bazi": {"day": bz["day"], "year": bz["year"], "element": bz["element"]},
            "western": ws, "kua": {"a": ca["supporting"]["kua_group"], "b": cb["supporting"]["kua_group"]},
        },
        "names": [ca["profile"]["name"], cb["profile"]["name"]],
        "confidence": [confidence(ca), confidence(cb)],
        "disclaimer": "Compatibility is guidance about tendencies, not a verdict on any relationship. Real people grow past any chart.",
    }


# ================================================================ Extra tools
import datetime as _dt
import horizons as _hz
import engine as _en


def _best_time(d, category):
    """Best planetary-hour window for a focus area that avoids the 'avoid' slot."""
    def _mins(w):
        try:
            a, b = (w or "").replace("-", "\u2013").split("\u2013")
            f = lambda t: int(t.strip()[:2]) * 60 + int(t.strip()[3:5])
            return f(a), f(b)
        except Exception:
            return None
    avoid = _mins(d.get("rahu_kalam"))
    for pref in HORA_PREF.get(category, HORA_PREF["overall"]):
        for h in d.get("horas", []):
            w = _mins(h.get("window"))
            if h.get("planet") == pref and not (avoid and w and w[0] < avoid[1] and avoid[0] < w[1]):
                return {"window": h["window"], "planet": pref}
    return {"window": d.get("abhijit_muhurta"), "planet": "Midday"}


PURPOSES = {
    "wedding": ("Wedding / engagement", "love"),
    "talk": ("Important conversation / proposal", "love"),
    "interview": ("Job interview / new job", "career"),
    "launch": ("Launch or publish something", "career"),
    "business": ("Start a business / sign a deal", "money"),
    "property": ("Buy property / housewarming", "money"),
    "vehicle": ("Buy a vehicle", "travel"),
    "travel": ("Start a journey", "travel"),
    "study": ("Start studying / exam", "study"),
    "health": ("Start treatment / fitness plan", "health"),
}


def _day(chart, date):
    return _hz._compute_single_day(chart, date)


def _eclipse_dates(start, days, tz):
    eclipses = set()
    months = {( (start + _dt.timedelta(days=i)).year, (start + _dt.timedelta(days=i)).month ) for i in range(days + 1)}
    for yr, mo in months:
        for _, jd in _hz._find_lunations_in_month(yr, mo, tz):
            sid = _en.calc_positions(jd, sidereal=True, include_outer=False)
            if _en.ang_sep(sid["Sun"]["lon"], sid["Rahu"]["lon"]) <= 15.0 or _en.ang_sep(sid["Sun"]["lon"], sid["Ketu"]["lon"]) <= 15.0:
                dt_s = _en.jd_to_date_str(jd, tz)
                base_d = _dt.date.fromisoformat(dt_s)
                for off in (-1, 0, 1):
                    eclipses.add((base_d + _dt.timedelta(days=off)).isoformat())
    return eclipses


def best_days(chart, purpose, start, days=30):
    if purpose not in PURPOSES:
        purpose = "business"
    label, cat = PURPOSES[purpose]
    days = max(7, min(int(days), 90))
    tz = chart["profile"]["tz"]
    auspicious_start = purpose in ("wedding", "business", "property", "vehicle", "travel", "launch", "talk")
    rikta_check = purpose in ("wedding", "business", "property", "vehicle")
    eclipses = _eclipse_dates(start, days, tz) if auspicious_start else set()

    rows = []
    for i in range(days):
        dt = start + _dt.timedelta(days=i)
        d = _day(chart, dt)
        s = cat_score(d, cat)
        cautions = []
        if auspicious_start:
            if dt.isoformat() in eclipses:
                s = _clamp(s - 22, 8, 95)
                cautions.append("Eclipse window")
            tnum = (d.get("panchanga") or {}).get("tithi_num")
            if tnum == 30:
                s = _clamp(s - 14, 8, 95)
                cautions.append("Amavasya (New Moon)")
            elif rikta_check and tnum in (4, 9, 14, 19, 24, 29):
                s = _clamp(s - 8, 8, 95)
                cautions.append("Rikta tithi")
        rows.append((s, dt, d, cautions))

    top = sorted(rows, key=lambda r: -r[0])[:8]
    low = sorted(rows, key=lambda r: r[0])[:3]

    def pack(r):
        s, dt, d, cautions = r
        bt = _best_time(d, cat)
        reasons = []
        br = d.get("score_breakdown") or {}
        if br.get("tarabala", 0) > 0:
            reasons.append("friendly birth star")
        if br.get("chandrabala", 0) > 0:
            reasons.append("supportive Moon")
        if br.get("bazi", 0) > 0:
            reasons.append("matching element")
        if not cautions and auspicious_start:
            reasons.append("clear of eclipses")
        why_txt = f"{', '.join(reasons[:2]).capitalize()} + {bt['planet']} hour" if reasons else f"{bt['planet']} hour"
        return {"date": dt.isoformat(), "weekday": d["weekday"], "score": s, "time": bt["window"],
                "planet": bt["planet"], "avoid": d.get("rahu_kalam"), "moon_sign": d.get("moon_sign"),
                "headline": _tier(s)[0], "why": why_txt, "caution": ", ".join(cautions)}

    return {"purpose": purpose, "label": label, "category": CAT_LABEL[cat], "start": start.isoformat(),
            "days": days, "best": [pack(r) for r in sorted(top, key=lambda r: r[1])],
            "avoid": [pack(r) for r in sorted(low, key=lambda r: r[1])],
            "average": round(sum(r[0] for r in rows) / len(rows))}


def plan(chart, start, days=14, category="overall"):
    days = max(1, min(int(days), 31))
    out = []
    for i in range(days):
        dt = start + _dt.timedelta(days=i)
        d = _day(chart, dt)
        s = cat_score(d, category)
        bt = _best_time(d, category)
        out.append({"date": dt.isoformat(), "weekday": d["weekday"], "score": s, "headline": _tier(s)[0],
                    "time": bt["window"], "planet": bt["planet"], "avoid": d.get("rahu_kalam")})
    return {"category": CAT_LABEL.get(category, "Overall"), "days": out}


def group_matrix(charts, relation="friend"):
    n = len(charts)
    names = [c["profile"]["name"] for c in charts]
    mat = [[None] * n for _ in range(n)]
    pairs = []
    for i in range(n):
        for j in range(i + 1, n):
            m = compatibility(charts[i], charts[j], relation)
            mat[i][j] = mat[j][i] = m["overall"]
            pairs.append({"a": names[i], "b": names[j], "score": m["overall"], "headline": m["headline"]})
    pairs.sort(key=lambda p: -p["score"])
    avg = [round(sum(v for v in row if v is not None) / max(1, n - 1)) for row in mat]
    return {"names": names, "matrix": mat, "pairs": pairs, "best": pairs[0] if pairs else None,
            "toughest": pairs[-1] if pairs else None,
            "most_compatible_overall": names[max(range(n), key=lambda i: avg[i])],
            "averages": avg, "relation": relation}


def timeline(chart, events):
    rows, counts = [], {}
    for ev in events[:30]:
        info = _en.analyze_date(chart, ev["date"])
        v = info["vimshottari"]
        da = ((info.get("bazi") or {}).get("da_yun") or {})
        da_txt = (da.get("pillar") or {}).get("py") if isinstance(da, dict) else None
        h = info.get("hellenistic") or {}
        rows.append({"date": ev["date"], "title": ev["title"], "kind": ev.get("kind", "neutral"),
                     "chapter": f"{v['md']}-{v['ad']}-{v['pd']}", "major": v["md"],
                     "wind": da_txt, "spotlight": h.get("profection_house")})
        key = (v["md"], ev.get("kind", "neutral"))
        counts[key] = counts.get(key, 0) + 1
    insights = []
    by_md = {}
    for r in rows:
        by_md.setdefault(r["major"], []).append(r)
    for md, lst in sorted(by_md.items(), key=lambda kv: -len(kv[1])):
        if len(lst) >= 2:
            kinds = {}
            for r in lst:
                kinds[r["kind"]] = kinds.get(r["kind"], 0) + 1
            top = max(kinds, key=kinds.get)
            insights.append(f"{len(lst)} of your {len(rows)} events happened during your {md} chapter, mostly {top} ones.")
    if not insights and rows:
        insights.append("Add more events (5 or more) to see patterns across your life chapters.")
    return {"events": rows, "insights": insights[:4]}


EKA = "Ekadashi"
def calendar(chart, year, month):
    m = _hz._compute_monthly(chart, year, month)
    ev = []
    for l in m["lunations"]:
        d = l["datetime"][:10]
        if l.get("eclipse_window"):
            ev.append({"date": d, "label": f"{l['kind']} + eclipse window", "tone": "red",
                       "meaning": "Eclipse season. Traditionally a time to stay calm, avoid launching things, and reflect."})
        elif l["kind"] == "Full Moon":
            ev.append({"date": d, "label": "Full Moon", "tone": "yellow",
                       "meaning": "Energy and emotions run high. Good for completing things and celebrating; avoid arguments."})
        else:
            ev.append({"date": d, "label": "New Moon", "tone": "blue",
                       "meaning": "A reset point. Good for quietly setting intentions and starting small."})
    for r in m["daily_scores"]:
        t = r.get("tithi", "")
        if EKA in t:
            ev.append({"date": r["date"], "label": t, "tone": "green",
                       "meaning": "Traditional day for light eating, prayer or reflection and a calmer mind."})
        elif "Purnima" in t and not any(e["date"] == r["date"] for e in ev):
            ev.append({"date": r["date"], "label": "Purnima", "tone": "yellow", "meaning": "Full-Moon day in the Hindu calendar."})
        elif "Amavasya" in t and not any(e["date"] == r["date"] for e in ev):
            ev.append({"date": r["date"], "label": "Amavasya", "tone": "blue", "meaning": "No-Moon day in the Hindu calendar. Quiet, inward energy."})
    ev.sort(key=lambda e: e["date"])
    ds = sorted(m["daily_scores"], key=lambda r: -r["score"])
    return {"year": year, "month": month, "label": m.get("month_label"), "events": ev,
            "best_days": [{"date": r["date"], "weekday": r["weekday"], "score": r["score"]} for r in ds[:5]],
            "tough_days": [{"date": r["date"], "weekday": r["weekday"], "score": r["score"]} for r in ds[-3:]],
            "days": [{"date": r["date"], "day": r["day"], "score": r["score"]} for r in m["daily_scores"]],
            "first_weekday": m.get("first_weekday", 0), "average": m.get("avg_score")}


ELEM_HABIT = {
    "Wood": "Add green plants and spend time outdoors; morning walks help you.",
    "Fire": "Bring in warm light and colour (red, orange); stay socially active.",
    "Earth": "Ground yourself: regular meals, sleep and routines; earthy yellow and brown tones help.",
    "Metal": "Declutter your space; keep it clean and organised; white or metallic touches help.",
    "Water": "Prioritise rest and hydration; calm blue or black tones and quiet time help.",
}
LORD_HABIT = {
    "Sun": "Start the day with sunlight and take one confident action.",
    "Moon": "Protect your sleep and mood; evening calm is your best reset.",
    "Mars": "Burn energy with exercise before tackling difficult talks.",
    "Mercury": "Write, plan or learn something small. Mercury favours clear thinking.",
    "Jupiter": "Practise gratitude and help someone. Jupiter rewards generosity.",
    "Venus": "Spend quality time with someone you like or do something creative.",
    "Saturn": "Do the disciplined, unglamorous task you've been avoiding.",
}
AREA_HABIT = {
    "love": "Send one kind message before any serious talk.",
    "money": "Review spending for 10 minutes; skip impulse purchases today.",
    "career": "Pick one top task and finish it before checking messages.",
    "health": "Drink more water and take a 10-minute walk.",
    "travel": "Double-check bookings and keep extra time before trips.",
    "study": "Study in 25-minute blocks with short breaks.",
}


def habits(chart, d, areas):
    ug = (chart.get("bazi") or {}).get("useful_gods") or []
    weak = min(areas, key=areas.get)
    out = [LORD_HABIT.get(d.get("vara_lord"), LORD_HABIT["Sun"]), AREA_HABIT.get(weak, "")]
    for g in ug[:1]:
        for el, tip in ELEM_HABIT.items():
            if el.lower() in str(g).lower():
                out.append(tip)
    return [x for x in out if x]


def confidence(chart):
    p = chart["profile"]
    prec = p.get("birth_precision", "exact")
    notes, level = [], "High"
    if prec in ("approx_1h", "unknown"):
        level = "Moon-First Safe Mode"
        notes.append("Birth time is approximate/unknown, so Vidyut automatically shifts weight to your Moon Chart, Nakshatra, Dasha, and BaZi while excluding fragile Rising/KP cusps.")
    elif prec == "approx_15m":
        level = "Moderate (±15m)"
        notes.append("Birth time is within ±15 min, so Lagna and Moon perspectives are blended and KP sub-lords are softened.")
    elif p["time"] == "12:00:00":
        level = "Approximate"
        notes.append("Birth time is exactly 12:00. If that's a guess, switch Birth-Time Accuracy to Approximate/Unknown in Edit Profile for Moon-First Safe Mode.")
    la = chart["parashari"]["lagna"]["lon"] % 30
    if prec == "exact" and (la < 1 or la > 29):
        level = "Approximate"
        notes.append("Your rising sign is within 1 degree of a sign boundary, so a few minutes of birth-time error could change it.")
    mo = chart["parashari"]["grahas"]["Moon"]["lon"] % 30
    if mo < 0.5 or mo > 29.5:
        notes.append("Your Moon is very close to a sign boundary; Moon-sign results depend on exact birth time.")
        if level == "High":
            level = "Approximate"
    if not notes:
        notes.append("Birth details look precise, so full Lagna, Dasha, and KP results are active.")
    return {"level": level, "notes": notes}


TOPIC_CFG = {
    "career": ("Career & Work", [10, 6, 1], "Amatyakaraka (AmK)",
               ["Pick one high-value skill or deliverable and finish it before noon.",
                "Use your best decision style rather than rushing under peer pressure.",
                "Watch your strongest upcoming month on the wave for pitches or role shifts."]),
    "love": ("Love & Marriage", [7, 5, 11], "Darakaraka (DK)",
             ["Say what you feel directly instead of expecting your partner to guess.",
              "Plan quality conversations during your shared high-luck days.",
              "Notice your emotional rhythm and avoid big relationship talks when tired."]),
    "money": ("Money & Wealth", [2, 11, 9], "Amatyakaraka (AmK)",
              ["Review recurring expenses weekly and protect savings before new risks.",
               "Lean into your balancing elements and supportive work hours for negotiations.",
               "Avoid impulsive purchases or deals during Static Drift hours."]),
    "health": ("Health & Energy", [1, 6, 8], "Atmakaraka (AK)",
               ["Match your daily workload to your energy wave: push on green days, rest on low days.",
                "Protect sleep consistency and hydration, especially during Recharge Mode days.",
                "Use morning movement to clear restlessness before intense mental work."]),
    "study": ("Study & Skill Growth", [5, 4, 9], "Atmakaraka (AK)",
              ["Study in focused 25-minute blocks during Dawn Focus or Mercury hours.",
               "Teach or summarize what you learn to lock it in.",
               "Use high-charge days for exams, interviews, and presentations."]),
    "relocation": ("Home, Travel & Relocation", [4, 9, 12], "Atmakaraka (AK)",
                   ["Face or arrange your desk toward one of your favourable Kua directions.",
                    "Book major trips on clear, high-luck travel days away from eclipse windows.",
                    "Keep home routines calm and clutter-free to recharge faster."]),
}


def topic_deep_dive(chart, hor, topic="career"):
    if topic not in TOPIC_CFG:
        topic = "career"
    label, houses, karaka_key, actions = TOPIC_CFG[topic]
    para = chart["parashari"]
    bz = chart["bazi"]
    hd = chart["human_design"]
    sup = chart["supporting"]
    y = hor["yearly"]
    m = hor["monthly"]

    sav_vals = [para["sav_by_house"][h] for h in houses]
    avg_sav = sum(sav_vals) / len(sav_vals)
    pls = [f"{p} ({g['dignity']})" for p, g in para["grahas"].items() if g["house"] in houses]
    dig_bonus = sum(6 if "Exalted" in x or "Own" in x else (-4 if "Debilitated" in x else 1) for x in pls)
    strength = _clamp(50 + (avg_sav - 27) * 3.0 + dig_bonus, 25, 95)

    karaka = (para["jaimini"]["chara_karakas"].get(karaka_key) or {}).get("planet", "Sun")
    mv = m["vimshottari_start"]
    spotlight_h = y["hellenistic_bday"]["profection_house"]
    in_spotlight = spotlight_h in houses

    wiring = [
        f"Your primary sky zones for {label.lower()} average {avg_sav:.0f} battery points (28+ is strong)" +
        (f", with {', '.join(pls[:3])} active there." if pls else "."),
        f"Your key driver planet here is {karaka}, and your {bz['day_master']} element stays balanced with {', '.join(bz['useful_gods'][:2])}.",
        f"You operate best as a {hd['type']} making choices via {hd['authority']}.",
    ]
    if topic == "relocation":
        wiring.append(f"Your best compass directions are {', '.join(sup['favorable_directions'])}.")

    cycle_status = "Active Spotlight" if in_spotlight else "Steady Build"
    right_now = (
        f"You are in the {mv['md']}-{mv['ad']}-{mv['pd']} life chapter, with {y['bazi']['da_yun']} as your 10-year wind. "
        f"{y['year']} spotlights Sector {spotlight_h} ({cycle_status} for {label.lower()})."
    )

    curve = sorted(y.get("monthly_curve") or [], key=lambda x: -x["score"])[:3]
    top_months = [f"{pt['month']} ({pt['score']}/100)" for pt in curve]
    summary = (
        f"Your {label.lower()} foundation scores {strength}/100 ({'strong' if strength >= 70 else 'steady' if strength >= 52 else 'needs care'}), "
        f"and {y['year']} is a {cycle_status.lower()} year for it."
    )

    return {
        "topic": topic,
        "label": label,
        "strength_score": strength,
        "status": cycle_status,
        "summary": summary,
        "wiring": wiring,
        "right_now": right_now,
        "top_months": top_months,
        "actions": actions,
        "confidence": confidence(chart),
    }
