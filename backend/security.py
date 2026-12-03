#!/usr/bin/env python3
"""Security Layer: Input Validation, Sliding-Window Rate Limiting, CORS & Headers."""
import os
import re
import time
import datetime
import threading
from collections import deque

MAX_BODY_BYTES = 65536  # 64 KB cap

SECURITY_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "strict-origin-when-cross-origin",
    "Permissions-Policy": "geolocation=(), microphone=(), camera=()",
    "Content-Security-Policy": (
        "default-src 'self'; "
        "script-src 'self' 'unsafe-inline' 'wasm-unsafe-eval' https://esm.run https://cdn.jsdelivr.net; "
        "worker-src 'self' blob:; "
        "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; "
        "font-src 'self' https://fonts.gstatic.com; "
        "img-src 'self' data: blob:; "
        "connect-src 'self' https://*.supabase.co https://*.onrender.com https://*.hf.space "
        "https://huggingface.co https://*.hf.co https://esm.run https://cdn.jsdelivr.net "
        "https://raw.githubusercontent.com https://nominatim.openstreetmap.org; "
        "frame-ancestors 'none'; base-uri 'self'"
    ),
}


class ValidationError(Exception):
    pass


class PayloadTooLargeError(Exception):
    pass


def clean_text(val, max_len, default=""):
    if val is None:
        return default
    s = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", "", str(val)).strip()
    return s[:max_len]


def validate_profile(data):
    if not isinstance(data, dict):
        raise ValidationError("Profile must be a JSON object.")
    name = clean_text(data.get("name"), 80)
    if not name:
        raise ValidationError("Profile 'name' is required (1-80 characters).")

    try:
        year = int(data["year"])
        month = int(data["month"])
        day = int(data["day"])
        datetime.date(year, month, day)
    except Exception:
        raise ValidationError("Invalid calendar date (year/month/day).")
    if not (1800 <= year <= 2200):
        raise ValidationError("Year must be between 1800 and 2200.")

    try:
        hour = int(data.get("hour", 12))
        minute = int(data.get("minute", 0))
        second = int(data.get("second", 0))
    except Exception:
        raise ValidationError("Invalid time fields.")
    if not (0 <= hour <= 23 and 0 <= minute <= 59 and 0 <= second <= 59):
        raise ValidationError("Time out of range (00:00:00 - 23:59:59).")

    try:
        tz = float(data.get("tz", 0.0))
        lat = float(data["lat"])
        lon = float(data["lon"])
        alt = float(data.get("alt", 100.0))
    except Exception:
        raise ValidationError("Invalid numeric coordinates or timezone.")
    if not (-14.0 <= tz <= 14.0):
        raise ValidationError("Timezone offset must be between -14 and +14.")
    if not (-89.0 <= lat <= 89.0):
        raise ValidationError("Latitude must be between -89 and +89.")
    if not (-180.0 <= lon <= 180.0):
        raise ValidationError("Longitude must be between -180 and +180.")
    alt = max(-500.0, min(9000.0, alt))

    gender = str(data.get("gender", "male")).lower().strip()
    if gender not in ("male", "female", "other"):
        raise ValidationError("Gender must be 'male', 'female', or 'other'.")

    birth_precision = str(data.get("birth_precision", "exact")).lower().strip()
    if birth_precision not in ("exact", "approx_15m", "approx_1h", "unknown"):
        birth_precision = "exact"

    place = clean_text(data.get("place"), 120, f"{lat:.2f}, {lon:.2f}")
    return {
        "name": name, "year": year, "month": month, "day": day,
        "hour": hour, "minute": minute, "second": second,
        "tz": tz, "lat": lat, "lon": lon, "alt": alt,
        "gender": gender, "place": place,
        "birth_precision": birth_precision,
    }


def validate_date_str(s):
    if not isinstance(s, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", s.strip()):
        raise ValidationError("Date must be YYYY-MM-DD.")
    y, m, d = [int(x) for x in s.strip().split("-")]
    try:
        datetime.date(y, m, d)
    except Exception:
        raise ValidationError("Invalid calendar date.")
    if not (1800 <= y <= 2200):
        raise ValidationError("Date year must be between 1800 and 2200.")
    return f"{y:04d}-{m:02d}-{d:02d}"


def validate_chat_payload(data):
    if not isinstance(data, dict):
        raise ValidationError("Chat payload must be a JSON object.")
    query = clean_text(data.get("query"), 1200)
    if not query:
        raise ValidationError("Query cannot be empty.")

    raw_hist = data.get("history") or []
    if not isinstance(raw_hist, list):
        raise ValidationError("History must be a list.")
    clean_hist = []
    for item in raw_hist[-8:]:
        if not isinstance(item, dict):
            continue
        role = item.get("role")
        # Strictly forbid injected 'system' roles from client
        if role not in ("user", "assistant"):
            continue
        content = clean_text(item.get("content"), 1800)
        if content:
            clean_hist.append({"role": role, "content": content})

    backend = str(data.get("backend", "auto")).lower().strip()
    if backend == "offline":
        backend = "vidyut-core"
    if backend not in ("auto", "vidyut-llm", "vidyut-core"):
        backend = "auto"

    model = clean_text(data.get("model"), 80) or None
    return {
        "query": query,
        "history": clean_hist,
        "backend": backend,
        "model": model,
        "api_key": None,
    }


class RateLimiter:
    """Thread-safe sliding-window per-IP rate limiter."""
    def __init__(self):
        self._lock = threading.Lock()
        self._hits = {}

    def check(self, key, limit, window_sec=60):
        now = time.monotonic()
        cutoff = now - window_sec
        with self._lock:
            dq = self._hits.get(key)
            if dq is None:
                dq = deque()
                self._hits[key] = dq
            while dq and dq[0] < cutoff:
                dq.popleft()
            if len(dq) >= limit:
                retry_after = max(1, int(math_ceil(dq[0] + window_sec - now)))
                return False, retry_after
            dq.append(now)
            return True, 0


def math_ceil(x):
    i = int(x)
    return i if x <= i else i + 1


def resolve_cors_origin(request_origin):
    raw = os.environ.get("ALLOWED_ORIGINS", "*").strip()
    if raw == "*" or not raw:
        return "*"
    allowed = [o.strip().rstrip("/") for o in raw.split(",") if o.strip()]
    if request_origin and request_origin.rstrip("/") in allowed:
        return request_origin.rstrip("/")
    return allowed[0] if allowed else "*"
