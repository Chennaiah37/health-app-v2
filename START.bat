@echo off
echo.
echo  =============================================
echo   VitalSense — Starting...
echo  =============================================
echo.
echo  [1/2] Installing requirements (if needed)...
pip install -r backend\requirements.txt -q

echo.
echo  [2/2] Starting Flask server...
echo.
echo  *** Open your browser at: http://127.0.0.1:5000/auth.html ***
echo.
cd backend
python app.py
pause
