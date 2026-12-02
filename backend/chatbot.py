#!/usr/bin/env python3
"""Vidyut Grounded AI Guide (Dedicated Vidyut LLM on Hugging Face + Vidyut Core Engine).

Injects live Daily, Weekly, Monthly, and Yearly horizons plus any specific dates
mentioned in the query so answers are strictly grounded in Swiss Ephemeris facts
without external commercial horoscope models.
"""
import os
import re
import json
import math
import datetime
import urllib.request
from collections import Counter

import engine
import horizons
import guide

MONTH_MAP = {
    "jan": 1, "january": 1, "feb": 2, "february": 2, "mar": 3, "march": 3,
    "apr": 4, "april": 4, "may": 5, "jun": 6, "june": 6, "jul": 7, "july": 7,
    "aug": 8, "august": 8, "sep": 9, "sept": 9, "september": 9,
    "oct": 10, "october": 10, "nov": 11, "november": 11, "dec": 12, "december": 12,
}

STOPWORDS = {
    "the", "a", "an", "is", "are", "was", "were", "am", "be", "to", "of", "and", "or",
    "in", "on", "for", "with", "about", "my", "me", "i", "you", "your", "what", "when",
    "why", "how", "which", "who", "do", "does", "did", "can", "could", "should", "will",
    "would", "this", "that", "it", "at", "from", "by", "as", "into", "tell", "explain",
    "please", "acc", "system", "systems", "chart", "kundali",
}


def tokenize(text):
    return [w for w in re.findall(r"[a-z0-9_]+", text.lower()) if w not in STOPWORDS and len(w) > 1]


def extract_dates_from_query(query, default_today=None):
    today = default_today or datetime.date.today().isoformat()
    found = []
    q = query.lower()
    for m in re.finditer(r"\b(19\d{2}|20\d{2})-(\d{1,2})-(\d{1,2})\b", q):
        y, mo, d = int(m.group(1)), int(m.group(2)), int(m.group(3))
        if 1 <= mo <= 12 and 1 <= d <= 31:
            found.append(f"{y:04d}-{mo:02d}-{d:02d}")
    for m in re.finditer(r"\b([a-z]{3,9})\s+(19\d{2}|20\d{2})\b", q):
        mo = MONTH_MAP.get(m.group(1))
        if mo:
            found.append(f"{int(m.group(2)):04d}-{mo:02d}-15")
    for m in re.finditer(r"\b(19[5-9]\d|20[0-8]\d)\b", q):
        y = int(m.group(1))
        if not any(d.startswith(f"{y:04d}-") for d in found):
            found.append(f"{y:04d}-06-15")
    if any(w in q for w in ("today", "now", "currently", "right now", "this week", "this month", "this year")):
        if today not in found:
            found.append(today)
    seen = set()
    out = []
    for d in found:
        if d not in seen:
            seen.add(d)
            out.append(d)
    return out[:3]


