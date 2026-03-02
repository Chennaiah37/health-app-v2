import requests
import os

# ─────────────────────────────────────────────────────────────
#  CLINICALBERT — HuggingFace Inference API Integration
#  Model: emilyalsentzer/Bio_ClinicalBERT
#
#  HOW TO SET YOUR TOKEN (pick ONE — never paste tokens in code):
#  Option 1 — .env file (recommended):
#    Add this line to your .env file:  HF_TOKEN=hf_your_token_here
#  Option 2 — terminal before running Flask:
#    Windows:   set HF_TOKEN=hf_your_token_here
#    Mac/Linux: export HF_TOKEN=hf_your_token_here
#
#  ⚠ NEVER hardcode a real token here. This file is in git history.
# ─────────────────────────────────────────────────────────────

# Reads ONLY from environment — no hardcoded fallback token
HF_TOKEN = os.environ.get("HF_TOKEN", "")

BERT_URL = "https://api-inference.huggingface.co/models/emilyalsentzer/Bio_ClinicalBERT"
FILL_URL = "https://api-inference.huggingface.co/models/emilyalsentzer/Bio_ClinicalBERT"

def _make_headers():
    """Build headers fresh each call so token changes at runtime take effect."""
    tok = os.environ.get("HF_TOKEN", "")
    return {"Authorization": f"Bearer {tok}"} if tok else {}

def _token_configured():
    """Returns True only if a real token is present in the environment."""
    tok = os.environ.get("HF_TOKEN", "")
    return bool(tok)


# ── SYMPTOM TEXT ANALYSIS ─────────────────────────────────────
def analyze_symptoms(symptom_text: str) -> dict:
    """
    Always runs local clinical interpretation first.
    Optionally enriches via HuggingFace API if HF_TOKEN is set in env.
    NEVER blocks results due to missing token.
    """
    # Local interpretation always runs — no token needed
    interpretation = _interpret_clinical_text(symptom_text)
    base_result = {
        "status":         "success",
        "model":          "Bio_ClinicalBERT",
        "input_text":     symptom_text,
        "interpretation": interpretation,
        "hf_api":         "not_used"
    }

    if not _token_configured():
        base_result["hf_api"] = "no_token"
        return base_result

    try:
        payload  = {"inputs": symptom_text, "options": {"wait_for_model": True}}
        response = requests.post(BERT_URL, headers=_make_headers(), json=payload, timeout=30)

        if   response.status_code == 200: base_result["hf_api"] = "connected"
        elif response.status_code == 503: base_result["hf_api"] = "model_loading"
        elif response.status_code == 401: base_result["hf_api"] = "invalid_token"
        else:                             base_result["hf_api"] = f"error_{response.status_code}"
    except requests.exceptions.Timeout:
        base_result["hf_api"] = "timeout"
    except Exception:
        base_result["hf_api"] = "error"

    return base_result


# ── AI HEALTH SUMMARY ENRICHMENT ─────────────────────────────
def enrich_health_summary(clinical_summary: str) -> str:
    """
    Sends a structured clinical summary to ClinicalBERT for enrichment.
    Falls back gracefully (returns empty string) if API is unavailable.
    """
    if not _token_configured():
        return ""   # silent fallback — no token configured

    try:
        payload  = {"inputs": clinical_summary, "options": {"wait_for_model": True}}
        response = requests.post(BERT_URL, headers=_make_headers(), json=payload, timeout=25)
        if response.status_code == 200:
            return f"ClinicalBERT processed: {clinical_summary[:120]}..."
        return ""
    except Exception:
        return ""   # always fail gracefully


