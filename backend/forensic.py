#!/usr/bin/env python3
"""Vidyut Deep Forensic Proof Engine (Universal Classical Jyotish + BNN + Drekkana/64th D9).

Derives specific body-zone + physical-cause/material signatures (e.g. head + metal/iron,
face + heat/burn) and exact Month Year Mars + Pratyantardasha + Node/Saturn trigger
windows from childhood (Age 1+) to present — strictly from universal planetary rules.
"""
import datetime
import swisseph as swe

import engine
import astro_deep
import guide

BODY_PARTS = {
    1: ("Head, forehead, or skull", "head/forehead"),
    2: ("Face, chin, teeth, or right eye", "face/eye"),
    3: ("Shoulders, collarbone, arms, or hands", "arm/shoulder"),
    4: ("Chest, ribs, or upper torso", "chest/ribs"),
    5: ("Upper stomach or upper back", "stomach/back"),
    6: ("Lower abdomen, digestion, or skin", "abdomen/skin"),
    7: ("Lower back or pelvis", "lower back"),
    8: ("Deep surgery, hidden trauma, or sudden shock", "surgery/trauma"),
    9: ("Hips or thighs", "hip/thigh"),
    10: ("Knees, joints, or bones", "knee/joint"),
    11: ("Shins, calves, or ankles", "ankle/shin"),
    12: ("Feet, toes, left eye, or hospital stay", "foot/left eye"),
}

AGNI_NAKS = {"Krittika", "Bharani", "Ardra", "Ashlesha", "Mula", "Purva Phalguni", "Purva Bhadrapada"}
FIRE_SIGNS = {0, 4, 8}

MRITYU_BHAGA = {
    "Sun": [20, 9, 12, 6, 8, 24, 16, 17, 22, 2, 3, 23],
    "Moon": [26, 12, 13, 25, 24, 11, 26, 14, 13, 25, 5, 12],
    "Mars": [19, 28, 25, 23, 29, 28, 14, 21, 2, 15, 11, 6],
    "Mercury": [15, 14, 13, 12, 8, 18, 20, 10, 21, 22, 7, 5],
    "Jupiter": [19, 29, 12, 27, 6, 4, 13, 10, 17, 11, 15, 28],
    "Venus": [28, 15, 11, 17, 10, 13, 4, 6, 27, 12, 29, 19],
    "Saturn": [10, 4, 7, 9, 12, 16, 3, 18, 28, 14, 13, 15],
}

_FORENSIC_SKY_CACHE = {}


def _forensic_month_sky(year, month):
    key = (int(year), int(month))
    if key in _FORENSIC_SKY_CACHE:
        return _FORENSIC_SKY_CACHE[key]
    jd = swe.julday(year, month, 15, 12.0, swe.GREG_CAL)
    sid = engine.calc_positions(jd, sidereal=True, mode=swe.SIDM_LAHIRI, include_outer=False, use_true_node=False)
    res = {p: sid[p] for p in ("Mars", "Saturn", "Jupiter", "Rahu", "Ketu", "Sun")}
    if len(_FORENSIC_SKY_CACHE) >= 4096:
        _FORENSIC_SKY_CACHE.clear()
    _FORENSIC_SKY_CACHE[key] = res
    return res