def chart_to_chunks(chart, today_info):
    prof = chart["profile"]
    para = chart["parashari"]
    bazi = chart["bazi"]
    hd = chart["human_design"]
    hell = chart["hellenistic"]
    kp = chart["kp"]
    lk = chart["lal_kitab"]
    sup = chart["supporting"]
    combo = engine.synthesize_best_combo(chart, today_info)

    return [
        {
            "source": "Core_Sector_Map",
            "text": (
                f"Birth: {prof['name']}, {prof['dob']} {prof['time']} (Solar Time {prof['tst']}) at {prof['place']}. "
                f"Rising Anchor: {para['lagna']['dms']} ({para['lagna']['nak']}), Core Mind Sign: {para['rashi']['sign_name']} "
                f"(Star Zone {para['panchanga']['nakshatra']}), Lunar Step: {para['panchanga']['tithi']}. "
                f"Key Boosters: {'; '.join(para['yogas'])}. 12-Zone Battery Sum={para['sav_sum']}, Sector 11={para['sav_by_house'][11]}, "
                f"Sector 4={para['sav_by_house'][4]}, Sector 7={para['sav_by_house'][7]}. "
                "Planets: " + ", ".join(f"{p} Sector {g['house']} {g['dms']} ({g['dignity']})" for p, g in para["grahas"].items())
            ),
        },
        {
            "source": "Life_Chapters_Map",
            "text": "Major Life Arcs: " + "; ".join(f"{m['lord']} ({m['start']} to {m['end']})" for m in para["vimshottari"]) +
                    ". Alt Chapter Clock: " + "; ".join(f"{a['lord']} ({a['start']} to {a['end']})" for a in para["ashtottari"]),
        },
        {
            "source": "Precision_Triggers",
            "text": (
                f"Active Day Conductors: Day={kp['ruling_planets']['day_lord']}, Mind={kp['ruling_planets']['moon_sign']}/{kp['ruling_planets']['moon_star']}/{kp['ruling_planets']['moon_sub']}, "
                f"Anchor={kp['ruling_planets']['lagna_sign']}/{kp['ruling_planets']['lagna_star']}/{kp['ruling_planets']['lagna_sub']}. "
                f"Sector Boundary Triggers: S2={kp['cusps'][1]['sub_lord']}, S4={kp['cusps'][3]['sub_lord']}, "
                f"S7={kp['cusps'][6]['sub_lord']}, S10={kp['cusps'][9]['sub_lord']}, S11={kp['cusps'][10]['sub_lord']}."
            ),
        },
        {
            "source": "Orbit_Shift_And_Compass",
            "text": (
                f"Soul Compass: Soul Driver={para['jaimini']['chara_karakas']['Atmakaraka (AK)']['planet']}, "
                f"Career Compass={para['jaimini']['chara_karakas']['Amatyakaraka (AmK)']['planet']}, "
                f"Public Mirror={para['jaimini']['arudha_lagna']}, Bond Anchor={para['jaimini']['upapada_lagna']}, "
                f"Core Calling={para['jaimini']['karakamsha']}. "
                f"Core Life Lessons: {', '.join(lk['rinas']) or 'None'}; {lk['current_varshaphal']['summary']}. "
                "Elemental Trios: " + "; ".join(f"{k}: {', '.join(x['planet']+'('+x['sign']+')' for x in v)}" for k, v in chart["bnn"]["trikonas"].items())
            ),
        },
        {
            "source": "Element_4Pillars",
            "text": (
                "4-Pillar Elements: " + " | ".join(f"{p['name']}: {p['zh']} {p['py']} ({p['ten_god']}, {p['nayin']})" for p in bazi["pillars"]) +
                f". Core Element: {bazi['day_master']} ({'Strong' if bazi['dm_strong'] else 'Balanced'}, support {bazi['support_pct']}%). "
                f"Elements %: {bazi['elem_pct']}. Balancing Elements: {', '.join(bazi['useful_gods'])}. "
                f"Creative Solitude Sparks: {bazi['hua_gai_pillars']}. Quiet Void Zones: {bazi['kong_wang_branches']}. "
                f"10-Year Winds (starts age {bazi['da_yun_start_age']} on {bazi['da_yun_onset']}): " +
                "; ".join(f"{d['years']} {d['pillar']['zh']} {d['pillar']['py']} ({d['ten_god']})" for d in bazi["da_yun"][:6])
            ),
        },
        {
            "source": "Orbit_Mandala_Tides",
            "text": (
                f"Sky Mode: {hell['sect']}, Horizon Rise: {hell['asc']}, Peak: {hell['mc']}. "
                f"Flow Point: {hell['lot_of_fortune']['dms']}, Drive Point: {hell['lot_of_spirit']['dms']}. "
                "Solar Grid: " + ", ".join(f"{p} Sector {v['ws_house']} {v['sign_name']}" for p, v in hell["ws_planets"].items()) +
                ". Drive Momentum Tides: " + "; ".join(f"{x['sign_name']} ({x['start']} to {x['end']})" for x in hell["zr_spirit"][:4])
            ),
        },
        {
            "source": "Circuit_Map_Wiring",
            "text": (
                f"Operating Style: {hd['type']}, Action Strategy: {hd['strategy']}, Decision Compass: {hd['authority']}, "
                f"Archetype: {hd['profile']}, Definition: {hd['definition']}, Baseline Sync: {hd['design_datetime']}. "
                f"Conscious Sun Code: {hd['personality']['Sun']['label']} ({hd['personality']['Sun']['name']}), "
                f"Moon Code: {hd['personality']['Moon']['label']} ({hd['personality']['Moon']['name']}). "
                f"Active Hubs: {', '.join(hd['defined_centers'])}. Receptive Hubs: {', '.join(hd['open_centers'])}. "
                f"Active Circuits: {'; '.join(c['channel']+' '+c['name'] for c in hd['defined_channels'])}."
            ),
        },
        {
            "source": "Signal_Blend_Highlights",
            "text": (
                f"Birth-Day Tune: {sup['javanese_weton']} (Score {sup['neptu']} - {sup['lakuning']}). "
                f"Harmony Number: {sup['tibetan_mewa']}. Power Compass #{sup['vietnamese_kua']} ({sup['kua_group']}), "
                f"Best Directions: {', '.join(sup['favorable_directions'])}. "
                + " || ".join(f"{c['title']}: {c['summary']}" for c in combo)
            ),
        },
    ]


