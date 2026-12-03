#!/usr/bin/env python3
"""Deep Core 3 Astrology Engine (Vedic Parashari + KP + BaZi/Western cross-check).

Computes Lagna-specific functional benefics/malefics/yogakarakas, house
lordships, classical Yogas, live slow transits (Saturn, Jupiter, Rahu/Ketu),
and multi-paragraph human-readable readings with zero made-up jargon.
"""
import datetime
import swisseph as swe

import engine
import guide

HOUSE_THEMES = {
    1: "identity, body, and personal independence",
    2: "money, family speech, and saved resources",
    3: "courage, communication, siblings, and self-effort",
    4: "home, mother, inner peace, and foundations",
    5: "creativity, romance, children, and sharp intellect",
    6: "daily work, competition, health habits, and problem-solving",
    7: "partnerships, marriage, and close one-on-one bonds",
    8: "sudden shifts, deep psychology, secrets, and transformation",
    9: "higher studies, beliefs, mentors/father, and long-distance growth",
    10: "career, public reputation, and leadership",
    11: "ambitions, friendships, networks, and financial gains",
    12: "rest, foreign lands, solitude, and hidden expenses",
}

RISING_TRAITS = [
    "Aries Rising gives you a direct, action-first presence. You learn fastest by jumping in rather than over-planning, and people notice your honesty immediately.",
    "Taurus Rising gives you a calm, grounded presence. You value stability, loyalty, and tangible results, and you rarely rush a decision once your mind is made up.",
    "Gemini Rising gives you a quick, curious mind. You connect ideas and people effortlessly, though your challenge is finishing what you start when new options appear.",
    "Cancer Rising makes you deeply perceptive and protective of the people you care about. You read moods in a room before anyone speaks, and your outer calm hides intense determination.",
    "Leo Rising gives you natural warmth and quiet authority. You take pride in what you build and naturally step up when a group needs direction.",
    "Virgo Rising gives you a sharp, analytical eye. You notice details others miss and feel best when your environment, skills, and daily routine are organized.",
    "Libra Rising gives you a diplomatic, balanced presence. You naturally see both sides of any situation and seek fairness, harmony, and aesthetic order.",
    "Scorpio Rising gives you quiet intensity and strong instincts. You don't open up easily, but when you commit to a goal or person, your focus is relentless.",
    "Sagittarius Rising gives you an optimistic, big-picture outlook. You crave freedom, learning, and meaning, and you bounce back quickly from setbacks.",
    "Capricorn Rising gives you a serious, self-reliant aura. You take responsibility early in life and build lasting success step by step.",
    "Aquarius Rising gives you an independent, future-focused mindset. You think outside conventional rules and care about fairness, systems, and original ideas.",
    "Pisces Rising gives you an empathetic, imaginative presence. You absorb the atmosphere around you easily and need quiet time to recharge your clarity.",
]

NAKSHATRA_TRAITS = {
    "Ashwini": "quick-acting, pioneering, and drawn to fixing things fast",
    "Bharani": "intense, enduring, and capable of carrying heavy responsibility",
    "Krittika": "sharp, principled, and unafraid to cut away what isn't working",
    "Rohini": "creative, steady, and drawn to beauty, comfort, and growth",
    "Mrigashira": "curious, restless, and always searching for deeper answers",
    "Ardra": "emotionally deep, sharp-minded, and forged through big turning points",
    "Punarvasu": "resilient, hopeful, and able to bounce back and rebuild",
    "Pushya": "nurturing, steady, and naturally protective of others",
    "Ashlesha": "perceptive, strategic, and able to read hidden motives",
    "Magha": "proud, traditional, and driven to leave a respected mark",
    "Purva Phalguni": "warm, expressive, and drawn to creativity and enjoyment",
    "Uttara Phalguni": "reliable, fair-minded, and built for long-term commitments",
    "Hasta": "skillful, practical, and sharp with hands-on problem solving",
    "Chitra": "artistic, driven, and focused on crafting something standout",
    "Swati": "independent, adaptable, and protective of personal freedom",
    "Vishakha": "determined, goal-focused, and willing to work patiently for a big aim",
    "Anuradha": "loyal, disciplined, and able to bridge very different people",
    "Jyeshtha": "protective, sharp, and often placed in senior or crisis roles",
    "Mula": "investigative, direct, and drawn to getting to the root of things",
    "Purva Ashadha": "persuasive, idealistic, and energized by big debates or causes",
    "Uttara Ashadha": "patient, principled, and built for lasting achievement",
    "Shravana": "observant, studious, and able to learn deeply by listening",
    "Dhanishta": "ambitious, rhythmic, and skilled at coordinating people or resources",
    "Shatabhisha": "independent, analytical, and drawn to unconventional solutions",
    "Purva Bhadrapada": "intense, idealistic, and capable of deep inner transformation",
    "Uttara Bhadrapada": "calm, wise, and steady even under heavy emotional weather",
    "Revati": "compassionate, imaginative, and naturally supportive of others",
}

