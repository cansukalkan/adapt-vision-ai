@echo off
rem ADAPT-Vision AI arayuzu: proje ortamindaki Streamlit ile acilir (anaconda degil).
rem Cift tiklayin; tarayicida http://localhost:8501 acilir. Kapatmak icin bu pencereyi kapatin.
cd /d "%~dp0.."
if "%ADAPT_RUNS_ROOT%"=="" set ADAPT_RUNS_ROOT=C:\adapt-data\work
"C:\Users\cansu\.venvs\adapt-vision\Scripts\streamlit.exe" run src\adapt_vision\interfaces\streamlit_app.py