def retrieve_top_chunks(query, chunks, k=6):
    q_toks = tokenize(query)
    if not q_toks:
        return chunks[:k]
    N = len(chunks)
    df = Counter()
    chunk_tfs = []
    for ch in chunks:
        tf = Counter(tokenize(ch["text"] + " " + ch["source"]))
        chunk_tfs.append(tf)
        for t in tf:
            df[t] += 1
    scored = []
    for ch, tf in zip(chunks, chunk_tfs):
        score = 0.0
        for t in q_toks:
            if t in tf:
                idf = math.log((N + 1.0) / (df[t] + 0.5)) + 1.0
                score += (1.0 + math.log(tf[t])) * idf
        scored.append((score, ch))
    scored.sort(key=lambda x: -x[0])
    return [x[1] for x in scored[:k]]


def format_date_block(dinfo):
    v = dinfo["vimshottari"]
    h = dinfo["hellenistic"]
    bz = dinfo["bazi"]
    zs = h.get("zr_spirit", {})
    zf = h.get("zr_fortune", {})
    dy = bz["da_yun"]["pillar"]["py"] if bz.get("da_yun") else "N/A"
    return "\n".join([
        f"### Live Epoch Snapshot for `{dinfo['date']}` (Age {h['completed_age']})",
        f"- **Life Chapters:** {v['md']} ({v.get('md_range','')}) -> {v['ad']} ({v.get('ad_range','')}) -> {v['pd']} ({v.get('pd_range','')})",
        f"- **Alt Chapter Clock:** {dinfo['ashtottari']['md']} ({dinfo['ashtottari']['range']})",
        f"- **Element Winds:** Annual `{bz['annual_pillar']['zh']} {bz['annual_pillar']['py']}` ({bz['annual_pillar']['nayin']}) | "
        f"Month `{bz['month_pillar']['zh']} {bz['month_pillar']['py']}` | 10-Year Wind: `{dy}`",
        f"- **Element Shifts:** {'; '.join(bz['interactions']) or 'Smooth Elemental Flow'}",
        f"- **Orbit Spotlight:** Sector {h['profection_house']} {h['profection_sign']} (Guide: {h['lord_of_year']}) | "
        f"Drive Tide: {zs.get('l1','?')}/{zs.get('l2','?')} ({zs.get('l2_range','')}{' [Peak Tide]' if zs.get('fortune_peak') else ''}) | "
        f"Flow Tide: {zf.get('l1','?')}/{zf.get('l2','?')}",
        f"- **Star-Sky Alignments:** {'; '.join(dinfo['sidereal_hits']) or 'None within 3.5 deg'}",
        f"- **Solar-Grid Shifts:** {'; '.join(dinfo['tropical_hits']) or 'None within 2.5 deg'}",
    ])


