@echo off
where cloudflared >nul 2>nul
if %errorlevel%==0 (
    cloudflared tunnel --url http://127.0.0.1:8000
) else (
    "C:\Program Files (x86)\cloudflared\cloudflared.exe" tunnel --url http://127.0.0.1:8000
)
pause