BAZI_DM_TRAITS = {
    "Wood": "growth-oriented, principled, and energized by learning and new projects",
    "Fire": "expressive, warm, and energized by momentum, visibility, and inspiration",
    "Earth": "steady, protective, and energized by trust, routine, and practical building",
    "Metal": "decisive, structured, and energized by clarity, standards, and clean boundaries",
    "Water": "adaptable, reflective, and energized by strategy, flow, and deep thinking",
}

DASHA_STORIES = {
    "Sun": "confidence, authority, visibility, and stepping into leadership",
    "Moon": "emotional needs, home life, intuition, and close personal comfort",
    "Mars": "drive, courage, decisive action, and clearing obstacles",
    "Mercury": "learning, communication, business sense, and skill-building",
    "Jupiter": "growth, mentors, wisdom, and long-term expansion",
    "Venus": "relationships, comfort, creativity, and financial harmony",
    "Saturn": "discipline, patience, real-world responsibility, and lasting foundations",
    "Rahu": "ambition, unconventional paths, sudden leaps, and breaking old limits",
    "Ketu": "detachment, sharp intuition, inner clarity, and letting go of what's fake",
}

CAREER_DOMAINS = {
    "Sun": "leadership, administration, medicine, or independent authority",
    "Moon": "product/people care, hospitality, psychology, or public-facing roles",
    "Mars": "engineering, tech execution, defense, surgery, or competitive leadership",
    "Mercury": "software, data/analytics, systems, writing, or commerce",
    "Jupiter": "strategy, advisory, teaching, law, or finance",
    "Venus": "design, media, client relations, aesthetics, or luxury/finance",
    "Saturn": "structured engineering, operations, law, or long-term systems",
    "Rahu": "cutting-edge tech, foreign networks, unconventional startups, or media",
    "Ketu": "deep research, backend/coding mastery, or specialized niche work",
}

PARTNER_STYLE = {
    "Sun": "proud, strong-willed, and independent",
    "Moon": "nurturing, emotionally sensitive, and home-focused",
    "Mars": "passionate, direct, and high-energy",
    "Mercury": "witty, communicative, and intellectually sharp",
    "Jupiter": "principled, supportive, and growth-minded",
    "Venus": "affectionate, creative, and harmony-driven",
    "Saturn": "serious, loyal, and steady (often maturing later or feeling like an old soul)",
    "Rahu": "magnetic, unconventional, or from a different background",
    "Ketu": "intensely intuitive, selective, and protective of personal space",
}


