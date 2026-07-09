@echo off
cd /d "%~dp0"
echo ================================================
echo   GoPNP Rack Slotting App
echo   URL : http://localhost:8600
echo ================================================
echo [1/2] installing libraries ...
python -m pip install -q -r requirements.txt
echo [2/2] starting ... a browser tab will open at http://localhost:8600
python -m streamlit run app.py --server.port 8600
pause