def format_horizons_block(hor):
    d = hor["daily"]
    w = hor["weekly"]
    m = hor["monthly"]
    y = hor["yearly"]
    return "\n".join([
        f"### Daily Voltage (`{d['date']}`, {d['weekday']}) — Charge: **{d['score']}/100 ({d['vibe']})**",
        f"- **Moon & 5-Beat Pulse:** {d['moon_sign']} (Sector {d['moon_house_lagna']}, {d.get('moon_phase','')}, {d.get('moon_illum_pct',0)}% lit) | {d['panchanga']['tithi']}, {d['panchanga']['nakshatra']} | Star Beat: {d['tarabala']} | Mind Sync: Sector {d['chandrabala_house']} ({d['chandrabala_status']}) | Battery: {d['sav_bindus']} pts",
        f"- **Power Windows:** Dawn Focus `{d.get('brahma_muhurta','')}` | Apex Spark `{d['abhijit_muhurta']}` | Static Drift `{d['rahu_kalam']}` | Routine Flow `{d.get('gulika_kalam','')}`",
        f"- **Element Day:** `{d['bazi_day_pillar']}` ({d['bazi_ten_god']}) | Climate: {d['day_officer']}",
        f"### 7-Day Wave (`{w['start_date']}` to `{w['end_date']}`) — Avg Charge: **{w['avg_score']}/100**",
        f"- **Peak Day:** {w['best_day']['weekday']} `{w['best_day']['date']}` ({w['best_day']['score']}/100 — {w['best_day']['reason']})",
        f"- **Recharge Day:** {w['rest_day']['weekday']} `{w['rest_day']['date']}` ({w['rest_day']['score']}/100 — {w['rest_day']['reason']})",
        f"### Monthly Calendar (`{m['month_label']}`) — Avg Charge: **{m['avg_score']}/100**",
        f"- **Moon Peaks:** " + ("; ".join(f"{l['kind']} {l['datetime']} in Star Sky {l['sidereal']} (Sector {l['sidereal_house']}){' [ECLIPSE WINDOW]' if l['eclipse_window'] else ''}" for l in m["lunations"]) or "None"),
        f"- **Month Element:** {m['bazi_month_pillar']}" + (f" | Season Shift: {m['jie_transition']}" if m["jie_transition"] else ""),
        f"### Annual Orbit (`{y['year']}`)",
        f"- **Solar Reset:** {y['solar_return_dt']} | Year Anchor {y['varsha_lagna']} | Focus Zone {y['muntha']}",
        f"- **Annual Spotlight (Age {y['hellenistic_bday']['completed_age']}):** Sector {y['hellenistic_bday']['profection_house']} {y['hellenistic_bday']['profection_sign']} (Guide: {y['hellenistic_bday']['lord_of_year']})",
        f"- **Year Element:** `{y['bazi']['annual_pillar']}` ({y['bazi']['ten_god']}, {y['bazi']['nayin']}) | 10-Yr Wind: {y['bazi']['da_yun']} | Signals: {'; '.join(y['bazi']['alerts']) or 'Steady'}",
        f"- **Slow Orbit Transits:** {y['slow_transits']['saturn']} | {y['slow_transits']['jupiter']}",
    ])


