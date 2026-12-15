#!/usr/bin/env python3
"""VINCheck - simple vehicle check by VIN, ORV or TP.

Basic data: official Czech vehicle register API (Datove kostky, Ministry of
Transport). The API key lives only in the server environment. Without a key
the app runs in a clearly labelled demo mode.

Factory equipment: only from a configured, lawful provider
(EQUIPMENT_API_URL). When nothing is configured or the provider has no data,
the UI simply says the equipment could not be determined. No scraping.
"""
import hashlib
import hmac
import json
import os
import re
import secrets
import sqlite3
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import defaultdict, deque
from datetime import date, datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PORT = int(os.environ.get("PORT", "8092"))
DATA_DIR = Path(os.environ.get("DATA_DIR", "/data"))
API_KEY = os.environ.get("DATAOVOZIDLECH_API_KEY", "").strip()
API_URL = os.environ.get(
    "DATAOVOZIDLECH_API_URL",
    "https://api.dataovozidlech.cz/api/vehicletechnicaldata/v2",
).strip()
EQUIPMENT_API_URL = os.environ.get("EQUIPMENT_API_URL", "").strip()
EQUIPMENT_API_KEY = os.environ.get("EQUIPMENT_API_KEY", "").strip()
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "").strip()
CACHE_TTL = int(os.environ.get("CACHE_TTL_SECONDS", str(24 * 3600)))
RATE_LIMIT = int(os.environ.get("RATE_LIMIT_PER_MINUTE", "20"))
UPSTREAM_LIMIT = int(os.environ.get("UPSTREAM_LIMIT_PER_MINUTE", "25"))

# ------------------------------------------------------------- web UI settings
# Self-host settings (API key etc.) can be changed in the web UI, protected by
# ADMIN_PASSWORD or a one-time setup token generated into the data directory.
# Stored settings override environment variables and never leave the server.
_settings_lock = threading.Lock()
_settings = {}


def _settings_path():
    return DATA_DIR / "settings.json"


def load_settings():
    global _settings
    try:
        _settings = json.loads(_settings_path().read_text())
        if not isinstance(_settings, dict):
            _settings = {}
    except Exception:
        _settings = {}
    return _settings


def save_settings(values: dict):
    with _settings_lock:
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        current = load_settings()
        for k, v in values.items():
            if v is None:
                continue
            current[k] = v
        tmp = _settings_path().with_suffix(".tmp")
        tmp.write_text(json.dumps(current))
        os.chmod(tmp, 0o600)
        tmp.replace(_settings_path())
        globals()["_settings"] = current
        return current


def setting(name: str, env_value: str) -> str:
    return str(_settings.get(name) or env_value or "").strip()


def api_key() -> str:
    return setting("dataovozidlech_api_key", API_KEY)


def equipment_url() -> str:
    return setting("equipment_api_url", EQUIPMENT_API_URL)


def equipment_key() -> str:
    return setting("equipment_api_key", EQUIPMENT_API_KEY)


def admin_secret() -> str:
    """Password/token that protects settings. Generated on first start."""
    if ADMIN_PASSWORD:
        return ADMIN_PASSWORD
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    token_file = DATA_DIR / "setup-token.txt"
    try:
        token = token_file.read_text().strip()
        if token:
            return token
    except OSError:
        pass
    token = secrets.token_urlsafe(24)
    token_file.write_text(token + "\n")
    os.chmod(token_file, 0o600)
    return token


def _session_token() -> str:
    return hmac.new(admin_secret().encode(), b"vincheck-settings",
                    hashlib.sha256).hexdigest()


def is_admin(handler) -> bool:
    cookie = handler.headers.get("Cookie", "")
    for part in cookie.split(";"):
        name, _, value = part.strip().partition("=")
        if name == "vincheck_admin":
            return hmac.compare_digest(value, _session_token())
    return False

VIN_RE = re.compile(r"^[A-HJ-NPR-Z0-9]{17}$")
ORV_RE = re.compile(r"^[A-Z]{3}[0-9]{6}$")
TP_RE = re.compile(r"^[A-Z]{2}[0-9]{6}$")

