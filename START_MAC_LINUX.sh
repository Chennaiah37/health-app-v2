#!/bin/bash
echo ""
echo " ============================================="
echo "  VitalSense — Starting..."
echo " ============================================="
echo ""
echo " Installing requirements..."
pip install -r backend/requirements.txt -q
echo ""
echo " Starting Flask server..."
echo ""
echo " *** Open your browser at: http://127.0.0.1:5000/auth.html ***"
echo ""
cd backend && python app.py
