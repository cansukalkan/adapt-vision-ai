<#
.SYNOPSIS
  Sunum demosunu tek komutla başlatır (demo veri tabanı: adapt_demo).

.DESCRIPTION
  1. Docker Desktop kapalıysa açar ve hazır olmasını bekler.
  2. Veri tabanını başlatır (docker compose up -d db).
  3. Sunucuyu ve ajan sürecini (worker) DEMO veri tabanıyla iki ayrı pencerede açar.
  4. Sunucu hazır olunca hazırlık kontrolünü çalıştırır ve tarayıcıda Proje sekmesini açar.

  Asıl veri tabanı (adapt) kullanılmaz ve değişmez.
  Kapatmak için açılan iki pencereyi kapatmanız yeterlidir.

.EXAMPLE
  powershell -ExecutionPolicy Bypass -File scripts/demo_start.ps1
  powershell -ExecutionPolicy Bypass -File scripts/demo_start.ps1 -Reset   # vaka listesini sıfırla
#>
param([switch]$Reset)

# Not: "Stop" kullanılmaz; PowerShell 5.1 programların hata çıktısını yönlendirirken betiği keser.
$ErrorActionPreference = "Continue"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root
$env:UV_PROJECT_ENVIRONMENT = "C:/Users/cansu/.venvs/adapt-vision-v3"
$env:VIRTUAL_ENV = ""
$env:PYTHONIOENCODING = "utf-8"

function Step($text) { Write-Host "`n==> $text" -ForegroundColor Cyan }

# 1) Docker Desktop
Step "Docker kontrol ediliyor"
docker info *> $null
if ($LASTEXITCODE -ne 0) {
  Write-Host "Docker Desktop kapalı; açılıyor (1-2 dakika sürebilir)..."
  Start-Process "C:\Program Files\Docker\Docker\Docker Desktop.exe"
  $ready = $false
  for ($i = 0; $i -lt 90; $i++) {
    Start-Sleep -Seconds 2
    docker info *> $null
    if ($LASTEXITCODE -eq 0) { $ready = $true; break }
  }
  if (-not $ready) { throw "Docker Desktop 3 dakikada hazır olmadı. Elle açıp tekrar deneyin." }
}
Write-Host "Docker hazır."

# 2) Veri tabanı
Step "Veri tabanı başlatılıyor"
docker compose up -d db | Out-Null
for ($i = 0; $i -lt 30; $i++) {
  docker compose exec -T db pg_isready -U adapt *> $null
  if ($LASTEXITCODE -eq 0) { break }
  Start-Sleep -Seconds 2
}
Write-Host "Veri tabanı hazır."

# Eski sunucu/worker açıksa (port 8000) uyar
$busy = Get-NetTCPConnection -LocalPort 8000 -State Listen -ErrorAction SilentlyContinue
if ($busy) { throw "8000 portu kullanımda: açık kalan 'adapt serve' penceresini kapatıp tekrar deneyin." }

$demoUrl = (uv run python scripts/demo_db.py url).Trim()

# İsteğe bağlı: vaka listesini sıfırla (sunucu kapalıyken yapılmalı)
if ($Reset) {
  Step "Demo veri tabanı sıfırlanıyor"
  uv run python scripts/demo_db.py reset
}

# 3) Sunucu ve worker (ayrı pencerelerde, demo veri tabanıyla)
Step "Sunucu ve ajan süreci açılıyor (iki yeni pencere)"
$common = "Set-Location '$root'; `$env:UV_PROJECT_ENVIRONMENT='C:/Users/cansu/.venvs/adapt-vision-v3'; `$env:VIRTUAL_ENV=''; `$env:PYTHONIOENCODING='utf-8'; `$env:ADAPT_DATABASE_URL='$demoUrl';"
Start-Process powershell -ArgumentList "-NoExit", "-Command", "$common `$host.UI.RawUI.WindowTitle='ADAPT sunucu (demo)'; uv run adapt serve"
Start-Process powershell -ArgumentList "-NoExit", "-Command", "$common `$host.UI.RawUI.WindowTitle='ADAPT worker (demo)'; uv run adapt worker"

for ($i = 0; $i -lt 60; $i++) {
  Start-Sleep -Seconds 1
  try { Invoke-WebRequest -UseBasicParsing http://127.0.0.1:8000/api/health -TimeoutSec 2 | Out-Null; break } catch {}
}
Start-Sleep -Seconds 8   # worker'ın kaydolması için

# Sıfırlandıysa demo vakalarını yeniden aç
if ($Reset) {
  Step "Demo vakaları hazırlanıyor"
  uv run python scripts/demo_db.py prepare
}

# 4) Kontrol ve tarayıcı
Step "Hazırlık kontrolü"
uv run python scripts/demo_check.py
Start-Process "http://127.0.0.1:8000/proje/"
Write-Host "`nHazır. Bağlantılar: demo\demo_links.md · Senaryo: demo\final_demo.md" -ForegroundColor Green