def functional_roles(chart):
    """Compute Lagna-specific house lordships and functional benefic/malefic roles."""
    para = chart["parashari"]
    lagna_sign = para["lagna"]["sign"]
    grahas = para["grahas"]

    house_lords = {}
    owns = {p: [] for p in engine.PLANETS_7}
    for h in range(1, 13):
        s = (lagna_sign + h - 1) % 12
        lord = engine.SIGN_LORD[s]
        house_lords[h] = lord
        owns[lord].append(h)

    roles = {}
    for p in engine.PLANETS_7:
        oh = owns[p]
        has_kendra = any(h in (1, 4, 7, 10) for h in oh)
        has_trikona = any(h in (1, 5, 9) for h in oh)
        has_dusthana = any(h in (6, 8, 12) for h in oh)
        if has_kendra and has_trikona and 1 not in oh:
            role = "Yogakaraka"
            plain = f"your chart's star power planet (rules houses {' & '.join(map(str, oh))})"
        elif has_trikona and not has_dusthana:
            role = "Core Benefic"
            plain = f"a natural supporter (rules houses {' & '.join(map(str, oh))})"
        elif has_dusthana and not has_trikona and not any(h in (4, 7, 10) for h in oh):
            role = "Testing / Karmic"
            plain = f"a pressure-and-growth planet (rules houses {' & '.join(map(str, oh))})"
        else:
            role = "Growth / Mixed"
            plain = f"active in practical results (rules houses {' & '.join(map(str, oh))})"
        g = grahas[p]
        roles[p] = {
            "role": role, "owns": oh, "house": g["house"],
            "sign": g["sign_name"], "dignity": g["dignity"], "plain_role": plain,
            "strength_score": g.get("strength_score", 55),
            "strength_label": g.get("strength_label", "Steady"),
        }

    for node in ("Rahu", "Ketu"):
        g = grahas[node]
        disp = engine.SIGN_LORD[g["sign"]]
        roles[node] = {
            "role": "Karmic Amplifier",
            "owns": owns.get(disp, []),
            "house": g["house"],
            "sign": g["sign_name"],
            "dignity": g["dignity"],
            "plain_role": f"amplifies House {g['house']} ({HOUSE_THEMES[g['house']]}) through {disp}",
        }

    return {
        "lagna_sign": lagna_sign,
        "lagna_name": engine.SIGNS[lagna_sign],
        "house_lords": house_lords,
        "owns": owns,
        "roles": roles,
        "grahas": grahas,
    }


