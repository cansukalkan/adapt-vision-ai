#!/usr/bin/env bash
# Gerçek 60 dakikalık oturum testi (needs §27, FR-22, NFR-13; Sprint 3 kabulü).
#
# Açık oturumun gerçek saatini izler ve şunları kanıtlar:
#   1. ~54,5. dakikada sıraya alınan kampanyanın adayı 55. dakikayı aşacaksa kampanya DURAKLAR.
#   2. 55. dakikadan sonra yeni kampanya açılamaz (HTTP 409 SESSION_REQUIRED).
#   3. 60. dakikada oturum kendiliğinden kapanır.
#   4. Yeni oturum açılınca duraklayan kampanya kaldığı yerden sürer ve biter.
# Ön koşul: `adapt serve` ve `adapt worker` çalışıyor, bir oturum açık.
# Kullanım: bash scripts/session_60min_test.sh releases/sprint-03
set -euo pipefail
export PYTHONIOENCODING=utf-8
OUT=${1:-releases/sprint-03}
API=http://127.0.0.1:8000/api
LOG="$OUT/session_60min.log"
SHOTS="$OUT/screenshots"
mkdir -p "$SHOTS"
: > "$LOG"

log() { echo "[$(date '+%H:%M:%S')] $*" | tee -a "$LOG"; }
field() { python -c "import json,sys; d=json.load(sys.stdin); print(eval(sys.argv[1]))" "$1"; }
elapsed() { curl -s "$API/sessions/current" | field "(d['session'] or {}).get('elapsed_seconds', -1)"; }
wait_elapsed() {  # $1 = saniye
  while :; do
    e=$(elapsed)
    python -c "import sys; sys.exit(0 if float('$e') >= $1 or float('$e') < 0 else 1)" && break
    sleep 5
  done
}
shot() { powershell.exe -NoProfile -File scripts/screenshot.ps1 -Out "$SHOTS/$1.png" \
  -Url "http://127.0.0.1:8000/deneyler/?kampanya=$2" -Height 1300 -WaitMs 4000 >/dev/null; log "Ekran görüntüsü: $1.png"; }
campaign_status() { curl -s "$API/campaigns/$1" | field "d['campaign']['status'] + ' | ' + str(d['campaign']['stop_reason'])"; }

SESSION=$(curl -s "$API/sessions/current" | field "d['session']['session_id']")
log "Oturum: $SESSION, başlangıç $(curl -s "$API/sessions/current" | field "d['session']['started_at']")"

log "54,5. dakika (3270 sn) bekleniyor…"
wait_elapsed 3270
log "Geçen: $(elapsed) sn. Kampanya sıraya alınıyor (B1 rastgele · blur_s1 · seed 1)."
CAMP=$(curl -s -X POST "$API/campaigns" -H "Content-Type: application/json" \
  -d '{"policy":"random","condition":"blur_s1","seed":1,"category":"capsule"}' | field "d['campaign']['id']")
log "Kampanya: $CAMP"
while :; do
  s=$(campaign_status "$CAMP")
  case "$s" in paused*|completed*|failed*) break ;; esac
  sleep 3
done
log "Kampanya durumu: $s (geçen $(elapsed) sn)"
shot 03-oturum-55dk-kampanya-duraklar "$CAMP"

log "55. dakika (3300 sn) bekleniyor…"
wait_elapsed 3305
code=$(curl -s -o /tmp/adapt_refused.json -w "%{http_code}" -X POST "$API/campaigns" \
  -H "Content-Type: application/json" -d '{"policy":"fixed","condition":"clean","seed":1}')
log "55. dakikadan sonra yeni kampanya isteği: HTTP $code $(cat /tmp/adapt_refused.json)"
log "Oturum: $(curl -s "$API/sessions/current")"
shot 04-oturum-55dk-yeni-is-yok "$CAMP"

log "60. dakika (3600 sn) bekleniyor…"
wait_elapsed 3600
sleep 3
log "60. dakika sonrası oturum: $(curl -s "$API/sessions/current")"
log "Kampanya durumu: $(campaign_status "$CAMP")"
shot 05-oturum-60dk-kapandi "$CAMP"

log "Yeni oturum açılıyor; duraklayan kampanya kaldığı yerden sürmeli."
curl -s -X POST "$API/sessions" -H "Content-Type: application/json" \
  -d '{"note":"60 dk testi: devam oturumu"}' | tee -a "$LOG"; echo >> "$LOG"
while :; do
  s=$(campaign_status "$CAMP")
  case "$s" in completed*|failed*) break ;; esac
  sleep 3
done
log "Kampanya durumu: $s"
log "Aday satırları: $(curl -s "$API/campaigns/$CAMP" | field "[(c['step_index'], c['action_id'], c['decision']) for c in d['campaign']['candidates']]")"
shot 06-yeni-oturumda-kaldigi-yerden "$CAMP"
log "TEST BİTTİ"
