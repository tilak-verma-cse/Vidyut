#!/usr/bin/env python3
"""Vidyut Trust, Proof, Family & Decision Engine.

Zero generic age-guessing: all past-event windows, blind reverse date checks,
and birth-time rectifications are computed strictly from Swiss Ephemeris
positions + multi-system convergence (Vedic Dasha & KP, Slow Transits &
Eclipses, Chinese BaZi & Shen Sha, and Hellenistic Profections / ZR).
"""
import datetime
import math
import swisseph as swe

import engine
import guide
import horizons
import astro_deep

PROOF_CATS = {
    "twist": "Sudden Turning Points / Plot Twists",
    "stress": "Heavy Stress, Burnout & Pressure",
    "win": "Breakthroughs, Wins & Momentum Spikes",
    "love": "Love, Heartbreak & Relationship Shifts",
    "move": "Moves, Relocation & Home Shifts",
    "career": "Career Pivots & Money Swings",
    "health": "Health, Energy Dips & Mental Fog",
}

CAT_KP_HOUSES = {
    "twist": {1, 8, 9, 12},
    "stress": {6, 8, 12},
    "win": {2, 5, 9, 10, 11},
    "love": {5, 7, 11},
    "move": {3, 4, 9, 12},
    "career": {2, 6, 10, 11},
    "health": {1, 6, 8, 12},
}

PEACH_BLOSSOM = {2: 3, 6: 3, 10: 3, 8: 9, 0: 9, 4: 9, 5: 6, 9: 6, 1: 6, 11: 0, 3: 0, 7: 0}
TRAVELING_HORSE = {2: 8, 6: 8, 10: 8, 8: 2, 0: 2, 4: 2, 5: 11, 9: 11, 1: 11, 11: 5, 3: 5, 7: 5}

_MONTH_SKY_CACHE = {}
_ECLIPSE_YEAR_CACHE = {}


STATION_THRESH = {"Saturn": 0.025, "Jupiter": 0.045, "Mars": 0.14, "Uranus": 0.015, "Pluto": 0.01}


def _month_sky(year, month):
    key = (int(year), int(month))
    if key in _MONTH_SKY_CACHE:
        return _MONTH_SKY_CACHE[key]
    jd = swe.julday(year, month, 15, 12.0, swe.GREG_CAL)
    sid = engine.calc_positions(jd, sidereal=True, mode=swe.SIDM_LAHIRI, include_outer=False, use_true_node=False)
    trp = engine.calc_positions(jd, sidereal=False, include_outer=True, use_true_node=True)
    stations = set()
    for p in ("Saturn", "Jupiter", "Mars"):
        if abs(sid[p]["speed"]) < STATION_THRESH[p]:
            stations.add(("sid", p))
    for p in ("Uranus", "Pluto"):
        if abs(trp[p]["speed"]) < STATION_THRESH[p]:
            stations.add(("trp", p))
    res = {
        "jd": jd,
        "sid": {p: sid[p] for p in ("Saturn", "Jupiter", "Rahu", "Ketu", "Mars")},
        "trp": {p: trp[p] for p in ("Saturn", "Jupiter", "Uranus", "Pluto")},
        "stations": stations,
    }
    if len(_MONTH_SKY_CACHE) >= 4096:
        _MONTH_SKY_CACHE.clear()
    _MONTH_SKY_CACHE[key] = res
    return res


def _eclipses_in_year(year):
    year = int(year)
    if year in _ECLIPSE_YEAR_CACHE:
        return _ECLIPSE_YEAR_CACHE[year]
    raw = guide._eclipse_dates(datetime.date(year, 1, 1), 366, 0.0)
    out = []
    for ds in sorted(raw):
        y, m, d = [int(x) for x in ds.split("-")]
        jd = swe.julday(y, m, d, 12.0, swe.GREG_CAL)
        sid = engine.calc_positions(jd, sidereal=True, mode=swe.SIDM_LAHIRI, include_outer=False, use_true_node=False)
        out.append({"date": ds, "jd": jd, "kind": "Eclipse", "lon": sid["Sun"]["lon"]})
    if len(_ECLIPSE_YEAR_CACHE) >= 256:
        _ECLIPSE_YEAR_CACHE.clear()
    _ECLIPSE_YEAR_CACHE[year] = out
    return out


def _kp_houses_of(chart, planet):
    sig = (chart.get("kp") or {}).get("significators", {}).get(planet) or {}
    out = set()
    for k in ("L1_star_occupant", "L2_occupant", "L3_star_lordship", "L4_lordship"):
        for h in sig.get(k) or []:
            out.add(int(h))
    return out


def _active_md_ad(chart, jd):
    for md in chart["parashari"]["vimshottari"]:
        if md["start_jd"] <= jd < md["end_jd"]:
            for ad in md["ads"]:
                if ad["start_jd"] <= jd < ad["end_jd"]:
                    return md, ad
    return None, None


def _bazi_month_gz(jd):
    by = engine.bazi_year_for_jd(jd)
    ay_idx = (by - 4) % 60
    ay_gz = engine.gz_label(ay_idx % 10, ay_idx % 12)
    mb = engine.bazi_month_branch_for_jd(jd)
    yin_s = ((ay_gz["stem"] % 5) * 2 + 2) % 10
    ms = (yin_s + ((mb - 2) % 12)) % 10
    return ay_gz, engine.gz_label(ms, mb)


