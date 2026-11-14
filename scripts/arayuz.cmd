@echo off
rem ADAPT-Vision AI arayuzu: proje ortamindaki Python ile acilir (anaconda degil).
rem Cift tiklayin; tarayicida http://localhost:8510 acilir. Kapatmak icin bu pencereyi kapatin.
cd /d "%~dp0.."
if "%ADAPT_RUNS_ROOT%"=="" set ADAPT_RUNS_ROOT=C:\adapt-data\work\runs_v2
"C:\Users\cansu\.venvs\adapt-vision\Scripts\python.exe" -m streamlit run src\adapt_vision\interfaces\streamlit_app.py --server.port 8510
