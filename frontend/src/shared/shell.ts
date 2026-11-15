// İki sayfada ortak üst menü davranışı: bağlantı rozeti ve ajan süreci (worker) uyarısı.

import { api } from "./api";
import type { OfficeState } from "./types";
import { byId } from "./dom";

const STATE_POLL_MS = 5000;

export function setConnectionBadge(connected: boolean | null, extra = ""): void {
  const badge = byId("connection-badge");
  if (connected === null) {
    badge.className = "badge badge-neutral";
    badge.textContent = "Bağlanıyor…";
  } else if (connected) {
    badge.className = "badge badge-live";
    badge.textContent = `Sunucuya bağlı${extra ? ` · ${extra}` : ""}`;
  } else {
    badge.className = "badge badge-offline";
    badge.textContent = "BAĞLANTI YOK · son bilinen durum";
  }
}

export function renderWorkerBanner(state: OfficeState | null): void {
  const banner = byId("worker-banner");
  if (!state) {
    banner.hidden = true;
    return;
  }
  const { worker, queue } = state;
  if (worker.online) {
    banner.hidden = true;
    return;
  }
  banner.hidden = false;
  const waiting = queue.queued > 0 ? ` ${queue.queued} vaka sırada bekliyor.` : "";
  banner.textContent =
    `Ajan süreci kapalı; ajanlar şu an çalışamaz.${waiting} Başlatmak için yeni bir terminalde: uv run adapt worker`;
}

/** Ofis durumunu düzenli yoklar (ajan süreci açık mı, kuyrukta kaç iş var). */
export function watchOfficeState(onState: (state: OfficeState | null) => void): void {
  const tick = async () => {
    try {
      const state = await api.officeState();
      renderWorkerBanner(state);
      onState(state);
    } catch {
      onState(null);
    } finally {
      window.setTimeout(() => void tick(), STATE_POLL_MS);
    }
  };
  void tick();
}