def offline_respond(query, chart, date_analyses, hor_info, retrieved_chunks):
    q = query.lower()
    prof = chart["profile"]
    para = chart["parashari"]
    bazi = chart["bazi"]
    hd = chart["human_design"]
    kp = chart["kp"]
    sup = chart["supporting"]
    g = para["grahas"]

    sections = []
    if any(k in q for k in ("explain what this part", "simple everyday words", "in simple words")):
        m_q = re.search(r'"([^"]+)"', query)
        card_txt = (m_q.group(1) if m_q else query).lower()
        d = hor_info["daily"]
        w = hor_info["weekly"]
        y = hor_info["yearly"]
        luck_now = guide.luck_of_day(chart, hor_info, "overall")
        meanings = []
        if any(t in card_txt for t in ("apex spark", "static drift", "dawn focus", "routine flow", "slow check", "power windows", "muhurta")):
            meanings.append(f"- **Power Windows:** *Apex Spark* (`{d['abhijit_muhurta']}`) is the strongest midday slot to launch or ask for something important. *Static Drift* (`{d['rahu_kalam']}`) is better kept for routine work rather than signing big deals.")
        if any(t in card_txt for t in ("today", "moon", "tithi", "charge", "star beat", "mind sync")):
            meanings.append(f"- **Today's Sky Mood:** Today's overall luck score is **{luck_now['score']}/100 ({luck_now['headline']})**. Your Moon flow is in **{d['moon_sign']}** (Sector {d['moon_house_lagna']}), with best hour `{luck_now['lucky']['time']}`.")
        if any(t in card_txt for t in ("week", "peak day", "recharge day")):
            meanings.append(f"- **Weekly Wave:** Your strongest day this week is **{w['best_day']['weekday']}** (`{w['best_day']['date']}`, {w['best_day']['score']}/100) — save big meetings for then.")
        if any(t in card_txt for t in ("chapter", "major arc", "sub-arc", "10-yr wind", "spotlight")):
            mv = hor_info["monthly"]["vimshottari_start"]
            meanings.append(f"- **Life Chapter:** You are currently in **{mv['md']}-{mv['ad']}-{mv['pd']}**, which sets the multi-year background theme, while **Sector {y['hellenistic_bday']['profection_house']}** is your main spotlight for {y['year']}.")
        if any(t in card_txt for t in ("orbit", "focus zone", "solar reset", "element")):
            meanings.append(f"- **Year & Elements:** Your **{y['year']} Focus Zone** (`{y['muntha']}`) shows where life events cluster this year. Your balancing elements are **{', '.join(bazi['useful_gods'])}**.")
        if any(t in card_txt for t in ("battery", "circuit", "compass", "rising", "core mind", "sector")):
            meanings.append(f"- **Blueprint Wiring:** **{para['lagna']['sign_name']}** is how you come across (`Rising Anchor`), **{para['rashi']['sign_name']}** is your emotional instinct (`Core Mind`), and **{hd['type']} ({hd['authority']})** is how you make your best decisions.")
        if not meanings:
            meanings.append(f"- **What this means:** This card summarizes one layer of your personal sky for **{prof['name']}**. Right now your daily score is **{luck_now['score']}/100 ({luck_now['headline']})**, best hour is `{luck_now['lucky']['time']}`, and main focus sector this year is **Sector {y['hellenistic_bday']['profection_house']}**.")
        sections.append(
            "### Plain-English Breakdown\n" + "\n".join(meanings) +
            "\n\n### Practical Takeaway\n"
            f"- **Best move today:** {luck_now['habits'][0] if luck_now['habits'] else 'Focus on one priority during your best hour.'}\n"
            f"- **Timing tip:** Use `{luck_now['lucky']['time']}` for important talks and avoid big risks during `{luck_now['lucky']['avoid_time']}`."
        )
        return "\n\n".join(sections) + f"\n\n*Grounded in `Vidyut Core Engine` (plain-English card explainer).*"

    if any(k in q for k in ("luck", "lucky", "best hour", "best time", "avoid today")):
        matched = True
        lk = guide.luck_of_day(chart, hor_info, "overall")
        sections.append(
            f"### Luck of the Day (`{lk['date']}`, {lk['weekday']})\n"
            f"- **Score:** **{lk['score']}/100 — {lk['headline']}** ({lk['advice']})\n"
            f"- **Best Time to Act:** `{lk['lucky']['time']}` | **Avoid Starting Things:** `{lk['lucky']['avoid_time']}`\n"
            f"- **Lucky Extras:** Colour **{lk['lucky']['color']}**, Number **{lk['lucky']['number']}**, Direction **{lk['lucky']['direction']}**\n"
            f"- **Small Habit:** {lk['habits'][0] if lk['habits'] else 'Keep a steady pace.'}"
        )

    if any(k in q for k in ("today", "daily", "week", "weekly", "month", "monthly", "year", "yearly", "forecast", "horoscope", "pulse", "orbit", "voltage")):
        sections.append(format_horizons_block(hor_info))

    if date_analyses and not any(k in q for k in ("today", "daily", "week", "weekly", "month", "monthly", "year", "yearly", "pulse")):
        sections.extend(format_date_block(d) for d in date_analyses)

    matched = False
    if any(k in q for k in ("career", "job", "work", "money", "wealth", "startup", "business", "profession")):
        matched = True
        ak = para["jaimini"]["chara_karakas"]["Atmakaraka (AK)"]["planet"]
        amk = para["jaimini"]["chara_karakas"]["Amatyakaraka (AmK)"]["planet"]
        sections.append(
            "### Career & Money Flow (Soul Compass + Precision Triggers + Element + Circuit)\n"
            f"- **Battery & Triggers:** `Sector 11 Battery = {para['sav_by_house'][11]} pts` | **Soul Driver {ak} & Career Compass {amk}** with Public Mirror **{para['jaimini']['arudha_lagna']}** | Career Trigger **{kp['cusps'][9]['sub_lord']}**, Income Trigger **{kp['cusps'][1]['sub_lord']}**.\n"
            f"- **Element Flow:** Core Element **{bazi['day_master']}** ({'Strong' if bazi['dm_strong'] else 'Balanced'}) | Balancing Elements: **{', '.join(bazi['useful_gods'])}**.\n"
            f"- **Execution Mode:** **{hd['type']} ({hd['profile']})** — verify big moves via **{hd['authority']}**, then test a small real-world version."
        )
    if any(k in q for k in ("decid", "decision", "choice", "overthink", "mind", "brain", "think", "personality", "myself", "wiring")):
        matched = True
        sections.append(
            "### Mind & Decision Wiring (Circuit Map + Sector Sky + Element Core)\n"
            f"- **Circuit Wiring:** **{hd['type']}** | Compass: **{hd['authority']}** | Archetype **{hd['profile']}** | Core Sun Code **{hd['personality']['Sun']['label']} ({hd['personality']['Sun']['name']})**.\n"
            f"- **Anchor & Focus:** **{para['lagna']['sign_name']} Rising Anchor**, Core Mind in **{para['rashi']['sign_name']} (Star Zone: {para['panchanga']['nakshatra']})**, Mercury in **Sector {g['Mercury']['house']} ({g['Mercury']['sign_name']}{' R' if g['Mercury']['retro'] else ''})**, Element **{bazi['day_master']}**."
        )
    if any(k in q for k in ("love", "marriage", "wife", "partner", "friend", "relationship", "trust", "people", "bond")):
        matched = True
        sections.append(
            "### Bonds & Inner Circle (Sector Sky + Solar Grid + Tune + Circuit Hubs)\n"
            f"- **Boundaries & Loyalty:** **Sector 11 Battery = {para['sav_by_house'][11]} pts** (Venus Sector {g['Venus']['house']} {g['Venus']['sign_name']}, Mars Sector {g['Mars']['house']} {g['Mars']['sign_name']}), Solar-Grid **Sector 7 = {engine.SIGNS[(chart['hellenistic']['asc_sign']+6)%12]}**, Birth-Day Tune **{sup['javanese_weton']} ({sup['lakuning']})**.\n"
            f"- **Energy Boundary:** **{len(hd['open_centers'])} Receptive Hubs** in your Circuit Map."
        )
    if any(k in q for k in ("energy", "health", "colour", "color", "hair", "sleep", "stress", "recharge", "environment", "direction")):
        matched = True
        sections.append(
            "### Energy, Environment & Spatial Flow (5-Element + Circuit + Compass)\n"
            f"- **Element Mix:** Water **{bazi['elem_pct']['Water']}%**, Fire **{bazi['elem_pct']['Fire']}%**, Wood **{bazi['elem_pct']['Wood']}%** | Balancing Elements: **{', '.join(bazi['useful_gods'])}**.\n"
            f"- **Spatial Resonance:** Harmony **#{sup['tibetan_mewa']}** | Power Compass **#{sup['vietnamese_kua']}**: best directions **{', '.join(sup['favorable_directions'])}**."
        )
    if any(k in q for k in ("dasha", "antardasha", "lal kitab", "varshaphal", "rina", "timing", "muhurta", "hora", "chapter", "orbit", "shift", "spark")):
        matched = True
        lk_vp = hor_info["yearly"].get("lal_kitab") or chart["lal_kitab"]["current_varshaphal"]
        top_horas = ", ".join(f"{h['planet']} ({h['window']})" for h in hor_info["daily"].get("horas", [])[:4])
        sections.append(
            "### Life Chapters, Power Windows & Orbit Shifts\n"
            f"- **Today's Early Currents:** {top_horas or 'Standard weekday cycle'}.\n"
            f"- **Annual Orbit Shift ({lk_vp['summary']}):** Power House planets: **{', '.join(lk_vp['pakka_active']) or 'Balanced'}** | Lessons: **{', '.join(chart['lal_kitab']['rinas']) or 'None'}**.\n"
            f"- **Pattern Boosters:** {'; '.join(para['yogas']) or 'Balanced planet spread'}."
        )

    if not matched and not date_analyses and not sections:
        today_info = engine.analyze_date(chart, datetime.date.today().isoformat())
        combo = engine.synthesize_best_combo(chart, today_info)
        sections.append(f"### Vidyut Signal Blend Overview for **{prof['name']}**\n" + "\n".join(f"- **{c['title']}:** {c['summary']}" for c in combo))

    if retrieved_chunks:
        cites = ", ".join(dict.fromkeys(c["source"] for c in retrieved_chunks[:4]))
        sections.append(f"*Grounded in `{cites}` (Vidyut Core Engine — deterministic telemetry synthesis).*")
    return "\n\n".join(sections)


