$root = Split-Path -Parent $MyInvocation.MyCommand.Path

if (-not (Test-Path "$root\.venv\Scripts\Activate.ps1")) {
    Write-Host "Ambiente Python non trovato in .venv — segui la sezione Build/run di CLAUDE.md prima di usare questo script." -ForegroundColor Red
    Read-Host "Premi INVIO per chiudere"
    exit 1
}

if (-not (Test-Path "$root\frontend\node_modules")) {
    Write-Host "Dipendenze frontend non installate — esegui 'npm install' dentro frontend/ prima di usare questo script." -ForegroundColor Red
    Read-Host "Premi INVIO per chiudere"
    exit 1
}

Write-Host "Avvio backend (FastAPI) su http://127.0.0.1:8000 ..."
# Invocato come modulo Python (-m uvicorn), non tramite lo stub .venv\Scripts\uvicorn.exe:
# Smart App Control di Windows puo' bloccare quello stub perche' rigenerato da pip a ogni
# reinstallazione dell'ambiente virtuale, senza reputazione consolidata (visto dal vivo 2026-08-28).
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$root'; .\.venv\Scripts\python.exe -m uvicorn app.main:app --reload"

Write-Host "Avvio frontend (Vite) su http://127.0.0.1:5173 ..."
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$root\frontend'; npm run dev"

Start-Sleep -Seconds 4
Start-Process "http://localhost:5173"

Write-Host ""
Write-Host "LillA e' in avvio in due finestre separate (backend + frontend)." -ForegroundColor Green
Write-Host "Chiudi quelle finestre (o premi CTRL+C al loro interno) per fermare l'app."
