<#
.SYNOPSIS
  Performans raporu (needs §28.6, AC-24, AC-28): ofis FPS'i, tarayıcı ve hesaplama CPU'su,
  bellek. Ölçüm iki durumda yapılır:
    - boşta: arka planda hesaplama yok;
    - yük altında: boş önbellekle yeniden üretim (`adapt experiment reproduce`) çalışıyor;
      bütün özellikler sıfırdan hesaplanır, işlemci dolu kalır.
  Her durumda 3D, düşük güç ve 2D görünümleri ölçülür.
  Sonuç: releases/sprint-06/performance.json
#>
param([string]$Out = "releases/sprint-06", [int]$Port = 9335, [int]$Seconds = 10)
$ErrorActionPreference = "Stop"
$root = Split-Path $PSScriptRoot -Parent
Set-Location $root
$env:UV_PROJECT_ENVIRONMENT = "$env:USERPROFILE\.venvs\adapt-vision-v3"
$env:VIRTUAL_ENV = ""
$env:PYTHONIOENCODING = "utf-8"

$edge = @("C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
          "C:\Program Files\Microsoft\Edge\Application\msedge.exe") | Where-Object { Test-Path $_ } | Select-Object -First 1
$profileDir = Join-Path $env:TEMP ("adapt-perf-" + [guid]::NewGuid().ToString("N").Substring(0, 8))
$null = Start-Process -FilePath $edge -PassThru -ArgumentList @(
  "--headless=new", "--enable-gpu", "--use-angle=d3d11", "--hide-scrollbars", "--no-first-run",
  "--remote-debugging-port=$Port", "--remote-allow-origins=*", "--user-data-dir=$profileDir",
  "--window-size=1280,720", "about:blank")
$script:cdpId = 0
function Cdp($method, $params) {
  $script:cdpId++
  $payload = @{ id = $script:cdpId; method = $method; params = $params } | ConvertTo-Json -Compress -Depth 6
  $bytes = [Text.Encoding]::UTF8.GetBytes($payload)
  $script:socket.SendAsync([ArraySegment[byte]]::new($bytes), "Text", $true, [Threading.CancellationToken]::None).Wait()
  $buffer = New-Object byte[] 1048576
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
function Js($expression) { return (Cdp "Runtime.evaluate" @{ expression = $expression; returnByValue = $true }).result.result.value }
function EdgeIds() { (Get-CimInstance Win32_Process -Filter "Name='msedge.exe'" | Where-Object { $_.CommandLine -like "*$profileDir*" }).ProcessId }
function CpuOf($ids) { if (-not $ids) { return 0 }; ($ids | ForEach-Object { (Get-Process -Id $_ -ErrorAction SilentlyContinue).CPU } | Measure-Object -Sum).Sum }
function MemOf($ids) { if (-not $ids) { return 0 }; [math]::Round((($ids | ForEach-Object { (Get-Process -Id $_ -ErrorAction SilentlyContinue).WorkingSet64 } | Measure-Object -Sum).Sum) / 1MB, 0) }
function LoadIds() { (Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -like "*adapt*experiment*reproduce*" -and $_.Name -notin @("powershell.exe", "bash.exe") }).ProcessId }

