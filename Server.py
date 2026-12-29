#!/usr/bin/env python3
"""
GUEST GEN - NEON ULTIMATE WEB SERVER
By LuanOri Zenith @LuanOri Zenith

Logic đăng ký gốc giữ nguyên 100%.
Bổ sung:
- Flask API + SSE stream log/status cho web UI.
- Prompt (user@host:path) lưu phía server + HMAC token, chống sửa từ client.
"""

import os, sys, re, json, time, hmac, uuid, random, string, hashlib, threading, subprocess, importlib
from queue import Queue, Empty

from Crypto.Cipher import AES
from Crypto.Util.Padding import pad


def _load(mod, pkg=None):
    try:
        importlib.import_module(mod)
    except ImportError:
        subprocess.check_call([sys.executable, "-m", "pip", "install", pkg or mod])


_load("requests")
_load("Crypto", "pycryptodome")
_load("urllib3")
_load("flask")
_load("flask_cors", "flask-cors")

import requests, urllib3
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

from flask import Flask, render_template, request, jsonify, Response, stream_with_context
from flask_cors import CORS


app = Flask(__name__, static_folder="public/static", static_url_path="/static")
CORS(app)
# ============================================================
# LOGIC GỐC (giữ nguyên 100%)
# ============================================================

_HERE  = os.path.dirname(os.path.abspath(__file__))
_ACCS  = os.path.join(_HERE, "accs.json")
_ALOCK = threading.Lock()


def _vout(n):
    if n < 0: return b""
    acc = bytearray()
    while True:
        q = n & 0x7F; n >>= 7
        if n: q |= 0x80
        acc.append(q)
        if not n: break
    return bytes(acc)


def _vin(buf, off):
    val, sh = 0, 0
    while off < len(buf):
        q = buf[off]; off += 1
        val |= (q & 0x7F) << sh
        if not (q & 0x80): break
        sh += 7
    return val, off


def _pbout(mapping):
    acc = bytearray()
    for k, v in mapping.items():
        if isinstance(v, dict):
            sub = _pbout(v)
            acc += _vout((k << 3) | 2) + _vout(len(sub)) + sub
        elif isinstance(v, bool):
            acc += _vout((k << 3) | 0) + _vout(int(v))
        elif isinstance(v, int):
            acc += _vout((k << 3) | 0) + _vout(v)
        elif isinstance(v, (str, bytes)):
            raw = v.encode() if isinstance(v, str) else v
            acc += _vout((k << 3) | 2) + _vout(len(raw)) + raw
    return bytes(acc)


def _pbin(buf):
    box_, off, n = {}, 0, len(buf)
    while off < n:
        try: t, off = _vin(buf, off)
        except Exception: break
        fid, wt = t >> 3, t & 7
        try:
            if wt == 0: val, off = _vin(buf, off)
            elif wt == 2:
                ln, off = _vin(buf, off)
                val = buf[off:off+ln]; off += ln
            elif wt == 5: val = buf[off:off+4]; off += 4
            elif wt == 1: val = buf[off:off+8]; off += 8
            else: break
        except Exception: break
        box_.setdefault(fid, []).append(val)
    return box_


def _pbint(box_, fid, fallback=0):
    v = box_.get(fid)
    if not v: return fallback
    try: return int(v[0])
    except Exception: return fallback


def _block(raw):
    return AES.new(_VK, AES.MODE_CBC, _VI).encrypt(pad(raw, 16))


def _gpwd():
    a = string.ascii_uppercase + string.digits
    g2 = "".join(random.choice(a) for _ in range(5))
    return f"LuanOri_{g2}_Zenith"


def _galias():
    letters = string.ascii_uppercase
    tail = "".join(random.choice(letters) for _ in range(5))
    return f"ZENITH{tail}"


def _gdev():
    return "02-" + str(uuid.uuid4())


