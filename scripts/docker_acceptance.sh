#!/usr/bin/env bash
# Docker temiz kurulum kabulü (DEC-011 + v3 + PB-48): iki imaj, v3 vakası, Hakem, A2A, WebSocket.
#
# Asıl veri tabanına dokunmaz: ayrı proje (adapt-clean) ve ayrı hacim (adapt_pgdata_clean).
# Port çakışmasın diye asıl veri tabanı geçici durdurulur ve sonunda yeniden açılır.
# 8000 portunu kullanan yerel 'adapt serve' kapalı olmalıdır.
#
# Çalıştırma:  uv run bash scripts/docker_acceptance.sh
cd "$(dirname "$0")/.." || exit 1
export PYTHONIOENCODING=utf-8
LOG=releases/sprint-06/docker_acceptance.log
C="docker compose -p adapt-clean -f compose.yaml -f docker/compose.clean-test.yaml"
API=http://127.0.0.1:8000
say() { echo "[$(date +%H:%M:%S)] $*" | tee -a "$LOG"; }
json() { python -c "import json,sys; d=json.load(sys.stdin); $1"; }
: > "$LOG"
say "Temiz kurulum kabulü · proje adapt-clean, hacim adapt_pgdata_clean"
docker compose stop db >/dev/null 2>&1
start=$(date +%s)
$C --profile demo up -d --build >/dev/null 2>&1; rc=$?
say "up --build: çıkış $rc · $(( $(date +%s) - start )) sn"
for _ in $(seq 1 90); do curl -fs $API/api/health >/dev/null && break; sleep 2; done
say "1. Sağlık: $(curl -s $API/api/health)"
say "2. Ajan kartları: $(curl -s $API/api/a2a/agents | json "print(len(d['agents']), 'kart ·', d['signed_roles'], 'imzalı rol')")"
run_case() {  # $1 görüntü kimliği, $2 başlık (ASCII)
  local id
  id=$(curl -s -X POST $API/api/cases -H 'content-type: application/json' \
    -d "{\"asset_id\":\"$1\",\"title\":\"$2\",\"idempotency_key\":\"acc-$1-$(date +%s%N)\"}" | json "print(d.get('id', ''))")
  [ -z "$id" ] && { echo ""; return; }  # görüntü yoksa beklemeden dön
  for _ in $(seq 1 180); do
    s=$(curl -s $API/api/cases/$id | json "print(d.get('status'))")
    case "$s" in awaiting_review|needs_evidence|failed) break;; esac; sleep 2
  done
  echo "$id"
}
z=$(run_case ast_48d54313cf26ac88 "kabul fermuar")
say "3. Fermuar vakası (v3): $(curl -s $API/api/cases/$z | json "a=d['analysis'] or {}; j=d.get('judge') or {}; print(d['status'], '· skor', a.get('score'), '· eşik', a.get('decision_threshold'), '· karar', 'KUSURLU' if a.get('predicted_defect') else 'sağlam', '· Hakem', j.get('passed'), j.get('score'), '· adım', len(d['trail']))")"
# Karanlık fayans türetilmiş bir görüntüdür (adapt db dark-copy); temiz kurulumda yoktur.
# PB-48 kuralı galeri vakasının kalite kaydından doğrulanır.
say "4. Kalite kuralı (PB-48): $(curl -s $API/api/cases/$z | json "q=d.get('quality') or {}; b=q.get('blur_check') or {}; print('kural', q.get('rules_version'), '· uyarılar', q.get('flags'), '· bulanıklık denetimi', b.get('checked'), '· keskinlik', b.get('normalized_sharpness'), '/ eşik', b.get('threshold'))")"
say "5. A2A: $(curl -s "$API/api/a2a/tasks?trace_id=$z" | json "print(len(d['tasks']), 'görev ·', d['states'], '· ihlal', len(d['violations']))")"
say "6. Mimari (10 bileşen):"
curl -s $API/api/project/architecture | json "
for c in d['components']:
    print('   ', {True:'✓',False:'✕',None:'—'}[c['ok']], c['id']+'.', c['name'], '·', c['detail'][:100])" | tee -a "$LOG"
ws=$(python - <<'PYEOF'
import asyncio, json, websockets
async def main():
    async with websockets.connect("ws://127.0.0.1:8000/api/office/ws?after_seq=0") as ws:
        hello = json.loads(await ws.recv())
        first = json.loads(await asyncio.wait_for(ws.recv(), 10))
        print(hello["transport"], "· ilk olay seq", first.get("seq"), first.get("event", {}).get("event_type"))
asyncio.run(main())
PYEOF
)
say "7. WebSocket: $ws"
say "8. İmajlar: $(docker images --format '{{.Repository}}:{{.Tag}} {{.Size}}' | grep -E 'adapt-vision-(api|worker)' | tr '\n' ';')"
$C --profile demo down -v >/dev/null 2>&1
docker compose up -d db >/dev/null 2>&1
for _ in $(seq 1 30); do docker compose exec -T db pg_isready -U adapt >/dev/null 2>&1 && break; sleep 2; done
say "9. Test projesi silindi (yalnız adapt_pgdata_clean); asıl veri tabanı yeniden açıldı: $(docker compose port db 5432)"
