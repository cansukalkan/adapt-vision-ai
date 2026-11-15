<#
.SYNOPSIS
  Ajanlar sekmesi için otomatik tarayıcı testi: yeniden bağlanma, kayıp olay tamamlama,
  yenileme sonrası aynı durum ve FPS / CPU ölçümü (needs §28.7, Sprint 4 Görev 6).

.DESCRIPTION
  Ön koşul: veri tabanı, `adapt serve` (8000) ve `adapt worker` çalışıyor.
  Adımlar:
    1. Sayfa CANLI açılır; son olay numarası okunur.
    2. API süreci kapatılır → sayfada "BAĞLANTI YOK" rozeti beklenir.
    3. API kapalıyken yeni bir vaka açılır (doğrudan veri tabanına). Worker işler ve
       olaylar oluşur; tarayıcı bunları göremez.
    4. API yeniden başlatılır → sayfa kayıp olayları tamamlamalı: son olay numarası
       veri tabanındaki son canlı olayla aynı olmalı, tekrar eden olay olmamalı.
    5. Sayfa yenilenir → aynı son olay numarası.
    6. FPS ve CPU: 3D, düşük güç ve 2D görünümde, worker bir vaka işlerken ölçülür.
  Sonuç: releases/sprint-04/browser_reconnect_report.json ve ekran görüntüleri.
#>
param(
  [string]$Out = "releases/sprint-04",
  [int]$Port = 9334
)
$ErrorActionPreference = "Stop"
$root = Split-Path $PSScriptRoot -Parent
Set-Location $root
$env:UV_PROJECT_ENVIRONMENT = "$env:USERPROFILE\.venvs\adapt-vision-v3"
$env:VIRTUAL_ENV = ""
$env:PYTHONIOENCODING = "utf-8"
$report = [ordered]@{ started_at = (Get-Date).ToString("s"); checks = [ordered]@{}; steps = @() }
function Log($text) { $line = "[{0}] {1}" -f (Get-Date -Format "HH:mm:ss"), $text; Write-Output $line; $script:report.steps += $line }

$edge = @("C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
          "C:\Program Files\Microsoft\Edge\Application\msedge.exe") | Where-Object { Test-Path $_ } | Select-Object -First 1
$profileDir = Join-Path $env:TEMP ("adapt-rc-" + [guid]::NewGuid().ToString("N").Substring(0, 8))
$null = Start-Process -FilePath $edge -PassThru -ArgumentList @(
  "--headless=new", "--enable-gpu", "--use-angle=d3d11", "--hide-scrollbars", "--no-first-run",
  "--remote-debugging-port=$Port", "--remote-allow-origins=*", "--user-data-dir=$profileDir",
  "--window-size=1600,900", "about:blank")