def guard_token():
    try:
        body = {
            "cid": _XCID, "ddv": "1.13.9", "ddvc": "4.0.42", "ddk": _XDK,
            "request": "https://ffmconnect.live.gop.garenanow.com/api/v2/oauth/guest:register",
            "os": "Android", "osr": "15", "osn": "VANILLA_ICE_CREAM", "osv": "35",
            "ua": "GarenaMSDK/4.0.42(25028RN03A ;Android 15;ar;EG;app 1.128.2 2019120828;)",
            "screen_x": "1640", "screen_y": "720", "screen_d": "320",
            "events": '[{"id":1,"message":"response validation","source":"sdk","date":'
                      + str(int(time.time() * 1000)) + '}]',
            "camera": '{"auth":"false","info":"{}"}',
            "mdl": "25028RN03A", "prd": "serenity_global", "mnf": "Xiaomi",
            "dev": "serenity", "hrd": "serenity",
            "fgp": "Redmi/serenity_global/serenity:15/AP3A.240905.015.A2/A15.0.26.0.VGWMIXM:user/release-keys",
            "tgs": "release-keys", "inte": "android-java-okhttp",
        }
        r = requests.post(
            "https://api-sdk.datadome.co/sdk/",
            data=body,
            headers={"User-Agent": "okhttp/4.12.0"},
            timeout=10, verify=False,
        )
        try:
            m = re.search(r"datadome=([^;]+)", r.json().get("cookie", ""))
            if m: return m.group(1)
        except Exception:
            pass
        return r.cookies.get("datadome")
    except Exception:
        return None


_UPL = "ffmconnect.live.gop.garenanow.com"
_MJR = "loginbp.ppmainecoonghj.com"
_UA  = "GarenaMSDK/4.0.44(25028RN03A ;Android 15;ar;EG;app 1.132.1 2019121229;)"
_UAD = "Dalvik/2.1.0 (Linux; U; Android 9; ASUS_I005DA Build/PI)"


def do_register(pwd, guard):
    body = json.dumps(
        {"app_id": 100067, "client_type": 2, "password": pwd, "source": 2},
        separators=(",", ":"),
    )
    sig = hmac.new(_YKEY, body.encode(), hashlib.sha256).hexdigest()
    h = {
        "User-Agent": _UA, "Accept": "application/json",
        "Accept-Encoding": "gzip", "Authorization": f"Signature {sig}",
        "Content-Type": "application/json; charset=utf-8",
        "Cookie": f"datadome={guard}", "Host": _UPL,
    }
    r = requests.post(f"https://{_UPL}/api/v2/oauth/guest:register",
                      headers=h, data=body, timeout=15, verify=False)
    if r.status_code != 200:
        raise RuntimeError(f"reg HTTP {r.status_code}")
    j = r.json()
    if j.get("code") != 0:
        raise RuntimeError(f"reg err {j}")
    return str(j["data"]["uid"])


def do_token(uid, pwd, guard):
    dev = _gdev()
    body = json.dumps({
        "client_id": 100067, "client_secret": _YKEY_STR,
        "client_type": 2, "device_id": dev, "password": pwd,
        "response_type": "token", "uid": int(uid),
    }, separators=(",", ":"))
    h = {
        "User-Agent": _UA, "Accept": "application/json",
        "Accept-Encoding": "gzip", "Content-Type": "application/json; charset=utf-8",
        "Cookie": f"datadome={guard}", "Host": _UPL,
    }
    r = requests.post(f"https://{_UPL}/api/v2/oauth/guest/token:grant",
                      headers=h, data=body, timeout=15, verify=False)
    if r.status_code != 200:
        raise RuntimeError(f"tok HTTP {r.status_code}")
    j = r.json()
    if j.get("code") != 0:
        raise RuntimeError(f"tok err {j}")
    d = j["data"]
    return d["access_token"], d["open_id"], dev


