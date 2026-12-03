#!/usr/bin/env python3
"""Hardened Render-Ready HTTP Server for Vidyut (Multi-Horizon + RLS + Dedicated Vidyut LLM)."""
import os
import sys
import json
import datetime
import urllib.parse
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler

THIS_DIR = os.path.dirname(os.path.abspath(__file__))
FRONTEND_DIR = os.path.join(os.path.dirname(THIS_DIR), "frontend")
_ENV_FILE = os.path.join(os.path.dirname(THIS_DIR), ".env")
if os.path.isfile(_ENV_FILE):
    for _line in open(_ENV_FILE, encoding="utf-8"):
        _line = _line.strip()
        if _line and not _line.startswith("#") and "=" in _line:
            _k, _v = _line.split("=", 1)
            os.environ.setdefault(_k.strip(), _v.strip().strip('"').strip("'"))
sys.path.insert(0, THIS_DIR)

import engine
import horizons
import guide
import proof
import forensic
import astro_deep
import chatbot
import security
from supabase_store import SupabaseClient, AuthError

STORE = SupabaseClient()
LIMITER = security.RateLimiter()
SAMPLE_CHART = engine.compute_chart(engine.SAMPLE_PROFILE)


def row_to_profile_dict(row):
    y, m, d = [int(x) for x in str(row["dob"]).split("-")]
    tparts = [int(x) for x in str(row["birth_time"]).split(":")]
    hh, mm = tparts[0], tparts[1]
    ss = tparts[2] if len(tparts) > 2 else 0
    return {
        "id": row["id"],
        "name": row["name"],
        "year": y, "month": m, "day": d,
        "hour": hh, "minute": mm, "second": ss,
        "tz": float(row["tz"]),
        "lat": float(row["lat"]),
        "lon": float(row["lon"]),
        "gender": row.get("gender", "male"),
        "place": row.get("place", ""),
    }


