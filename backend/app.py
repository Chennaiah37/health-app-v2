from flask import Flask, request, jsonify, session
from flask_cors import CORS
import os
from dotenv import load_dotenv
load_dotenv()

from modules.database   import (init_db, create_user, get_all_users,
                                 save_health_record, get_user_history,
                                 get_user_trend, save_symptom_analysis,
                                 get_symptom_history,
                                 create_auth_user, verify_auth_user,
                                 get_auth_user_by_email, update_last_login,
                                 delete_unverified_user)
from modules.risk_engine  import compute_risks
from modules.clinicalbert import analyze_symptoms, enrich_health_summary
from modules.auth         import (validate_password, generate_otp, store_otp,
                                  verify_otp, get_otp_ttl,
                                  send_otp_email, hash_password, verify_password)

# ── TOKEN STORE (replaces session cookies — works from file:// and any port) ──
import secrets, time as _time
_tokens = {}   # { token: { user, expires_at } }
_TOKEN_TTL = 60 * 60 * 24 * 7  # 7 days

def _make_token(user_dict):
    tok = secrets.token_hex(32)
    _tokens[tok] = {"user": user_dict, "expires_at": _time.time() + _TOKEN_TTL}
    return tok

def _get_token_user(req):
    """Read token from Authorization header or JSON body."""
    auth = req.headers.get("Authorization", "")
    if auth.startswith("Bearer "):
        tok = auth[7:].strip()
    else:
        try:
            tok = (req.get_json(silent=True) or {}).get("_token", "")
        except Exception:
            tok = ""
    record = _tokens.get(tok)
    if not record:
        return None
    if _time.time() > record["expires_at"]:
        del _tokens[tok]
        return None
    return record["user"]

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "vitalsense-secret-change-in-prod")

# ── CORS: open to all origins — token auth doesn't rely on cookies ──
CORS(app,
     supports_credentials=False,
     origins="*",
     allow_headers=["Content-Type", "Authorization"],
     methods=["GET", "POST", "OPTIONS"])

# Keep session config minimal — sessions no longer used for auth
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
app.config["SESSION_COOKIE_SECURE"]   = False
app.config["SESSION_COOKIE_HTTPONLY"] = True

init_db()

# In-memory pending registrations (keyed by email)
# Avoids relying on cookie sessions across OTP flow
_pending_signups = {}

# ─────────────────────────────────────────────
#  AUTH ROUTES
# ─────────────────────────────────────────────

@app.route("/api/auth/signup", methods=["POST"])
def api_signup():
    """Step 1: Validate fields, check email, send OTP."""
    d = request.json
    name     = d.get("name", "").strip()
    email    = d.get("email", "").strip().lower()
    password = d.get("password", "")
    age      = d.get("age")
    gender   = d.get("gender", "")

    # Basic field checks
    if not name or not email or not password:
        return jsonify({"success": False, "error": "All fields are required."}), 400

    if "@" not in email or "." not in email.split("@")[-1]:
        return jsonify({"success": False, "error": "Please enter a valid email address."}), 400

    # Password strength check
    pw_check = validate_password(password)
    if not pw_check["valid"]:
        return jsonify({
            "success":  False,
            "error":    "password_invalid",
            "errors":   pw_check["errors"],
            "strength": pw_check["strength"]
        }), 400

    # Check if email already registered & verified
    existing = get_auth_user_by_email(email)
    if existing and existing["verified"]:
        return jsonify({"success": False, "error": "This email is already registered. Please sign in."}), 400

    # Generate and send OTP
    otp    = generate_otp()
    result = send_otp_email(email, otp, name)

    if not result["success"]:
        # If email not configured, still work in dev mode
        if result.get("error") == "email_not_configured":
            store_otp(email, otp)
            _pending_signups[email] = {
                "name": name, "email": email,
                "password_hash": hash_password(password),
                "age": age, "gender": gender
            }
            return jsonify({
                "success":   True,
                "dev_mode":  True,
                "dev_otp":   otp,   # Only shown in dev when email not configured
                "message":   "Dev mode: OTP shown below (configure GMAIL_USER/PASS for production)",
                "ttl":       300
            })
        return jsonify({"success": False, "error": result["message"]}), 500

    store_otp(email, otp)
    _pending_signups[email] = {
        "name": name, "email": email,
        "password_hash": hash_password(password),
        "age": age, "gender": gender
    }

    return jsonify({
        "success": True,
        "message": f"OTP sent to {email}. Check your inbox.",
        "ttl":     300
    })

