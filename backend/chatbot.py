#!/usr/bin/env python3
"""Cloud-ready Grounded AI Chatbot (Groq / Gemini / OpenRouter / Offline Astro-RAG).

Injects live Daily, Weekly, Monthly, and Yearly horizons plus any specific dates
mentioned in the query so answers are strictly grounded in Swiss Ephemeris facts.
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
            "source": "01_Parashari_Core",
            "text": (
                f"Birth: {prof['name']}, {prof['dob']} {prof['time']} (TST {prof['tst']}) at {prof['place']}. "
                f"Sidereal Lagna: {para['lagna']['dms']} ({para['lagna']['nak']}), Moon Rashi: {para['rashi']['sign_name']} "
                f"({para['panchanga']['nakshatra']}), Tithi: {para['panchanga']['tithi']}. "
                f"Yogas: {'; '.join(para['yogas'])}. SAV Sum={para['sav_sum']}, H11={para['sav_by_house'][11]}, "
                f"H4={para['sav_by_house'][4]}, H7={para['sav_by_house'][7]}. "
                "Grahas: " + ", ".join(f"{p} H{g['house']} {g['dms']} ({g['dignity']})" for p, g in para["grahas"].items())
            ),
        },
        {
            "source": "01_Parashari_Dashas",
            "text": "Vimshottari Mahadashas: " + "; ".join(f"{m['lord']} ({m['start']} to {m['end']})" for m in para["vimshottari"]) +
                    ". Ashtottari Mahadashas: " + "; ".join(f"{a['lord']} ({a['start']} to {a['end']})" for a in para["ashtottari"]),
        },
        {
            "source": "02_KP_Paddhati",
            "text": (
                f"KP Ruling Planets: Day={kp['ruling_planets']['day_lord']}, Moon={kp['ruling_planets']['moon_sign']}/{kp['ruling_planets']['moon_star']}/{kp['ruling_planets']['moon_sub']}, "
                f"Lagna={kp['ruling_planets']['lagna_sign']}/{kp['ruling_planets']['lagna_star']}/{kp['ruling_planets']['lagna_sub']}. "
                f"KP Cusps: H2 Sub={kp['cusps'][1]['sub_lord']}, H4 Sub={kp['cusps'][3]['sub_lord']}, "
                f"H7 Sub={kp['cusps'][6]['sub_lord']}, H10 Sub={kp['cusps'][9]['sub_lord']}, H11 Sub={kp['cusps'][10]['sub_lord']}."
            ),
        },
        {
            "source": "03_Jaimini_04_LalKitab_05_Nadi",
            "text": (
                f"Jaimini: AK={para['jaimini']['chara_karakas']['Atmakaraka (AK)']['planet']}, "
                f"AmK={para['jaimini']['chara_karakas']['Amatyakaraka (AmK)']['planet']}, "
                f"AL={para['jaimini']['arudha_lagna']}, UL={para['jaimini']['upapada_lagna']}, "
                f"Karakamsha={para['jaimini']['karakamsha']}. "
                f"Lal Kitab Rinas: {', '.join(lk['rinas']) or 'None'}. "
                "Nadi Trikonas: " + "; ".join(f"{k}: {', '.join(x['planet']+'('+x['sign']+')' for x in v)}" for k, v in chart["bnn"]["trikonas"].items())
            ),
        },
        {
            "source": "20_Chinese_BaZi",
            "text": (
                "BaZi Pillars: " + " | ".join(f"{p['name']}: {p['zh']} {p['py']} ({p['ten_god']}, {p['nayin']})" for p in bazi["pillars"]) +
                f". Day Master: {bazi['day_master']} ({'Strong' if bazi['dm_strong'] else 'Weak'}, support {bazi['support_pct']}%). "
                f"Elements %: {bazi['elem_pct']}. Useful Gods: {', '.join(bazi['useful_gods'])}. "
                f"Hua Gai pillars: {bazi['hua_gai_pillars']}. Kong Wang: {bazi['kong_wang_branches']}. "
                f"Da Yun (starts age {bazi['da_yun_start_age']} on {bazi['da_yun_onset']}): " +
                "; ".join(f"{d['years']} {d['pillar']['zh']} {d['pillar']['py']} ({d['ten_god']})" for d in bazi["da_yun"][:6])
            ),
        },
        {
            "source": "11_Hellenistic_Astrology",
            "text": (
                f"Sect: {hell['sect']}, Tropical Asc: {hell['asc']}, MC: {hell['mc']}. "
                f"Lot of Fortune: {hell['lot_of_fortune']['dms']}, Lot of Spirit: {hell['lot_of_spirit']['dms']}. "
                "Whole Sign: " + ", ".join(f"{p} WS H{v['ws_house']} {v['sign_name']}" for p, v in hell["ws_planets"].items()) +
                ". ZR Spirit L1: " + "; ".join(f"{x['sign_name']} ({x['start']} to {x['end']})" for x in hell["zr_spirit"][:4])
            ),
        },
        {
            "source": "17_Human_Design",
            "text": (
                f"Human Design Type: {hd['type']}, Strategy: {hd['strategy']}, Authority: {hd['authority']}, "
                f"Profile: {hd['profile']}, Definition: {hd['definition']}, Design Epoch: {hd['design_datetime']}. "
                f"Personality Sun: {hd['personality']['Sun']['label']} ({hd['personality']['Sun']['name']}), "
                f"Moon: {hd['personality']['Moon']['label']} ({hd['personality']['Moon']['name']}). "
                f"Defined Centers: {', '.join(hd['defined_centers'])}. Open Centers: {', '.join(hd['open_centers'])}. "
                f"Channels: {'; '.join(c['channel']+' '+c['name'] for c in hd['defined_channels'])}."
            ),
        },
        {
            "source": "Supporting_Best_Combo",
            "text": (
                f"Javanese Weton: {sup['javanese_weton']} (Neptu {sup['neptu']} - {sup['lakuning']}). "
                f"Tibetan Mewa: {sup['tibetan_mewa']}. Vietnamese Kua: {sup['vietnamese_kua']} ({sup['kua_group']}), "
                f"Favorable Directions: {', '.join(sup['favorable_directions'])}. "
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
        f"### Live Computed Snapshot for `{dinfo['date']}` (Age {h['completed_age']})",
        f"- **Vimshottari Dasha:** {v['md']} ({v.get('md_range','')}) -> {v['ad']} ({v.get('ad_range','')}) -> {v['pd']} ({v.get('pd_range','')})",
        f"- **Ashtottari MD:** {dinfo['ashtottari']['md']} ({dinfo['ashtottari']['range']})",
        f"- **Chinese BaZi:** Annual `{bz['annual_pillar']['zh']} {bz['annual_pillar']['py']}` ({bz['annual_pillar']['nayin']}) | "
        f"Solar Month `{bz['month_pillar']['zh']} {bz['month_pillar']['py']}` | Active Da Yun: `{dy}`",
        f"- **BaZi Natal Interactions:** {'; '.join(bz['interactions']) or 'No direct Branch Clash/Fu Yin'}",
        f"- **Hellenistic:** Profection H{h['profection_house']} {h['profection_sign']} (Lord: {h['lord_of_year']}) | "
        f"ZR Spirit: {zs.get('l1','?')}/{zs.get('l2','?')} ({zs.get('l2_range','')}{' [Fortune-Peak]' if zs.get('fortune_peak') else ''}) | "
        f"ZR Fortune: {zf.get('l1','?')}/{zf.get('l2','?')}",
        f"- **Tight Sidereal Transit Hits:** {'; '.join(dinfo['sidereal_hits']) or 'None within 3.5°'}",
        f"- **Tight Tropical Transit Hits:** {'; '.join(dinfo['tropical_hits']) or 'None within 2.5°'}",
    ])


def format_horizons_block(hor):
    d = hor["daily"]
    w = hor["weekly"]
    m = hor["monthly"]
    y = hor["yearly"]
    return "\n".join([
        f"### Daily Horizon (`{d['date']}`, {d['weekday']}) — Score: **{d['score']}/100 ({d['vibe']})**",
        f"- **Moon & Panchanga:** {d['moon_sign']} (Natal H{d['moon_house_lagna']}) | {d['panchanga']['tithi']}, {d['panchanga']['nakshatra']} | Tarabala: {d['tarabala']} | Chandrabala: H{d['chandrabala_house']} ({d['chandrabala_status']}) | SAV: {d['sav_bindus']}",
        f"- **Timing Windows:** Abhijit Muhurta `{d['abhijit_muhurta']}` | Rahu Kalam `{d['rahu_kalam']}`",
        f"- **BaZi Day:** `{d['bazi_day_pillar']}` ({d['bazi_ten_god']}) | Day Officer: {d['day_officer']}",
        f"### Weekly Horizon (`{w['start_date']}` to `{w['end_date']}`) — Avg Score: **{w['avg_score']}/100**",
        f"- **Best Day:** {w['best_day']['weekday']} `{w['best_day']['date']}` ({w['best_day']['score']}/100 — {w['best_day']['reason']})",
        f"- **Rest / Low-Key Day:** {w['rest_day']['weekday']} `{w['rest_day']['date']}` ({w['rest_day']['score']}/100 — {w['rest_day']['reason']})",
        f"### Monthly Horizon (`{m['month_label']}`) — Avg Score: **{m['avg_score']}/100**",
        f"- **Lunations:** " + ("; ".join(f"{l['kind']} {l['datetime']} in Sidereal {l['sidereal']} (H{l['sidereal_house']}){' [ECLIPSE WINDOW]' if l['eclipse_window'] else ''}" for l in m["lunations"]) or "None"),
        f"- **BaZi Month:** {m['bazi_month_pillar']}" + (f" | Solar Term: {m['jie_transition']}" if m["jie_transition"] else ""),
        f"### Yearly Horizon (`{y['year']}`)",
        f"- **Sidereal Solar Return:** {y['solar_return_dt']} | Varsha Lagna {y['varsha_lagna']} | Muntha {y['muntha']}",
        f"- **Hellenistic Age {y['hellenistic_bday']['completed_age']}:** Profection H{y['hellenistic_bday']['profection_house']} {y['hellenistic_bday']['profection_sign']} (Lord: {y['hellenistic_bday']['lord_of_year']})",
        f"- **BaZi Year:** `{y['bazi']['annual_pillar']}` ({y['bazi']['ten_god']}, {y['bazi']['nayin']}) | Da Yun: {y['bazi']['da_yun']} | Alerts: {'; '.join(y['bazi']['alerts']) or 'Steady'}",
        f"- **Slow Transits:** {y['slow_transits']['saturn']} | {y['slow_transits']['jupiter']}",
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
    if any(k in q for k in ("today", "daily", "week", "weekly", "month", "monthly", "year", "yearly", "forecast", "horoscope")):
        sections.append(format_horizons_block(hor_info))

    if date_analyses and not any(k in q for k in ("today", "daily", "week", "weekly", "month", "monthly", "year", "yearly")):
        sections.extend(format_date_block(d) for d in date_analyses)

    matched = False
    if any(k in q for k in ("career", "job", "work", "money", "wealth", "startup", "business", "profession")):
        matched = True
        ak = para["jaimini"]["chara_karakas"]["Atmakaraka (AK)"]["planet"]
        amk = para["jaimini"]["chara_karakas"]["Amatyakaraka (AmK)"]["planet"]
        sections.append(
            "### Career & Wealth (Best-Combo: Jaimini + KP + BaZi + HD)\n"
            f"- **Vedic & KP:** `SAV H11 = {para['sav_by_house'][11]}` | Jaimini **AK {ak} & AmK {amk}** with Arudha Lagna **{para['jaimini']['arudha_lagna']}** | KP 10th Cusp Sub-Lord **{kp['cusps'][9]['sub_lord']}**, 2nd Sub-Lord **{kp['cusps'][1]['sub_lord']}**.\n"
            f"- **BaZi:** Day Master **{bazi['day_master']}** ({'Strong' if bazi['dm_strong'] else 'Moderate'}) | Useful Gods: **{', '.join(bazi['useful_gods'])}**.\n"
            f"- **Human Design Execution:** **{hd['type']} ({hd['profile']})** — verify big ideas via **{hd['authority']}** + focused logic, then test a small real-world version."
        )
    if any(k in q for k in ("decid", "decision", "choice", "overthink", "mind", "brain", "think", "personality", "myself")):
        matched = True
        sections.append(
            "### Mind & Decision Wiring (Best-Combo: Human Design + Parashari + BaZi)\n"
            f"- **Human Design:** **{hd['type']}** | **{hd['authority']}** | **Profile {hd['profile']}** | Personality Sun **Gate {hd['personality']['Sun']['label']} ({hd['personality']['Sun']['name']})**.\n"
            f"- **Vedic & BaZi:** **{para['lagna']['sign_name']} Lagna**, Moon in **{para['rashi']['sign_name']} ({para['panchanga']['nakshatra']})**, Mercury **H{g['Mercury']['house']} ({g['Mercury']['sign_name']}{' R' if g['Mercury']['retro'] else ''})**, BaZi **{bazi['day_master']}**."
        )
    if any(k in q for k in ("love", "marriage", "wife", "partner", "friend", "relationship", "trust", "people", "bond")):
        matched = True
        sections.append(
            "### Bonds & Inner Circle (Best-Combo: Parashari + Hellenistic + Weton + HD)\n"
            f"- **Boundaries & Loyalty:** Vedic **H11 SAV = {para['sav_by_house'][11]}** (Venus H{g['Venus']['house']} {g['Venus']['sign_name']}, Mars H{g['Mars']['house']} {g['Mars']['sign_name']}), Hellenistic **7th WS = {engine.SIGNS[(chart['hellenistic']['asc_sign']+6)%12]}**, Javanese **{sup['javanese_weton']} ({sup['lakuning']})**.\n"
            f"- **Energy Boundary:** **{len(hd['open_centers'])} Open Centers** in Human Design."
        )
    if any(k in q for k in ("energy", "health", "colour", "color", "hair", "sleep", "stress", "recharge", "environment", "direction")):
        matched = True
        sections.append(
            "### Energy, Environment & Spatial Alignment (Best-Combo: BaZi + HD + Mewa + Kua)\n"
            f"- **BaZi Elements:** Water **{bazi['elem_pct']['Water']}%**, Fire **{bazi['elem_pct']['Fire']}%**, Wood **{bazi['elem_pct']['Wood']}%** | Useful Gods: **{', '.join(bazi['useful_gods'])}**.\n"
            f"- **Mewa & Kua:** Tibetan **{sup['tibetan_mewa']}** | Vietnamese **Kua {sup['vietnamese_kua']}**: favorable directions **{', '.join(sup['favorable_directions'])}**."
        )

    if not matched and not date_analyses and not sections:
        today_info = engine.analyze_date(chart, datetime.date.today().isoformat())
        combo = engine.synthesize_best_combo(chart, today_info)
        sections.append(f"### Best-Combo Overview for **{prof['name']}**\n" + "\n".join(f"- **{c['title']}:** {c['summary']}" for c in combo))

    if retrieved_chunks:
        cites = ", ".join(dict.fromkeys(c["source"] for c in retrieved_chunks[:4]))
        sections.append(f"*Grounded in `{cites}` (Offline Smart Astro-RAG — deterministic, zero cost).*")
    return "\n\n".join(sections)


def available_cloud_providers():
    out = []
    if os.environ.get("GROQ_API_KEY"):
        out.append("groq")
    if os.environ.get("GEMINI_API_KEY"):
        out.append("gemini")
    if os.environ.get("OPENROUTER_API_KEY"):
        out.append("openrouter")
    out.append("offline")
    return out


def call_gemini(messages, system_prompt, api_key, model="gemini-2.5-flash"):
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
    contents = [{"role": ("model" if m["role"] == "assistant" else "user"), "parts": [{"text": m["content"]}]}
                for m in messages if m["role"] != "system"]
    payload = {
        "system_instruction": {"parts": [{"text": system_prompt}]},
        "contents": contents,
        "generationConfig": {"temperature": 0.4, "maxOutputTokens": 1400},
    }
    req = urllib.request.Request(url, data=json.dumps(payload).encode("utf-8"),
                                 headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=45) as resp:
        return json.loads(resp.read().decode("utf-8"))["candidates"][0]["content"]["parts"][0]["text"]


def call_openai_compat(url, messages, api_key, model, extra_headers=None):
    headers = {"Content-Type": "application/json", "Authorization": f"Bearer {api_key}"}
    if extra_headers:
        headers.update(extra_headers)
    payload = {"model": model, "messages": messages, "temperature": 0.4, "max_tokens": 1400}
    req = urllib.request.Request(url, data=json.dumps(payload).encode("utf-8"), headers=headers, method="POST")
    with urllib.request.urlopen(req, timeout=45) as resp:
        return json.loads(resp.read().decode("utf-8"))["choices"][0]["message"]["content"]


def build_system_prompt(chart, date_analyses, hor_info, retrieved_chunks):
    prof = chart["profile"]
    today_info = date_analyses[0] if date_analyses else engine.analyze_date(chart, datetime.date.today().isoformat())
    combo = engine.synthesize_best_combo(chart, today_info)
    blocks = [
        f"You are DoodleAstro AI, a grounded astrological analyst helping {prof['name']} ({prof['dob']} {prof['time']} at {prof['place']}).",
        "RULES: Rely ONLY on the computed astronomical/astrological facts below. Never invent planet degrees, dates, or scores. Cite systems and exact dates clearly.",
        "",
        "=== BEST-COMBO DOMAIN SUMMARY ===",
        "\n".join(f"- {c['title']} [{c['combo']}]: {c['summary']}" for c in combo),
        "",
        "=== MULTI-HORIZON FORECAST (DAILY / WEEKLY / MONTHLY / YEARLY) ===",
        format_horizons_block(hor_info),
    ]
    if date_analyses:
        blocks.append("\n=== LIVE COMPUTED DATE SNAPSHOTS ===")
        blocks.extend(format_date_block(d) for d in date_analyses)
    if retrieved_chunks:
        blocks.append("\n=== COMPUTED CHART DATA ===")
        blocks.extend(f"[{ch['source']}] {ch['text']}" for ch in retrieved_chunks)
    return "\n".join(blocks)


def ask_chatbot(query, chart, history=None, backend="auto", model=None, api_key=None, ref_date=None):
    history = history or []
    today_str = ref_date or datetime.date.today().isoformat()
    dates = extract_dates_from_query(query, today_str)
    date_analyses = [engine.analyze_date(chart, d) for d in dates]
    ref_for_hor = dates[0] if dates else today_str
    hor_info = horizons.compute_horizons(chart, ref_for_hor)
    today_info = date_analyses[0] if date_analyses else engine.analyze_date(chart, today_str)
    chunks = chart_to_chunks(chart, today_info)
    retrieved = retrieve_top_chunks(query, chunks, k=6)
    sys_prompt = build_system_prompt(chart, date_analyses, hor_info, retrieved)

    msgs = [{"role": "system", "content": sys_prompt}]
    for h in history[-8:]:
        if h.get("role") in ("user", "assistant") and h.get("content"):
            msgs.append({"role": h["role"], "content": h["content"]})
    msgs.append({"role": "user", "content": query})

    used_backend = backend
    warning = None
    reply = None

    def try_provider(prov, key_override=None):
        if prov == "groq":
            k = key_override or os.environ.get("GROQ_API_KEY")
            if not k:
                return None, None
            m = model or "llama-3.3-70b-versatile"
            return call_openai_compat("https://api.groq.com/openai/v1/chat/completions", msgs, k, m), f"groq ({m})"
        if prov == "gemini":
            k = key_override or os.environ.get("GEMINI_API_KEY")
            if not k:
                return None, None
            m = model or "gemini-2.5-flash"
            return call_gemini(msgs, sys_prompt, k, m), f"gemini ({m})"
        if prov == "openrouter":
            k = key_override or os.environ.get("OPENROUTER_API_KEY")
            if not k:
                return None, None
            m = model or "meta-llama/llama-3.3-70b-instruct:free"
            return call_openai_compat("https://openrouter.ai/api/v1/chat/completions", msgs, k, m,
                                      {"HTTP-Referer": "https://vercel.app", "X-Title": "DoodleAstro AI"}), f"openrouter ({m})"
        return None, None

    if backend == "auto":
        for prov in ("groq", "gemini", "openrouter"):
            try:
                reply, used_backend = try_provider(prov)
                if reply:
                    break
            except Exception as e:
                warning = f"{prov} unavailable; fell back."
    elif backend in ("groq", "gemini", "openrouter"):
        try:
            reply, used_backend = try_provider(backend, api_key)
            if not reply:
                warning = f"No {backend} API key configured; used Offline Astro-RAG."
        except Exception:
            warning = f"{backend} request failed; used Offline Astro-RAG."

    if reply is None:
        reply = offline_respond(query, chart, date_analyses, hor_info, retrieved)
        used_backend = "offline-astro-rag"

    return {
        "reply": reply,
        "backend_used": used_backend,
        "warning": warning,
        "live_dates_computed": dates,
        "citations": list(dict.fromkeys(c["source"] for c in retrieved)),
    }