class VidyutHandler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        pass

    def _client_ip(self):
        fwd = self.headers.get("X-Forwarded-For", "")
        if fwd:
            return fwd.split(",")[0].strip()
        return self.client_address[0] if self.client_address else "unknown"

    def _bearer_token(self):
        auth = self.headers.get("Authorization", "")
        if auth.lower().startswith("bearer "):
            return auth[7:].strip()
        return None

    def _require_token(self):
        tok = self._bearer_token()
        if not tok:
            raise AuthError("Authentication required.")
        return tok

    def _common_headers(self):
        cors_origin = security.resolve_cors_origin(self.headers.get("Origin", ""))
        self.send_header("Access-Control-Allow-Origin", cors_origin)
        self.send_header("Access-Control-Allow-Methods", "GET, POST, DELETE, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization")
        self.send_header("Vary", "Origin")
        for k, v in security.SECURITY_HEADERS.items():
            self.send_header(k, v)

    def _send_json(self, obj, code=200, extra_headers=None):
        raw = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self._common_headers()
        if extra_headers:
            for k, v in extra_headers.items():
                self.send_header(k, str(v))
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def _send_file(self, path, ctype):
        if not os.path.isfile(path):
            return self._send_json({"error": "Not found"}, 404)
        raw = open(path, "rb").read()
        self.send_response(200)
        self._common_headers()
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def _read_json(self):
        try:
            n = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            raise security.ValidationError("Invalid Content-Length header.")
        if n < 0:
            raise security.ValidationError("Negative Content-Length.")
        if n > security.MAX_BODY_BYTES:
            raise security.PayloadTooLargeError("Payload exceeds 64 KB limit.")
        if n == 0:
            return {}
        raw = self.rfile.read(n)
        try:
            return json.loads(raw.decode("utf-8"))
        except Exception:
            raise security.ValidationError("Malformed JSON body.")

    def _enforce_rate_limit(self, path):
        ip = self._client_ip()
        ok_glob, r_glob = LIMITER.check(f"global:{ip}", 90, 60)
        if not ok_glob:
            self._send_json({"error": "Rate limit exceeded. Slow down."}, 429, {"Retry-After": r_glob})
            return False
        if path in ("/api/chat", "/api/chat-context"):
            ok, ra = LIMITER.check(f"chat:{ip}", 20, 60)
            if not ok:
                self._send_json({"error": "Chat rate limit exceeded (20/min)."}, 429, {"Retry-After": ra})
                return False
        elif path in ("/api/chart", "/api/horizons", "/api/date", "/api/luck", "/api/match", "/api/bestday", "/api/plan", "/api/group", "/api/timeline", "/api/calendar", "/api/topic"):
            ok, ra = LIMITER.check(f"calc:{ip}", 30, 60)
            if not ok:
                self._send_json({"error": "Calculation rate limit exceeded (30/min)."}, 429, {"Retry-After": ra})
                return False
        return True

    def do_OPTIONS(self):
        self.send_response(204)
        self._common_headers()
        self.end_headers()

    def do_GET(self):
        p = urllib.parse.urlparse(self.path).path
        if not self._enforce_rate_limit(p):
            return
        try:
            if p == "/health":
                return self._send_json({
                    "app": "Vidyut",
                    "status": "ok",
                    "storage": STORE.status(),
                    "llm": chatbot.llm_status(),
                    "ai_providers": chatbot.available_providers(),
                    "accuracy_engine": "v2-deep",
                    "ephe_ready": os.path.isfile(os.path.join(engine.EPHE_DIR, "sepl_18.se1")),
                })
            if p in ("/", "/index.html"):
                return self._send_file(os.path.join(FRONTEND_DIR, "index.html"), "text/html; charset=utf-8")
            if p == "/config.js":
                return self._send_file(os.path.join(FRONTEND_DIR, "config.js"), "application/javascript; charset=utf-8")
            if p.startswith("/css/") or p.startswith("/js/"):
                rel = p.lstrip("/")
                full = os.path.realpath(os.path.join(FRONTEND_DIR, rel))
                root_real = os.path.realpath(FRONTEND_DIR)
                if not full.startswith(root_real + os.sep):
                    return self._send_json({"error": "Forbidden"}, 403)
                ctype = "text/css; charset=utf-8" if p.endswith(".css") else "application/javascript; charset=utf-8"
                return self._send_file(full, ctype)
            if p == "/api/sample-chart":
                qs = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
                today = security.validate_date_str(qs["date"][0]) if qs.get("date") else datetime.date.today().isoformat()
                dinfo = engine.analyze_date(SAMPLE_CHART, today)
                hor = horizons.compute_horizons(SAMPLE_CHART, today)
                return self._send_json({
                    "chart": SAMPLE_CHART,
                    "today": dinfo,
                    "horizons": hor,
                    "best_combo": engine.synthesize_best_combo(SAMPLE_CHART, dinfo),
                })

            # Authenticated multi-tenant endpoints (strict JWT + Supabase RLS)
            if p == "/api/me/profiles":
                tok = self._require_token()
                return self._send_json({"profiles": STORE.list_profiles(tok)})
            if p.startswith("/api/me/profiles/") and p.endswith("/messages"):
                tok = self._require_token()
                pid = p.split("/")[4]
                return self._send_json({"messages": STORE.list_messages(tok, pid)})
            if p.startswith("/api/me/profiles/") and p.endswith("/timeline"):
                tok = self._require_token()
                pid = p.split("/")[4]
                return self._send_json({"events": STORE.list_timeline_events(tok, pid)})
            if p.startswith("/api/me/profiles/") and p.endswith("/checkins"):
                tok = self._require_token()
                pid = p.split("/")[4]
                return self._send_json({"checkins": STORE.list_checkins(tok, pid)})
            if p == "/api/me/family":
                tok = self._require_token()
                return self._send_json({"members": STORE.list_family(tok)})

            if p == "/api/me/feedback":
                tok = self._require_token()
                return self._send_json({"feedback": STORE.list_feedback(tok)})
            return self._send_json({"error": "Not found"}, 404)
        except security.ValidationError as e:
            return self._send_json({"error": str(e)}, 400)
        except AuthError as e:
            return self._send_json({"error": str(e)}, 401)
        except Exception:
            return self._send_json({"error": "Internal calculation error"}, 500)

    def do_DELETE(self):
        p = urllib.parse.urlparse(self.path).path
        if not self._enforce_rate_limit(p):
            return
        try:
            if p.startswith("/api/me/profiles/"):
                tok = self._require_token()
                pid = p[len("/api/me/profiles/"):]
                STORE.delete_profile(tok, pid)
                return self._send_json({"deleted": pid})
            if p.startswith("/api/me/timeline/"):
                tok = self._require_token()
                eid = p[len("/api/me/timeline/"):]
                STORE.delete_timeline_event(tok, eid)
                return self._send_json({"deleted": eid})
            if p.startswith("/api/me/family/"):
                tok = self._require_token()
                fid = p[len("/api/me/family/"):]
                STORE.delete_family_member(tok, fid)
                return self._send_json({"deleted": fid})
            return self._send_json({"error": "Not found"}, 404)
        except AuthError as e:
            return self._send_json({"error": str(e)}, 401)
        except Exception:
            return self._send_json({"error": "Internal server error"}, 500)

    def do_POST(self):
        p = urllib.parse.urlparse(self.path).path
        if not self._enforce_rate_limit(p):
            return
        try:
            body = self._read_json()

            if p == "/api/chart":
                prof = security.validate_profile(body) if body else engine.SAMPLE_PROFILE
                chart = engine.compute_chart(prof)
                today = security.validate_date_str(body["date"]) if body.get("date") else datetime.date.today().isoformat()
                dinfo = engine.analyze_date(chart, today)
                hor = horizons.compute_horizons(chart, today)
                return self._send_json({
                    "chart": chart,
                    "today": dinfo,
                    "horizons": hor,
                    "best_combo": engine.synthesize_best_combo(chart, dinfo),
                })

            if p == "/api/horizons":
                prof = security.validate_profile(body["profile"]) if body.get("profile") else engine.SAMPLE_PROFILE
                ref_date = security.validate_date_str(body.get("date") or datetime.date.today().isoformat())
                yr_override = int(body["year"]) if body.get("year") else None
                if yr_override is not None and not (1800 <= yr_override <= 2200):
                    raise security.ValidationError("Year must be between 1800 and 2200.")
                chart = engine.compute_chart(prof)
                hor = horizons.compute_horizons(chart, ref_date, yr_override)
                return self._send_json({"horizons": hor})

            if p == "/api/date":
                prof = security.validate_profile(body["profile"]) if body.get("profile") else engine.SAMPLE_PROFILE
                dt = security.validate_date_str(body.get("date") or datetime.date.today().isoformat())
                chart = engine.compute_chart(prof)
                dinfo = engine.analyze_date(chart, dt)
                return self._send_json({
                    "date_analysis": dinfo,
                    "best_combo": engine.synthesize_best_combo(chart, dinfo),
                })

            if p == "/api/luck":
                prof = security.validate_profile(body["profile"]) if body.get("profile") else engine.SAMPLE_PROFILE
                dt = security.validate_date_str(body.get("date") or datetime.date.today().isoformat())
                chart = engine.compute_chart(prof)
                hor = horizons.compute_horizons(chart, dt)
                cat = security.clean_text(body.get("category"), 16, "overall")
                return self._send_json({"luck": guide.luck_of_day(chart, hor, cat)})

            if p in ("/api/bestday", "/api/plan", "/api/calendar", "/api/timeline"):
                prof = security.validate_profile(body["profile"]) if body.get("profile") else engine.SAMPLE_PROFILE
                chart = engine.compute_chart(prof)
                if p == "/api/calendar":
                    y = int(body.get("year") or datetime.date.today().year)
                    mo = int(body.get("month") or datetime.date.today().month)
                    if not (1800 <= y <= 2200 and 1 <= mo <= 12):
                        raise security.ValidationError("Invalid year or month.")
                    return self._send_json({"calendar": guide.calendar(chart, y, mo)})
                if p == "/api/timeline":
                    evs = []
                    for e in (body.get("events") or [])[:30]:
                        evs.append({"date": security.validate_date_str(e.get("date")),
                                    "title": security.clean_text(e.get("title"), 80, "Event"),
                                    "kind": security.clean_text(e.get("kind"), 10, "neutral")})
                    return self._send_json({"timeline": guide.timeline(chart, evs)})
                start = datetime.date.fromisoformat(security.validate_date_str(body.get("date") or datetime.date.today().isoformat()))
                if p == "/api/bestday":
                    return self._send_json({"bestday": guide.best_days(chart, security.clean_text(body.get("purpose"), 16, "business"), start, body.get("days") or 30)})
                cat = security.clean_text(body.get("category"), 16, "overall")
                return self._send_json({"plan": guide.plan(chart, start, body.get("days") or 14, cat)})

            if p == "/api/group":
                plist = body.get("profiles") or []
                if not (2 <= len(plist) <= 6):
                    raise security.ValidationError("Choose between 2 and 6 people.")
                charts = [engine.compute_chart(security.validate_profile(x)) for x in plist]
                rel = security.clean_text(body.get("relation"), 16, "friend")
                return self._send_json({"group": guide.group_matrix(charts, rel)})

            if p == "/api/topic":
                prof = security.validate_profile(body["profile"]) if body.get("profile") else engine.SAMPLE_PROFILE
                dt = security.validate_date_str(body.get("date") or datetime.date.today().isoformat())
                chart = engine.compute_chart(prof)
                hor = horizons.compute_horizons(chart, dt)
                topic = security.clean_text(body.get("topic"), 20, "career")
                return self._send_json({"deep_dive": guide.topic_deep_dive(chart, hor, topic)})

            if p == "/api/reading":
                prof = security.validate_profile(body["profile"]) if body.get("profile") else engine.SAMPLE_PROFILE
                dt = security.validate_date_str(body.get("date") or datetime.date.today().isoformat())
                chart = engine.compute_chart(prof)
                return self._send_json({"reading": astro_deep.deep_reading(chart, dt)})

            if p == "/api/match":
                if not body.get("profile_a") or not body.get("profile_b"):
                    raise security.ValidationError("Both people are required.")
                pa = security.validate_profile(body["profile_a"])
                pb = security.validate_profile(body["profile_b"])
                rel = security.clean_text(body.get("relation"), 16, "romantic")
                ref_dt = security.validate_date_str(body["date"]) if body.get("date") else None
                return self._send_json({"match": guide.compatibility(engine.compute_chart(pa), engine.compute_chart(pb), rel, ref_date=ref_dt)})

            if p == "/api/proof/past":
                prof = security.validate_profile(body["profile"]) if body.get("profile") else engine.SAMPLE_PROFILE
                cats = [security.clean_text(c, 16) for c in (body.get("categories") or [])[:7]]
                yrs = int(body.get("years_back") or 12)
                ref_dt = security.validate_date_str(body["date"]) if body.get("date") else None
                return self._send_json({"proof": proof.past_events(engine.compute_chart(prof), cats, yrs, ref_dt)})

            if p == "/api/proof/reverse":
                prof = security.validate_profile(body["profile"]) if body.get("profile") else engine.SAMPLE_PROFILE
                dt = security.validate_date_str(body.get("date"))
                return self._send_json({"reverse": proof.reverse_date_check(engine.compute_chart(prof), dt)})

            if p == "/api/proof/forensic":
                prof = security.validate_profile(body["profile"]) if body.get("profile") else engine.SAMPLE_PROFILE
                ref_dt = security.validate_date_str(body["date"]) if body.get("date") else None
                return self._send_json({"forensic": forensic.forensic_scan(engine.compute_chart(prof), ref_dt)})

            if p == "/api/proof/rectify":
                prof = security.validate_profile(body["profile"]) if body.get("profile") else engine.SAMPLE_PROFILE
                evs = []
                for e in (body.get("events") or [])[:6]:
                    evs.append({"date": security.validate_date_str(e.get("date")), "category": security.clean_text(e.get("category"), 16, "twist")})
                if len(evs) < 2:
                    raise security.ValidationError("Please enter at least 2 past events.")
                rising_vibe = security.clean_text(body.get("rising_vibe"), 24, "")
                window_min = max(30, min(120, int(body.get("window_min") or 45)))
                return self._send_json({"rectify": proof.rectify_birth_time(prof, evs, rising_vibe=rising_vibe, window_min=window_min)})

            if p == "/api/family":
                raw_m = body.get("members") or []
                if not (1 <= len(raw_m) <= 8):
                    raise security.ValidationError("Add between 1 and 8 family members.")
                members = []
                for m in raw_m:
                    members.append({
                        "id": security.clean_text(m.get("id"), 64, "m"),
                        "role": security.clean_text(m.get("role"), 24, "Family"),
                        "profile": security.validate_profile(m["profile"]) if m.get("profile") else engine.SAMPLE_PROFILE,
                    })
                ref_dt = security.validate_date_str(body["date"]) if body.get("date") else None
                return self._send_json({"family": proof.family_dashboard(members, ref_dt)})

            if p == "/api/decision":
                prof = security.validate_profile(body["profile"]) if body.get("profile") else engine.SAMPLE_PROFILE
                qtype = security.clean_text(body.get("question_type"), 24, "launch")
                qtxt = security.clean_text(body.get("custom_question"), 140, "")
                ref_dt = security.validate_date_str(body["date"]) if body.get("date") else None
                return self._send_json({"decision": proof.decision_helper(engine.compute_chart(prof), qtype, qtxt, ref_dt)})

            if p == "/api/compare-dates":
                prof = security.validate_profile(body["profile"]) if body.get("profile") else engine.SAMPLE_PROFILE
                da = security.validate_date_str(body.get("date_a"))
                db = security.validate_date_str(body.get("date_b"))
                purp = security.clean_text(body.get("purpose"), 16, "overall")
                return self._send_json({"compare": proof.compare_dates(engine.compute_chart(prof), da, db, purp)})

            if p == "/api/radar":
                prof = security.validate_profile(body["profile"]) if body.get("profile") else engine.SAMPLE_PROFILE
                ref_dt = security.validate_date_str(body["date"]) if body.get("date") else None
                return self._send_json({"radar": proof.shift_radar(engine.compute_chart(prof), ref_dt)})

            if p == "/api/checkins/stats":
                prof = security.validate_profile(body["profile"]) if body.get("profile") else engine.SAMPLE_PROFILE
                items = []
                for x in (body.get("checkins") or [])[:90]:
                    items.append({
                        "date": security.validate_date_str(x.get("date")),
                        "felt": security.clean_text(x.get("felt"), 10, "normal"),
                        "note": security.clean_text(x.get("note"), 200, ""),
                    })
                return self._send_json({"stats": proof.checkin_stats(engine.compute_chart(prof), items)})

            if p in ("/api/chat", "/api/chat-context"):
                c_in = security.validate_chat_payload(body)
                tok = self._bearer_token()
                pid = security.clean_text(body.get("profile_id"), 64) or None
                prof = security.validate_profile(body["profile"]) if body.get("profile") else None
                if not prof and pid and tok and STORE.enabled:
                    row = STORE.get_profile(tok, pid)
                    if row:
                        prof = row_to_profile_dict(row)
                chart = engine.compute_chart(prof) if prof else SAMPLE_CHART
                ref_date = security.validate_date_str(body["date"]) if body.get("date") else None
                if p == "/api/chat-context":
                    return self._send_json(chatbot.build_chat_context(c_in["query"], chart, ref_date=ref_date))
                res = chatbot.ask_chatbot(
                    query=c_in["query"],
                    chart=chart,
                    history=c_in["history"],
                    backend=c_in["backend"],
                    model=c_in["model"],
                    api_key=c_in["api_key"],
                    ref_date=ref_date,
                )
                if pid and tok and STORE.enabled:
                    STORE.add_message(tok, pid, "user", c_in["query"])
                    STORE.add_message(tok, pid, "assistant", res["reply"], res["backend_used"], res["live_dates_computed"])
                return self._send_json(res)

            # Authenticated Supabase RLS persistence routes
            if p == "/api/me/profiles":
                tok = self._require_token()
                prof = security.validate_profile(body)
                saved = STORE.create_profile(tok, prof)
                chart = engine.compute_chart(prof)
                today = datetime.date.today().isoformat()
                dinfo = engine.analyze_date(chart, today)
                hor = horizons.compute_horizons(chart, today)
                return self._send_json({
                    "profile": saved,
                    "chart": chart,
                    "today": dinfo,
                    "horizons": hor,
                    "best_combo": engine.synthesize_best_combo(chart, dinfo),
                }, 201)

            if p == "/api/me/save-chat":
                tok = self._require_token()
                pid = security.clean_text(body.get("profile_id"), 64)
                if not pid:
                    raise security.ValidationError("profile_id is required.")
                q_txt = security.clean_text(body.get("query"), 1200)
                a_txt = security.clean_text(body.get("reply"), 6000)
                b_used = security.clean_text(body.get("backend_used"), 80, "webllm")
                dates = [d for d in (body.get("live_dates_computed") or []) if isinstance(d, str)][:4]
                if not q_txt or not a_txt:
                    raise security.ValidationError("query and reply are required.")
                STORE.add_message(tok, pid, "user", q_txt)
                saved = STORE.add_message(tok, pid, "assistant", a_txt, b_used, dates)
                return self._send_json({"saved": saved}, 201)

            if p.startswith("/api/me/profiles/") and p.endswith("/timeline"):
                tok = self._require_token()
                pid = p.split("/")[4]
                ev_dt = security.validate_date_str(body.get("event_date"))
                title = security.clean_text(body.get("title"), 80)
                if not title:
                    raise security.ValidationError("Event title is required.")
                kind = security.clean_text(body.get("kind"), 10, "neutral")
                saved = STORE.add_timeline_event(tok, pid, ev_dt, title, kind)
                return self._send_json({"event": saved}, 201)

            if p == "/api/me/family":
                tok = self._require_token()
                role = security.clean_text(body.get("role"), 24, "Family")
                prof = security.validate_profile(body.get("profile") or body)
                saved = STORE.add_family_member(tok, role, prof)
                return self._send_json({"member": saved}, 201)

            if p.startswith("/api/me/profiles/") and p.endswith("/checkins"):
                tok = self._require_token()
                pid = p.split("/")[4]
                c_dt = security.validate_date_str(body.get("checkin_date"))
                felt = security.clean_text(body.get("felt"), 10, "normal")
                note = security.clean_text(body.get("note"), 200, "")
                saved = STORE.upsert_checkin(tok, pid, c_dt, felt, note)
                return self._send_json({"checkin": saved}, 201)

            if p == "/api/me/feedback":
                tok = self._require_token()
                fb = STORE.add_feedback(
                    jwt_token=tok,
                    profile_id=security.clean_text(body.get("profile_id"), 64) or None,
                    topic=security.clean_text(body.get("topic"), 200, "general"),
                    rating=security.clean_text(body.get("rating"), 16, "hit"),
                    note=security.clean_text(body.get("note"), 500, ""),
                )
                return self._send_json({"saved": fb}, 201)

            return self._send_json({"error": "Unknown endpoint"}, 404)
        except security.PayloadTooLargeError as e:
            return self._send_json({"error": str(e)}, 413)
        except security.ValidationError as e:
            return self._send_json({"error": str(e)}, 400)
        except AuthError as e:
            return self._send_json({"error": str(e)}, 401)
        except Exception:
            return self._send_json({"error": "Internal calculation error"}, 500)


CloudAstroHandler = VidyutHandler


def run_server(host="0.0.0.0", port=None):
    port = port or int(os.environ.get("PORT", "8765"))
    srv = ThreadingHTTPServer((host, port), VidyutHandler)
    print(f"Vidyut API running on http://{host}:{port} | storage={STORE.status()} | llm={chatbot.llm_status()}")
    srv.serve_forever()


if __name__ == "__main__":
    run_server()