@app.route("/api/auth/verify-otp", methods=["POST"])
def api_verify_otp():
    """Step 2: Verify OTP and complete registration."""
    d     = request.json
    email = d.get("email", "").strip().lower()
    otp   = d.get("otp", "").strip()

    result = verify_otp(email, otp)
    if not result["valid"]:
        return jsonify({"success": False, "error": result["reason"]}), 400

    # Create the user
    pending = _pending_signups.get(email)
    if not pending:
        return jsonify({"success": False, "error": "Session expired. Please sign up again."}), 400

    # Remove any previous unverified attempt
    delete_unverified_user(email)

    res = create_auth_user(
        pending["name"], email, pending["password_hash"],
        pending.get("age"), pending.get("gender")
    )
    if not res["success"]:
        return jsonify({"success": False, "error": res.get("error", "Registration failed.")}), 500

    verify_auth_user(email)
    _pending_signups.pop(email, None)
    user_dict = {"email": email, "name": pending["name"], "id": res["user_id"]}
    token = _make_token(user_dict)

    return jsonify({
        "success": True,
        "message": "Account verified and created successfully! Welcome to VitalSense.",
        "user":    {"name": pending["name"], "email": email},
        "token":   token
    })

@app.route("/api/auth/resend-otp", methods=["POST"])
def api_resend_otp():
    """Resend OTP — rate limited to once per 60s."""
    d     = request.json
    email = d.get("email", "").strip().lower()

    ttl = get_otp_ttl(email)
    if ttl > 240:  # Less than 60s elapsed since last send
        return jsonify({
            "success": False,
            "error": f"Please wait {ttl - 240}s before resending."
        }), 429

    pending = _pending_signups.get(email)
    name = pending.get("name", "User") if pending else "User"

    otp    = generate_otp()
    result = send_otp_email(email, otp, name)

    if result.get("error") == "email_not_configured":
        store_otp(email, otp)
        return jsonify({"success": True, "dev_mode": True, "dev_otp": otp, "ttl": 300})

    if not result["success"]:
        return jsonify({"success": False, "error": result["message"]}), 500

    store_otp(email, otp)
    return jsonify({"success": True, "message": "New OTP sent.", "ttl": 300})

@app.route("/api/auth/signin", methods=["POST"])
def api_signin():
    """Sign in with email + password."""
    d        = request.json
    email    = d.get("email", "").strip().lower()
    password = d.get("password", "")

    if not email or not password:
        return jsonify({"success": False, "error": "Email and password are required."}), 400

    user = get_auth_user_by_email(email)
    if not user:
        return jsonify({"success": False, "error": "No account found with this email."}), 404

    if not user["verified"]:
        return jsonify({"success": False, "error": "Account not verified. Please complete registration."}), 403

    if not verify_password(password, user["password"]):
        return jsonify({"success": False, "error": "Incorrect password. Please try again."}), 401

    update_last_login(email)
    user_dict = {"email": email, "name": user["name"], "id": user["id"]}
    token = _make_token(user_dict)

    return jsonify({
        "success": True,
        "message": f"Welcome back, {user['name']}!",
        "user":    {"name": user["name"], "email": email, "id": user["id"]},
        "token":   token
    })

@app.route("/api/auth/signout", methods=["POST"])
def api_signout():
    auth = request.headers.get("Authorization", "")
    if auth.startswith("Bearer "):
        _tokens.pop(auth[7:].strip(), None)
    session.pop("user", None)
    return jsonify({"success": True, "message": "Signed out."})

@app.route("/api/auth/me", methods=["GET"])
def api_me():
    user = _get_token_user(request) or session.get("user")
    if not user:
        return jsonify({"authenticated": False}), 401
    return jsonify({"authenticated": True, "user": user})