def _score_point(chart, target_jd, target_date_str, categories, is_daily=False, fr=None):
    para = chart["parashari"]
    fr = fr or astro_deep.functional_roles(chart)
    prec = chart["profile"].get("birth_precision", "exact")
    moon_first = prec in ("approx_1h", "unknown")
    approx_15m = (prec == "approx_15m")
    prec_mode = "moon_first" if moon_first else ("blended" if approx_15m else "exact")

    lagna_sign = para["lagna"]["sign"]
    moon_sign = para["grahas"]["Moon"]["sign"]
    natal_g = para["grahas"]
    bazi = chart["bazi"]
    natal_branches = {p["name"]: p["branch"] for p in bazi["pillars"]}
    day_br = bazi["day_branch"]
    year_br = bazi["year_branch"]
    useful = set(bazi.get("useful_gods") or [])

    ty, tm, td = [int(x) for x in target_date_str.split("-")]
    stations = set()
    if is_daily:
        sid = engine.calc_positions(target_jd, sidereal=True, mode=swe.SIDM_LAHIRI, include_outer=False, use_true_node=False)
        trp = engine.calc_positions(target_jd, sidereal=False, include_outer=True, use_true_node=True)
    else:
        sky = _month_sky(ty, tm)
        sid, trp = sky["sid"], sky["trp"]
        stations = sky.get("stations") or set()

    tz = chart["profile"]["tz"]
    vim = engine.active_vimshottari(para, target_jd, tz)
    md_lord, ad_lord, pd_lord = vim["md"], vim["ad"], vim["pd"]
    md, ad = _active_md_ad(chart, target_jd)
    md_kp = _kp_houses_of(chart, md_lord) if not moon_first else set()
    ad_kp = _kp_houses_of(chart, ad_lord) if not moon_first else set()
    pd_kp = _kp_houses_of(chart, pd_lord) if not moon_first else set()
    comb_kp = md_kp | ad_kp | pd_kp

    near_junction = False
    if ad and (abs(target_jd - ad["start_jd"]) <= 45 or abs(ad["end_jd"] - target_jd) <= 45):
        near_junction = True

    def _moon_houses_of(planet):
        out = {((natal_g[planet]["sign"] - moon_sign) % 12) + 1}
        for h in range(1, 13):
            if engine.SIGN_LORD[(moon_sign + h - 1) % 12] == planet:
                out.add(h)
        return out

    def _lagna_houses_of(planet):
        r = fr["roles"].get(planet) or {}
        out = set(r.get("owns") or [])
        if r.get("house"):
            out.add(r["house"])
        return out

    active_h_lag = _lagna_houses_of(md_lord) | _lagna_houses_of(ad_lord) | _lagna_houses_of(pd_lord)
    active_h_moon = _moon_houses_of(md_lord) | _moon_houses_of(ad_lord) | _moon_houses_of(pd_lord)
    active_h = active_h_moon if moon_first else (active_h_lag | active_h_moon)

    ad_role = (fr["roles"].get(ad_lord) or {}).get("role", "Growth / Mixed")
    ad_str = (natal_g.get(ad_lord) or {}).get("strength_score", 55)

    sat_h_moon = ((sid["Saturn"]["sign"] - moon_sign) % 12) + 1
    sat_h_lag = ((sid["Saturn"]["sign"] - lagna_sign) % 12) + 1
    jup_h_moon = ((sid["Jupiter"]["sign"] - moon_sign) % 12) + 1
    jup_h_lag = ((sid["Jupiter"]["sign"] - lagna_sign) % 12) + 1
    mars_h_moon = ((sid["Mars"]["sign"] - moon_sign) % 12) + 1
    mars_h_lag = ((sid["Mars"]["sign"] - lagna_sign) % 12) + 1
    rah_h_lag = ((sid["Rahu"]["sign"] - lagna_sign) % 12) + 1
    rah_h_moon = ((sid["Rahu"]["sign"] - moon_sign) % 12) + 1

    sat_touches = engine.vedic_aspected_houses("Saturn", sat_h_moon if moon_first else sat_h_lag)
    jup_touches = engine.vedic_aspected_houses("Jupiter", jup_h_moon if moon_first else jup_h_lag)
    mars_touches = engine.vedic_aspected_houses("Mars", mars_h_moon if moon_first else mars_h_lag)
    double_transit = sat_touches & jup_touches

    sat_bav = para["bav"]["Saturn"][sid["Saturn"]["sign"]]
    jup_bav = para["bav"]["Jupiter"][sid["Jupiter"]["sign"]]

    sat_tight_moon = engine.ang_sep(sid["Saturn"]["lon"], natal_g["Moon"]["lon"]) <= 6.0
    sat_tight_sun = engine.ang_sep(sid["Saturn"]["lon"], natal_g["Sun"]["lon"]) <= 6.0
    rah_tight_lum = any(
        engine.ang_sep(sid[n]["lon"], natal_g[l]["lon"]) <= 5.0
        for n in ("Rahu", "Ketu") for l in ("Sun", "Moon")
    )

    station_hit = None
    for kind, sp in stations:
        if kind == "sid":
            for np_name in ("Sun", "Moon", md_lord, ad_lord):
                if np_name in natal_g and engine.ang_sep(sid[sp]["lon"], natal_g[np_name]["lon"]) <= 2.5:
                    station_hit = f"{sp} stationing on birth {np_name}"
                    break
        if station_hit:
            break

    eclipses = _eclipses_in_year(ty)
    ecl_hit = None
    for ec in eclipses:
        if abs(target_jd - ec["jd"]) <= 22:
            for np_name in ("Sun", "Moon", "Venus"):
                if engine.ang_sep(ec["lon"], natal_g[np_name]["lon"]) <= 4.8:
                    ecl_hit = f"{ec['kind']} aligned with birth {np_name}"
                    break
        if ecl_hit:
            break

    natal_trp = chart["hellenistic"]["ws_planets"]
    uranus_hard = any(
        abs(engine.ang_sep(trp["Uranus"]["lon"], natal_trp[np_name]["lon"]) - ang) <= 2.5
        for np_name in ("Sun", "Moon")
        for ang in (0, 90, 180)
    )
    pluto_hard = any(
        abs(engine.ang_sep(trp["Pluto"]["lon"], natal_trp[np_name]["lon"]) - ang) <= 2.5
        for np_name in ("Sun", "Moon")
        for ang in (0, 90, 180)
    )

    ay_gz, am_gz = _bazi_month_gz(target_jd)
    day_clash = (ay_gz["branch"] - day_br) % 12 == 6 or (am_gz["branch"] - day_br) % 12 == 6
    year_clash = (ay_gz["branch"] - year_br) % 12 == 6 or (am_gz["branch"] - year_br) % 12 == 6
    fu_yin = ay_gz["branch"] == day_br or ay_gz["branch"] == year_br
    bazi_support = ay_gz["stem_elem"] in useful or am_gz["stem_elem"] in useful
    peach_hit = ay_gz["branch"] == PEACH_BLOSSOM[day_br] or am_gz["branch"] == PEACH_BLOSSOM[day_br]
    horse_hit = ay_gz["branch"] == TRAVELING_HORSE[day_br] or am_gz["branch"] == TRAVELING_HORSE[day_br]

    by, bm, bd = [int(x) for x in chart["profile"]["dob"].split("-")]
    hell_now = engine.active_hellenistic_for_date(chart["hellenistic"], by, bm, bd, target_date_str, target_jd)
    prof_h = hell_now["profection_house"]
    zr_lb = bool(hell_now["zr_spirit"].get("lb"))
    zr_peak = bool(hell_now["zr_spirit"].get("fortune_peak") or hell_now["zr_fortune"].get("fortune_peak"))

    kp_cusps = (chart.get("kp") or {}).get("cusps") or []
    cusp_idx_map = {"career": 9, "love": 6, "move": 3, "win": 10, "health": 5, "stress": 7, "twist": 0}

    results = {}
    for cat in categories:
        c1, c2, c3, c4 = 0, 0, 0, 0
        sigs = []
        cat_hs = CAT_KP_HOUSES[cat]
        kp_overlap = len(comb_kp & cat_hs) if not moon_first else 0
        h_overlap = len(active_h & cat_hs)

        if cat == "twist":
            if near_junction:
                c1 += 20
                sigs.append(f"Life Chapter junction ({md_lord}-{ad_lord}-{pd_lord})")
            if ad_lord in ("Rahu", "Ketu") or ad_role == "Testing / Karmic" or h_overlap >= 2:
                c1 += 10 + min(8, h_overlap * 3)
            if ecl_hit:
                c2 += 22
                sigs.append(ecl_hit)
            if station_hit:
                c2 += 16
                sigs.append(station_hit)
            if rah_tight_lum or uranus_hard:
                c2 += 16
                sigs.append("Sudden outer-planet/node alignment to Sun or Moon")
            if day_clash or fu_yin:
                c3 += 18
                sigs.append(f"BaZi structural clash/echo ({ay_gz['py']} / {am_gz['py']})")
            if not moon_first and (zr_lb or prof_h in (1, 8, 12)):
                c4 += 15
                sigs.append(f"Hellenistic Sector {prof_h} spotlight" + (" + ZR turning point" if zr_lb else ""))

        elif cat == "stress":
            bad_h = len(active_h & {6, 8, 12})
            if ad_role == "Testing / Karmic" or ad_str <= 40 or bad_h >= 2 or kp_overlap >= 2:
                c1 += 12 + min(14, bad_h * 4 + kp_overlap * 3)
                sigs.append(f"Chapter {md_lord}-{ad_lord}-{pd_lord} activates pressure houses (6/8/12)")
            if sat_h_moon in (12, 1, 2, 8) or sat_tight_moon or sat_tight_sun:
                pen = 16 if sat_bav >= 5 else 24
                c2 += pen
                sigs.append(f"Saturn in house {sat_h_moon} from Moon (Sade Sati / Ashtama, BAV {sat_bav}/8)")
            if jup_h_moon == 8:
                c2 += 12
                sigs.append("Jupiter 8th from Moon (Ashtama Guru — extra friction & delays)")
            if pluto_hard or (8 in mars_touches and sat_h_moon in (1, 8, 12)):
                c2 += 10
                sigs.append("Hard outer/Mars pressure testing resilience")
            if (day_clash or year_clash) and not bazi_support:
                c3 += 18
                sigs.append(f"BaZi clash without balancing element ({ay_gz['py']})")
            if not moon_first and prof_h in (6, 8, 12):
                c4 += 14
                sigs.append(f"Annual Spotlight on Sector {prof_h}")

        elif cat == "win":
            good_h = len(active_h & {2, 5, 9, 10, 11})
            if ad_role in ("Yogakaraka", "Core Benefic") or ad_str >= 68 or good_h >= 2 or kp_overlap >= 2:
                c1 += 12 + min(16, good_h * 4 + kp_overlap * 3)
                sigs.append(f"Chapter {md_lord}-{ad_lord}-{pd_lord} ({ad_role}) opens growth houses")
            if jup_h_moon in (2, 5, 7, 9, 11) or (11 in double_transit) or (9 in double_transit):
                c2 += 20 if jup_bav >= 4 else 14
                dt_txt = " + Double Transit" if (11 in double_transit or 9 in double_transit) else ""
                sigs.append(f"Jupiter blessing House {jup_h_moon} from Moon (BAV {jup_bav}/8){dt_txt}")
            if bazi_support and not day_clash:
                c3 += 18
                sigs.append(f"BaZi balancing elements active ({ay_gz['stem_elem']}/{am_gz['stem_elem']})")
            if not moon_first and (zr_peak or prof_h in (1, 5, 9, 10, 11)):
                c4 += 15
                sigs.append(f"Annual Spotlight Sector {prof_h}" + (" + ZR peak wave" if zr_peak else ""))

        elif cat == "love":
            love_h = len(active_h & {5, 7, 11})
            if love_h >= 1 or kp_overlap >= 1 or ad_lord == "Venus":
                c1 += 12 + min(16, love_h * 5 + kp_overlap * 3)
                sigs.append(f"Chapter {md_lord}-{ad_lord}-{pd_lord} lights up bond houses (5/7/11)")
            if 7 in double_transit or 5 in double_transit or (jup_h_lag in (1, 5, 7, 11) if not moon_first else jup_h_moon in (5, 7, 11)) or (rah_h_moon if moon_first else rah_h_lag) in (1, 7) or (ecl_hit and "Venus" in ecl_hit):
                c2 += 22 if (7 in double_transit or 5 in double_transit) else 18
                sigs.append("Double Transit / Jupiter-Node activation on relationship axis (5/7)")
            if peach_hit or day_clash:
                c3 += 20
                sigs.append("BaZi Peach Blossom / Partner-palace trigger")
            if not moon_first and prof_h in (5, 7, 11):
                c4 += 15
                sigs.append(f"Annual Spotlight on Sector {prof_h} (relationships)")

        elif cat == "move":
            mv_h = len(active_h & {3, 4, 9, 12})
            if mv_h >= 2 or kp_overlap >= 2 or near_junction:
                c1 += 12 + min(14, mv_h * 4 + kp_overlap * 3)
                sigs.append(f"Chapter {md_lord}-{ad_lord}-{pd_lord} activates movement/home houses (3/4/9/12)")
            if 4 in double_transit or 9 in double_transit or 12 in double_transit or (sat_h_moon if moon_first else sat_h_lag) == 4 or (rah_h_moon if moon_first else rah_h_lag) in (4, 9, 12):
                c2 += 20
                sigs.append("Slow-planet / Double Transit across home & travel sectors (4/9/12)")
            if horse_hit or year_clash:
                c3 += 22
                sigs.append("BaZi Traveling Horse / Year-branch shift")
            if not moon_first and prof_h in (3, 4, 9, 12):
                c4 += 15
                sigs.append(f"Annual Spotlight on Sector {prof_h} (travel/home)")

        elif cat == "career":
            car_h = len(active_h & {2, 6, 10, 11})
            if car_h >= 2 or kp_overlap >= 2 or ad_role in ("Yogakaraka", "Growth / Mixed"):
                c1 += 12 + min(16, car_h * 4 + kp_overlap * 3)
                sigs.append(f"Chapter {md_lord}-{ad_lord}-{pd_lord} drives work/income houses (2/6/10/11)")
            if 10 in double_transit or 11 in double_transit or (10 in sat_touches and 10 in jup_touches):
                c2 += 24
                sigs.append("Double Transit (Saturn + Jupiter) activating Career/Gains (10/11)")
            elif (sat_h_moon if moon_first else sat_h_lag) in (10, 11) or (jup_h_moon if moon_first else jup_h_lag) in (2, 10, 11):
                c2 += 17
                sigs.append("Jupiter/Saturn transit across career/gains")
            if bazi_support:
                c3 += 16
                sigs.append(f"BaZi career element flow ({ay_gz['py']})")
            if not moon_first and prof_h in (2, 10, 11):
                c4 += 16
                sigs.append(f"Annual Spotlight on Sector {prof_h} (career & income)")

        elif cat == "health":
            hl_h = len(active_h & {1, 6, 8, 12})
            if hl_h >= 2 or kp_overlap >= 2 or ad_role == "Testing / Karmic":
                c1 += 12 + min(14, hl_h * 4 + kp_overlap * 3)
                sigs.append(f"Chapter {md_lord}-{ad_lord}-{pd_lord} touches vitality houses (1/6/8/12)")
            if sat_h_moon in (1, 8, 12) or sat_tight_moon or ecl_hit or (6 in mars_touches and 8 in sat_touches):
                c2 += 22
                sigs.append("Saturn/Mars/Eclipse pressure on natal Moon or vitality")
            if (day_clash or fu_yin) and not bazi_support:
                c3 += 16
                sigs.append(f"BaZi element drain ({ay_gz['py']})")
            if not moon_first and prof_h in (1, 6, 8, 12):
                c4 += 14
                sigs.append(f"Annual Spotlight on Sector {prof_h} (body/rest)")

        # KP Cusp Sub-Lord Natal Promise bonus/penalty (exact charts only)
        if prec_mode == "exact" and kp_cusps:
            c_idx = cusp_idx_map.get(cat, 0)
            if c_idx < len(kp_cusps):
                sub_l = kp_cusps[c_idx].get("sub_lord")
                if sub_l:
                    sub_hs = _kp_houses_of(chart, sub_l)
                    if sub_hs & cat_hs:
                        c1 += 4
                    else:
                        c1 = max(0, c1 - 4)

        badges = []
        if c1 >= 14:
            badges.append("Vedic Dasha & Moon" if moon_first else "Vedic Dasha & KP")
        if c2 >= 16:
            badges.append("Transits & Eclipses")
        if c3 >= 14:
            badges.append("Chinese BaZi")
        if not moon_first and c4 >= 12:
            badges.append("Hellenistic")

        raw_score = min(98, int(round((c1 + c2 + c3) * 1.18 if moon_first else (c1 + c2 + c3 + c4))))
        # Natal/Dasha Promise Gate: transits alone cannot emit a high-confidence hit
        if c1 < 10:
            raw_score = min(raw_score, 42)
            if len(badges) > 1:
                badges = badges[:1]

        results[cat] = {
            "score": raw_score,
            "systems_agreed": len(badges),
            "badges": badges,
            "signals": sigs,
            "md": md_lord,
            "ad": ad_lord,
            "pd": pd_lord,
            "prof_h": prof_h,
            "double_transit": sorted(double_transit),
            "precision_mode": prec_mode,
        }
    return results