def llm_status():
    return "vidyut-llm-hf" if os.environ.get("VIDYUT_LLM_URL", "").strip() else "vidyut-core-ready"


def available_providers():
    return ["vidyut-llm", "vidyut-core"] if os.environ.get("VIDYUT_LLM_URL", "").strip() else ["vidyut-core"]


# Backward-compatible alias for any external caller
available_cloud_providers = available_providers


def call_vidyut_llm(url, messages, model="vidyut-astro-1.5b", token=None):
    endpoint = url.rstrip("/")
    if not endpoint.endswith("/v1/chat/completions"):
        endpoint = f"{endpoint}/v1/chat/completions"
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    payload = {
        "model": model,
        "messages": messages,
        "temperature": 0.15,
        "max_tokens": 1200,
    }
    req = urllib.request.Request(
        endpoint,
        data=json.dumps(payload).encode("utf-8"),
        headers=headers,
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=50) as resp:
        return json.loads(resp.read().decode("utf-8"))["choices"][0]["message"]["content"]


def build_system_prompt(chart, date_analyses, hor_info, retrieved_chunks):
    prof = chart["profile"]
    today_info = date_analyses[0] if date_analyses else engine.analyze_date(chart, datetime.date.today().isoformat())
    combo = engine.synthesize_best_combo(chart, today_info)
    blocks = [
        f"You are Vidyut Copilot, helping {prof['name']} ({prof['dob']} {prof['time']} at {prof['place']}).",
        "STRICT VIDYUT RULE: Never use generic horoscope stereotypes or outside assumptions. Explain insights using clean Vidyut Observatory terminology (Rising Anchor, Vidyut Charge, Star Beat, Apex Spark Window, Life Chapters, Annual Orbit Shift, Circuit Map, Balancing Elements) rather than dense technical jargon. Reason EXCLUSIVELY from the computed facts below and cite computed numbers.",
        "",
        "=== SIGNAL BLEND SUMMARY ===",
        "\n".join(f"- {c['title']} [{c['combo']}]: {c['summary']}" for c in combo),
        "",
        "=== PULSE WINDOWS (DAILY / 7-DAY WAVE / MONTHLY / ANNUAL ORBIT) ===",
        format_horizons_block(hor_info),
    ]
    if date_analyses:
        blocks.append("\n=== LIVE COMPUTED DATE SNAPSHOTS ===")
        blocks.extend(format_date_block(d) for d in date_analyses)
    if retrieved_chunks:
        blocks.append("\n=== COMPUTED CHART DATA ===")
        blocks.extend(f"[{ch['source']}] {ch['text']}" for ch in retrieved_chunks)
    return "\n".join(blocks)