@app.route("/api/auth/check-password", methods=["POST"])
def api_check_password():
    """Real-time password strength check for the frontend."""
    pw     = request.json.get("password", "")
    result = validate_password(pw)
    return jsonify(result)

# ─────────────────────────────────────────────
#  USER ROUTES
# ─────────────────────────────────────────────

@app.route("/api/users", methods=["POST"])
def api_create_user():
    d = request.json
    user_id = create_user(d["name"], d.get("age"), d.get("gender"))
    return jsonify({"user_id": user_id, "name": d["name"]})

@app.route("/api/users", methods=["GET"])
def api_get_users():
    return jsonify(get_all_users())

# ─────────────────────────────────────────────
#  HEALTH ANALYSIS
# ─────────────────────────────────────────────

@app.route("/api/analyze", methods=["POST"])
def api_analyze():
    data    = request.json
    user_id = data.get("user_id")
    result  = compute_risks(data)
    ai_summary = enrich_health_summary(result["clinical_summary"])
    result["ai_summary"] = ai_summary
    if user_id:
        save_health_record(user_id, data, result, ai_summary)
    result.pop("clinical_summary", None)
    return jsonify(result)

# ─────────────────────────────────────────────
#  CLINICALBERT
# ─────────────────────────────────────────────

@app.route("/api/analyze-symptoms", methods=["POST"])
def api_analyze_symptoms():
    data         = request.json
    symptom_text = data.get("text", "").strip()
    user_id      = data.get("user_id")
    if not symptom_text:
        return jsonify({"error": "No symptom text provided."}), 400
    result = analyze_symptoms(symptom_text)
    if user_id and result.get("status") == "success":
        save_symptom_analysis(user_id, symptom_text, str(result.get("interpretation", "")))
    return jsonify(result)

# ─────────────────────────────────────────────
#  HISTORY
# ─────────────────────────────────────────────

@app.route("/api/history/<int:user_id>", methods=["GET"])
def api_history(user_id):
    return jsonify(get_user_history(user_id))

@app.route("/api/history/<int:user_id>/trend", methods=["GET"])
def api_trend(user_id):
    return jsonify(get_user_trend(user_id))

@app.route("/api/symptoms/<int:user_id>", methods=["GET"])
def api_symptom_history(user_id):
    return jsonify(get_symptom_history(user_id))

# ─────────────────────────────────────────────
#  STATUS
# ─────────────────────────────────────────────

@app.route("/api/status", methods=["GET"])
def api_status():
    import os
    token_set = bool(os.environ.get("HF_TOKEN")) and os.environ.get("HF_TOKEN") != "PASTE_YOUR_TOKEN_HERE"
    gmail_set = bool(os.environ.get("GMAIL_USER")) and bool(os.environ.get("GMAIL_PASS"))
    return jsonify({
        "status":        "running",
        "clinicalbert":  "connected" if token_set else "token_not_set",
        "gmail_smtp":    "configured" if gmail_set else "not_configured",
        "database":      "active"
    })

# ─────────────────────────────────────────────
#  SERVE FRONTEND — eliminates all CORS / file:// issues
#  Visit: http://127.0.0.1:5000
# ─────────────────────────────────────────────

import mimetypes
from flask import send_from_directory

FRONTEND_DIR = os.path.join(os.path.dirname(__file__), "..", "frontend")
FRONTEND_DIR = os.path.abspath(FRONTEND_DIR)

@app.route("/")
def serve_index():
    return send_from_directory(FRONTEND_DIR, "index.html")

@app.route("/auth")
@app.route("/auth.html")
def serve_auth():
    return send_from_directory(FRONTEND_DIR, "auth.html")

@app.route("/<path:filename>")
def serve_static(filename):
    return send_from_directory(FRONTEND_DIR, filename)

if __name__ == "__main__":
    print("\n" + "="*55)
    print("  VitalSense is running!")
    print("  Open: http://127.0.0.1:5000/auth.html")
    print("="*55 + "\n")
    app.run(debug=True, port=5000)