def _build_specific_narrative(cat, r, fr, win_str):
    md, ad = r["md"], r["ad"]
    pd = r.get("pd", "")
    chp = f"{md}–{ad}" + (f"–{pd}" if pd else "")
    ad_r = fr["roles"].get(ad, {})
    ad_owns = ad_r.get("owns") or [1]
    ad_h = ad_r.get("house") or 1
    ad_role = ad_r.get("role", "active")
    domain = astro_deep.HOUSE_THEMES.get(ad_h, "core priorities")
    top_sig = r["signals"][0] if r["signals"] else "multi-system alignment"
    dt_note = f" Double Transit also hit House(s) {', '.join(map(str, r['double_transit'][:2]))}." if r.get("double_transit") else ""
    if cat == "twist":
        return (f"Plot Twist ({win_str})",
                f"During {chp} ({ad} is {ad_role}, ruling H{' & H'.join(map(str, ad_owns))} from H{ad_h}: {domain}), {top_sig.lower()}.{dt_note} This marks a sharp external pivot.")
    if cat == "stress":
        return (f"Heavy Pressure ({win_str})",
                f"In {chp}, {ad} (H{ad_h}: {domain}) came under pressure from {top_sig.lower()}.{dt_note} Expect heavier workload, delays, or mental strain.")
    if cat == "win":
        return (f"Breakthrough Window ({win_str})",
                f"During {chp}, {ad} ({ad_role}, ruling H{' & H'.join(map(str, ad_owns))}) aligned with {top_sig.lower()}.{dt_note} Smooth momentum opened in {domain}.")
    if cat == "love":
        return (f"Relationship Shift ({win_str})",
                f"With {chp} active and {top_sig.lower()},{dt_note} emotional focus turned toward {domain}—bringing a new bond, deeper commitment, or an honest turning point.")
    if cat == "move":
        return (f"Move / Environment Shift ({win_str})",
                f"{chp} combined with {top_sig.lower()},{dt_note} stirring travel, relocation, or a routine shift around {domain}.")
    if cat == "career":
        return (f"Career & Money Pivot ({win_str})",
                f"During {chp}, {ad} (H{ad_h}: {domain}) + {top_sig.lower()}{dt_note} pushed a noticeable shift in work, studies, or income.")
    return (f"Energy Dip ({win_str})",
            f"Under {chp} and {top_sig.lower()},{dt_note} physical stamina or sleep needed extra protection around {domain}.")


