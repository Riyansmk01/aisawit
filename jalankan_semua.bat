@echo off
setlocal enableextensions
title AI Sawit Lokal - Launcher Lengkap
set "ROOT=%~dp0"
if "%ROOT:~-1%"=="\" set "ROOT=%ROOT:~0,-1%"
set "LOG_TUNNEL=%ROOT%\reports\tunnel_api.log"
set "URL_FILE=%ROOT%\tunnel_url.txt"

if not exist "%ROOT%\reports" mkdir "%ROOT%\reports"

echo ============================================================
echo   AI SAWIT LOKAL - MENJALANKAN SEMUA LAYANAN
echo ============================================================
echo.

echo [1/5] Memeriksa layanan Ollama (http://127.0.0.1:11434)...
powershell -NoProfile -Command "try { Invoke-WebRequest -UseBasicParsing http://127.0.0.1:11434 -TimeoutSec 2 | Out-Null; exit 0 } catch { exit 1 }"
if errorlevel 1 (
    if exist "%LOCALAPPDATA%\Programs\Ollama\ollama.exe" (
        echo       Menjalankan Ollama server...
        start "Ollama Server" /min "%LOCALAPPDATA%\Programs\Ollama\ollama.exe" serve
        powershell -NoProfile -Command "for ($i=0; $i -lt 15; $i++) { try { Invoke-WebRequest -UseBasicParsing http://127.0.0.1:11434 -TimeoutSec 2 | Out-Null; exit 0 } catch { Start-Sleep -Seconds 1 } }; exit 1"
        if errorlevel 1 (
            echo       PERINGATAN: Ollama belum merespons. Pastikan model sudah terpasang.
        ) else (
            echo       Ollama aktif.
        )
    ) else (
        echo       PERINGATAN: ollama.exe tidak ditemukan di %LOCALAPPDATA%\Programs\Ollama.
    )
) else (
    echo       Ollama sudah aktif.
)

echo [2/5] Memeriksa Watcher auto re-index...
powershell -NoProfile -Command "if (Get-CimInstance Win32_Process -Filter \"Name='python.exe'\" | Where-Object { $_.CommandLine -like '*watcher.py*' }) { exit 0 } else { exit 1 }"
if errorlevel 1 (
    echo       Menjalankan Watcher di latar belakang...
    start "Watcher Pengetahuan" /min /D "%ROOT%\code" "%ROOT%\.venv\Scripts\python.exe" -u watcher.py
) else (
    echo       Watcher sudah berjalan.
)

echo [3/5] Memeriksa REST API FastAPI (http://127.0.0.1:8000)...
powershell -NoProfile -Command "try { Invoke-WebRequest -UseBasicParsing http://127.0.0.1:8000/ -TimeoutSec 2 | Out-Null; exit 0 } catch { exit 1 }"
if errorlevel 1 (
    echo       Menjalankan FastAPI...
    start "AI Sawit API" /min /D "%ROOT%\code" "%ROOT%\.venv\Scripts\python.exe" -m uvicorn api:app --host 127.0.0.1 --port 8000
    powershell -NoProfile -Command "for ($i=0; $i -lt 15; $i++) { try { Invoke-WebRequest -UseBasicParsing http://127.0.0.1:8000/ -TimeoutSec 2 | Out-Null; exit 0 } catch { Start-Sleep -Seconds 1 } }; exit 1"
    echo       REST API siap di http://127.0.0.1:8000
) else (
    echo       REST API sudah aktif di http://127.0.0.1:8000
)

echo [4/5] Memeriksa Cloudflare Tunnel API...
powershell -NoProfile -Command "if (Get-Process cloudflared -ErrorAction SilentlyContinue) { exit 0 } else { exit 1 }"
if errorlevel 1 (
    set "CF_EXE="
    for /f "delims=" %%I in ('where cloudflared 2^>nul') do if not defined CF_EXE set "CF_EXE=%%I"
    if not defined CF_EXE if exist "%ProgramFiles(x86)%\cloudflared\cloudflared.exe" set "CF_EXE=%ProgramFiles(x86)%\cloudflared\cloudflared.exe"
    if not defined CF_EXE if exist "%ProgramFiles%\cloudflared\cloudflared.exe" set "CF_EXE=%ProgramFiles%\cloudflared\cloudflared.exe"

    if defined CF_EXE (
        if exist "%LOG_TUNNEL%" del /f /q "%LOG_TUNNEL%" >nul 2>&1
        echo       Menjalankan Cloudflare Tunnel ke http://127.0.0.1:8000 ...
        start "Cloudflare Tunnel API" /min "%CF_EXE%" tunnel --logfile "%LOG_TUNNEL%" --url http://127.0.0.1:8000
        powershell -NoProfile -Command "for ($i=0; $i -lt 20; $i++) { if (Test-Path '%LOG_TUNNEL%') { $m = Select-String -Path '%LOG_TUNNEL%' -Pattern 'https://[a-z0-9-]+\.trycloudflare\.com' -AllMatches; if ($m) { $u = $m.Matches[0].Value; @(\"URL Dasar : $u\", \"URL /ask  : $u/ask\") | Set-Content -Encoding UTF8 '%URL_FILE%'; Write-Host \"      URL Tunnel : $u\"; Write-Host \"      URL n8n    : $u/ask\"; exit 0 } }; Start-Sleep -Seconds 1 }; Write-Host '      Menunggu URL tunnel... cek jendela Cloudflare Tunnel API atau reports\tunnel_api.log'; exit 0"
    ) else (
        echo       PERINGATAN: cloudflared.exe tidak ditemukan. Pasang via: winget install Cloudflare.cloudflared
    )
) else (
    echo       Cloudflare Tunnel sudah berjalan.
    if exist "%URL_FILE%" type "%URL_FILE%"
)

echo [5/5] Memeriksa Web Streamlit (http://localhost:8501)...
powershell -NoProfile -Command "try { Invoke-WebRequest -UseBasicParsing http://127.0.0.1:8501/_stcore/health -TimeoutSec 2 | Out-Null; exit 0 } catch { exit 1 }"
if errorlevel 1 (
    echo       Membuka http://localhost:8501 di browser...
    start "" http://localhost:8501
    cd /d "%ROOT%\code"
    ..\.venv\Scripts\python.exe -m streamlit run app.py --server.port 8501 --server.headless true
) else (
    echo       Web Streamlit sudah aktif di http://localhost:8501
    start "" http://localhost:8501
)

echo.
echo Semua layanan sudah dijalankan. URL tunnel tersimpan di tunnel_url.txt
pause
