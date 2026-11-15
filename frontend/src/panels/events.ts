// Olay akışı paneli: backend'in yazdığı gerçek olayların son kısmı.

import type { OfficeEvent } from "../types";
import { byId, el, formatTime } from "./dom";

const MODE_LABELS: Record<OfficeEvent["mode"], string> = {
  live: "canlı",
  replay: "gerçek kayıt",
  synthetic: "sentetik demo",
};

export function renderEventList(events: OfficeEvent[]): void {
  const list = byId("event-list");
  if (events.length === 0) {
    list.replaceChildren(el("li", { className: "empty", text: "Henüz olay yok." }));
    return;
  }
  list.replaceChildren(
    ...[...events].reverse().slice(0, 15).map((event) =>
      el(
        "li",
        {},
        el("span", { className: "seq", text: `#${event.seq} · ${formatTime(event.occurred_at)} · ${MODE_LABELS[event.mode]}` }),
        el("div", { text: event.summary }),
      ),
    ),
  );
}