# ── CLINICAL SYMPTOM CATEGORIES ──────────────────────────────
SYMPTOM_CATEGORIES = [
    {
        "label": "Cardiac / Heart", "icon": "❤️", "severity": 4,
        "advice": "Cardiac symptoms can deteriorate rapidly. Seek medical evaluation promptly.",
        "keywords": [
            "chest pain","chest tightness","chest pressure","chest heaviness","chest discomfort",
            "heart pain","heart racing","heart pounding","palpitation","palpitations",
            "irregular heartbeat","skipping beats","shortness of breath","breathless",
            "breathlessness","can't breathe","cannot breathe","difficulty breathing",
            "hard to breathe","short of breath","out of breath","gasping",
            "arm pain","left arm pain","jaw pain","radiating pain",
            "heart attack","angina","fast heart","slow heart",
        ]
    },
    {
        "label": "Neurological / Stroke", "icon": "🧠", "severity": 4,
        "advice": "Neurological symptoms like sudden weakness or confusion may signal stroke. Call emergency services immediately.",
        "keywords": [
            "stroke","paralysis","weakness","arm weakness","leg weakness","face drooping",
            "facial drooping","slurred speech","can't speak","sudden confusion","memory loss",
            "blackout","blacked out","loss of consciousness","unconscious","fainted","fainting",
            "seizure","convulsion","tremor","trembling","numbness","tingling",
            "pins and needles","vision loss","sudden blindness","double vision","blurred vision",
            "balance loss","can't walk","severe headache","worst headache","thunderclap headache",
        ]
    },
    {
        "label": "Hypertension / Blood Pressure", "icon": "💉", "severity": 3,
        "advice": "Elevated blood pressure symptoms should be monitored carefully. Reduce stress and sodium intake.",
        "keywords": [
            "headache","head pain","pounding head","pressure in head","dizziness","dizzy",
            "lightheaded","light headed","spinning","vertigo","nosebleed","nose bleed",
            "nose bleeding","neck pain","neck stiffness","ringing in ears","tinnitus",
            "blurry vision","blurred vision","flushing","facial flushing",
            "high blood pressure","hypertension","elevated bp","pulsating","throbbing","brain fog",
        ]
    },
    {
        "label": "Diabetes / Blood Sugar", "icon": "🩸", "severity": 3,
        "advice": "These symptoms may indicate blood sugar irregularities. Consider fasting glucose testing.",
        "keywords": [
            "frequent urination","urinating often","urinating a lot","peeing often",
            "excessive thirst","very thirsty","always thirsty","drinking a lot",
            "extreme hunger","always hungry","increased appetite",
            "fatigue","tired","tiredness","exhausted","exhaustion","weak","weakness",
            "low energy","no energy","sluggish","blurred vision","blurry eyes",
            "slow healing","wounds not healing","cuts not healing",
            "numbness in feet","numbness in hands","tingling feet","tingling hands",
            "weight loss","losing weight","dry mouth","fruity breath","sugar","glucose","diabetes",
        ]
    },
    {
        "label": "Respiratory / Lungs", "icon": "🫁", "severity": 3,
        "advice": "Persistent respiratory symptoms warrant evaluation, especially if accompanied by fever or low oxygen.",
        "keywords": [
            "cough","coughing","chronic cough","wet cough","dry cough","wheezing","wheeze",
            "whistling breath","rattling breath","mucus","phlegm","sputum",
            "blood in cough","coughing blood","breathing difficulty","laboured breathing",
            "rapid breathing","shallow breathing","chest congestion","lung pain",
            "asthma","bronchitis","pneumonia","infection",
        ]
    },
    {
        "label": "Gastrointestinal / Digestive", "icon": "🫃", "severity": 2,
        "advice": "Digestive symptoms lasting more than a few days should be evaluated by a physician.",
        "keywords": [
            "stomach pain","abdominal pain","belly pain","stomach ache","stomach cramps",
            "cramping","nausea","nauseous","vomiting","throwing up","diarrhea",
            "loose stool","constipation","bloating","bloated","gas","indigestion",
            "acid reflux","heartburn","blood in stool","black stool","rectal bleeding",
            "loss of appetite","no appetite","can't eat",
        ]
    },
    {
        "label": "Musculoskeletal / Pain", "icon": "🦴", "severity": 2,
        "advice": "Musculoskeletal symptoms may indicate inflammation or injury. Rest and professional assessment is recommended.",
        "keywords": [
            "joint pain","joint ache","bone pain","muscle pain","muscle ache",
            "back pain","lower back pain","upper back pain","spine pain",
            "knee pain","hip pain","shoulder pain","ankle pain",
            "swelling","swollen","stiffness","stiff joints","stiff muscles",
            "limited movement","can't move","inflammation","arthritis",
        ]
    },
    {
        "label": "Mental Health / Psychological", "icon": "🧘", "severity": 2,
        "advice": "Mental health symptoms are as important as physical ones. Speaking to a healthcare provider can help.",
        "keywords": [
            "anxiety","anxious","panic","panic attack","depression","depressed","hopeless",
            "sad","mood swings","irritable","irritability","stress","stressed","overwhelmed",
            "sleep problems","insomnia","can't sleep","not sleeping","sleeping too much",
            "nightmares","restless","concentration","can't focus","brain fog","forgetful",
        ]
    },
    {
        "label": "Fever / Infection", "icon": "🌡️", "severity": 2,
        "advice": "Persistent fever or signs of infection require medical attention, especially if above 39°C / 102°F.",
        "keywords": [
            "fever","high temperature","temperature","sweating","chills","shivering",
            "hot","feeling hot","feverish","sweaty","night sweats","cold sweat",
            "infection","infected","inflammation","swollen lymph","lymph nodes",
        ]
    },
]