# ---------------------------------------------------------------- identifiers

def normalize(value: str) -> str:
    return re.sub(r"[^A-Z0-9]", "", (value or "").upper())


def detect_type(value: str):
    """Return 'vin' | 'orv' | 'tp' | None for a normalized identifier."""
    if VIN_RE.match(value):
        return "vin"
    if ORV_RE.match(value):
        return "orv"
    if TP_RE.match(value):
        return "tp"
    return None


_VIN_VALUES = {c: i for i, c in enumerate("0123456789")}
_VIN_VALUES.update(dict(zip("ABCDEFGH", range(1, 9))))
_VIN_VALUES.update(dict(zip("JKLMN", range(1, 6))))
_VIN_VALUES.update({"P": 7, "R": 9})
_VIN_VALUES.update(dict(zip("STUVWXYZ", range(2, 10))))
_VIN_WEIGHTS = [8, 7, 6, 5, 4, 3, 2, 10, 0, 9, 8, 7, 6, 5, 4, 3, 2]


def vin_check_digit_ok(vin: str) -> bool:
    """North-American style check digit. Many EU VINs do not use it, so this
    is only a hint for OCR/manual entry, never a hard rejection."""
    if not VIN_RE.match(vin):
        return False
    total = sum(_VIN_VALUES[c] * w for c, w in zip(vin, _VIN_WEIGHTS))
    rest = total % 11
    expected = "X" if rest == 10 else str(rest)
    return vin[8] == expected


# ------------------------------------------------------------------- cache/db

_db_lock = threading.Lock()


def _db():
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DATA_DIR / "cache.sqlite3", timeout=5)
    conn.execute(
        "CREATE TABLE IF NOT EXISTS cache "
        "(key TEXT PRIMARY KEY, payload TEXT NOT NULL, created INTEGER NOT NULL)"
    )
    return conn


def cache_get(key: str):
    try:
        with _db_lock, _db() as conn:
            row = conn.execute(
                "SELECT payload, created FROM cache WHERE key=?", (key,)
            ).fetchone()
    except sqlite3.Error:
        return None
    if not row or time.time() - row[1] > CACHE_TTL:
        return None
    try:
        return json.loads(row[0])
    except ValueError:
        return None


def cache_put(key: str, payload: dict):
    try:
        with _db_lock, _db() as conn:
            conn.execute(
                "INSERT OR REPLACE INTO cache(key,payload,created) VALUES(?,?,?)",
                (key, json.dumps(payload), int(time.time())),
            )
    except sqlite3.Error:
        pass


def cache_key(kind: str, value: str) -> str:
    return hashlib.sha256(f"{kind}:{value}".encode()).hexdigest()


# ----------------------------------------------------------------- rate limit

class RateLimiter:
    def __init__(self, limit_per_minute: int):
        self.limit = limit_per_minute
        self.hits = defaultdict(deque)
        self.lock = threading.Lock()

    def allow(self, bucket: str) -> bool:
        now = time.time()
        with self.lock:
            q = self.hits[bucket]
            while q and q[0] < now - 60:
                q.popleft()
            if len(q) >= self.limit:
                return False
            q.append(now)
            return True


ip_limiter = RateLimiter(RATE_LIMIT)
upstream_limiter = RateLimiter(UPSTREAM_LIMIT)

# -------------------------------------------------------------------- mapping

FUEL = {
    "BA": "benzin", "NM": "nafta", "EL": "elektřina", "LPG": "LPG",
    "CNG": "CNG", "H2": "vodík",
}


def _clean(v):
    if v is None:
        return None
    s = str(v).strip()
    return s or None


def _date(v):
    s = _clean(v)
    if not s:
        return None
    try:
        return datetime.fromisoformat(s.replace("Z", "")).date().isoformat()
    except ValueError:
        return s[:10]


def _first_number(v):
    s = _clean(v)
    if not s:
        return None
    m = re.search(r"\d+(?:[.,]\d+)?", s)
    return m.group(0).replace(",", ".") if m else None


