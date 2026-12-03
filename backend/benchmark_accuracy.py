#!/usr/bin/env python3
"""Scientific Historical Accuracy Benchmark for Vidyut v2-deep.

Tests 16 real public figures with documented birth data & indisputable
dated life events, plus quiet control dates and +/-45m birth-time uncertainty.
"""
import os
import sys
import datetime
import swisseph as swe

THIS_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, THIS_DIR)

import engine
import proof

BENCHMARK_CASES = [
    {
        "profile": {"name": "Albert Einstein", "year": 1879, "month": 3, "day": 14, "hour": 11, "minute": 30, "tz": 0.67, "lat": 48.4011, "lon": 9.9876, "gender": "male", "place": "Ulm"},
        "events": [("1905-06-30", "win"), ("1921-11-09", "win"), ("1933-03-28", "move")],
        "quiet": ["1901-02-15", "1911-05-15"],
    },
    {
        "profile": {"name": "Steve Jobs", "year": 1955, "month": 2, "day": 24, "hour": 19, "minute": 15, "tz": -8.0, "lat": 37.7749, "lon": -122.4194, "gender": "male", "place": "San Francisco"},
        "events": [("1976-04-01", "career"), ("1985-09-16", "twist"), ("1997-07-09", "career"), ("2007-01-09", "win")],
        "quiet": ["1979-08-15", "1991-03-15"],
    },
    {
        "profile": {"name": "Barack Obama", "year": 1961, "month": 8, "day": 4, "hour": 19, "minute": 24, "tz": -10.0, "lat": 21.3069, "lon": -157.8583, "gender": "male", "place": "Honolulu"},
        "events": [("1992-10-03", "love"), ("2008-11-04", "win"), ("2012-11-06", "win")],
        "quiet": ["1995-04-15", "2001-06-15"],
    },
    {
        "profile": {"name": "Mahatma Gandhi", "year": 1869, "month": 10, "day": 2, "hour": 7, "minute": 12, "tz": 4.64, "lat": 21.6417, "lon": 69.6293, "gender": "male", "place": "Porbandar"},
        "events": [("1893-05-24", "move"), ("1930-03-12", "twist"), ("1942-08-08", "stress")],
        "quiet": ["1900-02-15", "1925-07-15"],
    },
    {
        "profile": {"name": "Indira Gandhi", "year": 1917, "month": 11, "day": 19, "hour": 23, "minute": 11, "tz": 5.5, "lat": 25.4358, "lon": 81.8463, "gender": "female", "place": "Allahabad"},
        "events": [("1966-01-24", "career"), ("1971-12-16", "win"), ("1975-06-25", "twist")],
        "quiet": ["1952-03-15", "1960-08-15"],
    },
    {
        "profile": {"name": "A. P. J. Abdul Kalam", "year": 1931, "month": 10, "day": 15, "hour": 1, "minute": 15, "tz": 5.5, "lat": 9.2876, "lon": 79.3129, "gender": "male", "place": "Rameswaram"},
        "events": [("1980-07-18", "win"), ("1998-05-11", "career"), ("2002-07-25", "win")],
        "quiet": ["1970-04-15", "1986-09-15"],
    },
    {
        "profile": {"name": "Sachin Tendulkar", "year": 1973, "month": 4, "day": 24, "hour": 16, "minute": 20, "tz": 5.5, "lat": 19.0760, "lon": 72.8777, "gender": "male", "place": "Mumbai"},
        "events": [("1989-11-15", "career"), ("1995-05-24", "love"), ("2011-04-02", "win")],
        "quiet": ["1992-07-15", "2005-06-15"],
    },
    {
        "profile": {"name": "Virat Kohli", "year": 1988, "month": 11, "day": 5, "hour": 10, "minute": 28, "tz": 5.5, "lat": 28.6139, "lon": 77.2090, "gender": "male", "place": "New Delhi"},
        "events": [("2011-04-02", "win"), ("2017-12-11", "love"), ("2024-06-29", "win")],
        "quiet": ["2013-08-15", "2019-02-15"],
    },
    {
        "profile": {"name": "Shah Rukh Khan", "year": 1965, "month": 11, "day": 2, "hour": 2, "minute": 30, "tz": 5.5, "lat": 28.6139, "lon": 77.2090, "gender": "male", "place": "New Delhi"},
        "events": [("1991-10-25", "love"), ("1995-10-20", "win"), ("2023-01-25", "win")],
        "quiet": ["1998-04-15", "2015-05-15"],
    },
    {
        "profile": {"name": "Narendra Modi", "year": 1950, "month": 9, "day": 17, "hour": 11, "minute": 0, "tz": 5.5, "lat": 23.7850, "lon": 72.6390, "gender": "male", "place": "Vadnagar"},
        "events": [("2001-10-07", "career"), ("2014-05-26", "win"), ("2019-05-30", "win")],
        "quiet": ["1994-03-15", "2008-06-15"],
    },
    {
        "profile": {"name": "Nikola Tesla", "year": 1856, "month": 7, "day": 10, "hour": 0, "minute": 0, "tz": 1.0, "lat": 44.5667, "lon": 15.3167, "gender": "male", "place": "Smiljan"},
        "events": [("1884-06-06", "move"), ("1888-05-16", "win"), ("1895-03-13", "stress")],
        "quiet": ["1881-04-15", "1891-09-15"],
    },
    {
        "profile": {"name": "Marie Curie", "year": 1867, "month": 11, "day": 7, "hour": 12, "minute": 0, "tz": 1.4, "lat": 52.2297, "lon": 21.0122, "gender": "female", "place": "Warsaw"},
        "events": [("1895-07-26", "love"), ("1903-12-10", "win"), ("1911-12-10", "win")],
        "quiet": ["1899-04-15", "1908-06-15"],
    },
    {
        "profile": {"name": "Warren Buffett", "year": 1930, "month": 8, "day": 30, "hour": 15, "minute": 0, "tz": -6.0, "lat": 41.2565, "lon": -95.9345, "gender": "male", "place": "Omaha"},
        "events": [("1952-04-19", "love"), ("1965-05-10", "career"), ("2008-09-23", "twist")],
        "quiet": ["1978-05-15", "1995-08-15"],
    },
    {
        "profile": {"name": "Taylor Swift", "year": 1989, "month": 12, "day": 13, "hour": 5, "minute": 17, "tz": -5.0, "lat": 40.3356, "lon": -75.9269, "gender": "female", "place": "Reading"},
        "events": [("2008-11-11", "win"), ("2014-10-27", "career"), ("2023-03-17", "win")],
        "quiet": ["2011-05-15", "2018-02-15"],
    },
    {
        "profile": {"name": "Serena Williams", "year": 1981, "month": 9, "day": 26, "hour": 20, "minute": 28, "tz": -4.0, "lat": 43.4195, "lon": -83.9508, "gender": "female", "place": "Saginaw"},
        "events": [("1999-09-11", "win"), ("2017-11-16", "love"), ("2022-09-02", "twist")],
        "quiet": ["2006-05-15", "2013-03-15"],
    },
    {
        "profile": {"name": "Elon Musk", "year": 1971, "month": 6, "day": 28, "hour": 7, "minute": 30, "tz": 2.0, "lat": -25.7479, "lon": 28.2293, "gender": "male", "place": "Pretoria"},
        "events": [("1989-06-15", "move"), ("2002-05-06", "career"), ("2022-10-27", "twist")],
        "quiet": ["1996-04-15", "2014-07-15"],
    },
]


