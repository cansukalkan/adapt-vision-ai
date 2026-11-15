<#
.SYNOPSIS
  Ofisin GERÇEK ZAMANLI ekran görüntülerini alır (Edge DevTools protokolü, ek paket gerektirmez).

.DESCRIPTION
  scripts/screenshot.ps1 "sanal zaman" kullanır; o modda animasyonlar ilerlemez. Bu betik Edge'i
  uzaktan kontrol eder: sayfayı açar, isteğe bağlı olarak belirli bir saniyede bir API isteği
  gönderir (ör. yeni vaka açar) ve verilen saniyelerde ekran görüntüsü alır.

.EXAMPLE
  powershell -File scripts/capture_live.ps1 -Url "http://127.0.0.1:8000/ajanlar/" `
    -OutPrefix releases/sprint-02/screenshots/canli -Shots "4;9;15" `
    -PostUrl http://127.0.0.1:8000/api/cases -PostBodyFile govde.json -PostAt 2
#>
param(
  [Parameter(Mandatory = $true)][string]$Url,
  [Parameter(Mandatory = $true)][string]$OutPrefix,
  [string]$Shots = "5",  # saniyeler, noktalı virgülle: "4;9;15"
  [int]$Width = 1600,
  [int]$Height = 900,
  [string]$PostUrl = "",
  [string]$PostBody = "",
  [string]$PostBodyFile = "",  # komut satırında tırnak kaybolmasın diye gövde dosyadan da okunabilir
  [double]$PostAt = 2,
  [int]$Port = 9333
)
$ErrorActionPreference = "Stop"
if ($PostBodyFile) { $PostBody = Get-Content -Raw -Encoding UTF8 $PostBodyFile }
$edge = @(
  "C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
  "C:\Program Files\Microsoft\Edge\Application\msedge.exe"
) | Where-Object { Test-Path $_ } | Select-Object -First 1
$profileDir = Join-Path $env:TEMP ("adapt-cdp-" + [guid]::NewGuid().ToString("N").Substring(0, 8))
$browser = Start-Process -FilePath $edge -PassThru -ArgumentList @(
  "--headless=new", "--enable-gpu", "--use-angle=d3d11", "--hide-scrollbars", "--no-first-run",
  "--remote-debugging-port=$Port", "--remote-allow-origins=*", "--user-data-dir=$profileDir", "--window-size=$Width,$Height", "about:blank")

function Invoke-Cdp($socket, [int]$id, [string]$method, $params) {
  $payload = @{ id = $id; method = $method; params = $params } | ConvertTo-Json -Compress -Depth 5
  $bytes = [Text.Encoding]::UTF8.GetBytes($payload)
  $socket.SendAsync([ArraySegment[byte]]::new($bytes), "Text", $true, [Threading.CancellationToken]::None).Wait()
  $buffer = New-Object byte[] 1048576
  $deadline = [DateTime]::UtcNow.AddSeconds(30)
  while ($true) {
    $stream = New-Object IO.MemoryStream
    do {
      $pending = $socket.ReceiveAsync([ArraySegment[byte]]::new($buffer), [Threading.CancellationToken]::None)
      if (-not $pending.Wait([Math]::Max(1, ($deadline - [DateTime]::UtcNow).TotalMilliseconds))) {
        throw "Edge '$method' komutuna 30 saniyede yanıt vermedi."
      }
      $result = $pending.Result
      $stream.Write($buffer, 0, $result.Count)
    } while (-not $result.EndOfMessage)
    $message = [Text.Encoding]::UTF8.GetString($stream.ToArray()) | ConvertFrom-Json
    if ($message.id -eq $id) { return $message }
  }
}

try {
  $target = $null
  for ($i = 0; $i -lt 50 -and -not $target; $i++) {
    Start-Sleep -Milliseconds 200
    try { $target = (Invoke-RestMethod "http://127.0.0.1:$Port/json/list") | Where-Object { $_.type -eq "page" } | Select-Object -First 1 } catch {}
  }
  if (-not $target) { throw "Edge uzaktan kontrol portu açılmadı." }
  $socket = New-Object Net.WebSockets.ClientWebSocket
  $socket.ConnectAsync([Uri]$target.webSocketDebuggerUrl, [Threading.CancellationToken]::None).Wait()
  $null = Invoke-Cdp $socket 1 "Emulation.setDeviceMetricsOverride" @{
    width = $Width; height = $Height; deviceScaleFactor = 1; mobile = $false }
  $null = Invoke-Cdp $socket 2 "Page.navigate" @{ url = $Url }
  $clock = [Diagnostics.Stopwatch]::StartNew()
  $posted = -not $PostUrl
  $id = 10
  $times = $Shots -split '[;\s]+' | Where-Object { $_ } | ForEach-Object { [double]::Parse($_, [Globalization.CultureInfo]::InvariantCulture) } | Sort-Object
  foreach ($at in $times) {
    while ($clock.Elapsed.TotalSeconds -lt $at) {
      if (-not $posted -and $clock.Elapsed.TotalSeconds -ge $PostAt) {
        $body = [Text.Encoding]::UTF8.GetBytes($PostBody)
        $null = Invoke-WebRequest -UseBasicParsing -Method Post -ContentType "application/json; charset=utf-8" -Body $body $PostUrl
        Write-Output ("İstek gönderildi: {0:N1} sn" -f $clock.Elapsed.TotalSeconds)
        $posted = $true
      }
      Start-Sleep -Milliseconds 100
    }
    $id++
    $shot = Invoke-Cdp $socket $id "Page.captureScreenshot" @{ format = "png" }
    $file = [IO.Path]::GetFullPath(("{0}-{1:00}s.png" -f $OutPrefix, [int]$at))
    New-Item -ItemType Directory -Force -Path (Split-Path $file) | Out-Null
    [IO.File]::WriteAllBytes($file, [Convert]::FromBase64String($shot.result.data))
    Write-Output ("Kaydedildi ({0:N1} sn): {1}" -f $clock.Elapsed.TotalSeconds, $file)
  }
} finally {
  Get-CimInstance Win32_Process -Filter "Name='msedge.exe'" |
    Where-Object { $_.CommandLine -like "*$profileDir*" } |
    ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }
}
