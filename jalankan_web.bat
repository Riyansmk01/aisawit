@echo off
cd /d "%~dp0code"
..\.venv\Scripts\python.exe -m streamlit run app.py --server.port 8501
pause