def detect_deep_yogas(chart, fr):
    """Detect classical Vedic yogas and explain them in plain everyday English."""
    g = fr["grahas"]
    owns = fr["owns"]
    yogas = []

    # 1. Gajakesari Yoga (Jupiter in 1, 4, 7, 10 from Moon)
    j_from_m = ((g["Jupiter"]["sign"] - g["Moon"]["sign"]) % 12) + 1
    if j_from_m in (1, 4, 7, 10):
        yogas.append({
            "name": "Gajakesari Yoga",
            "planets": "Jupiter & Moon",
            "plain": f"Jupiter sits in House {j_from_m} from your Moon, giving natural emotional resilience, good judgment under pressure, and respect from others.",
        })

    # 2. Budhaditya Yoga (Sun + Mercury same sign)
    if g["Sun"]["sign"] == g["Mercury"]["sign"]:
        yogas.append({
            "name": "Budhaditya Yoga",
            "planets": "Sun & Mercury",
            "plain": f"Sun and Mercury share House {g['Sun']['house']}, sharpening your intellect, communication, and ability to spot patterns quickly.",
        })

    # 3. Yogakaraka highlight
    for p, r in fr["roles"].items():
        if r["role"] == "Yogakaraka":
            yogas.append({
                "name": f"Yogakaraka {p}",
                "planets": p,
                "plain": f"{p} rules both a pillar house and a luck house for {fr['lagna_name']} Rising, sitting in House {r['house']} ({HOUSE_THEMES[r['house']]}). Whenever {p}'s chapter runs, life moves noticeably.",
            })

    # 4. Raja Yoga (Kendra + Trikona lord conjunction)
    kendras = {1, 4, 7, 10}
    trikonas = {1, 5, 9}
    k_lords = {p for p, hs in owns.items() if set(hs) & kendras}
    t_lords = {p for p, hs in owns.items() if set(hs) & trikonas}
    for kl in k_lords:
        for tl in t_lords:
            if kl < tl and g[kl]["sign"] == g[tl]["sign"]:
                h = g[kl]["house"]
                yogas.append({
                    "name": "Raja Yoga",
                    "planets": f"{kl} + {tl}",
                    "plain": f"{kl} and {tl} join in House {h} ({HOUSE_THEMES[h]}), combining effort with luck for strong rise when their chapters activate.",
                })
                break

    # 5. Vipareeta Raja Yoga (6/8/12 lord in 6/8/12)
    for p, hs in owns.items():
        if any(h in (6, 8, 12) for h in hs) and g[p]["house"] in (6, 8, 12) and not (set(hs) & {1, 5, 9}):
            yogas.append({
                "name": "Vipareeta Raja Yoga",
                "planets": p,
                "plain": f"{p} turns tough situations into comebacks—setbacks or sudden changes often clear the way for an unexpected win.",
            })
            break

    # 6. Grahan / Eclipse signature (Sun or Moon with Rahu/Ketu)
    for lum in ("Sun", "Moon"):
        for node in ("Rahu", "Ketu"):
            if g[lum]["sign"] == g[node]["sign"]:
                yogas.append({
                    "name": f"{lum}-{node} Intensity",
                    "planets": f"{lum} & {node}",
                    "plain": f"{lum} and {node} share House {g[lum]['house']}, giving unconventional ambition, deep curiosity, and a life path that doesn't follow a standard script.",
                })

    # 7. Saturn in 1st / 4th / 7th / 10th
    if g["Saturn"]["house"] in (1, 4, 7, 10):
        sh = g["Saturn"]["house"]
        yogas.append({
            "name": f"Saturn in House {sh}",
            "planets": "Saturn",
            "plain": f"Saturn in House {sh} ({HOUSE_THEMES[sh]}) means you take life seriously early on, but patience and steady work compound into rock-solid authority.",
        })

    # 8. Pancha Mahapurusha Yoga
    pm_names = {"Mars": "Ruchaka", "Mercury": "Bhadra", "Jupiter": "Hamsa", "Venus": "Malavya", "Saturn": "Sasha"}
    for p, yname in pm_names.items():
        if g[p]["house"] in (1, 4, 7, 10) and g[p]["dignity"] in ("Exalted", "Own Sign"):
            yogas.append({
                "name": f"{yname} Mahapurusha Yoga",
                "planets": p,
                "plain": f"{p} is {g[p]['dignity']} in pillar House {g[p]['house']}, giving standout natural strength in {HOUSE_THEMES[g[p]['house']]}.",
            })
            break

    # 9. Neecha Bhanga Raja Yoga
    for p, pg in g.items():
        if pg.get("neecha_bhanga"):
            yogas.append({
                "name": f"Neecha Bhanga ({p})",
                "planets": p,
                "plain": f"{p} starts challenged in {pg['sign_name']} but its debilitation cancels out—turning early struggle into a strong comeback.",
            })
            break

    # 10. Vargottama Power Planet
    for p, pg in g.items():
        if pg.get("vargottama") and pg.get("strength_score", 0) >= 65:
            yogas.append({
                "name": f"Vargottama {p}",
                "planets": p,
                "plain": f"{p} sits in {pg['sign_name']} in both your birth chart (D1) and Navamsha (D9), making its results unusually consistent and reliable.",
            })
            break

    return yogas[:6]


def analyze_house(chart, fr, house_num):
    """Analyze a house by lordship, occupants, Graha Drishti aspects, D9/D10, and Chandra Lagna."""
    para = chart["parashari"]
    grahas = fr["grahas"]
    lord = fr["house_lords"][house_num]
    lg = grahas[lord]
    occupants = [p for p, g in grahas.items() if g["house"] == house_num]
    aspecting = [
        p for p, g in grahas.items()
        if p not in occupants and house_num in engine.vedic_aspected_houses(p, g["house"])
    ]
    conjunctions = [p for p, g in grahas.items() if p != lord and g["sign"] == lg["sign"]]
    moon_sign = grahas["Moon"]["sign"]
    m_h_sign = (moon_sign + house_num - 1) % 12
    moon_occ = [p for p, g in grahas.items() if g["sign"] == m_h_sign]
    return {
        "house": house_num,
        "lord": lord,
        "lord_house": lg["house"],
        "lord_sign": lg["sign_name"],
        "lord_dignity": lg["dignity"],
        "lord_strength": lg.get("strength_score", 55),
        "lord_strength_label": lg.get("strength_label", "Steady"),
        "lord_d9": lg.get("d9_dignity", "Neutral"),
        "lord_d10": lg.get("d10_dignity", "Neutral"),
        "occupants": occupants,
        "aspecting": aspecting,
        "conjunctions": conjunctions,
        "sav": para["sav_by_house"][house_num],
        "moon_occupants": moon_occ,
    }


