# 🧠 VitalSense v2 — AI Health Risk Intelligence Platform
## Now with ClinicalBERT Integration!

---

## 📁 Project Structure

```
VitalSense-HealthApp-v2/
├── backend/
│   ├── app.py                  ← Main Flask app (routes only — clean!)
│   ├── requirements.txt
│   ├── health.db               ← Auto-created SQLite database
│   └── modules/
│       ├── __init__.py
│       ├── database.py         ← All DB operations (users, records, symptoms)
│       ├── risk_engine.py      ← Clinical risk scoring (Framingham/ADA/WHO)
│       └── clinicalbert.py     ← HuggingFace Bio_ClinicalBERT integration
└── frontend/
    ├── index.html              ← Full dashboard UI (4 tabs)
    └── script.js               ← All JS logic
```

---

## 🚀 Setup

### Step 1 — Install dependencies
```bash
cd backend
pip install -r requirements.txt
```

### Step 2 — Set your HuggingFace token (for ClinicalBERT)
```bash
# Windows
set HF_TOKEN=hf_your_token_here

# Mac/Linux
export HF_TOKEN=hf_your_token_here
```
Get a free token at: https://huggingface.co/settings/tokens

### Step 3 — Run the backend
```bash
python app.py
```

### Step 4 — Open the frontend
Double-click `frontend/index.html` in File Explorer.

---

## ✨ What's New in v2

### 🧠 ClinicalBERT Tab (NEW)
- Free-text symptom input
- AI-powered clinical signal detection
- Urgency flagging (urgent vs non-urgent)
- Powered by `emilyalsentzer/Bio_ClinicalBERT` (MIMIC-III trained)
- Symptom history saved to database per user

### 🗂️ Modular Backend (NEW)
| File | Responsibility |
|------|---------------|
| `app.py` | Route definitions only |
| `modules/database.py` | All SQLite operations |
| `modules/risk_engine.py` | Clinical risk scoring |
| `modules/clinicalbert.py` | HuggingFace API calls |

### 📊 Full Dashboard (4 Tabs)
- ⚡ **Analyze** — Vitals-based multi-disease risk scoring
- 🧠 **AI Symptoms** — ClinicalBERT free-text analysis
- 👤 **Profile** — User management
- 📈 **History** — Past analyses per user

---

## 🌐 API Endpoints

| Method | Route | Description |
|--------|-------|-------------|
| POST | /api/users | Create user profile |
| GET  | /api/users | List all users |
| POST | /api/analyze | Run health analysis |
| POST | /api/analyze-symptoms | ClinicalBERT symptom analysis |
| GET  | /api/history/:id | User's health record history |
| GET  | /api/history/:id/trend | Trend data |
| GET  | /api/symptoms/:id | User's symptom analysis history |
| GET  | /api/status | Check backend + token status |

---

## ⚕️ Disclaimer
For educational and informational purposes only.
Not a substitute for professional medical advice.
