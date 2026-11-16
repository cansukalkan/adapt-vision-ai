#!/usr/bin/env bash
# Sürüm geri dönüş kanıtı (AC-09): v1 → v2 → v1, her geçişte banka özeti doğrulanır.
# Aynı vaka görüntüsü her sürümle gerçek worker üzerinden analiz edilir; v1'e dönünce skor
# Sprint 2 ölçümüyle birebir aynı olmalıdır. Kullanım:
#   bash scripts/rollback_demo.sh <v2 kampanya kimliği> <worker'ı yeniden başlatan komut>
# Not: Ön koşul olarak API çalışıyor olmalı. Worker bu betik tarafından başlatılır/durdurulur.
set -euo pipefail
export PYTHONIOENCODING=utf-8
CAMPAIGN=$1
OUT=releases/sprint-06/rollback.log
API=http://127.0.0.1:8000/api
ASSET=ast_3147a26044e455f2   # tile · crack demo görüntüsü
: > "$OUT"
log() { echo "[$(date '+%H:%M:%S')] $*" | tee -a "$OUT"; }

worker_pid=""
start_worker() {
  uv run adapt worker > "$OUT.worker" 2>&1 &
  worker_pid=$!
  sleep 8
}
stop_worker() {
  [ -n "$worker_pid" ] && kill "$worker_pid" 2>/dev/null || true
  # uv → adapt → python zinciri: kalanları da kapat
  powershell.exe -NoProfile -Command "Get-CimInstance Win32_Process | Where-Object { \$_.CommandLine -like '*adapt*worker*' -and \$_.Name -ne 'powershell.exe' } | ForEach-Object { Stop-Process -Id \$_.ProcessId -Force -ErrorAction SilentlyContinue }" >/dev/null
  sleep 2
}
analyze() {  # $1 = başlık
  local id
  id=$(curl -s -X POST "$API/cases" -H "Content-Type: application/json" \
    -d "{\"asset_id\":\"$ASSET\",\"title\":\"$1\",\"idempotency_key\":\"rb-$1-$RANDOM\"}" \
    | python -c "import json,sys;print(json.load(sys.stdin)['id'])")
  for _ in $(seq 1 60); do
    st=$(curl -s "$API/cases/$id" | python -c "import json,sys;print(json.load(sys.stdin)['status'])")
    [ "$st" = "awaiting_review" ] && break
    sleep 2
  done
  curl -s "$API/cases/$id" | python -c "import json,sys;a=json.load(sys.stdin)['analysis'];print(a['score'], a['model_version'])"
}

stop_worker
log "Kayıtlar:"
uv run adapt model register v1 --note "Sprint 2 dondurulmuş muayene modeli" | tee -a "$OUT"
uv run adapt model register v2 --campaign "$CAMPAIGN" | tee -a "$OUT"
start_worker
log "v1 (etkin) ile analiz: $(analyze 'S6 geri donus v1')"
stop_worker
uv run adapt model promote v2 | tee -a "$OUT"
start_worker
log "v2 ile analiz: $(analyze 'S6 geri donus v2')"
stop_worker
uv run adapt model rollback | tee -a "$OUT"
start_worker
log "Geri dönüş sonrası (v1) analiz: $(analyze 'S6 geri donus v1 tekrar')"
stop_worker
uv run adapt model list | tee -a "$OUT"
log "BİTTİ"