def live_slow_transits(chart, ref_date_str):
    """Compute real current sidereal slow transits (Saturn, Jupiter, Rahu, Ketu)."""
    y, m, d = [int(x) for x in ref_date_str.split("-")]
    tz = chart["profile"]["tz"]
    jd = swe.julday(y, m, d, 12.0 - tz, swe.GREG_CAL)
    sid = engine.calc_positions(jd, sidereal=True, mode=swe.SIDM_LAHIRI, include_outer=False, use_true_node=False)
    lagna_s = chart["parashari"]["lagna"]["sign"]
    moon_s = chart["parashari"]["grahas"]["Moon"]["sign"]
    natal_g = chart["parashari"]["grahas"]

    bullets = []
    sat_l = ((sid["Saturn"]["sign"] - lagna_s) % 12) + 1
    sat_m = ((sid["Saturn"]["sign"] - moon_s) % 12) + 1
    sat_bav = chart["parashari"]["bav"]["Saturn"][sid["Saturn"]["sign"]]
    sat_note = f"Saturn is in {sid['Saturn']['sign_name']} (House {sat_l}: {HOUSE_THEMES[sat_l]}, BAV {sat_bav}/8)."
    if sat_m in (12, 1, 2):
        sat_note += " This is Sade Sati (Saturn near your Moon)—a maturity-building phase asking for patience and clean habits."
    elif sat_m == 8:
        sat_note += " Saturn is 8th from your Moon (Ashtama Shani), testing resilience and rewarding slow, careful decisions."
    elif sat_m == 4:
        sat_note += " Saturn is 4th from your Moon, putting extra focus on home, peace of mind, and foundations."
    bullets.append(sat_note)

    jup_l = ((sid["Jupiter"]["sign"] - lagna_s) % 12) + 1
    jup_m = ((sid["Jupiter"]["sign"] - moon_s) % 12) + 1
    jup_bav = chart["parashari"]["bav"]["Jupiter"][sid["Jupiter"]["sign"]]
    jup_note = f"Jupiter is in {sid['Jupiter']['sign_name']} (House {jup_l}: {HOUSE_THEMES[jup_l]}, BAV {jup_bav}/8)."
    if jup_m in (2, 5, 7, 9, 11):
        jup_note += " From your Moon, Jupiter is supportive—helping growth, mentors, and smoother outcomes."
    elif jup_m == 8:
        jup_note += " From your Moon, Jupiter is in the 8th (Ashtama Guru)—better for quiet inner work and research than risky leaps."
    bullets.append(jup_note)

    dt_houses = sorted(engine.vedic_aspected_houses("Saturn", sat_l) & engine.vedic_aspected_houses("Jupiter", jup_l))
    if dt_houses:
        bullets.append(f"Double Transit active: both Saturn and Jupiter currently touch House(s) {', '.join(map(str, dt_houses))}—making those life areas a real turning point.")

    rah_l = ((sid["Rahu"]["sign"] - lagna_s) % 12) + 1
    ket_l = ((sid["Ketu"]["sign"] - lagna_s) % 12) + 1
    bullets.append(f"Rahu & Ketu are across Houses {rah_l} & {ket_l}, pulling your curiosity toward {HOUSE_THEMES[rah_l]}.")

    for tp in ("Saturn", "Jupiter", "Rahu"):
        for np_name in ("Sun", "Moon", "Venus", "Mars"):
            if sid[tp]["sign"] == natal_g[np_name]["sign"]:
                bullets.append(f"Transit {tp} is currently in the same sign as your birth {np_name} (House {natal_g[np_name]['house']}), activating that area directly.")
                break
    return bullets


