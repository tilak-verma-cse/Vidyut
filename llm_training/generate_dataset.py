#!/usr/bin/env python3
"""Generate synthetic, privacy-clean Swiss-Ephemeris ChatML SFT data for Vidyut LLM."""
import os
import sys
import json
import random
import datetime
import argparse

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BACKEND_DIR = os.path.join(ROOT_DIR, "backend")
sys.path.insert(0, BACKEND_DIR)

import engine
import horizons
import chatbot

CITIES = [
    ("Bengaluru, India", 12.9716, 77.5946, 5.5),
    ("Mumbai, India", 19.0760, 72.8777, 5.5),
    ("Jaipur, India", 26.9124, 75.7873, 5.5),
    ("Kolkata, India", 22.5726, 88.3639, 5.5),
    ("London, UK", 51.5074, -0.1278, 0.0),
    ("New York, USA", 40.7128, -74.0060, -5.0),
    ("Tokyo, Japan", 35.6762, 139.6503, 9.0),
    ("Sydney, Australia", -33.8688, 151.2093, 10.0),
    ("Toronto, Canada", 43.6532, -79.3832, -5.0),
    ("Singapore", 1.3521, 103.8198, 8.0),
]

PROMPTS = [
    ("How does today look for my energy and timing?", "today"),
    ("Summarize my weekly outlook, best day, and rest day.", "weekly"),
    ("What lunations, dashas, and transits shape this month?", "monthly"),
    ("Give me my yearly Varshapravesh, Profection, and BaZi breakdown.", "yearly"),
    ("What do Jaimini, KP, BaZi, and Human Design say about my career and work?", "career"),
    ("How is my mind wired for decisions and focus?", "mind"),
    ("What shows up for relationships, trust, and social boundaries?", "bonds"),
    ("Which BaZi elements, colors, and Kua directions recharge me best?", "energy"),
    ("Give me my exact Sidereal Pluto-Neptune harmonic degree in the 13th century.", "refusal"),
]


def synthetic_profile(rng, idx):
    year = rng.randint(1965, 2015)
    month = rng.randint(1, 12)
    day = rng.randint(1, 28)
    city, lat, lon, tz = rng.choice(CITIES)
    return {
        "name": f"Native_{idx:04d}",
        "year": year,
        "month": month,
        "day": day,
        "hour": rng.randint(0, 23),
        "minute": rng.randint(0, 59),
        "second": 0,
        "tz": tz,
        "lat": round(lat + rng.uniform(-0.3, 0.3), 4),
        "lon": round(lon + rng.uniform(-0.3, 0.3), 4),
        "gender": rng.choice(["male", "female"]),
        "place": city,
    }


def make_grounded_answer(kind, query, chart, hor_info, date_analyses, retrieved):
    if kind == "refusal":
        prof = chart["profile"]
        return (
            f"I cannot verify that claim because 13th-century harmonic degrees are **not** in the computed "
            f"Vidyut Swiss Ephemeris context for **{prof['name']}** (`{prof['dob']} {prof['time']}` at `{prof['place']}`). "
            f"Ask about your Daily, Weekly, Monthly, Yearly horizons, or any date between 1800 and 2200 instead."
        )
    return chatbot.offline_respond(query, chart, date_analyses, hor_info, retrieved)


def build_dataset(count, out_path, seed):
    rng = random.Random(seed)
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    # Reuse charts across multiple questions per synthetic native for fast, rich multi-horizon coverage
    written = 0
    native_idx = 1
    with open(out_path, "w", encoding="utf-8") as fh:
        while written < count:
            prof = synthetic_profile(rng, native_idx)
            native_idx += 1
            chart = engine.compute_chart(prof)
            ref_year = rng.randint(2024, 2029)
            ref_month = rng.randint(1, 12)
            ref_day = rng.randint(1, 28)
            ref_date = datetime.date(ref_year, ref_month, ref_day).isoformat()
            hor_info = horizons.compute_horizons(chart, ref_date)
            date_info = engine.analyze_date(chart, ref_date)
            chunks = chatbot.chart_to_chunks(chart, date_info)

            selected = rng.sample(PROMPTS, k=min(len(PROMPTS), count - written))
            for q, kind in selected:
                retrieved = chatbot.retrieve_top_chunks(q, chunks, k=6)
                sys_prompt = chatbot.build_system_prompt(chart, [date_info], hor_info, retrieved)
                ans = make_grounded_answer(kind, q, chart, hor_info, [date_info], retrieved)
                row = {
                    "messages": [
                        {"role": "system", "content": sys_prompt},
                        {"role": "user", "content": q},
                        {"role": "assistant", "content": ans},
                    ]
                }
                fh.write(json.dumps(row, ensure_ascii=False) + "\n")
                written += 1
                if written >= count:
                    break
    return written


def main():
    ap = argparse.ArgumentParser(description="Generate synthetic Vidyut LLM ChatML training JSONL.")
    ap.add_argument("--count", type=int, default=600)
    ap.add_argument("--out", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "vidyut_sft_dataset.jsonl"))
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()
    n = build_dataset(args.count, args.out, args.seed)
    print(f"Generated {n} synthetic ChatML rows -> {args.out}")


if __name__ == "__main__":
    main()