def drekkana_sign(lon):
    s = engine.sign_of(lon)
    part = int((engine.norm360(lon) % 30.0) // 10.0)
    return (s + part * 4) % 12


def khara_info(para):
    khara_s = drekkana_sign((para["lagna"]["lon"] + 210.0) % 360.0)
    return khara_s, engine.SIGN_LORD[khara_s]


def nav64_info(para):
    nav64_lag = (para["d9_lagna_sign"] + 3) % 12
    nav64_moon = (para["grahas"]["Moon"]["d9_sign"] + 3) % 12
    return nav64_lag, nav64_moon


def _bnn_locks(para):
    grahas = para["grahas"]
    tri_names = {0: "Fire", 1: "Earth", 2: "Air", 3: "Water"}
    locks = []
    plist = list(engine.PLANETS_9)
    for i in range(len(plist)):
        for j in range(i + 1, len(plist)):
            p1, p2 = plist[i], plist[j]
            g1, g2 = grahas[p1], grahas[p2]
            if g1["sign"] % 4 == g2["sign"] % 4:
                gap = abs(g1["deg_in_sign"] - g2["deg_in_sign"])
                if gap <= 6.0:
                    locks.append({
                        "planets": f"{p1}–{p2}",
                        "p1": p1,
                        "p2": p2,
                        "element": tri_names[g1["sign"] % 4],
                        "deg_gap": round(gap, 2),
                        "tight": gap <= 2.5,
                        "plain": f"{p1} ({g1['sign_name']} {g1['deg_in_sign']:.1f}°) locks with {p2} ({g2['sign_name']} {g2['deg_in_sign']:.1f}°) within {gap:.2f}° in {tri_names[g1['sign'] % 4]} Trikona.",
                    })
    locks.sort(key=lambda x: x["deg_gap"])
    return locks


def _infer_cause(afflictors, sign_idx, nak_name):
    aff = set(afflictors)
    if ("Sun" in aff and "Mars" in aff) or (("Mars" in aff or "Sun" in aff) and (sign_idx in FIRE_SIGNS or nak_name in AGNI_NAKS) and ("Ketu" in aff or "Rahu" in aff or "Sun" in aff)):
        return ("Heat, fire, hot liquid, or burn mark",
                "Fire-element & Mars/Sun affliction points to burns, scalding heat, fever flare-ups, or sharp heat scars.")
    if "Saturn" in aff and ("Mars" in aff or "Rahu" in aff):
        return ("Metal / iron object, hard edge, or blunt impact",
                "Saturn (iron/hard surfaces) combined with Mars/Rahu points to a sharp knock, metal/iron impact, or fall against a hard edge.")
    if "Mars" in aff and "Ketu" in aff:
        return ("Sharp cut, blade/metal edge, or stitches/scar",
                "Mars + Ketu indicates a sudden clean cut, sharp metal/pointed object, or a small lasting mark.")
    if "Rahu" in aff and ("Mars" in aff or "Saturn" in aff):
        return ("Sudden impact, vehicle jolt, or unexpected shock",
                "Rahu paired with Mars/Saturn points to abrupt accidents, vehicle bumps, or sudden external jolts.")
    if "Mars" in aff:
        return ("Sharp edge, collision, sports hit, or heat/cut",
                "Mars affliction points to fast impacts, sharp cuts, sports knocks, or heat/inflammation.")
    if "Saturn" in aff:
        return ("Fall, bone/joint knock, or heavy iron/stone impact",
                "Saturn affliction points to hard surfaces, blunt impact, falls, or bone/joint strain.")
    if "Ketu" in aff:
        return ("Sudden cut, small scar, or hidden flare-up",
                "Ketu points to abrupt unseen scrapes, sharp objects, or tricky-to-spot flare-ups.")
    return ("Heat, strain, or sudden physical shock",
            "Combined 6th/8th house pressure pointing to temporary physical stress or sharp mishaps.")


def detect_forensic_signatures(chart):
    para = chart["parashari"]
    grahas = para["grahas"]
    fr = astro_deep.functional_roles(chart)
    prec = chart["profile"].get("birth_precision", "exact")
    moon_first = prec in ("approx_1h", "unknown")
    base_sign = grahas["Moon"]["sign"] if moon_first else para["lagna"]["sign"]

    l6 = engine.SIGN_LORD[(base_sign + 5) % 12]
    l8 = engine.SIGN_LORD[(base_sign + 7) % 12]
    l12 = engine.SIGN_LORD[(base_sign + 11) % 12]
    khara_s, khara_lord = khara_info(para)
    nav64_lag, nav64_moon = nav64_info(para)
    locks = _bnn_locks(para)

    mrityu_planets = []
    for p, degs in MRITYU_BHAGA.items():
        g = grahas[p]
        if abs(g["deg_in_sign"] - degs[g["sign"]]) <= 1.2:
            mrityu_planets.append(p)

    # Score candidate body houses (1, 2, 3, 4, 6, 10, 12)
    malefics = {"Mars", "Saturn", "Rahu", "Ketu", "Sun", l6, l8, khara_lord}
    candidates = []
    for h in (1, 2, 3, 4, 6, 10, 12):
        h_sign = (base_sign + h - 1) % 12
        sc = 0
        afflictors = []
        evidence = []
        anchor_lons = []

        for p, g in grahas.items():
            p_h = ((g["sign"] - base_sign) % 12) + 1
            if p_h == h and p in malefics:
                wt = 14 if p in ("Mars", "Saturn", "Rahu", "Ketu") else 9
                if g["dignity"] in ("Enemy", "Debilitated") or g.get("combust"):
                    wt += 6
                if g.get("retro") and p in ("Mars", "Saturn"):
                    wt += 4
                if p in mrityu_planets:
                    wt += 6
                sc += wt
                afflictors.append(p)
                anchor_lons.append(g["lon"])
                evidence.append(f"{p} sits directly in House {h} ({g['sign_name']}, {g['dignity']})")
            elif p_h != h and p in ("Mars", "Saturn", "Rahu", "Ketu", l8, l6):
                if h in engine.vedic_aspected_houses(p, p_h):
                    sc += 8 if p in ("Mars", "Saturn", "Rahu", "Ketu") else 5
                    afflictors.append(p)
                    evidence.append(f"{p} (House {p_h}) casts direct aspect onto House {h}")

        # BNN Trikona locks connecting any occupant of house h with malefics
        occ_h = [p for p, g in grahas.items() if ((g["sign"] - base_sign) % 12) + 1 == h]
        for lk in locks:
            if (lk["p1"] in occ_h and lk["p2"] in malefics) or (lk["p2"] in occ_h and lk["p1"] in malefics):
                sc += 14 if lk["tight"] else 8
                other = lk["p2"] if lk["p1"] in occ_h else lk["p1"]
                afflictors.append(other)
                evidence.append(f"BNN degree lock ({lk['deg_gap']}°): {lk['planets']}")

        if h_sign in (nav64_lag, nav64_moon, khara_s):
            sc += 8
            evidence.append(f"House {h} aligns with sensitive 64th Navamsha / 22nd Drekkana")
        if h == 1 and h_sign in (0, 3):  # Aries (Kaal Purush head) or Cancer with Saturn/Mars
            sc += 4

        if sc >= 16 and afflictors:
            dom_p = afflictors[0]
            nak_name = grahas[dom_p]["nakshatra"]
            cause_short, cause_detail = _infer_cause(afflictors, h_sign, nak_name)
            body_full, body_short = BODY_PARTS[h]
            candidates.append({
                "house": h,
                "sign": h_sign,
                "sign_name": engine.SIGNS[h_sign],
                "body_area": body_full,
                "body_short": body_short,
                "cause_short": cause_short,
                "cause_detail": cause_detail,
                "score": sc,
                "afflictors": list(dict.fromkeys(afflictors)),
                "anchor_lons": anchor_lons or [para["lagna"]["lon"]],
                "evidence": evidence[:4],
            })

    candidates.sort(key=lambda x: -x["score"])
    primary_phys = candidates[0] if candidates else {
        "house": 1, "sign": base_sign, "sign_name": engine.SIGNS[base_sign],
        "body_area": BODY_PARTS[1][0], "body_short": BODY_PARTS[1][1],
        "cause_short": "Physical strain or sudden impact",
        "cause_detail": "General 1st/6th/8th house sensitivity during Mars-Saturn transits.",
        "score": 16, "afflictors": ["Saturn", "Mars"], "anchor_lons": [para["lagna"]["lon"]],
        "evidence": ["Baseline Lagna/Moon sensitivity"],
    }

    # Childhood home & standout life-shaping locks
    h4_occ = [p for p, g in grahas.items() if g["house"] == 4]
    moon_g = grahas["Moon"]
    childhood_imprint = (
        f"Moon in {moon_g['sign_name']} (House {moon_g['house']}, {moon_g['nakshatra']})"
        + (f" with {', '.join(h4_occ)} in House 4" if h4_occ else "")
        + " shaped your early emotional instincts and home environment."
    )

    extra_marks = [
        {"title": "Childhood Home & Emotional Imprint", "detail": childhood_imprint}
    ]
    if locks:
        extra_marks.append({"title": f"Tightest BNN Degree Lock ({locks[0]['planets']})", "detail": locks[0]["plain"]})

    return {
        "precision_mode": "moon_first" if moon_first else ("blended" if prec == "approx_15m" else "exact"),
        "primary_physical": primary_phys,
        "secondary_physical": candidates[1] if len(candidates) > 1 else None,
        "extra_marks": extra_marks,
        "bnn_locks": locks[:5],
        "technical_markers": {
            "khara_sign": engine.SIGNS[khara_s],
            "khara_lord": khara_lord,
            "nav64_lagna": engine.SIGNS[nav64_lag],
            "nav64_moon": engine.SIGNS[nav64_moon],
            "mrityu_planets": mrityu_planets,
        },
        "l6": l6, "l8": l8, "l12": l12, "khara_lord": khara_lord,
    }


def forensic_scan(chart, ref_date=None):
    """Scan Age 1 to present for exact Month Year physical/forensic convergence windows."""
    ref_dt = datetime.date.fromisoformat(ref_date) if ref_date else datetime.date.today()
    para = chart["parashari"]
    tz = chart["profile"]["tz"]
    by = int(chart["profile"]["dob"].split("-")[0])
    sigs = detect_forensic_signatures(chart)
    prim = sigs["primary_physical"]

    target_sign = prim["sign"]
    anchor_lons = prim["anchor_lons"]
    trig_planets = set(prim["afflictors"]) | {sigs["l6"], sigs["l8"], sigs["khara_lord"], "Mars", "Saturn", "Rahu", "Ketu"}
    moon_sign = para["grahas"]["Moon"]["sign"]

    raw_hits = []
    cur_y, cur_m = by + 1, 1
    end_dt = ref_dt - datetime.timedelta(days=15)
    while datetime.date(cur_y, cur_m, 15) <= end_dt:
        jd = swe.julday(cur_y, cur_m, 15, 12.0 - tz, swe.GREG_CAL)
        vim = engine.active_vimshottari(para, jd, tz)
        sky = _forensic_month_sky(cur_y, cur_m)

        # 1. Fast Trigger: Mars (~45-day sign/degree window)
        mars_s = sky["Mars"]["sign"]
        mars_in = (mars_s == target_sign)
        mars_asp = (target_sign in engine.vedic_aspects("Mars", mars_s))
        mars_anchor = any(engine.ang_sep(sky["Mars"]["lon"], alon) <= 8.5 for alon in anchor_lons)
        fast_pts = (22 if mars_in else (12 if mars_asp else 0)) + (18 if mars_anchor else 0)

        # 2. Dasha Trigger: AD + PD (narrows to 1-3 months)
        dasha_pts = (16 if vim["ad"] in trig_planets else 0) + (14 if vim["pd"] in trig_planets else 0) + (8 if vim["md"] in trig_planets else 0)

        # 3. Slow Trigger: Saturn / Rahu / Ketu
        slow_pts = 0
        slow_notes = []
        for sp in ("Saturn", "Rahu", "Ketu"):
            ss = sky[sp]["sign"]
            if ss == target_sign or ss == (target_sign + 6) % 12 or ss == moon_sign:
                slow_pts += 12
                slow_notes.append(f"{sp} in {sky[sp]['sign_name']}")

        if fast_pts >= 18 and (vim["ad"] in trig_planets or vim["pd"] in trig_planets):
            total = min(96, max(55, 34 + fast_pts + dasha_pts + min(20, slow_pts)))
            dt_obj = datetime.date(cur_y, cur_m, 15)
            chp = f"{vim['md']}-{vim['ad']}-{vim['pd']}"
            why = f"Mars in {sky['Mars']['sign_name']} triggered your {prim['body_short']} zone during {chp}" + (f" ({', '.join(slow_notes[:2])})." if slow_notes else ".")
            raw_hits.append({
                "id": f"for-{cur_y:04d}-{cur_m:02d}",
                "idx": (cur_y - by) * 12 + cur_m,
                "month_year": dt_obj.strftime("%b %Y"),
                "iso_month": f"{cur_y:04d}-{cur_m:02d}",
                "age": cur_y - by,
                "body_area": prim["body_area"],
                "likely_cause": prim["cause_short"],
                "chapter": chp,
                "score": total,
                "why_exact_month": why,
                "signals": [
                    f"Mars transiting {sky['Mars']['sign_name']} ({'direct hit' if mars_in else 'aspect/degree lock'})",
                    f"Active Dasha: {chp}",
                ] + slow_notes[:2],
            })
        cur_m += 1
        if cur_m > 12:
            cur_m = 1
            cur_y += 1

    # Deduplicate adjacent months (keep peak within +-4 months)
    raw_hits.sort(key=lambda x: (-x["score"], x["idx"]))
    picked = []
    for h in raw_hits:
        if any(abs(h["idx"] - p["idx"]) <= 4 for p in picked):
            continue
        picked.append(h)

    childhood = [h for h in picked if 1 <= h["age"] <= 12][:3]
    youth_adult = [h for h in picked if h["age"] >= 13][:3]
    for h in childhood + youth_adult:
        h.pop("idx", None)

    return {
        "precision_mode": sigs["precision_mode"],
        "confidence": guide.confidence(chart),
        "primary_physical": {
            "body_area": prim["body_area"],
            "likely_cause": prim["cause_short"],
            "cause_detail": prim["cause_detail"],
            "evidence": prim["evidence"],
            "afflictors": prim["afflictors"],
        },
        "childhood_windows": childhood,
        "youth_adult_windows": youth_adult,
        "extra_marks": sigs["extra_marks"],
        "bnn_locks": sigs["bnn_locks"],
        "technical_markers": sigs["technical_markers"],
        "honest_note": "Forensic Proof combines classical 1st/6th/8th/Khara/64th-Navamsha markers with BNN degree locks and Mars + Pratyantardasha triggers. Exact Month-Year windows narrow down when physical/accident-prone energy peaked.",
    }
