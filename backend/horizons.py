#!/usr/bin/env python3
"""Multi-Horizon Personalized Astrology Engine: Daily, Weekly, Monthly & Yearly.

Computes all 4 tactical & strategic horizons for any birth chart using
Swiss Ephemeris (.ephe) and the calibrated Best-Combo systems.
"""
import copy
import math
import datetime
import calendar
import swisseph as swe

import engine

TARABALA_NAMES = [
    (1, "Janma (Self-Focus Day)", 0),
    (2, "Sampat (Growth & Gain)", 8),
    (3, "Vipat (Watch Friction)", -8),
    (4, "Kshema (Comfort & Ease)", 6),
    (5, "Pratyak (Double-Check Pace)", -7),
    (6, "Sadhana (Smooth Execution)", 9),
    (7, "Naidhana (Rest & Low-Stakes)", -11),
    (8, "Mitra (Support & Teamwork)", 7),
    (0, "Parama Mitra (Peak Support)", 10),
]

DAY_OFFICERS = [
    ("Build & Start", 6), ("Reset & Clear", 5), ("Peak & Harvest", 8),
    ("Balance & Align", 6), ("Settle & Lock", 8), ("Steady Execution", 4),
    ("Breakthrough Shift", -9), ("Caution & Buffer", -6), ("Success Lock", 11),
    ("Receive & Absorb", 7), ("Open Doors", 10), ("Wrap-Up & Quiet", -4),
]

# Weekday index 0=Mon..6=Sun -> 1-indexed segment out of 8 daytime parts
RAHU_KALAM_SLOT = {0: 2, 1: 7, 2: 5, 3: 6, 4: 4, 5: 3, 6: 8}
GULIKA_SLOT = {0: 6, 1: 5, 2: 4, 3: 3, 4: 2, 5: 1, 6: 7}
YAMAGANDA_SLOT = {0: 4, 1: 3, 2: 2, 3: 1, 4: 7, 5: 6, 6: 5}
CHALDEAN_ORDER = ["Saturn", "Jupiter", "Mars", "Sun", "Venus", "Mercury", "Moon"]
TIAN_YI_NOBLE = {
    0: (1, 7), 4: (1, 7), 6: (1, 7),
    1: (0, 8), 5: (0, 8),
    2: (11, 9), 3: (11, 9),
    8: (3, 5), 9: (3, 5),
    7: (2, 6),
}

CHANDRABALA_FAV = {1, 3, 6, 7, 10, 11}
CHANDRABALA_NEUT = {2, 5, 9}
_HORIZON_CACHE = {}
_DAY_CACHE = {}


def _sun_rise_set(year, month, day, lat, lon, alt, tz):
    day0 = swe.julday(year, month, day, 0.0 - tz, swe.GREG_CAL)
    geo = (lon, lat, alt)
    try:
        r1 = swe.rise_trans(day0, swe.SUN, swe.CALC_RISE, geo)
        r2 = swe.rise_trans(day0, swe.SUN, swe.CALC_SET, geo)
        sr = r1[1][0] if r1[0] >= 0 else day0 + 0.25
        ss = r2[1][0] if r2[0] >= 0 else day0 + 0.75
    except Exception:
        sr, ss = day0 + 0.25, day0 + 0.75
    return sr, ss


def _ten_god(dm_stem, other_stem):
    d_el = engine.ELEM_ORDER.index(engine.STEM_ELEM[dm_stem])
    o_el = engine.ELEM_ORDER.index(engine.STEM_ELEM[other_stem])
    return engine.TEN_GODS[((o_el - d_el) % 5, (dm_stem % 2) == (other_stem % 2))]


def _slot_window(sr, day_dur, slot_1_to_8, tz):
    seg = day_dur / 8.0
    s_jd = sr + (slot_1_to_8 - 1) * seg
    e_jd = sr + slot_1_to_8 * seg
    return f"{engine.jd_to_datetime_str(s_jd, tz).split(' ')[1][:5]}–{engine.jd_to_datetime_str(e_jd, tz).split(' ')[1][:5]}"


