#!/usr/bin/env python3
"""Vidyut Human-Readable AI Guide.

Grounds every answer in `astro_deep.deep_reading`, live horizons, and
date-specific Swiss Ephemeris calculations. Supports optional server-side
Gemini / Groq / OpenAI / HF Space LLMs, with a rich plain-English built-in
explainer (zero made-up jargon, zero robotic telemetry dumps).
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
import astro_deep
import proof
import forensic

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
    dr = astro_deep.deep_reading(chart, today_info["date"])
    chunks = []
    for sec in dr["sections"]:
        chunks.append({
            "source": sec["title"],
            "text": f"{sec['headline']}. " + " ".join(sec["paragraphs"]),
        })
    return chunks


def retrieve_top_chunks(query, chunks, k=4):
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


def _sec_markdown(sec):
    paras = "\n\n".join(sec["paragraphs"])
    tips = "\n".join(f"- {t}" for t in sec["takeaways"])
    return f"### {sec['title']} ({sec['headline']})\n{paras}\n\n**What to do:**\n{tips}"


def offline_respond(query, chart, date_analyses, hor_info, retrieved_chunks):
    q = query.lower()
    ref_str = hor_info["ref_date"]
    dr = astro_deep.deep_reading(chart, ref_str)
    sec_map = {s["key"]: s for s in dr["sections"]}
    lk = guide.luck_of_day(chart, hor_info, "overall")
    d = hor_info["daily"]
    w = hor_info["weekly"]

    # 1. Card "Explain in simple words"
    if any(k in q for k in ("explain what this part", "simple everyday words", "in simple words")):
        m_q = re.search(r'"([^"]+)"', query)
        card_txt = (m_q.group(1) if m_q else query).lower()
        parts = []
        if any(t in card_txt for t in ("chapter", "dasha", "saturn", "venus", "jupiter", "rahu", "ketu", "mercury", "sun", "moon", "mars")):
            parts.append("\n\n".join(sec_map["chapter"]["paragraphs"][:2]))
        elif any(t in card_txt for t in ("career", "work", "10th", "job")):
            parts.append("\n\n".join(sec_map["career"]["paragraphs"]))
        elif any(t in card_txt for t in ("love", "marriage", "7th", "partner")):
            parts.append("\n\n".join(sec_map["love"]["paragraphs"]))
        elif any(t in card_txt for t in ("money", "wealth", "2nd", "11th")):
            parts.append("\n\n".join(sec_map["money"]["paragraphs"]))
        else:
            parts.append(
                f"Right now your overall day score is **{lk['score']}/100 ({lk['headline']})**. "
                f"{lk['advice']} Your best window for important talks or action is **{lk['lucky']['time']}**, "
                f"while **{lk['lucky']['avoid_time'] or 'Rahu Kalam'}** is better kept for routine tasks."
            )
        return (
            "### Plain-English Breakdown\n" + "\n\n".join(parts) +
            "\n\n### Practical Takeaway\n"
            f"- **Best move today:** {lk['habits'][0] if lk['habits'] else 'Focus on one meaningful priority.'}\n"
            f"- **Timing:** Use `{lk['lucky']['time']}` for key conversations."
        )

    out = []

    # 2. Specific past/future date in query
    explicit_dates = [da for da in date_analyses if da["date"] != ref_str]
    if explicit_dates:
        da = explicit_dates[0]
        rv = proof.reverse_date_check(chart, da["date"])
        p = rv["primary"]
        out.append(
            f"### What Was Active on `{da['date']}`\n"
            f"- **Main Theme:** {p['label']} ({p.get('domain_hit', '')}) — {p['plain_guess']}\n"
            f"- **Life Chapter:** {rv['sky_snapshot']['chapter']} | **BaZi:** {rv['sky_snapshot']['bazi_year_month']} | **Mode:** {rv['sky_snapshot'].get('precision_mode', 'exact')}\n"
            f"- **Sky Signals:** {'; '.join(p['signals']) or rv['sky_snapshot']['day_summary']}"
        )

    # 3. Topic routing
    matched = False
    if any(k in q for k in ("today", "luck", "lucky", "best hour", "best time", "this week", "daily", "forecast")):
        matched = True
        out.append(
            f"### Today ({lk['date']}, {lk['weekday']}) — {lk['score']}/100 ({lk['headline']})\n"
            f"{lk['advice']}\n\n"
            f"- **Best Time to Act:** `{lk['lucky']['time']}`\n"
            f"- **Avoid Starting Big Things:** `{lk['lucky']['avoid_time'] or '-'}`\n"
            f"- **Best Day This Week:** **{w['best_day']['weekday']} ({w['best_day']['date']})** — {w['best_day']['score']}/100"
        )
    if any(k in q for k in ("chapter", "dasha", "antardasha", "right now", "currently", "2026", "2027", "transit")):
        matched = True
        out.append(_sec_markdown(sec_map["chapter"]))
    if any(k in q for k in ("personality", "who am i", "myself", "strength", "yoga", "wiring")):
        matched = True
        out.append(_sec_markdown(sec_map["personality"]))
    if any(k in q for k in ("career", "job", "work", "business", "startup", "profession")):
        matched = True
        out.append(_sec_markdown(sec_map["career"]))
    if any(k in q for k in ("love", "marriage", "wife", "husband", "partner", "relationship", "dating")):
        matched = True
        out.append(_sec_markdown(sec_map["love"]))
    if any(k in q for k in ("money", "wealth", "finance", "income", "rich")):
        matched = True
        out.append(_sec_markdown(sec_map["money"]))
    if any(k in q for k in ("health", "stress", "sleep", "energy", "anxiety", "tired")):
        matched = True
        out.append(_sec_markdown(sec_map["health"]))
    if any(k in q for k in ("injury", "accident", "burn", "scar", "mark", "head", "face", "childhood", "surgery", "forensic")):
        matched = True
        fs = forensic.forensic_scan(chart, ref_str)
        pp = fs["primary_physical"]
        cw = ", ".join(f"{w['month_year']} (Age {w['age']}, {w['chapter']})" for w in fs["childhood_windows"][:2]) or "None flagged"
        yw = ", ".join(f"{w['month_year']} (Age {w['age']}, {w['chapter']})" for w in fs["youth_adult_windows"][:2]) or "None flagged"
        out.append(
            f"### Forensic Physical & Mark Signature\n"
            f"- **Body Zone:** {pp['body_area']}\n"
            f"- **Likely Cause / Material:** {pp['likely_cause']} — {pp['cause_detail']}\n"
            f"- **Childhood Trigger Windows (Ages 1–12):** {cw}\n"
            f"- **Youth / Adult Trigger Windows (13+):** {yw}"
        )

    if not matched and not out:
        out.append(_sec_markdown(sec_map["personality"]))
        out.append(_sec_markdown(sec_map["chapter"]))

    return "\n\n".join(out)


def llm_status():
    if os.environ.get("GEMINI_API_KEY", "").strip():
        return "gemini-ready"
    if os.environ.get("GROQ_API_KEY", "").strip():
        return "groq-ready"
    if os.environ.get("OPENAI_API_KEY", "").strip():
        return "openai-ready"
    if os.environ.get("VIDYUT_LLM_URL", "").strip():
        return "vidyut-llm-hf"
    return "vidyut-core-ready"


def available_providers():
    provs = ["vidyut-core"]
    if any(os.environ.get(k, "").strip() for k in ("GEMINI_API_KEY", "GROQ_API_KEY", "OPENAI_API_KEY", "VIDYUT_LLM_URL")):
        provs.insert(0, "vidyut-llm")
    return provs


available_cloud_providers = available_providers


def call_vidyut_llm(url, messages, model="vidyut-astro-1.5b", token=None):
    endpoint = url.rstrip("/")
    if not endpoint.endswith("/v1/chat/completions"):
        endpoint = f"{endpoint}/v1/chat/completions"
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    payload = {"model": model, "messages": messages, "temperature": 0.15, "max_tokens": 1200}
    req = urllib.request.Request(endpoint, data=json.dumps(payload).encode("utf-8"), headers=headers, method="POST")
    with urllib.request.urlopen(req, timeout=50) as resp:
        return json.loads(resp.read().decode("utf-8"))["choices"][0]["message"]["content"]


def _call_cloud_llm(messages):
    gem = os.environ.get("GEMINI_API_KEY", "").strip()
    if gem:
        m = os.environ.get("GEMINI_MODEL", "gemini-2.5-flash")
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{m}:generateContent?key={gem}"
        sys_txt = "\n".join(x["content"] for x in messages if x["role"] == "system")
        usr_txt = "\n\n".join(f"{x['role'].upper()}: {x['content']}" for x in messages if x["role"] != "system")
        payload = {"systemInstruction": {"parts": [{"text": sys_txt}]}, "contents": [{"parts": [{"text": usr_txt}]}]}
        req = urllib.request.Request(url, data=json.dumps(payload).encode("utf-8"), headers={"Content-Type": "application/json"}, method="POST")
        with urllib.request.urlopen(req, timeout=40) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        return data["candidates"][0]["content"]["parts"][0]["text"], f"gemini ({m})"

    groq = os.environ.get("GROQ_API_KEY", "").strip()
    if groq:
        m = os.environ.get("GROQ_MODEL", "llama-3.3-70b-versatile")
        return call_vidyut_llm("https://api.groq.com/openai", messages, model=m, token=groq), f"groq ({m})"

    oai = os.environ.get("OPENAI_API_KEY", "").strip()
    if oai:
        m = os.environ.get("OPENAI_MODEL", "gpt-4o-mini")
        return call_vidyut_llm("https://api.openai.com", messages, model=m, token=oai), f"openai ({m})"

    return None, None


def build_system_prompt(chart, date_analyses, hor_info, retrieved_chunks):
    prof = chart["profile"]
    dr = astro_deep.deep_reading(chart, hor_info["ref_date"])
    blocks = [
        f"You are Vidyut, a warm, clear, plain-English astrologer speaking directly to {prof['name']} ({prof['dob']} {prof['time']} at {prof['place']}).",
        "STRICT VIDYUT RULE: Speak like a smart, empathetic human—never dump raw JSON or robot telemetry. Never use made-up jargon like 'Apex Spark', 'Static Drift', 'Star Beat', 'Zone Battery', or 'Circuit Map'. Use real, simple English and cite the actual houses, planets, and dasha chapters below.",
        "",
        f"Rising: {dr['hero']['rising']} | Moon: {dr['hero']['moon']} | Active Chapter: {dr['hero']['active_chapter']} | Precision: {dr['hero'].get('precision_mode', 'exact')}",
        "Key Yogas: " + "; ".join(f"{y['name']}: {y['plain']}" for y in dr["hero"]["yogas"]),
        "Live Transits: " + " | ".join(dr["transits"]),
        "",
        "=== DEEP READING CONTEXT ===",
    ]
    for ch in retrieved_chunks:
        blocks.append(f"[{ch['source']}] {ch['text']}")
    try:
        fs = forensic.forensic_scan(chart, hor_info["ref_date"])
        pp = fs["primary_physical"]
        cw = ", ".join(f"{w['month_year']} (Age {w['age']})" for w in fs["childhood_windows"][:2])
        yw = ", ".join(f"{w['month_year']} (Age {w['age']})" for w in fs["youth_adult_windows"][:2])
        blocks.append("")
        blocks.append("=== FORENSIC SIGNATURES ===")
        blocks.append(f"Primary Physical Zone: {pp['body_area']} | Cause: {pp['likely_cause']} | Childhood: {cw} | Youth/Adult: {yw}")
    except Exception:
        pass
    return "\n".join(blocks)


def build_chat_context(query, chart, ref_date=None):
    today_str = ref_date or datetime.date.today().isoformat()
    dates = extract_dates_from_query(query, today_str)
    date_analyses = [engine.analyze_date(chart, d) for d in dates]
    ref_for_hor = dates[0] if dates else today_str
    hor_info = horizons.compute_horizons(chart, ref_for_hor)
    today_info = date_analyses[0] if date_analyses else engine.analyze_date(chart, today_str)
    chunks = chart_to_chunks(chart, today_info)
    retrieved = retrieve_top_chunks(query, chunks, k=4)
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
                warning = "External LLM unavailable; answered via Vidyut Core Engine."
        else:
            try:
                reply, used_backend = _call_cloud_llm(msgs)
            except Exception:
                warning = "Cloud LLM unavailable; answered via Vidyut Core Engine."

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
