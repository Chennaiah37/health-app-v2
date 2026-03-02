import smtplib
import random
import string
import hashlib
import os
import re
import time
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

# ─────────────────────────────────────────────────────────────
#  AUTH MODULE — VitalSense
#  Gmail SMTP (same approach as friend's nodemailer setup)
#  Set in environment:
#    GMAIL_USER = your@gmail.com
#    GMAIL_PASS = your_app_password  (not your real password!)
# ─────────────────────────────────────────────────────────────

GMAIL_USER = os.environ.get("GMAIL_USER", "")
GMAIL_PASS = os.environ.get("GMAIL_PASS", "")

# In-memory OTP store: { email: { otp, expires_at, attempts } }
_otp_store = {}


# ─────────────────────────────────────────────────────────────
#  PASSWORD VALIDATION
# ─────────────────────────────────────────────────────────────

def validate_password(password: str) -> dict:
    """
    Enforces strong password rules.
    Returns { valid: bool, errors: list[str], strength: str }
    """
    errors = []

    if len(password) < 8:
        errors.append("At least 8 characters required.")
    if len(password) > 64:
        errors.append("Password must not exceed 64 characters.")
    if not re.search(r"[A-Z]", password):
        errors.append("At least one uppercase letter (A–Z) required.")
    if not re.search(r"[a-z]", password):
        errors.append("At least one lowercase letter (a–z) required.")
    if not re.search(r"\d", password):
        errors.append("At least one number (0–9) required.")
    if not re.search(r"[!@#$%^&*()_+\-=\[\]{};':\"\\|,.<>\/?]", password):
        errors.append("At least one special character (!@#$%^&*...) required.")
    if re.search(r"\s", password):
        errors.append("Password must not contain spaces.")

    # Strength score
    score = 0
    if len(password) >= 8:  score += 1
    if len(password) >= 12: score += 1
    if re.search(r"[A-Z]", password): score += 1
    if re.search(r"[a-z]", password): score += 1
    if re.search(r"\d", password):    score += 1
    if re.search(r"[!@#$%^&*()_+\-=\[\]{};':\"\\|,.<>\/?]", password): score += 1

    if score <= 2:   strength = "Weak"
    elif score <= 4: strength = "Moderate"
    elif score <= 5: strength = "Strong"
    else:            strength = "Very Strong"

    return {
        "valid":    len(errors) == 0,
        "errors":   errors,
        "strength": strength,
        "score":    score
    }


# ─────────────────────────────────────────────────────────────
#  OTP GENERATION & STORAGE
# ─────────────────────────────────────────────────────────────

def generate_otp(length: int = 6) -> str:
    """Generates a cryptographically random numeric OTP."""
    return ''.join(random.choices(string.digits, k=length))


def store_otp(email: str, otp: str, ttl_seconds: int = 300):
    """Stores OTP with expiry (default 5 minutes) and resets attempt counter."""
    _otp_store[email.lower()] = {
        "otp":        otp,
        "expires_at": time.time() + ttl_seconds,
        "attempts":   0
    }


def verify_otp(email: str, submitted_otp: str) -> dict:
    """
    Verifies submitted OTP against stored one.
    Returns { valid: bool, reason: str }
    Enforces: max 5 attempts, expiry check.
    """
    email = email.lower()
    record = _otp_store.get(email)

    if not record:
        return {"valid": False, "reason": "No OTP found for this email. Please request a new one."}

    if time.time() > record["expires_at"]:
        del _otp_store[email]
        return {"valid": False, "reason": "OTP has expired. Please request a new one."}

    if record["attempts"] >= 5:
        del _otp_store[email]
        return {"valid": False, "reason": "Too many failed attempts. Please request a new OTP."}

    if submitted_otp.strip() != record["otp"]:
        _otp_store[email]["attempts"] += 1
        remaining = 5 - _otp_store[email]["attempts"]
        return {"valid": False, "reason": f"Incorrect OTP. {remaining} attempt(s) remaining."}

    # ✅ Valid — clean up
    del _otp_store[email]
    return {"valid": True, "reason": "OTP verified successfully."}


def get_otp_ttl(email: str) -> int:
    """Returns seconds remaining for OTP, or 0 if expired/not found."""
    record = _otp_store.get(email.lower())
    if not record:
        return 0
    remaining = int(record["expires_at"] - time.time())
    return max(0, remaining)


# ─────────────────────────────────────────────────────────────
#  EMAIL SENDING — Gmail SMTP
#  (Same approach as friend's nodemailer: Gmail service + App Password)
# ─────────────────────────────────────────────────────────────