def human_fuel(raw, electric, hybrid):
    if str(electric).upper() == "ANO":
        return "elektřina"
    s = (_clean(raw) or "").upper()
    parts = []
    for code, name in FUEL.items():
        if re.search(rf"\b{code}\b", s) and name not in parts:
            parts.append(name)
    if str(hybrid).upper() == "ANO" and "hybrid" not in parts:
        parts.append("hybrid")
    return " + ".join(parts) if parts else _clean(raw)


def map_registry(data: dict) -> dict:
    """Map Datove kostky fields to a small human-readable result."""
    brand = _clean(data.get("TovarniZnacka"))
    model = _clean(data.get("ObchodniOznaceni")) or _clean(data.get("Typ"))
    variant = _clean(data.get("Varianta"))
    first_reg = _date(data.get("DatumPrvniRegistrace"))
    first_cz = _date(data.get("DatumPrvniRegistraceVCr"))
    stk = _date(data.get("PravidelnaTechnickaProhlidkaDo"))
    owners = data.get("PocetVlastniku")
    operators = data.get("PocetProvozovatelu")
    power = _first_number(data.get("MotorMaxVykon"))
    volume = data.get("MotorZdvihObjem")

    warnings = []
    today = date.today()
    if stk:
        try:
            if date.fromisoformat(stk) < today:
                warnings.append("stk_expired")
        except ValueError:
            pass
    imported = False
    if first_reg and first_cz:
        try:
            imported = (date.fromisoformat(first_cz)
                        - date.fromisoformat(first_reg)).days > 30
        except ValueError:
            pass
    if imported:
        warnings.append("imported")
    if isinstance(owners, int) and owners >= 4:
        warnings.append("many_owners")
    if data.get("OrvZadrzeno") or data.get("RzZadrzena"):
        warnings.append("documents_withheld")
    status = _clean(data.get("StatusNazev"))
    if status and "PROVOZOVAN" not in status.upper():
        warnings.append("not_in_operation")

    return {
        "brand": brand,
        "model": model,
        "variant": variant,
        "year": int(first_reg[:4]) if first_reg and first_reg[:4].isdigit() else None,
        "first_registration": first_reg,
        "first_registration_cz": first_cz,
        "imported": imported,
        "body": _clean(data.get("KaroserieDruh")) or _clean(data.get("VozidloDruh")),
        "color": _clean(data.get("VozidloKaroserieBarva")),
        "fuel": human_fuel(data.get("Palivo"), data.get("VozidloElektricke"),
                           data.get("VozidloHybridni")),
        "engine_volume_ccm": volume if isinstance(volume, (int, float)) and volume else None,
        "power_kw": float(power) if power else None,
        "engine_type": _clean(data.get("MotorTyp")),
        "transmission": None,  # registry does not publish it
        "seats": _clean(data.get("VozidloKaroserieMist")),
        "stk_until": stk,
        "owners": owners if isinstance(owners, int) else None,
        "operators": operators if isinstance(operators, int) else None,
        "status": status,
        "vin": normalize(_clean(data.get("VIN")) or "") or None,
        "warnings": warnings,
    }


# ------------------------------------------------------------------ equipment

def fetch_equipment(vin):
    """Factory equipment from a configured lawful provider only.

    EQUIPMENT_API_URL may contain {vin}. Expected JSON: {"equipment": [...]}
    or a bare list of strings / {"name": ...} objects. Anything else, any
    error, or no provider configured -> None (UI says it could not be found).
    """
    if not vin or not equipment_url():
        return None
    url = equipment_url().replace("{vin}", urllib.parse.quote(vin))
    headers = {"Accept": "application/json", "User-Agent": "VINCheck/1.0"}
    if equipment_key():
        headers["Authorization"] = f"Bearer {equipment_key()}"
    try:
        req = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req, timeout=8) as resp:
            payload = json.loads(resp.read(512_000).decode("utf-8", "replace"))
    except Exception:
        return None
    items = payload.get("equipment") if isinstance(payload, dict) else payload
    if not isinstance(items, list):
        return None
    out = []
    for item in items[:200]:
        name = item.get("name") if isinstance(item, dict) else item
        name = _clean(name)
        if name:
            out.append(name)
    return out or None


# ----------------------------------------------------------------------- demo

