#!/usr/bin/env python3
"""Multi-Tenant Supabase RLS Client (Caller JWT Auth, Zero Shared Profiles).

Verifies the user's Supabase Access Token (JWT) via /auth/v1/user and
forwards that exact Bearer token to PostgREST with SUPABASE_ANON_KEY so
Postgres Row-Level Security (auth.uid() = user_id) enforces data isolation.
"""
import os
import json
import urllib.request
import urllib.parse
import urllib.error


class AuthError(Exception):
    pass


class SupabaseClient:
    def __init__(self):
        self.url = os.environ.get("SUPABASE_URL", "").rstrip("/")
        self.anon_key = os.environ.get("SUPABASE_ANON_KEY", "")
        self.enabled = bool(self.url and self.anon_key)

    def status(self):
        return "supabase-rls" if self.enabled else "guest-local-only"

    def _req(self, method, full_url, jwt_token, body=None, prefer=None):
        headers = {
            "apikey": self.anon_key,
            "Authorization": f"Bearer {jwt_token}",
            "Content-Type": "application/json",
        }
        if prefer:
            headers["Prefer"] = prefer
        data = json.dumps(body).encode("utf-8") if body is not None else None
        req = urllib.request.Request(full_url, data=data, headers=headers, method=method)
        try:
            with urllib.request.urlopen(req, timeout=15) as resp:
                raw = resp.read().decode("utf-8")
                return json.loads(raw) if raw else []
        except urllib.error.HTTPError as e:
            if e.code in (401, 403):
                raise AuthError("Invalid or expired Supabase session token.")
            raise

    def verify_user(self, jwt_token):
        if not self.enabled:
            raise AuthError("Supabase cloud sync is not configured on this server.")
        if not jwt_token:
            raise AuthError("Missing Bearer access token.")
        user = self._req("GET", f"{self.url}/auth/v1/user", jwt_token)
        if not user or not user.get("id"):
            raise AuthError("Invalid Supabase user session.")
        return user

    def list_profiles(self, jwt_token):
        self.verify_user(jwt_token)
        return self._req("GET", f"{self.url}/rest/v1/profiles?select=*&order=created_at.desc", jwt_token)

    def get_profile(self, jwt_token, pid):
        self.verify_user(jwt_token)
        rows = self._req("GET", f"{self.url}/rest/v1/profiles?id=eq.{urllib.parse.quote(pid)}&select=*", jwt_token)
        return rows[0] if rows else None

    def create_profile(self, jwt_token, p):
        user = self.verify_user(jwt_token)
        row = {
            "user_id": user["id"],
            "name": p["name"],
            "dob": f"{p['year']:04d}-{p['month']:02d}-{p['day']:02d}",
            "birth_time": f"{p['hour']:02d}:{p['minute']:02d}:{p.get('second', 0):02d}",
            "tz": p["tz"],
            "lat": p["lat"],
            "lon": p["lon"],
            "gender": p["gender"],
            "place": p["place"],
        }
        res = self._req("POST", f"{self.url}/rest/v1/profiles", jwt_token, body=row, prefer="return=representation")
        return res[0]

    def delete_profile(self, jwt_token, pid):
        self.verify_user(jwt_token)
        self._req("DELETE", f"{self.url}/rest/v1/profiles?id=eq.{urllib.parse.quote(pid)}", jwt_token)
        return True

    def list_messages(self, jwt_token, pid):
        self.verify_user(jwt_token)
        return self._req(
            "GET",
            f"{self.url}/rest/v1/chat_messages?profile_id=eq.{urllib.parse.quote(pid)}&select=*&order=created_at.asc",
            jwt_token,
        )

    def add_message(self, jwt_token, pid, role, content, backend_used="", live_dates=None):
        user = self.verify_user(jwt_token)
        row = {
            "user_id": user["id"],
            "profile_id": pid,
            "role": role,
            "content": content,
            "backend_used": backend_used,
            "live_dates": live_dates or [],
        }
        res = self._req("POST", f"{self.url}/rest/v1/chat_messages", jwt_token, body=row, prefer="return=representation")
        return res[0]

    def add_feedback(self, jwt_token, profile_id, topic, rating, note=""):
        user = self.verify_user(jwt_token)
        row = {
            "user_id": user["id"],
            "profile_id": profile_id or None,
            "topic": topic[:200],
            "rating": rating if rating in ("hit", "partial", "miss") else "hit",
            "note": note[:500],
        }
        res = self._req("POST", f"{self.url}/rest/v1/calibration_feedback", jwt_token, body=row, prefer="return=representation")
        return res[0]

    def list_feedback(self, jwt_token):
        self.verify_user(jwt_token)
        return self._req("GET", f"{self.url}/rest/v1/calibration_feedback?select=*&order=created_at.desc&limit=50", jwt_token)


    def list_timeline_events(self, jwt_token, pid):
        self.verify_user(jwt_token)
        return self._req(
            "GET",
            f"{self.url}/rest/v1/timeline_events?profile_id=eq.{urllib.parse.quote(pid)}&select=*&order=event_date.asc",
            jwt_token,
        )

    def add_timeline_event(self, jwt_token, pid, event_date, title, kind="neutral"):
        user = self.verify_user(jwt_token)
        row = {
            "user_id": user["id"],
            "profile_id": pid,
            "event_date": event_date,
            "title": title[:80],
            "kind": kind if kind in ("good", "hard", "change", "neutral") else "neutral",
        }
        res = self._req("POST", f"{self.url}/rest/v1/timeline_events", jwt_token, body=row, prefer="return=representation")
        return res[0]

    def delete_timeline_event(self, jwt_token, eid):
        self.verify_user(jwt_token)
        self._req("DELETE", f"{self.url}/rest/v1/timeline_events?id=eq.{urllib.parse.quote(eid)}", jwt_token)
        return True

    def list_family(self, jwt_token):
        self.verify_user(jwt_token)
        return self._req("GET", f"{self.url}/rest/v1/family_members?select=*&order=created_at.asc", jwt_token)

    def add_family_member(self, jwt_token, role, p):
        user = self.verify_user(jwt_token)
        row = {
            "user_id": user["id"],
            "role": role[:24] or "Family",
            "name": p["name"],
            "dob": f"{p['year']:04d}-{p['month']:02d}-{p['day']:02d}",
            "birth_time": f"{p['hour']:02d}:{p['minute']:02d}:{p.get('second', 0):02d}",
            "tz": p["tz"],
            "lat": p["lat"],
            "lon": p["lon"],
            "gender": p["gender"],
            "place": p["place"],
        }
        res = self._req("POST", f"{self.url}/rest/v1/family_members", jwt_token, body=row, prefer="return=representation")
        return res[0]

    def delete_family_member(self, jwt_token, fid):
        self.verify_user(jwt_token)
        self._req("DELETE", f"{self.url}/rest/v1/family_members?id=eq.{urllib.parse.quote(fid)}", jwt_token)
        return True

    def list_checkins(self, jwt_token, pid):
        self.verify_user(jwt_token)
        return self._req(
            "GET",
            f"{self.url}/rest/v1/daily_checkins?profile_id=eq.{urllib.parse.quote(pid)}&select=*&order=checkin_date.desc&limit=90",
            jwt_token,
        )

    def upsert_checkin(self, jwt_token, pid, checkin_date, felt, note=""):
        user = self.verify_user(jwt_token)
        row = {
            "user_id": user["id"],
            "profile_id": pid,
            "checkin_date": checkin_date,
            "felt": felt if felt in ("great", "normal", "rough") else "normal",
            "note": note[:200],
        }
        res = self._req(
            "POST",
            f"{self.url}/rest/v1/daily_checkins?on_conflict=user_id,profile_id,checkin_date",
            jwt_token,
            body=row,
            prefer="resolution=merge-duplicates,return=representation",
        )
        return res[0]