_XCID_BYTES = (
    70,87,84,78,100,74,84,104,86,112,81,101,98,83,50,85,119,70,68,68,86,117,84,
    68,85,114,111,111,68,82,79,78,107,119,99,51,82,111,116,107,111,122,90,69,108,
    51,54,85,100,57,97,109,70,89,70,65,83,108,80,81,77,70,126,53,80,48,114,103,
    68,103,49,72,79,85,126,107,86,82,122,67,120,70,54,83,122,75,76,120,113,126,
    110,49,119,111,75,52,57,97,82,53,74,75,68,75,54,87,101,79,49,115,80,99,81,49,
    87,52,49,77,74,76,87,102,48,77,117,114,106,84
)
_XCID = bytes(_XCID_BYTES).decode()

_XDK_BYTES = (65,69,51,70,48,52,65,68,51,70,48,68,51,65,52,54,50,52,56,49,65,
              51,51,55,52,56,53,48,56,49)
_XDK = bytes(_XDK_BYTES).decode()

_KS = bytes((
    48,48,48,50,48,49,55,48,48,48,48,48,50,48,49,55,48,48,48,48,48,50,48,49,55,
    48,48,48,48,48,50,48
))


def _xor_oid(oid):
    return bytes(ord(c) ^ _KS[i % len(_KS)] for i, c in enumerate(oid))


REGIONS = {
    "BD":  {"edge": "https://clientbp.ppmainecoonghj.com",
            "major": "https://loginbp.ppmainecoonghj.com", "lang": "bn"},
    "IND": {"edge": "https://client.ind.freefiremobile.com",
            "major": "https://loginbp.ppmainecoonghj.com", "lang": "hi"},
    "ID":  {"edge": "https://clientbp.ppmainecoonghj.com",
            "major": "https://loginbp.ppmainecoonghj.com", "lang": "id"},
    "BR":  {"edge": "https://client.us.freefiremobile.com",
            "major": "https://loginbp.ppmainecoonghj.com", "lang": "pt"},
    "ME":  {"edge": "https://clientbp.ppmainecoonghj.com",
            "major": "https://loginbp.ppmainecoonghj.com", "lang": "ar"},
    "VN":  {"edge": "https://clientbp.ppmainecoonghj.com",
            "major": "https://loginbp.ppmainecoonghj.com", "lang": "vi"},
    "TH":  {"edge": "https://clientbp.ppmainecoonghj.com",
            "major": "https://loginbp.ppmainecoonghj.com", "lang": "th"},
    "CIS": {"edge": "https://clientbp.ppmainecoonghj.com",
            "major": "https://loginbp.ppmainecoonghj.com", "lang": "ru"},
    "PK":  {"edge": "https://clientbp.ppmainecoonghj.com",
            "major": "https://loginbp.ppmainecoonghj.com", "lang": "ur"},
    "SG":  {"edge": "https://clientbp.ppmainecoonghj.com",
            "major": "https://loginbp.ppmainecoonghj.com", "lang": "en"},
    "SAC": {"edge": "https://client.us.freefiremobile.com",
            "major": "https://loginbp.ppmainecoonghj.com", "lang": "es"},
    "TW":  {"edge": "https://clientbp.ppmainecoonghj.com",
            "major": "https://loginbp.ppmainecoonghj.com", "lang": "zh"},
    "NA":  {"edge": "https://client.us.freefiremobile.com",
            "major": "https://loginbp.ppmainecoonghj.com", "lang": "en"},
    "EU":  {"edge": "https://clientbp.ppmainecoonghj.com",
            "major": "https://loginbp.ppmainecoonghj.com", "lang": "en"},
    "RU":  {"edge": "https://clientbp.ppmainecoonghj.com",
            "major": "https://loginbp.ppmainecoonghj.com", "lang": "ru"},
    "MENA":{"edge": "https://clientbp.ppmainecoonghj.com",
            "major": "https://loginbp.ppmainecoonghj.com", "lang": "ar"},
}

_YKEY_BYTES = (
    50,101,101,52,52,56,49,57,101,57,98,52,53,57,56,56,52,53,49,52,49,48,54,
    55,98,50,56,49,54,50,49,56,55,52,100,48,100,53,100,55,97,102,57,100,56,
    102,55,101,48,48,99,49,101,53,52,55,49,53,98,55,100,49,101,51
)
_YKEY_STR = bytes(_YKEY_BYTES).decode("ascii")
_YKEY = _YKEY_STR.encode("ascii")