def past_events(chart, categories=None, years_back=12, ref_date=None):
    """Scan past years for multi-system astronomical convergence (zero age-guessing)."""
    cats = [c for c in (categories or ["twist", "stress", "win"]) if c in PROOF_CATS]
    if not cats:
        cats = ["twist", "stress", "win"]
    years_back = max(3, min(25, int(years_back or 12)))
    ref_dt = datetime.date.fromisoformat(ref_date) if ref_date else datetime.date.today()
    by = int(chart["profile"]["dob"].split("-")[0])
    start_year = max(by + 10, ref_dt.year - years_back)
    end_dt = ref_dt - datetime.timedelta(days=30)
    fr = astro_deep.functional_roles(chart)

    series = {c: [] for c in cats}
    cur_y, cur_m = start_year, 1
    while datetime.date(cur_y, cur_m, 15) <= end_dt:
        ds = f"{cur_y:04d}-{cur_m:02d}-15"
        jd = swe.julday(cur_y, cur_m, 15, 12.0, swe.GREG_CAL)
        pts = _score_point(chart, jd, ds, cats, is_daily=False, fr=fr)
        for c in cats:
            series[c].append((cur_y, cur_m, ds, pts[c]))
        cur_m += 1
        if cur_m > 12:
            cur_m = 1
            cur_y += 1

    windows = []
    for c in cats:
        rows = series[c]
        n = len(rows)
        picked_peaks = []
        picked_md_ad = set()
        candidates = sorted(
            [(i, r) for i, r in enumerate(rows) if r[3]["systems_agreed"] >= 2 and r[3]["score"] >= 38],
            key=lambda x: -(x[1][3]["systems_agreed"] * 14 + x[1][3]["score"]),
        )
        for idx, r in candidates:
            if any(abs(idx - p) < 7 for p in picked_peaks):
                continue
            md_ad_key = (c, r[3]["md"], r[3]["ad"])
            if md_ad_key in picked_md_ad:
                continue
            picked_peaks.append(idx)
            picked_md_ad.add(md_ad_key)
            lo = max(0, idx - 1)
            hi = min(n - 1, idx + 1)
            if lo > 0 and rows[lo - 1][3]["score"] >= r[3]["score"] * 0.84:
                lo -= 1
            if hi < n - 1 and rows[hi + 1][3]["score"] >= r[3]["score"] * 0.84:
                hi += 1
            s_dt = datetime.date(rows[lo][0], rows[lo][1], 1)
            e_dt = datetime.date(rows[hi][0], rows[hi][1], 1)
            win_str = f"{s_dt.strftime('%b %Y')} – {e_dt.strftime('%b %Y')}" if lo != hi else s_dt.strftime("%b %Y")
            headline, felt = _build_specific_narrative(c, r[3], fr, win_str)
            windows.append({
                "id": f"{c}-{r[0]:04d}-{r[1]:02d}",
                "category": c,
                "category_label": PROOF_CATS[c],
                "window": win_str,
                "peak_date": r[2],
                "active_chapter": f"{r[3]['md']}-{r[3]['ad']}-{r[3].get('pd', '')}".rstrip("-"),
                "precision_mode": r[3].get("precision_mode", "exact"),
                "intensity": min(96, max(45, r[3]["score"] + r[3]["systems_agreed"] * 5)),
                "systems_agreed": r[3]["systems_agreed"],
                "system_badges": r[3]["badges"],
                "headline": headline,
                "what_it_felt_like": felt,
                "proof_signals": r[3]["signals"][:4],
                "_rank": r[3]["systems_agreed"] * 14 + r[3]["score"],
            })
            if len([w for w in windows if w["category"] == c]) >= 2:
                break

    windows.sort(key=lambda w: -w["_rank"])
    top = windows[:6]
    for w in top:
        w.pop("_rank", None)

    return {
        "scanned_range": f"{start_year}-01 to {end_dt.isoformat()}",
        "categories": cats,
        "predictions": top,
        "confidence": guide.confidence(chart),
    }


