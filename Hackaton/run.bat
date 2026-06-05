@echo off
REM ============================================================
REM  FraudShield AI — LBS Hackathon IT 2026
REM  Script de lancement rapide
REM ============================================================

echo.
echo  ========================================
echo   FraudShield AI — Hackathon INTELO2026
echo  ========================================
echo.

REM Vérifie que Python est disponible
py --version >nul 2>&1
if errorlevel 1 (
    echo [ERREUR] Python introuvable. Installez Python depuis https://python.org
    pause
    exit /b 1
)

echo [1/3] Installation des dependances...
py -m pip install -r requirements.txt -q
if errorlevel 1 (
    echo [ERREUR] Echec de l'installation des dependances.
    pause
    exit /b 1
)

echo [2/3] Lancement des tests...
py -m pytest tests/ -v
echo.

echo [3/3] Demarrage de l'interface Streamlit...
echo       Ouvrez votre navigateur sur http://localhost:8501
echo.
py -m streamlit run app.py

pause