_VK = bytes((52,62,33,63,68,77,70,42,52,85,43,58,84,36,46,52))
_VI = bytes((116,114,117,49,42,101,78,33,116,73,67,46,98,125,106,126))


def do_major(token, oid, uid, region, alias):
    r_ = region.upper()
    info = REGIONS.get(r_, REGIONS["BD"])
    payload = {
        1: alias, 2: token, 3: oid, 5: 102000007, 6: 4, 7: 1, 13: 1,
        14: _xor_oid(oid), 15: info["lang"], 16: 1, 17: 1, 22: _ZFILL,
    }
    sealed = _block(_pbout(payload))
    h = {
        "Accept-Encoding": "gzip", "Authorization": "Bearer",
        "Content-Type": "application/x-www-form-urlencoded",
        "Host": _MJR, "ReleaseVersion": "OB56", "User-Agent": _UAD,
        "X-GA": "v1 1", "X-Unity-Version": "2018.4.",
    }
    r = requests.post(f"https://{_MJR}/MajorRegister",
                      headers=h, data=sealed, timeout=15, verify=False)
    if r.status_code != 200:
        raise RuntimeError(f"mjr HTTP {r.status_code}")
    box_ = _pbin(r.content)
    return str(_pbint(box_, 3, "N/A"))


def _load_accs():
    if not os.path.exists(_ACCS):
        return []
    try:
        with open(_ACCS, "r", encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, list):
            return data
    except Exception:
        pass
    return []


def _save_accs(rows):
    tmp = _ACCS + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(rows, f, indent=2, ensure_ascii=False)
    os.replace(tmp, _ACCS)


def acc_add(rec):
    with _ALOCK:
        rows = _load_accs()
        if any(r.get("uid") == rec.get("uid") for r in rows):
            return False
        rows.append(rec)
        _save_accs(rows)
        return True


_ZFILL = bytes((
    71,71,82,69,1,1,1,0,109,2,0,0,103,20,189,12,148,254,212,105,165,48,196,177,
    96,38,132,96,32,65,130,182,128,3,74,14,216,80,136,2,203,224,103,123,10,215,
    74,219,153,29,241,52,152,26,25,201,200,96,80,141,179,174,195,157,244,102,220,
    34,154,220,244,87,249,46,200,184,37,118,79,185,171,182,97,100,19,224,155,206,
    9,47,139,27,205,51,155,43,59,235,10,11,3,80,196,49,116,148,179,243,246,191,
    198,38,109,125,146,166,169,234,76,204,111,101,76,135,63,131,25,111,137,210,
    210,157,62,75,2,88,176,197,79,195,91,167,206,164,180,131,179,247,45,113,40,
    63,32,147,153,241,170,206,225,11,242,44,191,36,163,173,186,124,169,250,206,
    227,177,91,52,158,23,249,165,141,52,81,107,246,29,31,129,48,59,15,157,182,
    131,27,162,226,110,97,8,75,64,41,131,254,106,228,226,43,86,158,21,119,88,111,
    99,137,49,208,189,165,254,101,240,28,57,255,110,126,144,46,109,155,93,18,72,
    19,242,166,207,166,127,29,39,111,61,240,240,132,125,205,206,109,119,90,159,
    159,207,29,253,158,13,121,186,144,95,226,135,228,198,232,177,142,91,20,24,
    241,94,98,42,0,48,35,244,140,19,209,29,156,187,178,233,113,213,54,125,8,26,
    231,62,128,103,210,123,113,30,246,163,131,195,59,179,64,166,254,113,7,232,
    175,181,40,178,218,154,228,72,243,100,137,67,248,44,228,114,98,92,210,57,241,
    165,108,16,49,63,156,101,186,195,173,7,126,241,52,233,237,164,29,27,185,36,
    157,95,240,38,225,158,250,41,226,230,253,241,1,125,186,175,239,112,59,68,16,
    156,204,255,237,235,186,129,24,6,38,166,138,234,207,106,227,87,89,23,115,31,
    157,80,52,72,44,20,42,83,38,200,146,32,251,95,81,175,153,254,35,5,188,76,185,
    140,154,153,128,30,142,175,223,62,13,182,40,203,93,165,0,254,23,164,114,11,
    176,123,186,191,109,76,114,11,67,38,54,32,123,124,219,10,50,219,149,189,251,
    41,243,181,5,94,62,228,244,73,187,114,40,159,106,200,22,119,148,222,61,28,136,
    200,181,141,224,195,172,40,21,90,185,208,42,228,223,17,191,72,49,164,4,26,
    171,33,96,200,95,123,142,209,232,238,171,204,208,60,75,5,92,129,227,114,219,
    218,70,195,142,108,40,249,166,132,178,212,205,195,221,117,155,170,163,204,146,
    30,175,0,131,112,250,207,9,211,180,173,7,203,1,9,47,214,88,132,134,158,148,199,
    177,131,18,90,218,12,241,127,18,100,60,131,99,112,205,90,155,242,32,114,215,
    216,238,23,96,92,204,32,167,160,65,109,67,105,62,24,39,246,70,143,207,162,104,
    46,5,89,156,234,187,234,185,151,65,57,55,49,5,61,208,3,169,142,96,231,80,195,
    163,249,242,155,182,52,151,38,242,9,199,29,91,16,255,86,190,8,238,99,244,38,
    185,120,212,150,114,87,155,188,3,56,177,0,0,0,0
))