WMI_BRANDS = {
    "TMB": "Škoda", "WVW": "Volkswagen", "WAU": "Audi", "WBA": "BMW",
    "WBS": "BMW M", "WMW": "MINI", "VSS": "SEAT", "VF1": "Renault",
    "VF3": "Peugeot", "W0L": "Opel", "WF0": "Ford", "JTD": "Toyota",
    "KMH": "Hyundai", "KNA": "Kia", "ZFA": "Fiat", "UU1": "Dacia",
}


def demo_result(kind: str, value: str) -> dict:
    brand = WMI_BRANDS.get(value[:3]) if kind == "vin" else None
    return {
        "demo": True,
        "identifier_type": kind,
        "vehicle": {
            "brand": brand or "Škoda",
            "model": "Octavia Combi (ukázka)",
            "variant": None,
            "year": 2019,
            "first_registration": "2019-05-14",
            "first_registration_cz": "2019-05-14",
            "imported": False,
            "body": "OSOBNÍ KOMBI",
            "color": "ŠEDÁ",
            "fuel": "nafta",
            "engine_volume_ccm": 1968,
            "power_kw": 110.0,
            "engine_type": None,
            "transmission": None,
            "seats": "5 / 5 / 0",
            "stk_until": "2027-05-31",
            "owners": 2,
            "operators": 2,
            "status": "PROVOZOVANÉ",
            "vin": value if kind == "vin" else None,
            "warnings": [],
        },
        "equipment": None,
    }


# ---------------------------------------------------------------------- check

class CheckError(Exception):
    def __init__(self, code, status=400):
        super().__init__(code)
        self.code = code
        self.status = status


def check(kind: str, value: str) -> dict:
    key = cache_key(kind, value)
    cached = cache_get(key)
    if cached is not None:
        return cached

    if not api_key():
        result = demo_result(kind, value)
        cache_put(key, result)
        return result

    if not upstream_limiter.allow("upstream"):
        raise CheckError("busy", 429)

    url = f"{API_URL}?{urllib.parse.urlencode({kind: value})}"
    payload = None
    last_error = None
    for attempt in range(4):  # register API intermittently returns 401
        req = urllib.request.Request(url, headers={
            "API_KEY": api_key(),
            "Accept": "application/json",
            "User-Agent": "VINCheck/1.0",
        })
        try:
            with urllib.request.urlopen(req, timeout=15) as resp:
                payload = json.loads(resp.read(1_000_000).decode("utf-8", "replace"))
            break
        except urllib.error.HTTPError as e:
            if e.code == 404:
                raise CheckError("not_found", 404)
            last_error = f"HTTP {e.code}"
        except Exception as e:  # noqa: BLE001 - logged without identifier
            last_error = type(e).__name__
        if attempt < 3:
            time.sleep(1 + attempt)
    if payload is None:
        print(f"upstream error: {last_error}", flush=True)
        raise CheckError("upstream", 502)

    data = payload.get("Data") if isinstance(payload, dict) else None
    if not isinstance(data, dict) or not data:
        raise CheckError("not_found", 404)

    vehicle = map_registry(data)
    result = {
        "demo": False,
        "identifier_type": kind,
        "vehicle": vehicle,
        "equipment": fetch_equipment(vehicle.get("vin")
                                     or (value if kind == "vin" else None)),
    }
    cache_put(key, result)
    return result


# ----------------------------------------------------------------------- http

STATIC = {
    "/": ("index.html", "text/html; charset=utf-8"),
    "/index.html": ("index.html", "text/html; charset=utf-8"),
    "/app.js": ("app.js", "text/javascript; charset=utf-8"),
    "/app.css": ("app.css", "text/css; charset=utf-8"),
    "/icon.svg": ("icon.svg", "image/svg+xml"),
}