function Measure-View($view, $label) {
  $null = Js "document.querySelector('[data-view=""$view""]').click()"
  Start-Sleep 2
  $edge0 = CpuOf (EdgeIds); $load = LoadIds; $load0 = CpuOf $load
  $total = @(); $fps = @()
  for ($i = 0; $i -lt $Seconds; $i++) {
    Start-Sleep 1
    $fps += [int](Js "window.__adaptFps ?? -1")
    $total += [math]::Round((Get-CimInstance Win32_Processor | Measure-Object LoadPercentage -Average).Average, 1)  # dil bağımsız
  }
  $row = [ordered]@{
    state = $label; view = $view; fps = $fps;
    fps_mean = [math]::Round(($fps | Measure-Object -Average).Average, 1)
    edge_cpu_seconds_per_second = [math]::Round(((CpuOf (EdgeIds)) - $edge0) / $Seconds, 3)
    compute_cpu_seconds_per_second = if ($load) { [math]::Round(((CpuOf $load) - $load0) / $Seconds, 3) } else { 0 }
    system_cpu_percent_mean = [math]::Round(($total | Measure-Object -Average).Average, 1)
    edge_memory_mb = MemOf (EdgeIds); compute_memory_mb = if ($load) { MemOf $load } else { 0 }
  }
  Write-Output ("{0,-12} {1,-4} FPS {2,5} · Edge CPU {3:N2} · hesaplama CPU {4:N2} sn/sn · sistem %{5} · Edge {6} MB · hesaplama {7} MB" -f $label, $view, $row.fps_mean, $row.edge_cpu_seconds_per_second, $row.compute_cpu_seconds_per_second, $row.system_cpu_percent_mean, $row.edge_memory_mb, $row.compute_memory_mb)
  return $row
}

$rows = @()
try {
  for ($i = 0; $i -lt 50 -and -not $target; $i++) {
    Start-Sleep -Milliseconds 200
    try { $target = (Invoke-RestMethod "http://127.0.0.1:$Port/json/list") | Where-Object { $_.type -eq "page" } | Select-Object -First 1 } catch {}
  }
  $script:socket = New-Object Net.WebSockets.ClientWebSocket
  $script:socket.ConnectAsync([Uri]$target.webSocketDebuggerUrl, [Threading.CancellationToken]::None).Wait()
  $null = Cdp "Emulation.setDeviceMetricsOverride" @{ width = 1280; height = 720; deviceScaleFactor = 1; mobile = $false }
  $null = Cdp "Page.navigate" @{ url = "http://127.0.0.1:8000/ajanlar/#demo=sentetik&gorunum=3d" }
  Start-Sleep 6
  foreach ($view in @("3d", "low", "2d")) { $rows += Measure-View $view "boşta" }
  $null = Js "document.querySelector('[data-view=""3d""]').click()"
  $tmp = Join-Path $env:TEMP "adapt-perf-repro.json"
  # Yük: arka arkaya 3 yeniden üretim (her biri boş önbellekle ~30–40 sn); ölçüm bitince durdurulur.
  $loop = "for (`$i = 0; `$i -lt 3; `$i++) { uv run adapt experiment reproduce --out '$tmp' }"
  $load = Start-Process -FilePath "powershell.exe" -ArgumentList "-NoProfile", "-Command", $loop -WorkingDirectory $root -WindowStyle Hidden -PassThru
  Start-Sleep 5
  foreach ($view in @("2d", "low", "3d")) { $rows += Measure-View $view "yük altında" }
  Get-CimInstance Win32_Process | Where-Object { $_.ProcessId -eq $load.Id -or $_.CommandLine -like "*adapt*experiment*reproduce*" } |
    ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }
} finally {
  $machine = Get-CimInstance Win32_ComputerSystem
  $cpu = (Get-CimInstance Win32_Processor | Select-Object -First 1).Name
  $gpu = (Get-CimInstance Win32_VideoController | Select-Object -First 1).Name
  $report = [ordered]@{
    measured_at = (Get-Date).ToString("s"); cpu = $cpu.Trim(); gpu = $gpu
    ram_gb = [math]::Round($machine.TotalPhysicalMemory / 1GB, 1)
    viewport = "1280x720, devicePixelRatio 1, headless Edge (Direct3D 11)"
    scene = "Ajanlar sekmesi, sentetik demo (30 ajan sürekli hareketli)"
    load = "adapt experiment reproduce: 3 kampanya, boş önbellek (bütün özellikler sıfırdan)"
    rows = $rows
  }
  $report | ConvertTo-Json -Depth 6 | Out-File -Encoding utf8 (Join-Path $root "$Out/performance.json")
  Get-CimInstance Win32_Process -Filter "Name='msedge.exe'" | Where-Object { $_.CommandLine -like "*$profileDir*" } |
    ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }
}