def reverse_date_check(chart, target_date_str):
    """Blind reverse date check: user gives a past date, Vidyut predicts what happened."""
    ty, tm, td = [int(x) for x in target_date_str.split("-")]
    tz = chart["profile"]["tz"]
    t_jd = swe.julday(ty, tm, td, 12.0 - tz, swe.GREG_CAL)
    all_cats = list(PROOF_CATS.keys())
    pts = _score_point(chart, t_jd, target_date_str, all_cats, is_daily=True)
    day_data = horizons._compute_single_day(chart, datetime.date(ty, tm, td))
    d_an = engine.analyze_date(chart, target_date_str)

    ranked = sorted(all_cats, key=lambda c: -(pts[c]["systems_agreed"] * 14 + pts[c]["score"]))
    p_cat = ranked[0]
    p_res = pts[p_cat]
    fr = astro_deep.functional_roles(chart)
    headline, felt = _build_specific_narrative(p_cat, p_res, fr, target_date_str)
    cat_hs = CAT_KP_HOUSES[p_cat]
    dba_hs = set()
    for pl in (p_res["md"], p_res["ad"], p_res.get("pd")):
        if pl and pl in fr["roles"]:
            dba_hs.update(fr["roles"][pl].get("owns") or [])
            if fr["roles"][pl].get("house"):
                dba_hs.add(fr["roles"][pl]["house"])
    hit_hs = sorted(dba_hs & cat_hs)
    ad_h = hit_hs[0] if hit_hs else ((fr["roles"].get(p_res["ad"]) or {}).get("house") or 1)
    domain_hit = f"House {ad_h}: {astro_deep.HOUSE_THEMES.get(ad_h, 'core priorities').capitalize()}"
    quiet_cat = ranked[-1]
    probably_not = f"Probably NOT primarily about {PROOF_CATS[quiet_cat].lower()}."
    scenarios = [
        f"A noticeable moment around {astro_deep.HOUSE_THEMES.get(ad_h, 'daily plans')}.",
        p_res["signals"][0] if p_res["signals"] else "A subtle chapter shift.",
        f"Overall day energy was {day_data['score']}/100 ({day_data.get('day_officer', '')} day).",
    ]

    secondary = []
    for sc in ranked[1:3]:
        sr = pts[sc]
        secondary.append({
            "category": sc,
            "label": PROOF_CATS[sc],
            "match_pct": min(94, max(32, sr["score"] + sr["systems_agreed"] * 4)),
            "short_reason": sr["signals"][0] if sr["signals"] else "Background planetary influence",
        })

    return {
        "date": target_date_str,
        "day_score": day_data["score"],
        "tone": headline,
        "primary": {
            "category": p_cat,
            "label": PROOF_CATS[p_cat],
            "domain_hit": domain_hit,
            "match_pct": min(97, max(42, p_res["score"] + p_res["systems_agreed"] * 5)),
            "plain_guess": felt,
            "likely_scenarios": scenarios,
            "probably_not": probably_not,
            "systems_agreed": p_res["systems_agreed"],
            "badges": p_res["badges"],
            "signals": p_res["signals"][:4],
        },
        "secondary": secondary,
        "sky_snapshot": {
            "chapter": f"{d_an['vimshottari']['md']}-{d_an['vimshottari']['ad']}-{d_an['vimshottari']['pd']}",
            "bazi_year_month": f"{d_an['bazi']['annual_pillar']['py']} / {d_an['bazi']['month_pillar']['py']}",
            "profection": f"Sector {d_an['hellenistic']['profection_house']} ({d_an['hellenistic']['lord_of_year']})",
            "precision_mode": p_res.get("precision_mode", "exact"),
            "double_transit": p_res.get("double_transit", []),
            "active_hits": (d_an["sidereal_hits"] + d_an["tropical_hits"] + d_an["bazi"]["interactions"])[:4],
            "day_summary": f"Moon in {day_data.get('moon_sign', '')}, {day_data.get('tithi', '')}, {day_data.get('day_officer', '')} day.",
        },
        "confidence": guide.confidence(chart),
    }