class Handler(BaseHTTPRequestHandler):
    server_version = "VINCheck/1.0"

    def log_message(self, fmt, *args):  # never log identifiers/query strings
        pass

    def _send(self, status, body: bytes, content_type: str):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _json(self, status, obj):
        self._send(status, json.dumps(obj, ensure_ascii=False).encode(),
                   "application/json; charset=utf-8")

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        if path in STATIC:
            name, ctype = STATIC[path]
            try:
                self._send(200, (ROOT / name).read_bytes(), ctype)
            except OSError:
                self._json(404, {"error": "not_found"})
            return
        if path == "/api/health":
            self._json(200, {"ok": True, "demo": not bool(api_key()),
                             "equipment_provider": bool(equipment_url())})
            return
        if path == "/api/check":
            self._check(parsed)
            return
        if path == "/api/settings":
            if not is_admin(self):
                self._json(401, {"error": "unauthorized"})
                return
            self._json(200, {
                "api_key_set": bool(api_key()),
                "equipment_api_url": equipment_url(),
                "equipment_key_set": bool(equipment_key()),
                "demo": not bool(api_key()),
            })
            return
        self._json(404, {"error": "not_found"})

    def do_POST(self):
        path = urllib.parse.urlparse(self.path).path
        try:
            length = min(int(self.headers.get("Content-Length") or 0), 16384)
            body = json.loads(self.rfile.read(length) or b"{}")
        except Exception:
            self._json(400, {"error": "bad_request"})
            return
        if path == "/api/settings/login":
            client = self.client_address[0]
            if not ip_limiter.allow("login:" + client):
                self._json(429, {"error": "rate_limited"})
                return
            supplied = str(body.get("password") or "")
            if not supplied or not hmac.compare_digest(supplied, admin_secret()):
                self._json(401, {"error": "unauthorized"})
                return
            payload = json.dumps({"ok": True}).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(payload)))
            secure = "; Secure" if self.headers.get("X-Forwarded-Proto") == "https" else ""
            self.send_header("Set-Cookie",
                             f"vincheck_admin={_session_token()}; HttpOnly; "
                             f"SameSite=Strict; Path=/{secure}; Max-Age=86400")
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(payload)
            return
        if path == "/api/settings":
            if not is_admin(self):
                self._json(401, {"error": "unauthorized"})
                return
            values = {}
            if "dataovozidlech_api_key" in body:
                values["dataovozidlech_api_key"] = str(
                    body["dataovozidlech_api_key"] or "").strip()
            if "equipment_api_url" in body:
                url = str(body["equipment_api_url"] or "").strip()
                if url and not url.startswith(("https://", "http://")):
                    self._json(400, {"error": "bad_url"})
                    return
                values["equipment_api_url"] = url
            if "equipment_api_key" in body:
                values["equipment_api_key"] = str(
                    body["equipment_api_key"] or "").strip()
            save_settings(values)
            # cached demo/old-key results must not survive a key change
            try:
                with _db_lock, _db() as conn:
                    conn.execute("DELETE FROM cache")
            except Exception:
                pass
            self._json(200, {"ok": True, "demo": not bool(api_key())})
            return
        self._json(404, {"error": "not_found"})

    def _check(self, parsed):
        params = urllib.parse.parse_qs(parsed.query)
        raw = (params.get("q") or params.get("vin") or [""])[0]
        value = normalize(raw)
        forced = (params.get("type") or [""])[0].lower()
        kind = forced if forced in ("vin", "orv", "tp") else detect_type(value)
        if not kind:
            self._json(400, {"error": "invalid_identifier"})
            return
        # validate shape for the chosen type too
        pattern = {"vin": VIN_RE, "orv": ORV_RE, "tp": TP_RE}[kind]
        if not pattern.match(value):
            self._json(400, {"error": "invalid_identifier"})
            return
        client = self.headers.get("X-Forwarded-For", "").split(",")[0].strip() \
            or self.client_address[0]
        if not ip_limiter.allow(client):
            self._json(429, {"error": "rate_limited"})
            return
        try:
            result = check(kind, value)
        except CheckError as e:
            self._json(e.status, {"error": e.code})
            return
        result = dict(result)
        result["check_digit_ok"] = vin_check_digit_ok(value) if kind == "vin" else None
        self._json(200, result)


def main():
    server = ThreadingHTTPServer(("0.0.0.0", PORT), Handler)
    load_settings(); admin_secret()
    print(f"VINCheck on :{PORT} demo={not bool(api_key())}", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()