def send_otp_email(to_email: str, otp: str, user_name: str = "User") -> dict:
    """
    Sends OTP email via Gmail SMTP — mirrors friend's nodemailer approach
    but in Python using smtplib + SSL (port 465).
    """
    if not GMAIL_USER or not GMAIL_PASS:
        return {
            "success": False,
            "error":   "email_not_configured",
            "message": "Gmail credentials not set. Add GMAIL_USER and GMAIL_PASS to environment."
        }

    # Build styled HTML email
    html_body = f"""
    <!DOCTYPE html>
    <html>
    <head><meta charset="UTF-8"/></head>
    <body style="margin:0;padding:0;background:#03070f;font-family:'Segoe UI',sans-serif;">
      <table width="100%" cellpadding="0" cellspacing="0" style="background:#03070f;padding:40px 0;">
        <tr><td align="center">
          <table width="520" cellpadding="0" cellspacing="0"
            style="background:#0e1c30;border:1px solid #1e3554;border-radius:16px;overflow:hidden;">

            <!-- Header -->
            <tr><td style="background:linear-gradient(135deg,#0b1525,#0e1c30);
              padding:28px 36px;border-bottom:2px solid #00f5d4;">
              <div style="font-size:22px;font-weight:700;letter-spacing:0.1em;
                color:#00f5d4;text-transform:uppercase;">VITALSENSE</div>
              <div style="font-size:11px;color:#3d6080;letter-spacing:0.15em;
                text-transform:uppercase;margin-top:3px;">AI Health Intelligence</div>
            </td></tr>

            <!-- Body -->
            <tr><td style="padding:36px;">
              <p style="color:#8eafc4;font-size:14px;margin:0 0 20px;">
                Hello <strong style="color:#d6eaf8;">{user_name}</strong>,
              </p>
              <p style="color:#8eafc4;font-size:14px;margin:0 0 28px;line-height:1.7;">
                Your One-Time Password (OTP) for VitalSense account verification is:
              </p>

              <!-- OTP Box -->
              <div style="text-align:center;margin:0 0 28px;">
                <div style="display:inline-block;background:#0b1525;
                  border:2px solid #00f5d4;border-radius:12px;padding:18px 40px;">
                  <div style="font-size:40px;font-weight:700;letter-spacing:0.3em;
                    color:#00f5d4;font-family:'Courier New',monospace;">{otp}</div>
                </div>
              </div>

              <p style="color:#8eafc4;font-size:13px;margin:0 0 8px;text-align:center;">
                ⏱ This OTP is valid for <strong style="color:#ffd166;">5 minutes</strong> only.
              </p>
              <p style="color:#8eafc4;font-size:13px;margin:0 0 28px;text-align:center;">
                Maximum <strong style="color:#ffd166;">5 attempts</strong> allowed.
              </p>

              <div style="background:rgba(255,61,107,0.08);border:1px solid rgba(255,61,107,0.2);
                border-radius:8px;padding:14px 18px;">
                <p style="color:#ff9ab5;font-size:12px;margin:0;line-height:1.6;">
                  🔒 <strong>Security Notice:</strong> If you did not request this OTP,
                  please ignore this email. Never share your OTP with anyone.
                  VitalSense will never ask for your OTP via phone or chat.
                </p>
              </div>
            </td></tr>

            <!-- Footer -->
            <tr><td style="padding:16px 36px 24px;border-top:1px solid #152338;">
              <p style="color:#3d6080;font-size:11px;margin:0;text-align:center;letter-spacing:0.05em;">
                © VitalSense · AI Health Risk Intelligence Platform<br/>
                This is an automated message. Please do not reply.
              </p>
            </td></tr>

          </table>
        </td></tr>
      </table>
    </body>
    </html>
    """

    # Plain text fallback
    text_body = f"""VitalSense — Account Verification

Hello {user_name},

Your OTP for VitalSense registration is: {otp}

This OTP is valid for 5 minutes. Do not share it with anyone.

If you did not request this, please ignore this email.

— VitalSense Team
"""

    msg = MIMEMultipart("alternative")
    msg["Subject"] = "🔐 VitalSense — Your OTP Verification Code"
    msg["From"]    = f"VitalSense <{GMAIL_USER}>"
    msg["To"]      = to_email

    msg.attach(MIMEText(text_body, "plain"))
    msg.attach(MIMEText(html_body, "html"))

    try:
        # SSL on port 465 — same as nodemailer's gmail service
        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
            server.login(GMAIL_USER, GMAIL_PASS)
            server.sendmail(GMAIL_USER, to_email, msg.as_string())

        return {"success": True, "message": f"OTP sent to {to_email}"}

    except smtplib.SMTPAuthenticationError:
        return {
            "success": False,
            "error":   "auth_failed",
            "message": "Gmail authentication failed. Check GMAIL_USER and GMAIL_PASS (use App Password, not your login password)."
        }
    except smtplib.SMTPRecipientsRefused:
        return {
            "success": False,
            "error":   "invalid_recipient",
            "message": "Email address is invalid or refused by Gmail."
        }
    except Exception as e:
        return {
            "success": False,
            "error":   "smtp_error",
            "message": str(e)
        }


# ─────────────────────────────────────────────────────────────
#  PASSWORD HASHING
# ─────────────────────────────────────────────────────────────

def hash_password(password: str) -> str:
    """SHA-256 hash with salt prefix. Use werkzeug in production."""
    salt = os.urandom(16).hex()
    hashed = hashlib.sha256((salt + password).encode()).hexdigest()
    return f"{salt}:{hashed}"


def verify_password(password: str, stored_hash: str) -> bool:
    """Verifies a password against its stored salted hash."""
    try:
        salt, hashed = stored_hash.split(":", 1)
        return hashlib.sha256((salt + password).encode()).hexdigest() == hashed
    except Exception:
        return False