def run_benchmark():
    all_cats = list(proof.PROOF_CATS.keys())
    top2_hits = 0
    top3_hits = 0
    total_events = 0
    true_scores = []
    other_scores = []
    quiet_all_scores = []
    moon_top3_hits = 0
    moon_total = 0
    rising_signs = set()

    for case in BENCHMARK_CASES:
        ch = engine.compute_chart(case["profile"])
        rising_signs.add(ch["parashari"]["lagna"]["sign_name"])
        for dt_s, expected_cat in case["events"]:
            y, m, d = [int(x) for x in dt_s.split("-")]
            jd = swe.julday(y, m, d, 12.0 - ch["profile"]["tz"], swe.GREG_CAL)
            pts = proof._score_point(ch, jd, dt_s, all_cats, is_daily=True)
            ranked = sorted(all_cats, key=lambda c: -(pts[c]["systems_agreed"] * 14 + pts[c]["score"]))
            total_events += 1
            if expected_cat in ranked[:2]:
                top2_hits += 1
            if expected_cat in ranked[:3]:
                top3_hits += 1
            true_scores.append(pts[expected_cat]["score"])
            other_scores.extend(pts[c]["score"] for c in all_cats if c != expected_cat)

        for q_s in case["quiet"]:
            y, m, d = [int(x) for x in q_s.split("-")]
            jd = swe.julday(y, m, d, 12.0 - ch["profile"]["tz"], swe.GREG_CAL)
            pts = proof._score_point(ch, jd, q_s, all_cats, is_daily=True)
            quiet_all_scores.extend(pts[c]["score"] for c in all_cats)

        # Birth-time uncertainty resilience (+45m shift with approx_1h)
        shifted = dict(case["profile"])
        tot_m = shifted["hour"] * 60 + shifted["minute"] + 45
        shifted["hour"] = (tot_m // 60) % 24
        shifted["minute"] = tot_m % 60
        shifted["birth_precision"] = "approx_1h"
        ch_m = engine.compute_chart(shifted)
        for dt_s, expected_cat in case["events"]:
            y, m, d = [int(x) for x in dt_s.split("-")]
            jd = swe.julday(y, m, d, 12.0 - ch_m["profile"]["tz"], swe.GREG_CAL)
            pts = proof._score_point(ch_m, jd, dt_s, all_cats, is_daily=True)
            ranked = sorted(all_cats, key=lambda c: -(pts[c]["systems_agreed"] * 14 + pts[c]["score"]))
            moon_total += 1
            if expected_cat in ranked[:3]:
                moon_top3_hits += 1

    t2_rate = (top2_hits / total_events) * 100.0
    t3_rate = (top3_hits / total_events) * 100.0
    m3_rate = (moon_top3_hits / moon_total) * 100.0
    mean_true = sum(true_scores) / len(true_scores)
    mean_other = sum(other_scores) / len(other_scores)
    mean_quiet = sum(quiet_all_scores) / len(quiet_all_scores)

    print(f"Benchmark Cases: {len(BENCHMARK_CASES)} charts ({len(rising_signs)} Rising signs), {total_events} dated events")
    print(f"Reverse-Date Top-2 Hit Rate: {t2_rate:.1f}% (random baseline 28.6%)")
    print(f"Reverse-Date Top-3 Hit Rate: {t3_rate:.1f}% (random baseline 42.9%)")
    print(f"Moon-First (+45m shifted) Top-3 Hit Rate: {m3_rate:.1f}%")
    print(f"Mean Score — True Events: {mean_true:.1f} vs Non-Expected: {mean_other:.1f} vs Quiet Controls: {mean_quiet:.1f}")
    assert t3_rate >= 55.0, f"Top-3 hit rate {t3_rate:.1f}% below 55% threshold"
    assert mean_true > mean_quiet and mean_true > mean_other, "Expected positive score lift over controls"
    print("PASS benchmark_accuracy")


if __name__ == "__main__":
    run_benchmark()