def _selftest():
    assert len(_XCID) == 128
    assert _XDK == "AE3F04AD3F0D3A462481A337485081"
    assert len(_YKEY) == 64
    assert _YKEY_STR == "2ee44819e9b4598845141067b281621874d0d5d7af9d8f7e00c1e54715b7d1e3"
    assert len(_ZFILL) > 600 and _ZFILL[:4] == b"GGRE"
    assert len(_KS) == 32


# ============================================================
# PROMPT CONFIG (SERVER-SIDE, HMAC-PROTECTED)
# ============================================================

_PROMPT_FILE = os.path.join(_HERE, "prompt.json")

# Prompt mặc định (sửa tại đây nếu muốn đổi mặc định)
_DEFAULT_PROMPT = {"user": "LuanOri", "host": "Linux", "path": "~"}

# Khóa bí mật để ký prompt + mã admin đổi prompt
# Có thể đổi thành chuỗi khác; web sẽ yêu cầu nhập key này khi SAVE.
_ADMIN_KEY = os.environ.get("GUESTGEN_PROMPT_KEY", "LuanOri04㉿Zenith")
_HMAC_SECRET = os.environ.get("GUESTGEN_HMAC_SECRET", "LuanOri04㉿Zenith")

_PROMPT_LOCK = threading.Lock()


def _normalize_prompt(p):
    def clean(v, fb):
        s = str(v if v is not None else "").strip()
        return (s or fb)[:24]
    return {
        "user": clean(p.get("user"), _DEFAULT_PROMPT["user"]),
        "host": clean(p.get("host"), _DEFAULT_PROMPT["host"]),
        "path": clean(p.get("path"), _DEFAULT_PROMPT["path"]),
    }


def _prompt_sig(p):
    raw = f"{p['user']}|{p['host']}|{p['path']}".encode("utf-8")
    return hmac.new(_HMAC_SECRET.encode("utf-8"), raw, hashlib.sha256).hexdigest()