def rectify_birth_time(profile, events, rising_vibe="", window_min=45):
    """Test candidate birth times (-window_min to +window_min) against real past events + Rising vibe."""
    base_chart = engine.compute_chart(profile)
    yr, mo, dy = int(profile["year"]), int(profile["month"]), int(profile["day"])
    hr, mn = int(profile["hour"]), int(profile["minute"])
    sc = int(profile.get("second", 0))
    tz = float(profile["tz"])
    lat, lon = float(profile["lat"]), float(profile["lon"])
    base_jd = swe.julday(yr, mo, dy, hr + mn / 60.0 + sc / 3600.0 - tz, swe.GREG_CAL)
    w_min = max(30, min(120, int(window_min or 45)))
    step = 10 if w_min > 60 else 5
    vibe_groups = {"action": {0, 4, 8}, "steady": {1, 5, 9}, "curious": {2, 6, 10}, "deep": {3, 7, 11}}
    vibe_signs = vibe_groups.get((rising_vibe or "").lower().strip(), set())

    ev_ctx = []
    for ev in events[:6]:
        dt_s = ev["date"]
        cat = ev.get("category", "twist")
        if cat not in CAT_KP_HOUSES:
            cat = "twist"
        ey, em, ed = [int(x) for x in dt_s.split("-")]
        ejd = swe.julday(ey, em, ed, 12.0 - tz, swe.GREG_CAL)
        vim = engine.active_vimshottari(base_chart["parashari"], ejd, tz)
        sky = _month_sky(ey, em)
        ev_ctx.append({"date": dt_s, "cat": cat, "houses": CAT_KP_HOUSES[cat], "vim": vim, "sky": sky, "ey": ey})

    candidates = []
    stated_entry = None
    for off in range(-w_min, w_min + 1, step):
        c_jd = base_jd + off / 1440.0
        kp_c = engine.compute_kp(c_jd, lat, lon, base_chart["parashari"]["vara_lord"])
        _, sid_ang = engine.calc_houses(c_jd, lat, lon, b"P", sidereal=True, mode=swe.SIDM_LAHIRI)
        lag_lon = sid_ang["Asc"]
        lag_sign = engine.sign_of(lag_lon)
        d9_sign = engine.navamsha_sign(lag_lon)

        total = 6 if lag_sign in vibe_signs else 0
        for ev in ev_ctx:
            target_h = ev["houses"]
            for lord_k, wt in (("md", 4), ("ad", 7), ("pd", 5)):
                lord = ev["vim"][lord_k]
                sig = kp_c["significators"].get(lord) or {}
                l_houses = set()
                for lk in ("L1_star_occupant", "L2_occupant", "L3_star_lordship", "L4_lordship"):
                    l_houses.update(sig.get(lk) or [])
                _, owns = engine.lagna_functional_role(lag_sign, lord)
                l_houses.update(owns)
                total += len(l_houses & target_h) * wt
            sat_h = ((ev["sky"]["sid"]["Saturn"]["sign"] - lag_sign) % 12) + 1
            jup_h = ((ev["sky"]["sid"]["Jupiter"]["sign"] - lag_sign) % 12) + 1
            rah_h = ((ev["sky"]["sid"]["Rahu"]["sign"] - lag_sign) % 12) + 1
            dt_hs = engine.vedic_aspected_houses("Saturn", sat_h) & engine.vedic_aspected_houses("Jupiter", jup_h)
            if dt_hs & target_h:
                total += 8
            if sat_h in target_h:
                total += 5
            if jup_h in target_h:
                total += 5
            if rah_h in target_h:
                total += 4

        _, _, _, ch = swe.revjul(c_jd + tz / 24.0, swe.GREG_CAL)
        t_str = engine.hfmt(ch)[:5]
        b_hr, b_mn = [int(x) for x in t_str.split(":")]
        entry = {
            "offset_min": off,
            "time_str": t_str,
            "hour": b_hr,
            "minute": b_mn,
            "lagna": engine.SIGNS[lag_sign],
            "d9": engine.SIGNS[d9_sign],
            "kp_sub": f"{kp_c['cusps'][0]['star_lord']}/{kp_c['cusps'][0]['sub_lord']}",
            "score": total,
        }
        candidates.append(entry)
        if off == 0:
            stated_entry = entry

    best = max(candidates, key=lambda x: (x["score"], -abs(x["offset_min"])))
    diff_pct = best["score"] - stated_entry["score"]
    if best["offset_min"] == 0 or diff_pct <= 2:
        verdict = "Looks Accurate"
        summary = f"Your stated birth time ({stated_entry['time_str']}, {stated_entry['lagna']} Rising) already aligns strongly with your {len(ev_ctx)} real events."
    elif abs(best["offset_min"]) <= 15:
        verdict = "Small Shift Worth Testing"
        summary = f"A {best['offset_min']:+d} minute shift ({best['time_str']}, {best['lagna']} Rising, KP sub {best['kp_sub']}) scores {best['score']} vs {stated_entry['score']} on your events."
    else:
        verdict = "Notable Shift Suggested"
        summary = f"Events align noticeably better around {best['time_str']} ({best['offset_min']:+d} min, {best['lagna']} Rising) — worth double-checking your birth record."

    return {
        "stated_time": stated_entry["time_str"],
        "stated_score": stated_entry["score"],
        "stated_lagna": stated_entry["lagna"],
        "stated_d9": stated_entry["d9"],
        "stated_kp_sub": stated_entry["kp_sub"],
        "best_time": best["time_str"],
        "best_hour": best["hour"],
        "best_minute": best["minute"],
        "best_offset_min": best["offset_min"],
        "best_score": best["score"],
        "best_lagna": best["lagna"],
        "best_d9": best["d9"],
        "best_kp_sub": best["kp_sub"],
        "verdict": verdict,
        "summary": summary,
        "candidates": candidates,
        "honest_note": "Mini rectification tests house & KP sub-lord alignment across ±45 minutes. Add 3–4 sharp events (marriage, job change, relocation) for highest confidence.",
    }