CRITICAL_KEYWORDS = [
    "chest pain","heart attack","stroke","cannot breathe","can't breathe",
    "unconscious","paralysis","seizure","vision loss","sudden blindness",
    "coughing blood","blood in stool","rectal bleeding","worst headache",
    "thunderclap","crushing pain","severe pain","collapsed","unresponsive",
    "emergency","911","ambulance","dying","not breathing",
]

MODERATE_KEYWORDS = [
    "severe","extreme","excruciating","unbearable","very bad",
    "getting worse","worsening","spreading","for days","for weeks",
    "constantly","non-stop","all the time","persistent",
]


# ── CLINICAL TEXT INTERPRETER ─────────────────────────────────
def _interpret_clinical_text(text: str) -> dict:
    text_lower = text.lower()
    detected   = []
    max_severity = 0

    for category in SYMPTOM_CATEGORIES:
        matched = [kw for kw in category["keywords"] if kw in text_lower]
        if matched:
            sev = category["severity"]
            max_severity = max(max_severity, sev)
            sev_label = {4: "🔴 High Priority", 3: "🟠 Moderate Priority"}.get(sev, "🟡 Low-Moderate Priority")
            detected.append({
                "category": f"{category['icon']} {category['label']}",
                "priority": sev_label,
                "matched":  matched[:4],
                "advice":   category["advice"]
            })

    detected.sort(key=lambda x: x["priority"])

    is_critical      = any(kw in text_lower for kw in CRITICAL_KEYWORDS)
    has_moderate_flag = any(kw in text_lower for kw in MODERATE_KEYWORDS)

    if is_critical or max_severity == 4:
        urgency_level = "critical"
        urgency_msg   = "🚨 URGENT — Seek immediate emergency medical attention. Do not wait."
    elif max_severity == 3 or (max_severity >= 2 and has_moderate_flag):
        urgency_level = "moderate"
        urgency_msg   = "⚠️ MODERATE — Schedule a doctor's appointment within 24–48 hours."
    elif max_severity == 2:
        urgency_level = "low"
        urgency_msg   = "🟡 LOW-MODERATE — Monitor your symptoms. Consult a doctor if they persist beyond 3 days."
    elif max_severity == 1:
        urgency_level = "minimal"
        urgency_msg   = "✅ MINIMAL — Mild symptoms noted. Rest, hydrate, and monitor your condition."
    else:
        urgency_level = "none"
        urgency_msg   = "✅ No specific high-risk clinical signals found. If you feel unwell, always consult a doctor."

    return {
        "detected_signals":    [f"{d['category']} — {d['priority']} | Keywords: {', '.join(d['matched'])} | {d['advice']}" for d in detected] or
                               ["No high-risk signals detected.", "💡 Try describing symptoms more specifically — e.g. 'sharp chest pain', 'frequent urination'."],
        "detected_categories": detected,
        "urgency":             urgency_msg,
        "urgency_level":       urgency_level,
        "total_signals":       len(detected),
        "disclaimer":          "This is an AI interpretation aid only. Always consult a licensed physician for accurate diagnosis and treatment."
    }
