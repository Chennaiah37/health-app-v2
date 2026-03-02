# ─────────────────────────────────────────────────────────────
#  CLINICAL RISK ENGINE
#  Sources: Framingham Heart Study, ADA FINDRISC, WHO/JNC8
# ─────────────────────────────────────────────────────────────

def compute_risks(d):
    age            = float(d.get("age", 40))
    bmi            = float(d.get("bmi", 22))
    systolic       = float(d.get("systolic_bp", 120))
    diastolic      = float(d.get("diastolic_bp", 80))
    glucose        = float(d.get("fasting_glucose", 90))
    cholesterol    = float(d.get("cholesterol", 180))
    sleep          = float(d.get("sleep_hours", 7))
    activity       = int(d.get("activity_level", 3))
    smoker         = int(d.get("smoker", 0))
    family_history = int(d.get("family_history", 0))
    gender         = d.get("gender", "male").lower()

    # ── HEART DISEASE RISK (Framingham-inspired) ──
    heart = 0
    heart += max(0, (age - 30) * 0.8)
    heart += (cholesterol - 180) * 0.1 if cholesterol > 180 else 0
    heart += (systolic - 120) * 0.25   if systolic > 120 else 0
    heart += 12 if smoker else 0
    heart += 8  if family_history else 0
    heart += (bmi - 25) * 0.5 if bmi > 25 else 0
    heart += 5  if gender == "male" else 2
    heart -= (activity - 1) * 2
    heart = max(0, min(100, heart))

    # ── DIABETES RISK (ADA FINDRISC-inspired) ──
    diabetes = 0
    diabetes += (glucose - 100) * 0.8 if glucose > 100 else 0
    diabetes += (bmi - 25) * 1.5      if bmi > 25 else 0
    diabetes += max(0, (age - 35) * 0.5)
    diabetes += 15 if family_history else 0
    diabetes += 8  if activity <= 1 else 0
    diabetes -= (activity - 1) * 2
    diabetes = max(0, min(100, diabetes))

    # ── HYPERTENSION RISK (WHO/JNC8-inspired) ──
    hypertension = 0
    hypertension += (systolic - 120) * 0.6  if systolic > 120 else 0
    hypertension += (diastolic - 80) * 0.4  if diastolic > 80 else 0
    hypertension += (bmi - 25) * 0.8        if bmi > 25 else 0
    hypertension += max(0, (age - 40) * 0.5)
    hypertension += 10 if smoker else 0
    hypertension += 8  if family_history else 0
    hypertension -= (activity - 1) * 1.5
    hypertension = max(0, min(100, hypertension))

    # ── OBESITY RISK (WHO BMI Categories) ──
    if   bmi < 18.5: obesity = 5
    elif bmi < 25:   obesity = 10
    elif bmi < 30:   obesity = 40
    elif bmi < 35:   obesity = 65
    elif bmi < 40:   obesity = 80
    else:            obesity = 95
    obesity += 5 if activity <= 1 else 0
    obesity -= (activity - 1) * 3
    obesity = max(0, min(100, obesity))

    # ── SLEEP PENALTY ──
    sleep_penalty = 5 if (sleep < 6 or sleep > 9) else 0

    # ── AGGREGATE HEALTH SCORE ──
    avg_risk = (heart * 0.3 + diabetes * 0.25 + hypertension * 0.25 + obesity * 0.2)
    health_score = max(0, min(100, 100 - avg_risk - sleep_penalty))

    # ── RISK LEVEL ──
    if   health_score >= 80: risk_level = "Excellent"
    elif health_score >= 65: risk_level = "Good"
    elif health_score >= 50: risk_level = "Moderate"
    elif health_score >= 35: risk_level = "High Risk"
    else:                    risk_level = "Critical"

    # ── PERSONALIZED RECOMMENDATIONS ──
    recommendations = []
    if heart > 40:
        recommendations.append("❤️ Reduce saturated fat and sodium intake. Target 150 min/week of cardio exercise.")
    if diabetes > 40:
        recommendations.append("🍎 Limit refined sugars and white carbs. Monitor fasting glucose monthly.")
    if hypertension > 40:
        recommendations.append("🧂 Restrict daily sodium to under 2,300mg. Practice stress-reduction techniques.")
    if obesity > 40:
        recommendations.append("⚖️ Aim for a 500-calorie daily deficit through diet and exercise combined.")
    if sleep < 6:
        recommendations.append("😴 Poor sleep raises cortisol and glucose. Target 7–9 hours per night.")
    if smoker:
        recommendations.append("🚭 Smoking cessation is the single most impactful change you can make.")
    if activity <= 2:
        recommendations.append("🏃 Increase physical activity. Start with 20-minute walks 5x per week.")
    if not recommendations:
        recommendations.append("✅ Great habits! Maintain your current lifestyle and schedule annual check-ups.")

    # ── RISK EXPLANATIONS ──
    explanations = []
    if systolic > 130:
        explanations.append(f"Blood pressure ({systolic}/{diastolic} mmHg) is above optimal range.")
    if glucose > 100:
        explanations.append(f"Fasting glucose ({glucose} mg/dL) is in the pre-diabetic range (>100 mg/dL).")
    if bmi > 25:
        cat = "overweight" if bmi < 30 else "obese"
        explanations.append(f"BMI of {bmi:.1f} places you in the {cat} category.")
    if cholesterol > 200:
        explanations.append(f"Cholesterol ({cholesterol} mg/dL) exceeds the healthy threshold of 200 mg/dL.")

    # ── CLINICAL SUMMARY (sent to ClinicalBERT for enrichment) ──
    clinical_summary = (
        f"Patient: {gender}, age {int(age)}. "
        f"BMI {bmi:.1f}. Blood pressure {systolic}/{diastolic} mmHg. "
        f"Fasting glucose {glucose} mg/dL. Cholesterol {cholesterol} mg/dL. "
        f"Sleep {sleep} hrs. Activity level {activity}/5. "
        f"{'Smoker. ' if smoker else ''}"
        f"{'Family history of disease. ' if family_history else ''}"
        f"Calculated risks — heart: {heart:.1f}%, diabetes: {diabetes:.1f}%, "
        f"hypertension: {hypertension:.1f}%, obesity: {obesity:.1f}%."
    )

    return {
        "heart_risk":        round(heart, 1),
        "diabetes_risk":     round(diabetes, 1),
        "hypertension_risk": round(hypertension, 1),
        "obesity_risk":      round(obesity, 1),
        "health_score":      round(health_score, 1),
        "risk_level":        risk_level,
        "recommendations":   recommendations,
        "explanations":      explanations,
        "clinical_summary":  clinical_summary,
        "bmi":               round(bmi, 1),
    }