def build_chat_context(query, chart, ref_date=None):
    today_str = ref_date or datetime.date.today().isoformat()
    dates = extract_dates_from_query(query, today_str)
    date_analyses = [engine.analyze_date(chart, d) for d in dates]
    ref_for_hor = dates[0] if dates else today_str
    hor_info = horizons.compute_horizons(chart, ref_for_hor)
    today_info = date_analyses[0] if date_analyses else engine.analyze_date(chart, today_str)
    chunks = chart_to_chunks(chart, today_info)
    retrieved = retrieve_top_chunks(query, chunks, k=6)
    sys_prompt = build_system_prompt(chart, date_analyses, hor_info, retrieved)
    return {
        "system_prompt": sys_prompt,
        "live_dates_computed": dates,
        "citations": list(dict.fromkeys(c["source"] for c in retrieved)),
        "fallback_reply": offline_respond(query, chart, date_analyses, hor_info, retrieved),
    }


def ask_chatbot(query, chart, history=None, backend="auto", model=None, api_key=None, ref_date=None):
    history = history or []
    ctx = build_chat_context(query, chart, ref_date=ref_date)

    msgs = [{"role": "system", "content": ctx["system_prompt"]}]
    for h in history[-8:]:
        if h.get("role") in ("user", "assistant") and h.get("content"):
            msgs.append({"role": h["role"], "content": h["content"]})
    msgs.append({"role": "user", "content": query})

    norm_backend = "vidyut-core" if backend == "offline" else (backend or "auto")
    used_backend = norm_backend
    warning = None
    reply = None

    if norm_backend in ("auto", "vidyut-llm"):
        llm_url = os.environ.get("VIDYUT_LLM_URL", "").strip()
        if llm_url:
            m = model or os.environ.get("VIDYUT_LLM_MODEL", "vidyut-astro-1.5b")
            tok = os.environ.get("VIDYUT_LLM_TOKEN", "").strip() or None
            try:
                reply = call_vidyut_llm(llm_url, msgs, model=m, token=tok)
                used_backend = f"vidyut-llm ({m})"
            except Exception:
                warning = "Vidyut LLM Space waking up or not configured; answered via Vidyut Core Engine."
        elif norm_backend == "vidyut-llm":
            warning = "Vidyut LLM Space waking up or not configured; answered via Vidyut Core Engine."

    if reply is None:
        reply = ctx["fallback_reply"]
        used_backend = "vidyut-core-engine"

    return {
        "reply": reply,
        "backend_used": used_backend,
        "warning": warning,
        "live_dates_computed": ctx["live_dates_computed"],
        "citations": ctx["citations"],
    }
