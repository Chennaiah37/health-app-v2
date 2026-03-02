import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(__file__), "..", "health.db")

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            name        TEXT NOT NULL,
            age         INTEGER,
            gender      TEXT,
            created_at  TEXT DEFAULT (datetime('now'))
        );

        CREATE TABLE IF NOT EXISTS health_records (
            id                INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id           INTEGER NOT NULL,
            bmi               REAL,
            systolic_bp       REAL,
            diastolic_bp      REAL,
            fasting_glucose   REAL,
            cholesterol       REAL,
            sleep_hours       REAL,
            activity_level    INTEGER,
            smoker            INTEGER,
            family_history    INTEGER,
            heart_risk        REAL,
            diabetes_risk     REAL,
            hypertension_risk REAL,
            obesity_risk      REAL,
            health_score      REAL,
            risk_level        TEXT,
            ai_summary        TEXT,
            recorded_at       TEXT DEFAULT (datetime('now')),
            FOREIGN KEY(user_id) REFERENCES users(id)
        );

        CREATE TABLE IF NOT EXISTS auth_users (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            name         TEXT NOT NULL,
            email        TEXT UNIQUE NOT NULL,
            password     TEXT NOT NULL,
            age          INTEGER,
            gender       TEXT,
            verified     INTEGER DEFAULT 0,
            created_at   TEXT DEFAULT (datetime('now')),
            last_login   TEXT
        );

        CREATE TABLE IF NOT EXISTS symptom_analyses (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id     INTEGER,
            symptom_text TEXT,
            ai_response  TEXT,
            analyzed_at  TEXT DEFAULT (datetime('now')),
            FOREIGN KEY(user_id) REFERENCES users(id)
        );
    """)
    conn.commit()
    conn.close()

# ── USER OPERATIONS ──────────────────────────

def create_user(name, age, gender):
    conn = get_db()
    cur = conn.execute(
        "INSERT INTO users (name, age, gender) VALUES (?, ?, ?)",
        (name, age, gender)
    )
    conn.commit()
    user_id = cur.lastrowid
    conn.close()
    return user_id

def get_all_users():
    conn = get_db()
    users = conn.execute("SELECT * FROM users ORDER BY created_at DESC").fetchall()
    conn.close()
    return [dict(u) for u in users]

# ── HEALTH RECORD OPERATIONS ─────────────────

def save_health_record(user_id, data, result, ai_summary=""):
    conn = get_db()
    conn.execute("""
        INSERT INTO health_records
        (user_id, bmi, systolic_bp, diastolic_bp, fasting_glucose, cholesterol,
         sleep_hours, activity_level, smoker, family_history,
         heart_risk, diabetes_risk, hypertension_risk, obesity_risk,
         health_score, risk_level, ai_summary)
        VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
    """, (
        user_id,
        data.get("bmi"), data.get("systolic_bp"), data.get("diastolic_bp"),
        data.get("fasting_glucose"), data.get("cholesterol"),
        data.get("sleep_hours"), data.get("activity_level"),
        data.get("smoker", 0), data.get("family_history", 0),
        result["heart_risk"], result["diabetes_risk"],
        result["hypertension_risk"], result["obesity_risk"],
        result["health_score"], result["risk_level"],
        ai_summary
    ))
    conn.commit()
    conn.close()

def get_user_history(user_id, limit=10):
    conn = get_db()
    records = conn.execute("""
        SELECT * FROM health_records
        WHERE user_id = ?
        ORDER BY recorded_at DESC LIMIT ?
    """, (user_id, limit)).fetchall()
    conn.close()
    return [dict(r) for r in records]

def get_user_trend(user_id, limit=10):
    conn = get_db()
    records = conn.execute("""
        SELECT recorded_at, health_score, heart_risk, diabetes_risk,
               hypertension_risk, obesity_risk
        FROM health_records WHERE user_id = ?
        ORDER BY recorded_at ASC LIMIT ?
    """, (user_id, limit)).fetchall()
    conn.close()
    return [dict(r) for r in records]

# ── SYMPTOM ANALYSIS OPERATIONS ──────────────

def save_symptom_analysis(user_id, symptom_text, ai_response):
    conn = get_db()
    conn.execute("""
        INSERT INTO symptom_analyses (user_id, symptom_text, ai_response)
        VALUES (?, ?, ?)
    """, (user_id, symptom_text, ai_response))
    conn.commit()
    conn.close()

def get_symptom_history(user_id, limit=10):
    conn = get_db()
    records = conn.execute("""
        SELECT * FROM symptom_analyses
        WHERE user_id = ?
        ORDER BY analyzed_at DESC LIMIT ?
    """, (user_id, limit)).fetchall()
    conn.close()
    return [dict(r) for r in records]

# ── AUTH USER OPERATIONS ──────────────────────

def create_auth_user(name, email, password_hash, age=None, gender=None):
    conn = get_db()
    try:
        cur = conn.execute(
            "INSERT INTO auth_users (name, email, password, age, gender, verified) VALUES (?,?,?,?,?,0)",
            (name, email.lower(), password_hash, age, gender)
        )
        conn.commit()
        user_id = cur.lastrowid
        conn.close()
        return {"success": True, "user_id": user_id}
    except Exception as e:
        conn.close()
        if "UNIQUE" in str(e):
            return {"success": False, "error": "email_exists"}
        return {"success": False, "error": str(e)}

def verify_auth_user(email):
    conn = get_db()
    conn.execute("UPDATE auth_users SET verified=1 WHERE email=?", (email.lower(),))
    conn.commit()
    conn.close()

def get_auth_user_by_email(email):
    conn = get_db()
    user = conn.execute("SELECT * FROM auth_users WHERE email=?", (email.lower(),)).fetchone()
    conn.close()
    return dict(user) if user else None

def update_last_login(email):
    conn = get_db()
    conn.execute("UPDATE auth_users SET last_login=datetime('now') WHERE email=?", (email.lower(),))
    conn.commit()
    conn.close()

def delete_unverified_user(email):
    conn = get_db()
    conn.execute("DELETE FROM auth_users WHERE email=? AND verified=0", (email.lower(),))
    conn.commit()
    conn.close()
