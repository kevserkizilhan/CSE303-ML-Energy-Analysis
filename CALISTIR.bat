@echo off
chcp 65001 >nul
cd /d "%~dp0"
set PYTHONIOENCODING=utf-8
set VENV=%LOCALAPPDATA%\cse303_venv
echo ============================================================
echo  CSE303 projesi - kurulum ve deneyler
echo  Lutfen bu pencereyi KAPATMAYIN ve bilgisayari kullanmayin.
echo ============================================================
where py >nul 2>nul
if %errorlevel%==0 (set PY=py -3) else (set PY=python)
if not exist "%VENV%\Scripts\python.exe" (
  echo [1/4] Sanal ortam olusturuluyor...
  %PY% -m venv "%VENV%" > setup_log.txt 2>&1
)
echo [2/4] Kutuphaneler kuruluyor (birkac dakika)...
"%VENV%\Scripts\python.exe" -m pip install --upgrade pip >> setup_log.txt 2>&1
"%VENV%\Scripts\python.exe" -m pip install -r requirements.txt >> setup_log.txt 2>&1
if errorlevel 1 (echo KURULUM HATASI - setup_log.txt dosyasina bakin & pause & exit /b 1)
if not exist test_output\results\summary.csv (
  echo [3/4] Hizli test calisiyor...
  "%VENV%\Scripts\python.exe" -u main.py --test > test_log.txt 2>&1
)
echo [4/4] Asil deneyler calisiyor (yaklasik 20 dk). Ilerleme: run_log.txt
"%VENV%\Scripts\python.exe" -u main.py --out new_run > run_log.txt 2>&1
if errorlevel 1 (echo DENEY HATASI - run_log.txt dosyasina bakin & pause & exit /b 1)
echo ALL_DONE >> run_log.txt
echo BITTI. Yeni sonuclar new_run klasorunde. Rapordaki sonuclar degismedi.
pause