def deep_reading(chart, ref_date=None):
    """Generate a rich, chart-specific 6-section plain-English reading."""
    ref_str = ref_date or datetime.date.today().isoformat()
    para = chart["parashari"]
    bazi = chart["bazi"]
    kp = chart["kp"]
    prof = chart["profile"]
    fr = functional_roles(chart)
    yogas = detect_deep_yogas(chart, fr)
    transits = live_slow_transits(chart, ref_str)

    y, m, d = [int(x) for x in ref_str.split("-")]
    jd = swe.julday(y, m, d, 12.0 - prof["tz"], swe.GREG_CAL)
    vim = engine.active_vimshottari(para, jd, prof["tz"])
    md_l, ad_l, pd_l = vim["md"], vim["ad"], vim["pd"]
    md_r = fr["roles"].get(md_l, {})
    ad_r = fr["roles"].get(ad_l, {})

    lagna_s = para["lagna"]["sign"]
    lagna_name = para["lagna"]["sign_name"]
    moon_g = para["grahas"]["Moon"]
    nak_name = para["panchanga"]["nakshatra"].split(" (")[0]
    nak_trait = NAKSHATRA_TRAITS.get(nak_name, "emotionally perceptive and resilient")
    dm_elem = bazi["day_master"].split("(")[-1].rstrip(")")
    dm_trait = BAZI_DM_TRAITS.get(dm_elem, "balanced and adaptable")

    l1_lord = fr["house_lords"][1]
    l7_lord = fr["house_lords"][7]
    l10_lord = fr["house_lords"][10]
    l2_lord = fr["house_lords"][2]
    l11_lord = fr["house_lords"][11]
    l1_g = fr["grahas"][l1_lord]
    l7_g = fr["grahas"][l7_lord]
    l10_g = fr["grahas"][l10_lord]
    l2_g = fr["grahas"][l2_lord]
    l11_g = fr["grahas"][l11_lord]

    prec = prof.get("birth_precision", "exact")
    moon_first = prec in ("approx_1h", "unknown")
    prec_mode = "moon_first" if moon_first else ("blended" if prec == "approx_15m" else "exact")
    h1 = analyze_house(chart, fr, 1)
    h7 = analyze_house(chart, fr, 7)
    h10 = analyze_house(chart, fr, 10)
    h2 = analyze_house(chart, fr, 2)
    h11 = analyze_house(chart, fr, 11)

    def _occ_asp(ha):
        parts = []
        if ha["occupants"]:
            parts.append(f"{', '.join(ha['occupants'])} sitting inside")
        if ha["aspecting"]:
            parts.append(f"{', '.join(ha['aspecting'])} aspecting")
        return " and ".join(parts)

    h1_extra = _occ_asp(h1)
    h10_extra = _occ_asp(h10)
    h7_extra = _occ_asp(h7)
    h11_extra = _occ_asp(h11)

    p1_lead = (
        f"Because your birth time is approximate, this reading leads with your {moon_g['sign_name']} Moon ({nak_name} birth star)—making you {nak_trait}."
        if moon_first else RISING_TRAITS[lagna_s]
    )
    p1_mid = (
        f"Your Moon in {moon_g['sign_name']} ({nak_name}) and {bazi['day_master']} BaZi core work together: {dm_trait}."
        if moon_first else
        f"Inside, your Moon in {moon_g['sign_name']} (House {moon_g['house']}: {HOUSE_THEMES[moon_g['house']]}) and {nak_name} birth star make you {nak_trait}. Your chart ruler {l1_lord} ({l1_g['strength_label']}, {l1_g['strength_score']}/100) sits in House {l1_g['house']} ({l1_g['sign_name']})" + (f", with {h1_extra} on your 1st house." if h1_extra else ".")
    )

    sections = [
        {
            "key": "personality",
            "title": "Who You Really Are",
            "headline": f"{moon_g['sign_name']} Moon ({nak_name})" if moon_first else f"{lagna_name} Rising · {moon_g['sign_name']} Moon ({nak_name})",
            "paragraphs": [
                p1_lead,
                p1_mid,
                f"Cross-checked with Chinese BaZi, your core element is {bazi['day_master']}—{dm_trait}. Adding {', '.join(bazi['useful_gods'])} energy keeps you at your sharpest.",
            ],
            "takeaways": [
                f"Lean into {HOUSE_THEMES[l1_g['house']]}—that's where your chart ruler {l1_lord} sits.",
                f"Protect your emotional balance with {bazi['useful_gods'][0]} habits (routine, environment, and pacing).",
                yogas[0]["plain"] if yogas else "Trust steady, consistent effort over quick shortcuts.",
            ],
            "astro_basis": f"Vedic: {lagna_name} Lagna, Moon {moon_g['sign_name']} ({nak_name}), {l1_lord} in H{l1_g['house']} | BaZi: {bazi['day_master']}",
        },
        {
            "key": "chapter",
            "title": "What's Happening Right Now",
            "headline": f"{md_l}–{ad_l}–{pd_l} Chapter",
            "paragraphs": [
                f"You are currently living through your {md_l} Major Chapter ({vim['md_range']}) and {ad_l} Sub-Chapter ({vim['ad_range']}). In plain English, {md_l} sets the multi-year background around {DASHA_STORIES.get(md_l, 'growth')}, while {ad_l} brings {DASHA_STORIES.get(ad_l, 'change')} into focus right now.",
                f"For {lagna_name} Rising specifically, {md_l} is {md_r.get('plain_role', '')} and sits in House {md_r.get('house', '?')}, while {ad_l} is {ad_r.get('plain_role', '')} and sits in House {ad_r.get('house', '?')}. That means your current decisions directly affect {HOUSE_THEMES.get(ad_r.get('house', 1), 'your main goals')}.",
                " ".join(transits[:2]),
            ],
            "takeaways": [
                f"Current micro-phase ({pd_l}) runs {vim['pd_range']}—use it for focused steps in House {ad_r.get('house', 1)} themes.",
                transits[2] if len(transits) > 2 else "Stay steady with slow-moving transits.",
                "Don't force overnight results during Saturn-flavored chapters; build systems that last.",
            ],
            "astro_basis": f"Vimshottari: {md_l}-{ad_l}-{pd_l} | Live Transits ({ref_str})",
        },
        {
            "key": "career",
            "title": "Career & Ambition",
            "headline": f"10th Lord {l10_lord} ({l10_g['strength_label']}) · D10 {l10_g.get('d10_dignity', 'Neutral')}",
            "paragraphs": [
                f"Your career house (10th) is ruled by {l10_lord} ({l10_g['strength_score']}/100, D10 Dashamsha {l10_g.get('d10_dignity', 'Neutral')}), placed in House {l10_g['house']} ({HOUSE_THEMES[l10_g['house']]})." + (f" Directly influencing your career house: {h10_extra}." if h10_extra else "") + f" Practically, this points toward {CAREER_DOMAINS.get(l10_lord, 'structured skill mastery')}.",
                f"With Amatyakaraka {para['jaimini']['chara_karakas']['Amatyakaraka (AmK)']['planet']} ({CAREER_DOMAINS.get(para['jaimini']['chara_karakas']['Amatyakaraka (AmK)']['planet'], 'specialist work')}) and 10th-house SAV {para['sav_by_house'][10]} pts (KP sub-lord {kp['cusps'][9]['sub_lord']}), your strongest rise comes from measurable execution rather than passive roles.",
            ],
            "takeaways": [
                f"Aim for roles involving {HOUSE_THEMES[l10_g['house']]}.",
                "Build measurable proof of skill—your chart rewards competence over hype.",
                f"Check {kp['cusps'][9]['sub_lord']}'s timing windows before major job switches.",
            ],
            "astro_basis": f"10th Lord {l10_lord} in H{l10_g['house']} | SAV H10={para['sav_by_house'][10]} | KP 10th Sub={kp['cusps'][9]['sub_lord']}",
        },
        {
            "key": "love",
            "title": "Love, Marriage & Bonds",
            "headline": f"7th Lord {l7_lord} · Venus {fr['grahas']['Venus']['strength_label']} (D9 {fr['grahas']['Venus'].get('d9_dignity', 'Neutral')})",
            "paragraphs": [
                f"Your partnership house (7th) is ruled by {l7_lord} in House {l7_g['house']} ({HOUSE_THEMES[l7_g['house']]})." + (f" Your 7th house has {h7_extra}, which strongly colors commitment." if h7_extra else "") + f" Venus sits in House {fr['grahas']['Venus']['house']} ({fr['grahas']['Venus']['sign_name']}, D9 {fr['grahas']['Venus'].get('d9_dignity', 'Neutral')}).",
                f"In real life, {PARTNER_STYLE.get(l7_lord, 'steady and loyal')} traits show up strongly in your partner—reinforced by Darakaraka {para['jaimini']['chara_karakas']['Darakaraka (DK)']['planet']} ({PARTNER_STYLE.get(para['jaimini']['chara_karakas']['Darakaraka (DK)']['planet'], 'authentic')}).",
            ],
            "takeaways": [
                "Communicate expectations early instead of assuming the other person can read your mind.",
                f"Shared growth around {HOUSE_THEMES[l7_g['house']]} strengthens your closest bonds.",
                "Use the Love & Family tab to check real compatibility and shared days.",
            ],
            "astro_basis": f"7th Lord {l7_lord} in H{l7_g['house']} | Venus H{fr['grahas']['Venus']['house']} ({fr['grahas']['Venus']['dignity']}) | KP 7th Sub={kp['cusps'][6]['sub_lord']}",
        },
        {
            "key": "money",
            "title": "Money & Financial Growth",
            "headline": f"2nd Lord {l2_lord} (H{l2_g['house']}) & 11th Lord {l11_lord} (H{l11_g['house']})",
            "paragraphs": [
                f"Your savings house (2nd) is guided by {l2_lord} in House {l2_g['house']}, while your gains and income-growth house (11th) is guided by {l11_lord} in House {l11_g['house']}." + (f" Your 11th house also has {h11_extra}." if h11_extra else ""),
                f"With an 11th-house strength of {para['sav_by_house'][11]} Ashtakavarga points and KP income sub-lord {kp['cusps'][10]['sub_lord']}, your wealth grows best through consistent skill compounding, smart networks, and avoiding impulsive emotional spending.",
            ],
            "takeaways": [
                "Automate savings first—don't rely on willpower during stressful weeks.",
                f"Leverage friendships and networks ({para['sav_by_house'][11]} pts in House 11) for opportunities.",
                "Avoid high-risk financial commitments on low-score or Rahu-Kalam windows.",
            ],
            "astro_basis": f"2nd Lord {l2_lord} H{l2_g['house']} | 11th Lord {l11_lord} H{l11_g['house']} | SAV H11={para['sav_by_house'][11]}",
        },
        {
            "key": "health",
            "title": "Stress, Health & Energy",
            "headline": f"Moon in {moon_g['sign_name']} · 6th House SAV {para['sav_by_house'][6]} pts",
            "paragraphs": [
                f"Your physical and mental recharge depends heavily on protecting your {moon_g['sign_name']} Moon and balancing your {bazi['day_master']} element core. When you overcommit, stress shows up first in sleep quality and mental overthinking.",
                f"Keeping a consistent daily rhythm—especially during {md_l}–{ad_l}—protects your stamina and keeps small worries from snowballing.",
            ],
            "takeaways": [
                "Prioritize 7–8 hours of sleep and a wind-down routine away from screens.",
                f"Add {', '.join(bazi['useful_gods'])} balance (e.g. walks, water/nature, structured breaks).",
                "Use Recharge days (under 54) for rest and cleanup rather than forcing big output.",
            ],
            "astro_basis": f"Moon {moon_g['sign_name']} H{moon_g['house']} | H6 SAV={para['sav_by_house'][6]} | BaZi Useful={', '.join(bazi['useful_gods'])}",
        },
    ]

    return {
        "ref_date": ref_str,
        "hero": {
            "name": prof["name"],
            "dob": prof["dob"],
            "place": prof["place"],
            "rising": f"{lagna_name} ({para['lagna']['dms']})",
            "moon": f"{moon_g['sign_name']} ({para['panchanga']['nakshatra']})",
            "bazi_core": bazi["day_master"],
            "active_chapter": f"{md_l}–{ad_l}–{pd_l}",
            "chapter_dates": f"Sub-chapter: {vim['ad_range']}",
            "precision_mode": prec_mode,
            "yogas": yogas,
            "roles": fr["roles"],
        },
        "sections": sections,
        "transits": transits,
        "confidence": guide.confidence(chart),
    }