def family_dashboard(members, ref_date=None):
    """Household weather, member cards, non-romantic family bonds, and best family days."""
    ref_dt = datetime.date.fromisoformat(ref_date) if ref_date else datetime.date.today()
    ref_str = ref_dt.isoformat()

    charts = []
    cards = []
    for m in members[:8]:
        prof = m["profile"]
        ch = engine.compute_chart(prof)
        hor = horizons.compute_horizons(ch, ref_str)
        lk = guide.luck_of_day(ch, hor, "overall")
        charts.append((m.get("id", prof["name"]), m.get("role", "Family"), ch))
        cards.append({
            "id": m.get("id", prof["name"]),
            "name": prof["name"],
            "role": m.get("role", "Family"),
            "score": lk["score"],
            "headline": lk["headline"],
            "best_area": lk["best_area"],
            "worst_area": lk["worst_area"],
            "best_time": lk["lucky"]["time"],
            "avoid_time": lk["lucky"]["avoid_time"] or "-",
            "moon_sign": ch["parashari"]["grahas"]["Moon"]["sign_name"],
            "element": ch["bazi"]["day_master"],
            "hd_type": ch["human_design"]["type"],
        })

    avg_score = round(sum(c["score"] for c in cards) / len(cards))
    strongest = max(cards, key=lambda c: c["score"])
    weakest = min(cards, key=lambda c: c["score"])
    vibe = "Smooth & upbeat" if avg_score >= 70 else ("Steady household flow" if avg_score >= 54 else "Low-key / take it easy")

    bonds = []
    for i in range(len(charts)):
        for j in range(i + 1, len(charts)):
            id_a, role_a, ch_a = charts[i]
            id_b, role_b, ch_b = charts[j]
            is_partner = ("Partner" in (role_a, role_b)) and (role_a in ("Self", "Partner") and role_b in ("Self", "Partner"))
            rel = "romantic" if is_partner else "family"
            comp = guide.compatibility(ch_a, ch_b, rel, ref_date=ref_str)
            bonds.append({
                "a_id": id_a, "a_name": comp["names"][0], "a_role": role_a,
                "b_id": id_b, "b_name": comp["names"][1], "b_role": role_b,
                "relation": rel,
                "overall": comp["overall"],
                "headline": comp["headline"],
                "summary": comp["summary"],
                "tips": comp["tips"][:3],
                "areas": comp["areas"],
            })

    # Best family days together (next 21 days)
    day_rows = []
    eclipses = _eclipses_in_year(ref_dt.year)
    ecl_dates = {e["date"] for e in eclipses}
    for off in range(21):
        d = ref_dt + datetime.timedelta(days=off)
        ds = d.isoformat()
        if ds in ecl_dates:
            continue
        scores = []
        best_win = "-"
        amavasya = False
        for _, _, ch in charts:
            sd = horizons._compute_single_day(ch, d)
            if sd.get("tithi_num") == 30:
                amavasya = True
            scores.append(sd["score"])
            if best_win == "-":
                best_win = sd.get("abhijit_muhurta") or "-"
        if amavasya:
            continue
        avg_d = sum(scores) / len(scores)
        min_d = min(scores)
        rank_d = round(0.65 * avg_d + 0.35 * min_d)
        day_rows.append({
            "date": ds,
            "weekday": d.strftime("%A"),
            "household_score": round(avg_d),
            "min_score": min_d,
            "best_window": best_win,
            "why": f"Everyone averages {round(avg_d)}/100 (lowest member {min_d}/100) — great for family plans.",
            "_rank": rank_d,
        })
    day_rows.sort(key=lambda x: -x["_rank"])
    best_family_days = day_rows[:5]
    for r in best_family_days:
        r.pop("_rank", None)

    # Shared family patterns
    elems = {"Wood": 0, "Fire": 0, "Earth": 0, "Metal": 0, "Water": 0}
    for _, _, ch in charts:
        for e in elems:
            elems[e] += ch["bazi"]["elem_pct"].get(e, 0)
    for e in elems:
        elems[e] = round(elems[e] / len(charts), 1)
    dom_el = max(elems, key=elems.get)
    low_el = min(elems, key=elems.get)

    return {
        "date": ref_str,
        "household": {
            "score": avg_score,
            "vibe": vibe,
            "strongest_today": {"name": strongest["name"], "role": strongest["role"], "score": strongest["score"], "best_time": strongest["best_time"]},
            "needs_patience_today": {"name": weakest["name"], "role": weakest["role"], "score": weakest["score"]},
            "tip": f"{strongest['name']} ({strongest['role']}) has the clearest flow today ({strongest['score']}/100); give {weakest['name']} ({weakest['score']}/100) extra breathing room.",
        },
        "members": cards,
        "bonds": bonds,
        "best_family_days": best_family_days,
        "shared_patterns": {
            "element_averages": elems,
            "dominant_element": dom_el,
            "missing_element": low_el,
            "note": f"Your household leans strongest on {dom_el} ({elems[dom_el]}%) and benefits from adding {low_el} ({elems[low_el]}%) energy.",
        },
    }


DECISION_MAP = {
    "job_switch": ("Switch Job / Role", "career", True),
    "launch": ("Launch Project / Business", "career", True),
    "big_purchase": ("Make a Big Purchase", "money", True),
    "difficult_talk": ("Have a Difficult Conversation", "love", False),
    "travel": ("Start a Trip / Travel", "travel", True),
    "relationship_move": ("Relationship Step / Proposal", "love", False),
    "invest": ("Financial Commitment / Invest", "money", True),
    "study_exam": ("Exam / Important Application", "study", False),
}


def decision_helper(chart, question_type="launch", custom_question="", ref_date=None):
    q_label, cat, merc_sensitive = DECISION_MAP.get(question_type, ("Make This Move", "overall", False))
    ref_dt = datetime.date.fromisoformat(ref_date) if ref_date else datetime.date.today()
    hor = horizons.compute_horizons(chart, ref_dt.isoformat())
    lk = guide.luck_of_day(chart, hor, cat)
    d = hor["daily"]
    score = lk["score"]

    reasons = [f"Your {lk['category_label'].lower()} score today is {score}/100 ({lk['headline']})."]
    merc_retro = chart["parashari"]["grahas"]["Mercury"].get("retro", False)
    if merc_sensitive and d.get("tithi_num") in (4, 9, 14, 19, 24, 29, 30):
        score -= 8
        reasons.append(f"Today's lunar phase ({d.get('tithi')}) is traditionally avoided for fresh launches or contracts.")
    if d.get("day_officer") in ("Close", "Destruction"):
        score -= 6
        reasons.append(f"Chinese Day Officer is '{d.get('day_officer')}' — better for wrapping up than starting new.")
    elif d.get("day_officer") in ("Establish", "Success", "Open"):
        score += 4
        reasons.append(f"Chinese Day Officer '{d.get('day_officer')}' supports new initiatives.")
    if merc_sensitive and merc_retro:
        reasons.append("Double-check fine print and dates before signing.")
    score = max(15, min(96, score))

    if score >= 70:
        verdict, v_title = "GREEN", "Go Ahead (Good Window)"
    elif score >= 52:
        verdict, v_title = "YELLOW", "Proceed Carefully (Double-Check)"
    else:
        verdict, v_title = "RED", "Wait if You Can"

    next_green = []
    for off in range(1, 22):
        dt2 = ref_dt + datetime.timedelta(days=off)
        sd2 = horizons._compute_single_day(chart, dt2)
        cs = guide.cat_score(sd2, cat)
        if cs >= 70 and sd2.get("tithi_num") != 30:
            bt = guide._best_time(sd2, cat)
            next_green.append({
                "date": dt2.isoformat(),
                "weekday": dt2.strftime("%A"),
                "score": cs,
                "best_hour": f"{bt['window']} ({bt['planet']} hour)",
            })
        if len(next_green) >= 3:
            break

    return {
        "date": ref_dt.isoformat(),
        "question_type": question_type,
        "question_label": q_label,
        "custom_question": custom_question,
        "verdict": verdict,
        "verdict_title": v_title,
        "score": score,
        "summary": lk["advice"],
        "reasons": reasons[:4],
        "best_window_today": lk["lucky"]["time"],
        "avoid_window_today": lk["lucky"]["avoid_time"] or "-",
        "next_green_windows": next_green,
        "confidence": lk["confidence"],
    }