def _moon_phase_label(elong_deg):
    illum = int(round((1.0 - math.cos(math.radians(elong_deg))) * 50.0))
    if elong_deg < 22.5 or elong_deg >= 337.5:
        lbl = "New Moon"
    elif elong_deg < 67.5:
        lbl = "Waxing Crescent"
    elif elong_deg < 112.5:
        lbl = "First Quarter"
    elif elong_deg < 157.5:
        lbl = "Waxing Gibbous"
    elif elong_deg < 202.5:
        lbl = "Full Moon"
    elif elong_deg < 247.5:
        lbl = "Waning Gibbous"
    elif elong_deg < 292.5:
        lbl = "Last Quarter"
    else:
        lbl = "Waning Crescent"
    return lbl, illum


def _compute_single_day(chart, dt_obj):
    """Compute Daily Panchanga, Muhurta, Horas, Tarabala, Chandrabala, SAV, BaZi & Cosmic Score."""
    prof = chart["profile"]
    dk = (
        prof["dob"], prof["time"], prof["tz"], prof["lat"],
        prof["lon"], prof.get("alt", 300.0), prof["gender"],
        prof.get("birth_precision", "exact"), dt_obj.isoformat(),
    )
    if dk in _DAY_CACHE:
        return copy.deepcopy(_DAY_CACHE[dk])

    para = chart["parashari"]
    bazi = chart["bazi"]
    tz, lat, lon = prof["tz"], prof["lat"], prof["lon"]
    alt = float(prof.get("alt", 150.0))
    y, m, d = dt_obj.year, dt_obj.month, dt_obj.day
    jd = swe.julday(y, m, d, 12.0 - tz, swe.GREG_CAL)

    sr, ss = _sun_rise_set(y, m, d, lat, lon, alt, tz)
    day_dur = max(0.1, ss - sr)
    dow = swe.day_of_week(sr + tz / 24.0)

    # Sacred & Inauspicious Vedic Windows
    brahma_start = sr - (96.0 / 1440.0)
    brahma_end = sr - (48.0 / 1440.0)
    m_len = day_dur / 15.0
    abhijit_start = sr + 7 * m_len
    abhijit_end = sr + 8 * m_len

    # 12 Daytime Vedic Planetary Horas
    vara_lord = engine.VARA_LORDS[dow]
    h_idx0 = CHALDEAN_ORDER.index(vara_lord)
    hora_len = day_dur / 12.0
    horas = []
    for k in range(12):
        hs = sr + k * hora_len
        he = sr + (k + 1) * hora_len
        horas.append({
            "planet": CHALDEAN_ORDER[(h_idx0 + k) % 7],
            "window": f"{engine.jd_to_datetime_str(hs, tz).split(' ')[1][:5]}–{engine.jd_to_datetime_str(he, tz).split(' ')[1][:5]}",
        })

    # Daily Sidereal positions at local noon
    sid = engine.calc_positions(jd, sidereal=True, mode=swe.SIDM_LAHIRI, include_outer=False, use_true_node=False)
    trp = engine.calc_positions(jd, sidereal=False, include_outer=True, use_true_node=True)

    sun_l = sid["Sun"]["lon"]
    moon_l = sid["Moon"]["lon"]
    diff = (moon_l - sun_l) % 360.0
    phase_name, illum_pct = _moon_phase_label(diff)
    tithi_idx = int(diff // 12.0)
    paksha = "Shukla" if tithi_idx < 15 else "Krishna"
    tithi_str = f"{paksha} {engine.TITHI_NAMES[tithi_idx]}"
    m_nak = engine.nak_info(moon_l)
    yoga_name = engine.YOGA_NAMES[int(((sun_l + moon_l) % 360.0) // (360.0 / 27.0))]
    kar_idx = int(diff // 6.0)
    karana = engine.FIXED_KARANAS[kar_idx] if kar_idx in engine.FIXED_KARANAS else engine.MOVABLE_KARANAS[(kar_idx - 1) % 7]

    natal_lagna_sign = para["lagna"]["sign"]
    natal_moon_sign = para["rashi"]["sign"]
    natal_moon_nak = engine.nak_info(para["grahas"]["Moon"]["lon"])["num"]

    m_sign = sid["Moon"]["sign"]
    m_house_lagna = ((m_sign - natal_lagna_sign) % 12) + 1
    chandrabala_h = ((m_sign - natal_moon_sign) % 12) + 1
    tara_rem = ((m_nak["num"] - natal_moon_nak) % 27 + 1) % 9
    _, tara_name, tara_pts = next(x for x in TARABALA_NAMES if x[0] == tara_rem)
    sav_bindus = para["sav"][m_sign]

    # BaZi Daily Pillar, 12 Day Officer, San He, Liu He & Tian Yi Nobleman
    jdn = int(swe.julday(y, m, d, 12.0, swe.GREG_CAL))
    d_idx = (jdn + 49) % 60
    d_gz = engine.gz_label(d_idx % 10, d_idx % 12)
    d_ten_god = _ten_god(bazi["day_stem"], d_gz["stem"])
    m_branch = engine.bazi_month_branch_for_jd(jd)
    officer_name, officer_pts = DAY_OFFICERS[(d_gz["branch"] - m_branch) % 12]

    bazi_tags = []
    bazi_pts = 0
    if d_gz["stem_elem"] in bazi["useful_gods"] or d_gz["branch_elem"] in bazi["useful_gods"]:
        bazi_tags.append(f"Balancing Element ({d_gz['stem_elem']}/{d_gz['branch_elem']})")
        bazi_pts += 6
    if d_gz["branch"] in TIAN_YI_NOBLE.get(bazi["day_stem"], ()):
        bazi_tags.append("Mentor Aid Active")
        bazi_pts += 4
    if (d_gz["branch"] - bazi["day_branch"]) % 12 == 6:
        bazi_tags.append("Day Tempo Friction")
        bazi_pts -= 9
    elif (d_gz["branch"] + bazi["day_branch"]) % 12 == 1:
        bazi_tags.append("Pairwise Flow Link")
        bazi_pts += 5
    elif d_gz["branch"] != bazi["day_branch"] and (d_gz["branch"] - bazi["day_branch"]) % 4 == 0:
        bazi_tags.append("Triple Element Sync")
        bazi_pts += 4
    if (d_gz["branch"] - bazi["year_branch"]) % 12 == 6:
        bazi_tags.append("Year Tempo Friction")
        bazi_pts -= 4
    bazi_pts = max(-12, min(12, bazi_pts))

    # Tight Tropical inner-planet transits (<= 2 deg) + Sidereal Moon-to-Natal contacts (<= 4 deg)
    natal_trp = chart["hellenistic"]["ws_planets"]
    inner_hits = []
    transit_pts = 0
    for tp in ("Sun", "Mercury", "Venus", "Mars"):
        t_lon = trp[tp]["lon"]
        for np_name in ("Sun", "Moon", "Mercury", "Venus", "Mars", "Jupiter"):
            sep = engine.ang_sep(t_lon, natal_trp[np_name]["lon"])
            for aname, ang, pts in [("flow", 120, 4), ("spark", 60, 3), ("align", 0, 3), ("friction", 90, -3), ("tension", 180, -3)]:
                if abs(sep - ang) <= 2.0:
                    inner_hits.append(f"Sky {tp} {aname} birth {np_name} ({abs(sep-ang):.1f}°)")
                    transit_pts += pts if tp != "Mars" or aname in ("flow", "spark") else -2

    for np_name, pts in (("Jupiter", 3), ("Venus", 3), ("Saturn", -3), ("Rahu", -3), ("Ketu", -3)):
        sep_m = engine.ang_sep(moon_l, para["grahas"][np_name]["lon"])
        if sep_m <= 4.0:
            transit_pts += pts
            inner_hits.append(f"Moon aligned with birth {np_name} ({sep_m:.1f}°)")

    # Moon BAV, Gochar Vedha, & Active Chapter / Slow-Transit Climate
    moon_bav = para["bav"]["Moon"][m_sign]
    moon_bav_pts = max(-8, min(8, (moon_bav - 4) * 3))
    sav_pts = max(-5, min(6, round((sav_bindus - 28) * 0.7)))

    MOON_VEDHA = {1: 5, 3: 9, 6: 12, 7: 2, 10: 4, 11: 8}
    vedha_by = None
    cb_pts = 8 if chandrabala_h in CHANDRABALA_FAV else (1 if chandrabala_h in CHANDRABALA_NEUT else (-12 if chandrabala_h == 8 else -6))
    if chandrabala_h in MOON_VEDHA:
        vh = MOON_VEDHA[chandrabala_h]
        for tp in ("Sun", "Mars", "Jupiter", "Venus", "Saturn", "Rahu", "Ketu"):
            if ((sid[tp]["sign"] - natal_moon_sign) % 12) + 1 == vh:
                vedha_by = tp
                cb_pts = 2
                break

    vim_now = engine.active_vimshottari(para, jd, tz)
    ad_role, _ = engine.lagna_functional_role(natal_lagna_sign, vim_now["ad"])
    ad_str = (para["grahas"].get(vim_now["ad"]) or {}).get("strength_score", 55)
    sat_m = ((sid["Saturn"]["sign"] - natal_moon_sign) % 12) + 1
    sat_bav = para["bav"]["Saturn"][sid["Saturn"]["sign"]]
    jup_m = ((sid["Jupiter"]["sign"] - natal_moon_sign) % 12) + 1
    jup_bav = para["bav"]["Jupiter"][sid["Jupiter"]["sign"]]
    climate_pts = 0
    if ad_role in ("Yogakaraka", "Core Benefic") or ad_str >= 70:
        climate_pts += 2
    elif ad_role == "Testing / Karmic" or ad_str <= 38:
        climate_pts -= 2
    if sat_m in (12, 1, 2, 8):
        climate_pts += (-1 if sat_bav >= 5 else -3)
    if jup_m in (2, 5, 7, 9, 11):
        climate_pts += (4 if jup_bav >= 5 else 3)
    climate_pts = max(-6, min(6, climate_pts))

    officer_adj = round(officer_pts * 0.4, 1)
    clamped_tr = max(-7, min(7, transit_pts))
    score = int(max(20, min(95, round(50 + tara_pts + cb_pts + moon_bav_pts + sav_pts + bazi_pts + officer_adj + clamped_tr + climate_pts))))

    if score >= 74:
        vibe = "Peak Charge"
    elif score >= 54:
        vibe = "Steady Current"
    else:
        vibe = "Recharge Mode"

    dos = []
    watch = []
    if tara_pts > 0:
        dos.append(f"Ride today's {tara_name.split('(')[0].strip()} star alignment for key tasks")
    else:
        watch.append(f"{tara_name} — avoid forced gambles or rushed agreements")
    if chandrabala_h in CHANDRABALA_FAV and not vedha_by:
        dos.append(f"Moon in House {chandrabala_h} from your birth Moon supports outreach & clear execution")
    elif vedha_by:
        watch.append(f"Moon's support is partly blocked by {vedha_by} today — double-check details")
    elif chandrabala_h == 8:
        watch.append("Moon is 8th from your birth Moon — prioritize rest & low-stakes work")
    if moon_bav >= 5:
        dos.append(f"Strong Moon Ashtakavarga ({moon_bav}/8) in {sid['Moon']['sign_name']} backs confidence")
    if bazi["useful_gods"]:
        dos.append(f"Lean into your supportive elements ({', '.join(bazi['useful_gods'][:2])})")

    prec_mode = "moon_first" if prof.get("birth_precision", "exact") in ("approx_1h", "unknown") else "full"

    out = {
        "date": dt_obj.isoformat(),
        "weekday": engine.WEEKDAYS[dow],
        "vara_lord": vara_lord,
        "score": score,
        "vibe": vibe,
        "precision_mode": prec_mode,
        "moon_bav_bindus": moon_bav,
        "vedha_by": vedha_by,
        "score_breakdown": {
            "baseline": 50, "tarabala": tara_pts, "chandrabala": cb_pts,
            "moon_bav": moon_bav_pts, "sav": sav_pts, "bazi": bazi_pts,
            "officer": officer_adj, "transits": clamped_tr, "climate": climate_pts,
        },
        "sunrise": engine.jd_to_datetime_str(sr, tz).split(" ")[1][:5],
        "sunset": engine.jd_to_datetime_str(ss, tz).split(" ")[1][:5],
        "brahma_muhurta": f"{engine.jd_to_datetime_str(brahma_start, tz).split(' ')[1][:5]}–{engine.jd_to_datetime_str(brahma_end, tz).split(' ')[1][:5]}",
        "abhijit_muhurta": f"{engine.jd_to_datetime_str(abhijit_start, tz).split(' ')[1][:5]}–{engine.jd_to_datetime_str(abhijit_end, tz).split(' ')[1][:5]}",
        "rahu_kalam": _slot_window(sr, day_dur, RAHU_KALAM_SLOT[dow], tz),
        "gulika_kalam": _slot_window(sr, day_dur, GULIKA_SLOT[dow], tz),
        "yamaganda": _slot_window(sr, day_dur, YAMAGANDA_SLOT[dow], tz),
        "horas": horas,
        "moon_phase": phase_name,
        "moon_illum_pct": illum_pct,
        "sun_sign": sid["Sun"]["sign_name"],
        "panchanga": {
            "tithi": tithi_str, "tithi_num": tithi_idx + 1, "nakshatra": f"{m_nak['name']} P{m_nak['pada']}",
            "yoga": yoga_name, "karana": karana,
        },
        "moon_sign": sid["Moon"]["sign_name"],
        "moon_house_lagna": m_house_lagna,
        "chandrabala_house": chandrabala_h,
        "chandrabala_status": "Synced Flow" if chandrabala_h in CHANDRABALA_FAV else ("Soft Recharge Caution" if chandrabala_h == 8 else "Balanced"),
        "tarabala": tara_name,
        "sav_bindus": sav_bindus,
        "bazi_day_pillar": f"{d_gz['zh']} {d_gz['py']}",
        "bazi_ten_god": d_ten_god,
        "day_officer": officer_name,
        "bazi_tags": bazi_tags,
        "inner_hits": inner_hits[:5],
        "dos": dos,
        "watch_outs": watch,
    }
    if len(_DAY_CACHE) >= 4096:
        _DAY_CACHE.clear()
    _DAY_CACHE[dk] = out
    return copy.deepcopy(out)


def _find_lunations_in_month(year, month, tz):
    """Find exact New Moon (0 deg) and Full Moon (180 deg) JDs inside (year, month)."""
    _, ndays = calendar.monthrange(year, month)
    jd_start = swe.julday(year, month, 1, 0.0 - tz, swe.GREG_CAL)
    jd_end = swe.julday(year, month, ndays, 23.99 - tz, swe.GREG_CAL)

    def elong(j):
        m = swe.calc_ut(j, swe.MOON, swe.FLG_SWIEPH)[0][0]
        s = swe.calc_ut(j, swe.SUN, swe.FLG_SWIEPH)[0][0]
        return (m - s) % 360.0

    lunations = []
    j = jd_start
    prev = elong(j)
    while j < jd_end:
        j_nxt = min(jd_end, j + 0.5)
        cur = elong(j_nxt)
        if prev > 330.0 and cur < 30.0:
            ex = engine.find_crossing(j, j_nxt, 0.0, elong)
            lunations.append(("New Moon", ex))
        elif prev < 180.0 <= cur:
            ex = engine.find_crossing(j, j_nxt, 180.0, elong)
            lunations.append(("Full Moon", ex))
        j = j_nxt
        prev = cur
    return lunations


def _compute_monthly(chart, year, month):
    prof = chart["profile"]
    para = chart["parashari"]
    tz = prof["tz"]
    _, ndays = calendar.monthrange(year, month)
    jd_mid = swe.julday(year, month, 15, 12.0 - tz, swe.GREG_CAL)
    jd_s = swe.julday(year, month, 1, 0.0 - tz, swe.GREG_CAL)
    jd_e = swe.julday(year, month, ndays, 23.9 - tz, swe.GREG_CAL)

    # Lunations + eclipse check
    lunations_out = []
    swe.set_sid_mode(swe.SIDM_LAHIRI)
    for kind, lj in _find_lunations_in_month(year, month, tz):
        m_sid = swe.calc_ut(lj, swe.MOON, swe.FLG_SWIEPH | swe.FLG_SIDEREAL)[0][0]
        n_sid = swe.calc_ut(lj, swe.MEAN_NODE, swe.FLG_SWIEPH | swe.FLG_SIDEREAL)[0][0]
        node_sep = min(engine.ang_sep(m_sid, n_sid), engine.ang_sep(m_sid, (n_sid + 180.0) % 360.0))
        m_trp = swe.calc_ut(lj, swe.MOON, swe.FLG_SWIEPH)[0][0]
        sid_h = ((engine.sign_of(m_sid) - para["lagna"]["sign"]) % 12) + 1
        ws_h = ((engine.sign_of(m_trp) - chart["hellenistic"]["asc_sign"]) % 12) + 1
        lunations_out.append({
            "kind": kind,
            "datetime": engine.jd_to_datetime_str(lj, tz),
            "sidereal": engine.dms_str(m_sid, True),
            "sidereal_house": sid_h,
            "tropical": engine.dms_str(m_trp, True),
            "ws_house": ws_h,
            "eclipse_window": node_sep < 17.0,
        })

    # Active Vimshottari & PD shifts inside month
    vim_start = engine.active_vimshottari(para, jd_s, tz)
    vim_end = engine.active_vimshottari(para, jd_e, tz)
    hell_mid = engine.active_hellenistic_for_date(
        chart["hellenistic"], *[int(x) for x in prof["dob"].split("-")],
        f"{year:04d}-{month:02d}-15", jd_mid
    )

    # BaZi Solar Month Pillar + Jie boundary inside month
    bazi_yr = engine.bazi_year_for_jd(jd_mid)
    ay_idx = (bazi_yr - 4) % 60
    ys = ay_idx % 10
    mb_mid = engine.bazi_month_branch_for_jd(jd_mid)
    yin_s = ((ys % 5) * 2 + 2) % 10
    ms_mid = (yin_s + ((mb_mid - 2) % 12)) % 10
    m_gz_mid = engine.gz_label(ms_mid, mb_mid)

    jie_in_month = None
    for deg, jname, br in engine.JIE_DEFS:
        jjd = engine.find_jie_jd(year, deg)
        if jd_s <= jjd <= jd_e:
            jie_in_month = f"{jname} ({engine.jd_to_datetime_str(jjd, tz)}) -> {engine.ANIMALS[br]} Month"
            break

    # Sidereal planetary ingresses during month
    ingresses = []
    for p, bid in (("Sun", swe.SUN), ("Mercury", swe.MERCURY), ("Venus", swe.VENUS),
                   ("Mars", swe.MARS), ("Jupiter", swe.JUPITER), ("Saturn", swe.SATURN)):
        s_prev = engine.sign_of(swe.calc_ut(jd_s, bid, swe.FLG_SWIEPH | swe.FLG_SIDEREAL)[0][0])
        for d in range(2, ndays + 1):
            jj = swe.julday(year, month, d, 12.0 - tz, swe.GREG_CAL)
            s_cur = engine.sign_of(swe.calc_ut(jj, bid, swe.FLG_SWIEPH | swe.FLG_SIDEREAL)[0][0])
            if s_cur != s_prev:
                ingresses.append(f"{p} enters {engine.SIGNS[s_cur]} (~{year:04d}-{month:02d}-{d:02d})")
                s_prev = s_cur

    # Full-month daily scores for interactive calendar heatmap + accurate average
    daily_scores = []
    for d in range(1, ndays + 1):
        dt = datetime.date(year, month, d)
        ds = _compute_single_day(chart, dt)
        daily_scores.append({
            "day": d,
            "date": dt.isoformat(),
            "weekday": dt.strftime("%a"),
            "score": ds["score"],
            "tithi": ds["panchanga"]["tithi"],
            "moon_sign": ds["moon_sign"],
        })
    avg_score = int(round(sum(x["score"] for x in daily_scores) / len(daily_scores)))

    return {
        "month_label": f"{calendar.month_name[month]} {year}",
        "first_weekday": datetime.date(year, month, 1).weekday(),
        "avg_score": avg_score,
        "daily_scores": daily_scores,
        "lunations": lunations_out,
        "vimshottari_start": vim_start,
        "vimshottari_end": vim_end,
        "hellenistic": hell_mid,
        "bazi_month_pillar": f"{m_gz_mid['zh']} {m_gz_mid['py']} ({_ten_god(chart['bazi']['day_stem'], ms_mid)})",
        "jie_transition": jie_in_month,
        "ingresses": ingresses,
    }


def _compute_yearly(chart, target_year):
    prof = chart["profile"]
    para = chart["parashari"]
    bazi = chart["bazi"]
    tz, lat, lon = prof["tz"], prof["lat"], prof["lon"]
    by, bm, bd = [int(x) for x in prof["dob"].split("-")]

    # Exact Sidereal Solar Return (Tajika Varshapravesh)
    natal_sid_sun = para["grahas"]["Sun"]["lon"]
    swe.set_sid_mode(swe.SIDM_LAHIRI)

    def sid_sun(j):
        return swe.calc_ut(j, swe.SUN, swe.FLG_SWIEPH | swe.FLG_SIDEREAL)[0][0] % 360.0

    jd_sr = swe.julday(target_year, bm, bd, 12.0 - tz, swe.GREG_CAL)
    for _ in range(30):
        diff = ((natal_sid_sun - sid_sun(jd_sr) + 180.0) % 360.0) - 180.0
        if abs(diff) < 1e-8:
            break
        jd_sr += diff / 0.9856
    _, sr_ang = engine.calc_houses(jd_sr, lat, lon, b"P", sidereal=True, mode=swe.SIDM_LAHIRI)
    varsha_lagna_s = engine.sign_of(sr_ang["Asc"])
    completed_years = max(0, target_year - by)
    muntha_sign = (para["lagna"]["sign"] + completed_years) % 12
    muntha_house = ((muntha_sign - varsha_lagna_s) % 12) + 1

    # Hellenistic Profection & ZR on birthday + mid-year
    hell_bday = engine.active_hellenistic_for_date(chart["hellenistic"], by, bm, bd, f"{target_year:04d}-{bm:02d}-{bd:02d}", jd_sr)
    jd_mid = swe.julday(target_year, 7, 1, 12.0 - tz, swe.GREG_CAL)
    vim_jan = engine.active_vimshottari(para, swe.julday(target_year, 1, 15, 12.0 - tz, swe.GREG_CAL), tz)
    vim_jul = engine.active_vimshottari(para, jd_mid, tz)
    vim_dec = engine.active_vimshottari(para, swe.julday(target_year, 12, 15, 12.0 - tz, swe.GREG_CAL), tz)
    asht_mid = engine.active_ashtottari(para, jd_mid)

    # BaZi Annual Pillar & Da Yun
    ay_idx = (target_year - 4) % 60
    ay_gz = engine.gz_label(ay_idx % 10, ay_idx % 12)
    ay_ten_god = _ten_god(bazi["day_stem"], ay_gz["stem"])
    lichun_jd = engine.find_jie_jd(target_year, 315.0)
    dy_active = next((lp for lp in bazi["da_yun"]
                      if int(lp["years"].split("-")[0]) <= target_year <= int(lp["years"].split("-")[1])), None)
    bazi_alerts = []
    if ay_gz["stem_elem"] in bazi["useful_gods"] or ay_gz["branch_elem"] in bazi["useful_gods"]:
        bazi_alerts.append(f"Boosts Balancing Element ({ay_gz['stem_elem']}/{ay_gz['branch_elem']})")
    for p in bazi["pillars"]:
        if (ay_gz["branch"] - p["branch"]) % 12 == 6:
            bazi_alerts.append(f"Tension shift with birth {p['name']} ({p['py']})")
        elif ay_gz["branch"] == p["branch"]:
            bazi_alerts.append(f"Double Echo on birth {p['name']} ({p['py']})")

    # Saturn & Jupiter Transit Diagnosis at mid-year
    sid_mid = engine.calc_positions(jd_mid, sidereal=True, mode=swe.SIDM_LAHIRI, include_outer=False)
    sat_s = sid_mid["Saturn"]["sign"]
    jup_s = sid_mid["Jupiter"]["sign"]
    sat_from_moon = ((sat_s - para["rashi"]["sign"]) % 12) + 1
    jup_from_moon = ((jup_s - para["rashi"]["sign"]) % 12) + 1
    sat_tag = (
        "Deep Reset Phase (Saturn near Moon Zone)" if sat_from_moon in (12, 1, 2) else
        "Heavy Restructuring (Saturn Sector 8 from Moon)" if sat_from_moon == 8 else
        "Structure Pressure Check (Saturn Angle)" if sat_from_moon in (4, 7, 10) else
        f"Saturn Sector {sat_from_moon} from Moon (Steady Tempo)"
    )
    jup_tag = (
        f"Jupiter Sector {jup_from_moon} from Moon (Growth & Expansion)" if jup_from_moon in (1, 2, 5, 7, 9, 11) else
        f"Jupiter Sector {jup_from_moon} from Moon (Inner Consolidation)"
    )

    # 12-Month Energy Curve (sampled on 15th of each month for crisp responsive plot)
    monthly_curve = []
    for mo in range(1, 13):
        sc = _compute_single_day(chart, datetime.date(target_year, mo, 15))["score"]
        monthly_curve.append({"month": calendar.month_abbr[mo], "month_num": mo, "score": sc})

    return {
        "year": target_year,
        "solar_return_dt": engine.jd_to_datetime_str(jd_sr, tz),
        "varsha_lagna": engine.dms_str(sr_ang["Asc"], True),
        "muntha": f"{engine.SIGNS[muntha_sign]} (Annual Sector {muntha_house})",
        "lal_kitab": engine.lal_kitab_varshaphal(chart["lal_kitab"]["natal_houses"], max(1, target_year - by + 1)),
        "hellenistic_bday": hell_bday,
        "vimshottari": {"jan": vim_jan, "jul": vim_jul, "dec": vim_dec},
        "ashtottari_mid": asht_mid,
        "bazi": {
            "lichun": engine.jd_to_datetime_str(lichun_jd, tz),
            "annual_pillar": f"{ay_gz['zh']} {ay_gz['py']}",
            "ten_god": ay_ten_god,
            "nayin": ay_gz["nayin"],
            "da_yun": f"{dy_active['pillar']['zh']} {dy_active['pillar']['py']} ({dy_active['years']})" if dy_active else "N/A",
            "alerts": bazi_alerts,
        },
        "slow_transits": {
            "saturn": f"{sid_mid['Saturn']['sign_name']} — {sat_tag}",
            "jupiter": f"{sid_mid['Jupiter']['sign_name']} — {jup_tag}",
        },
        "monthly_curve": monthly_curve,
    }


def compute_horizons(chart, ref_date_str=None, year_override=None):
    """Compute Daily, Weekly (7-day), Monthly, and Yearly horizons for `chart` (cached)."""
    ref_str = ref_date_str or datetime.date.today().isoformat()
    ref_dt = datetime.date.fromisoformat(ref_str)
    yr = int(year_override) if year_override else ref_dt.year
    prof = chart["profile"]
    ck = (
        prof["dob"], prof["time"], prof["tz"], prof["lat"],
        prof["lon"], prof.get("alt", 300.0), prof["gender"],
        prof.get("birth_precision", "exact"), ref_str, yr,
    )
    if ck in _HORIZON_CACHE:
        return copy.deepcopy(_HORIZON_CACHE[ck])

    daily = _compute_single_day(chart, ref_dt)
    weekly_days = [_compute_single_day(chart, ref_dt + datetime.timedelta(days=i)) for i in range(7)]
    best_day = max(weekly_days, key=lambda x: x["score"])
    rest_day = min(weekly_days, key=lambda x: x["score"])
    avg_week = int(round(sum(x["score"] for x in weekly_days) / 7.0))

    monthly = _compute_monthly(chart, ref_dt.year, ref_dt.month)
    yearly = _compute_yearly(chart, yr)

    out = {
        "ref_date": ref_str,
        "daily": daily,
        "weekly": {
            "start_date": ref_str,
            "end_date": (ref_dt + datetime.timedelta(days=6)).isoformat(),
            "avg_score": avg_week,
            "best_day": {"date": best_day["date"], "weekday": best_day["weekday"], "score": best_day["score"], "reason": best_day["tarabala"]},
            "rest_day": {"date": rest_day["date"], "weekday": rest_day["weekday"], "score": rest_day["score"], "reason": rest_day["chandrabala_status"]},
            "days": weekly_days,
        },
        "monthly": monthly,
        "yearly": yearly,
    }
    if len(_HORIZON_CACHE) >= 128:
        _HORIZON_CACHE.clear()
    _HORIZON_CACHE[ck] = out
    return copy.deepcopy(out)
