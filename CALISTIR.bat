@echo off
rem Kurulumu yapar, hizli testi ve ardindan 45 deneyi calistirir.
cd /d "%~dp0"

if not exist venv python -m venv venv
call venv\Scripts\activate.bat
pip install -r requirements.txt
if errorlevel 1 (echo Kurulum basarisiz. & pause & exit /b 1)

python main.py --test
if errorlevel 1 (echo Test basarisiz. & pause & exit /b 1)

python main.py --out new_run
if errorlevel 1 (echo Deney tamamlanamadi. & pause & exit /b 1)

echo Bitti. Sonuclar new_run klasorunde.
pause