$script:cdpId = 0
function Cdp($method, $params) {
  $script:cdpId++
  $payload = @{ id = $script:cdpId; method = $method; params = $params } | ConvertTo-Json -Compress -Depth 6
  $bytes = [Text.Encoding]::UTF8.GetBytes($payload)
  $script:socket.SendAsync([ArraySegment[byte]]::new($bytes), "Text", $true, [Threading.CancellationToken]::None).Wait()
  $buffer = New-Object byte[] 4194304
  while ($true) {
    $stream = New-Object IO.MemoryStream
    do {
      $pending = $script:socket.ReceiveAsync([ArraySegment[byte]]::new($buffer), [Threading.CancellationToken]::None)
      if (-not $pending.Wait(30000)) { throw "Edge '$method' yanıt vermedi." }
      $stream.Write($buffer, 0, $pending.Result.Count)
    } while (-not $pending.Result.EndOfMessage)
    $message = [Text.Encoding]::UTF8.GetString($stream.ToArray()) | ConvertFrom-Json
    if ($message.id -eq $script:cdpId) { return $message }
  }
}
function Probe() {
  $r = Cdp "Runtime.evaluate" @{ expression = "JSON.stringify(window.__adaptOffice ? window.__adaptOffice() : null)"; returnByValue = $true }
  return $r.result.result.value | ConvertFrom-Json
}
function Js($expression) { return (Cdp "Runtime.evaluate" @{ expression = $expression; returnByValue = $true }).result.result.value }
function Shot($name) {
  $s = Cdp "Page.captureScreenshot" @{ format = "png" }
  $file = Join-Path $root "$Out/screenshots/$name.png"
  [IO.File]::WriteAllBytes($file, [Convert]::FromBase64String($s.result.data))
  Log "Ekran görüntüsü: $name.png"
}
function DbScalar($sql) {
  return (docker compose exec -T db psql -U adapt -d adapt -At -c $sql).Trim()
}
function ApiPid() { (Get-NetTCPConnection -LocalPort 8000 -State Listen -ErrorAction SilentlyContinue | Select-Object -First 1).OwningProcess }
function WaitApi() {
  for ($i = 0; $i -lt 60; $i++) {
    try { if ((Invoke-RestMethod http://127.0.0.1:8000/api/health).status -eq "ok") { return } } catch {}
    Start-Sleep -Milliseconds 500
  }
  throw "API açılmadı."
}
function NewCase($assetId, $title) {
  $code = "import json; from adapt_vision.config import get_settings; from adapt_vision.storage.db import make_engine, make_session_factory, session_scope; from adapt_vision.storage import repositories as repo; e=make_engine(get_settings().database_url); f=make_session_factory(e)`nwith session_scope(f) as s: c,_=repo.create_case(s,'$assetId','$title',None,None); print(c.id)"
  return (uv run python -c $code | Select-Object -Last 1).Trim()
}
function CpuSeconds($ids) { ($ids | ForEach-Object { (Get-Process -Id $_ -ErrorAction SilentlyContinue).CPU } | Measure-Object -Sum).Sum }

try {
  for ($i = 0; $i -lt 50 -and -not $target; $i++) {
    Start-Sleep -Milliseconds 200
    try { $target = (Invoke-RestMethod "http://127.0.0.1:$Port/json/list") | Where-Object { $_.type -eq "page" } | Select-Object -First 1 } catch {}
  }
  $script:socket = New-Object Net.WebSockets.ClientWebSocket
  $script:socket.ConnectAsync([Uri]$target.webSocketDebuggerUrl, [Threading.CancellationToken]::None).Wait()
  $null = Cdp "Emulation.setDeviceMetricsOverride" @{ width = 1600; height = 900; deviceScaleFactor = 1; mobile = $false }
  $null = Cdp "Page.navigate" @{ url = "http://127.0.0.1:8000/ajanlar/#gorunum=3d" }
  Start-Sleep 6
  $before = Probe
  Log "Açılış: son olay #$($before.lastSeq), rozet '$($before.badge)'"

  # 2. API kapanır
  $apiPid = ApiPid
  Get-CimInstance Win32_Process | Where-Object { $_.ProcessId -eq $apiPid -or $_.ParentProcessId -eq $apiPid } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }
  Log "API süreci kapatıldı (pid $apiPid)"
  Start-Sleep 7
  $down = Probe
  Log "API kapalıyken rozet: '$($down.badge)'"
  $report.checks.offline_badge_shown = $down.badge -like "*BAĞLANTI YOK*"
  Shot "05-yeniden-baglanma-1-baglanti-yok"

  # 3. API kapalıyken olay üret
  $caseId = NewCase "ast_42dd6c5ac379b11f" "S4 yeniden baglanma testi"
  Log "API kapalıyken vaka açıldı: $caseId (worker işliyor)"
  for ($i = 0; $i -lt 60; $i++) {
    if ((DbScalar "select status from cases where id='$caseId'") -eq "awaiting_review") { break }
    Start-Sleep 1
  }
  $dbSeqOffline = [int](DbScalar "select max(seq) from events where mode='live'")
  Log "Veri tabanındaki son canlı olay: #$dbSeqOffline (sayfa #$($down.lastSeq)'de kaldı)"

  # 4. API yeniden açılır
  $logFile = Join-Path $env:TEMP "adapt-serve-reconnect.log"
  Start-Process -FilePath "uv" -ArgumentList "run", "adapt", "serve" -WorkingDirectory $root -WindowStyle Hidden -RedirectStandardOutput $logFile -RedirectStandardError "$logFile.err"
  WaitApi
  Log "API yeniden açıldı"
  Start-Sleep 10
  $after = Probe
  Log "Yeniden bağlandıktan sonra: son olay #$($after.lastSeq), tekrar eden olay $($after.duplicates), rozet '$($after.badge)'"
  $report.checks.reconnected = $after.badge -like "*Sunucuya bağlı*"
  $report.checks.missed_events_filled = [int]$after.lastSeq -ge $dbSeqOffline
  $report.checks.no_duplicate_events = [int]$after.duplicates -eq 0
  Shot "05-yeniden-baglanma-2-tamamlandi"

  # 5. Yenileme
  $null = Cdp "Page.reload" @{}
  Start-Sleep 7
  $reload = Probe
  $dbSeq = [int](DbScalar "select max(seq) from events where mode='live'")
  Log "Yenilemeden sonra: son olay #$($reload.lastSeq) (veri tabanı #$dbSeq)"
  $report.checks.reload_same_cursor = [int]$reload.lastSeq -eq $dbSeq

  # 6. FPS / CPU ölçümü
  $edgeIds = (Get-CimInstance Win32_Process -Filter "Name='msedge.exe'" | Where-Object { $_.CommandLine -like "*$profileDir*" }).ProcessId
  # uv → adapt.exe → python zinciri: hepsi toplanır (uv boştayken CPU harcamaz)
  $workerIds = (Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -like "*adapt*worker*" -and $_.Name -notin @("powershell.exe", "pwsh.exe", "bash.exe") }).ProcessId
  Log "Ölçülen worker süreçleri: $($workerIds -join ', ')"
  $measure = [ordered]@{}
  foreach ($view in @("3d", "low", "2d")) {
    $null = Js "document.querySelector('[data-view=""$view""]').click()"
    $busyCase = NewCase "ast_3147a26044e455f2" "S4 FPS olcumu ($view)"
    Start-Sleep 2
    $edgeCpu0 = CpuSeconds $edgeIds; $workerCpu0 = CpuSeconds $workerIds
    $samples = @()
    for ($i = 0; $i -lt 12; $i++) { Start-Sleep 1; $samples += [int](Js "window.__adaptFps ?? -1") }
    $edgeCpu = (CpuSeconds $edgeIds) - $edgeCpu0; $workerCpu = (CpuSeconds $workerIds) - $workerCpu0
    $measure[$view] = [ordered]@{ fps_samples = $samples; fps_max = ($samples | Measure-Object -Maximum).Maximum;
      edge_cpu_seconds_per_second = [math]::Round($edgeCpu / 12, 3);
      worker_cpu_seconds_per_second = [math]::Round($workerCpu / 12, 3); case = $busyCase }
    Log ("{0}: FPS {1} · Edge CPU {2:N2} sn/sn · worker CPU {3:N2} sn/sn" -f $view, ($samples -join ","), ($edgeCpu / 12), ($workerCpu / 12))
    if ($view -eq "low") { Shot "06-dusuk-guc" }
  }
  $report.fps_cpu = $measure
  $report.checks.fps_cap_30 = $measure["3d"].fps_max -le 31
  $report.checks.low_power_cap_12 = $measure["low"].fps_max -le 13
  $report.checks.two_d_draws_nothing = $measure["2d"].fps_max -eq 0
  $report.ok = -not ($report.checks.Values -contains $false)
  Log ("SONUÇ: " + ($(if ($report.ok) { "GEÇTİ" } else { "KALDI" })))
} finally {
  $report.finished_at = (Get-Date).ToString("s")
  $report | ConvertTo-Json -Depth 6 | Out-File -Encoding utf8 (Join-Path $root "$Out/browser_reconnect_report.json")
  Get-CimInstance Win32_Process -Filter "Name='msedge.exe'" | Where-Object { $_.CommandLine -like "*$profileDir*" } |
    ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }
}
