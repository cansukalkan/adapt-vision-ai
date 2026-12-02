<#
.SYNOPSIS
  Çalışan ofis arayüzünün ekran görüntüsünü alır (Microsoft Edge, görünmez modda).

.EXAMPLE
  powershell -File scripts/screenshot.ps1 -Out releases/sprint-01/screenshots/01-ofis.png
#>
param(
  [Parameter(Mandatory = $true)][string]$Out,
  [string]$Url = "http://127.0.0.1:8000/",
  [int]$Width = 1600,
  [int]$Height = 900,
  [int]$WaitMs = 6000
)

$edge = @(
  "C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
  "C:\Program Files\Microsoft\Edge\Application\msedge.exe"
) | Where-Object { Test-Path $_ } | Select-Object -First 1
if (-not $edge) { throw "Microsoft Edge bulunamadı." }

$target = [System.IO.Path]::GetFullPath($Out)
New-Item -ItemType Directory -Force -Path (Split-Path $target) | Out-Null
$profileDir = Join-Path $env:TEMP "adapt-screenshot-profile"
# Önbellek temizlenir: yeni derlenen arayüz yerine eski CSS/JS gösterilmesin.
Remove-Item (Join-Path $profileDir "Default\Cache") -Recurse -Force -ErrorAction SilentlyContinue
Remove-Item (Join-Path $profileDir "Default\Code Cache") -Recurse -Force -ErrorAction SilentlyContinue

# Gerçek GPU (Direct3D 11) kullanılır; yazılımsal swiftshader ile WebGL çıktısı yakalanamadı.
# Not: Sayfada açık kalan bir akış (SSE) varsa Edge beklemeyi hiç bitiremez. Bu yüzden
# arayüz adreslerine "?yoklama=1" eklenir: sayfa SSE yerine 2 saniyelik yoklama kullanır.
Remove-Item $target -ErrorAction SilentlyContinue
& $edge --headless=new --enable-gpu --use-angle=d3d11 --hide-scrollbars --no-first-run `
  "--user-data-dir=$profileDir" "--window-size=$Width,$Height" "--virtual-time-budget=$WaitMs" `
  "--screenshot=$target" $Url 2>$null | Out-Null

if (Test-Path $target) { Write-Output "Kaydedildi: $target" } else { throw "Ekran görüntüsü alınamadı." }