def compare_dates(chart, date_a, date_b, purpose="overall"):
    cat = purpose if purpose in guide.CATEGORIES else "overall"
    da = datetime.date.fromisoformat(date_a)
    db = datetime.date.fromisoformat(date_b)
    sa = horizons._compute_single_day(chart, da)
    sb = horizons._compute_single_day(chart, db)
    ca = guide.cat_score(sa, cat)
    cb = guide.cat_score(sb, cat)
    bta = guide._best_time(sa, cat)
    btb = guide._best_time(sb, cat)

    def _pack(dt_obj, sd, sc, bt):
        return {
            "date": dt_obj.isoformat(),
            "weekday": dt_obj.strftime("%A"),
            "overall_score": sd["score"],
            "purpose_score": sc,
            "tithi": sd.get("tithi"),
            "day_officer": sd.get("day_officer"),
            "best_hour": f"{bt['window']} ({bt['planet']} hour)",
            "avoid_hour": sd.get("rahu_kalam") or "-",
        }

    pa, pb = _pack(da, sa, ca, bta), _pack(db, sb, cb, btb)
    margin = abs(ca - cb)
    if margin <= 2:
        winner = "TIE"
        headline = f"{date_a} and {date_b} are nearly tied ({ca} vs {cb})"
    elif ca > cb:
        winner = "A"
        headline = f"{date_a} ({pa['weekday']}) wins by +{margin} points"
    else:
        winner = "B"
        headline = f"{date_b} ({pb['weekday']}) wins by +{margin} points"

    win_p = pa if ca >= cb else pb
    lose_p = pb if ca >= cb else pa
    reasons = [
        f"Stronger {guide.CAT_LABEL.get(cat, 'Overall').lower()} alignment ({win_p['purpose_score']}/100 vs {lose_p['purpose_score']}/100).",
        f"Best action window on {win_p['date']}: {win_p['best_hour']}.",
        f"Day climate: {win_p['day_officer']} ({win_p['tithi']}) vs {lose_p['day_officer']}.",
    ]
    return {"winner": winner, "margin": margin, "headline": headline, "reasons": reasons, "a": pa, "b": pb}


def shift_radar(chart, ref_date=None):
    """Return next 3-4 real upcoming shifts sorted by days_away."""
    ref_dt = datetime.date.fromisoformat(ref_date) if ref_date else datetime.date.today()
    tz = chart["profile"]["tz"]
    ref_jd = swe.julday(ref_dt.year, ref_dt.month, ref_dt.day, 12.0 - tz, swe.GREG_CAL)
    shifts = []

    # 1. Next Antardasha shift
    md, ad = _active_md_ad(chart, ref_jd)
    if ad:
        ad_end = datetime.date.fromisoformat(engine.jd_to_date_str(ad["end_jd"], tz))
        days_left = (ad_end - ref_dt).days
        if days_left > 0:
            shifts.append({
                "days_away": days_left,
                "date": ad_end.isoformat(),
                "title": f"Sub-chapter shifts after {ad['lord']}",
                "detail": f"Your {md['lord']}-{ad['lord']} chapter ends in {days_left} days.",
                "tone": "blue",
            })

    # 2. Peak luck day in next 21 days
    best_d, best_s = None, -1
    for off in range(1, 22):
        d = ref_dt + datetime.timedelta(days=off)
        sd = horizons._compute_single_day(chart, d)
        if sd["score"] > best_s:
            best_s = sd["score"]
            best_d = d
    if best_d:
        shifts.append({
            "days_away": (best_d - ref_dt).days,
            "date": best_d.isoformat(),
            "title": f"Peak luck day ({best_s}/100)",
            "detail": f"{best_d.strftime('%a %b %d')} is your highest-energy day in the next 3 weeks.",
            "tone": "green",
        })

    # 3. Next Eclipse within 180 days
    eclipses = _eclipses_in_year(ref_dt.year) + _eclipses_in_year(ref_dt.year + 1)
    for ec in eclipses:
        ed = datetime.date.fromisoformat(ec["date"])
        da = (ed - ref_dt).days
        if 0 < da <= 180:
            shifts.append({
                "days_away": da,
                "date": ec["date"],
                "title": ec["kind"],
                "detail": "Avoid major launches within ±2 days of an eclipse.",
                "tone": "yellow",
            })
            break

    # 4. Next Birthday / Solar Return
    by, bm, bd = [int(x) for x in chart["profile"]["dob"].split("-")]
    try:
        nb = datetime.date(ref_dt.year, bm, bd)
    except ValueError:
        nb = datetime.date(ref_dt.year, bm, 28)
    if nb <= ref_dt:
        try:
            nb = datetime.date(ref_dt.year + 1, bm, bd)
        except ValueError:
            nb = datetime.date(ref_dt.year + 1, bm, 28)
    shifts.append({
        "days_away": (nb - ref_dt).days,
        "date": nb.isoformat(),
        "title": "Annual Solar Spotlight Reset",
        "detail": f"Your yearly focus sector shifts on {nb.isoformat()}.",
        "tone": "purple",
    })

    shifts.sort(key=lambda x: x["days_away"])
    return {"ref_date": ref_dt.isoformat(), "shifts": shifts[:4]}


def checkin_stats(chart, checkins):
    """Compare user's real-world 'Felt Great/Normal/Rough' check-ins vs Vidyut predictions."""
    sys_hits = {"Vedic Moon & Star": [0, 0], "Chinese BaZi & Officer": [0, 0], "Planetary Transits": [0, 0]}
    overall_hits = 0
    history = []

    for item in (checkins or [])[:90]:
        ds = item.get("date")
        felt = item.get("felt", "normal")
        if not ds:
            continue
        dt = datetime.date.fromisoformat(ds)
        sd = horizons._compute_single_day(chart, dt)
        sc = sd["score"]
        br = sd.get("score_breakdown") or {}

        if (felt == "great" and sc >= 66) or (felt == "normal" and 46 <= sc <= 75) or (felt == "rough" and sc <= 58):
            match = "hit"
            overall_hits += 1
        elif abs(sc - (75 if felt == "great" else 60 if felt == "normal" else 45)) <= 12:
            match = "partial"
            overall_hits += 0.5
        else:
            match = "miss"

        vedic_v = (br.get("tarabala", 0) + br.get("chandrabala", 0) + br.get("sav", 0))
        bazi_v = (br.get("bazi", 0) + br.get("officer", 0))
        tr_v = br.get("transits", 0)
        for sname, val in (("Vedic Moon & Star", vedic_v), ("Chinese BaZi & Officer", bazi_v), ("Planetary Transits", tr_v)):
            sys_hits[sname][1] += 1
            if (felt == "great" and val >= 0) or (felt == "rough" and val <= 0) or (felt == "normal" and abs(val) <= 6):
                sys_hits[sname][0] += 1

        history.append({"date": ds, "felt": felt, "predicted_score": sc, "match": match, "note": item.get("note", "")})

    total = len(history)
    overall_rate = round((overall_hits / total) * 100) if total else 0
    per_system = []
    for sname, (h, n) in sys_hits.items():
        rate = round((h / n) * 100) if n else 0
        per_system.append({"name": sname, "hit_rate": rate, "samples": n})
    per_system.sort(key=lambda x: -x["hit_rate"])
    best_sys = per_system[0]["name"] if total else "-"

    return {
        "total": total,
        "overall_hit_rate": overall_rate,
        "best_system": best_sys,
        "per_system": per_system,
        "history": sorted(history, key=lambda x: x["date"], reverse=True)[:20],
    }