def _load_prompt():
    with _PROMPT_LOCK:
        if not os.path.exists(_PROMPT_FILE):
            p = dict(_DEFAULT_PROMPT)
            _save_prompt_unlocked(p)
            return p, _prompt_sig(p)
        try:
            with open(_PROMPT_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            p = _normalize_prompt(data.get("prompt", {}))
            sig = data.get("sig", "")
            # Nếu file bị sửa tay mà không khớp chữ ký -> quay về default
            if not hmac.compare_digest(sig, _prompt_sig(p)):
                p = dict(_DEFAULT_PROMPT)
                _save_prompt_unlocked(p)
            return p, _prompt_sig(p)
        except Exception:
            p = dict(_DEFAULT_PROMPT)
            _save_prompt_unlocked(p)
            return p, _prompt_sig(p)


def _save_prompt_unlocked(p):
    tmp = _PROMPT_FILE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump({"prompt": p, "sig": _prompt_sig(p)}, f, indent=2, ensure_ascii=False)
    os.replace(tmp, _PROMPT_FILE)


def _save_prompt(p):
    p = _normalize_prompt(p)
    with _PROMPT_LOCK:
        _save_prompt_unlocked(p)
    return p, _prompt_sig(p)


# ============================================================
# WEB SERVER / JOB RUNNER
# ============================================================

app = Flask(__name__)
CORS(app)

_STATE = {
    "running": False,
    "ok": 0,
    "fail": 0,
    "total": 0,
    "region": "VN",
    "status": "IDLE",
    "created": [],
    "logs": [],
}
_LOCK = threading.Lock()
_SUBS = []
_SUBS_LOCK = threading.Lock()


def push_event(kind, **data):
    evt = {"kind": kind, "ts": time.time(), **data}
    with _LOCK:
        if kind == "log":
            _STATE["logs"].append(evt)
            if len(_STATE["logs"]) > 2000:
                _STATE["logs"] = _STATE["logs"][-2000:]
    with _SUBS_LOCK:
        for q in list(_SUBS):
            try: q.put_nowait(evt)
            except Exception: pass


def log(msg, level="info"):
    push_event("log", level=level, msg=msg)


def _worker(region, count):
    try:
        push_event("status", status="RUNNING", region=region, total=count)
        log(f"start region={region} count={count}")

        for idx in range(count):
            with _LOCK:
                if not _STATE["running"]:
                    break
                _STATE["status"] = f"RUNNING ({idx}/{count})"
            push_event("state", **_public_state())

            try:
                ck = guard_token()
                if not ck:
                    raise RuntimeError("guard cookie failed")
                pwd = _gpwd()
                uid = do_register(pwd, ck)
                tok, oid, dev = do_token(uid, pwd, ck)
                alias = _galias()
                aid = do_major(tok, oid, uid, region, alias)

                rec = {
                    "name": alias,
                    "uid": uid,
                    "pass": pwd,
                    "account_uid": aid,
                    "region": region,
                }
                acc_add(rec)

                with _LOCK:
                    _STATE["ok"] += 1
                    _STATE["created"].append(rec)
                log(f"OK {alias} | uid={uid} | acc={aid}", "ok")
                push_event("account", account=rec)

            except Exception as e:
                with _LOCK:
                    _STATE["fail"] += 1
                log(f"ERR {e}", "err")

            push_event("state", **_public_state())

            if idx < count - 1:
                time.sleep(random.uniform(6.0, 10.0))

        with _LOCK:
            _STATE["running"] = False
            _STATE["status"] = "DONE"
        push_event("status", status="DONE", region=region, total=count)
        push_event("state", **_public_state())
        log("job finished", "ok")

    except Exception as e:
        with _LOCK:
            _STATE["running"] = False
            _STATE["status"] = "ERROR"
        log(f"fatal {e}", "err")
        push_event("state", **_public_state())


def _public_state():
    return {
        "running": _STATE["running"],
        "ok": _STATE["ok"],
        "fail": _STATE["fail"],
        "total": _STATE["total"],
        "region": _STATE["region"],
        "status": _STATE["status"],
        "created": _STATE["created"],
    }


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/regions")
def api_regions():
    return jsonify(list(REGIONS.keys()))


@app.route("/api/state")
def api_state():
    return jsonify(_public_state())


# ---------- PROMPT API (server-side protected) ----------

@app.route("/api/prompt", methods=["GET"])
def api_prompt_get():
    p, sig = _load_prompt()
    # Trả prompt + token HMAC để web kiểm tra lại với server
    return jsonify({"prompt": p, "token": sig})


@app.route("/api/prompt/verify", methods=["POST"])
def api_prompt_verify():
    """Web gọi định kỳ để phát hiện sửa DOM / localStorage."""
    data = request.get_json(force=True, silent=True) or {}
    client = data.get("prompt") or {}
    p, sig = _load_prompt()
    ok = (
        _normalize_prompt(client) == p and
        hmac.compare_digest(str(data.get("token", "")), sig)
    )
    return jsonify({"ok": ok, "prompt": p, "token": sig})


@app.route("/api/prompt", methods=["POST"])
def api_prompt_set():
    """Đổi prompt yêu cầu ADMIN KEY + token hợp lệ."""
    data = request.get_json(force=True, silent=True) or {}
    key = str(data.get("key", "")).strip()
    token = str(data.get("token", "")).strip()
    newp = data.get("prompt") or {}

    p, sig = _load_prompt()
    if not hmac.compare_digest(token, sig):
        return jsonify({"ok": False, "error": "token mismatch"}), 403
    if not key or not hmac.compare_digest(key, _ADMIN_KEY):
        return jsonify({"ok": False, "error": "invalid admin key"}), 403

    p2, sig2 = _save_prompt(newp)
    log(f"prompt changed -> {p2['user']}㉿{p2['host']}:{p2['path']}", "warn")
    push_event("prompt", prompt=p2, token=sig2)
    return jsonify({"ok": True, "prompt": p2, "token": sig2})


# ---------- START / STOP / STREAM ----------

@app.route("/api/start", methods=["POST"])
def api_start():
    data = request.get_json(force=True, silent=True) or {}
    region = str(data.get("region", "VN")).upper()
    try:
        count = int(data.get("count", 1))
    except Exception:
        count = 1

    if region not in REGIONS:
        region = "VN"
    count = max(1, min(count, 100))

    with _LOCK:
        if _STATE["running"]:
            return jsonify({"ok": False, "error": "Already running"}), 400
        _STATE.update({
            "running": True,
            "ok": 0,
            "fail": 0,
            "total": count,
            "region": region,
            "status": "STARTING",
            "created": [],
            "logs": [],
        })

    threading.Thread(target=_worker, args=(region, count), daemon=True).start()
    return jsonify({"ok": True})


@app.route("/api/stop", methods=["POST"])
def api_stop():
    with _LOCK:
        _STATE["running"] = False
        _STATE["status"] = "STOPPING"
    push_event("status", status="STOPPING", region=_STATE["region"], total=_STATE["total"])
    log("stop requested", "warn")
    return jsonify({"ok": True})


@app.route("/api/stream")
def api_stream():
    def gen():
        q = Queue()
        with _SUBS_LOCK:
            _SUBS.append(q)
        try:
            yield "data: " + json.dumps({"kind": "state", **_public_state()}) + "\n\n"
            p, sig = _load_prompt()
            yield "data: " + json.dumps({"kind": "prompt", "prompt": p, "token": sig}) + "\n\n"
            while True:
                try:
                    evt = q.get(timeout=15)
                    yield "data: " + json.dumps(evt) + "\n\n"
                except Empty:
                    yield ": ping\n\n"
        finally:
            with _SUBS_LOCK:
                if q in _SUBS:
                    _SUBS.remove(q)

    return Response(stream_with_context(gen()), mimetype="text/event-stream",
                    headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


if __name__ == "__main__":
    _selftest()
    print("=" * 60)
    print(" GUEST GEN - NEON ULTIMATE WEB SERVER")
    print(" Open: http://127.0.0.1:5000")
    print(" Prompt admin key:", _ADMIN_KEY)
    print("=" * 60)
    app.run(host="0.0.0.0", port=5000, threaded=True, debug=False)
