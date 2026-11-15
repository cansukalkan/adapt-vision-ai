// Ajanlar sayfasının yan paneli: şu an çalışanlar, departmanlar, seçili ajan ve olay akışı.

import { byId, el, formatTime } from "../shared/dom";
import { ACTIVE_STATUSES, STATUS_LABELS } from "../shared/types";
import type { Layout, OfficeEvent } from "../shared/types";
import type { OfficeWorld } from "./world";

export type Mode = "live" | "replay" | "synthetic";

export interface FeedEntry {
  event: OfficeEvent;
  playedAt: Date;
}

const MODE_TEXT: Record<Mode, { label: string; css: string; hint: string }> = {
  live: { label: "CANLI", css: "mode-live", hint: "Gerçek ajanlar, gerçek iş. Her hareket backend'deki bir olaydan gelir." },
  replay: { label: "GERÇEK KAYIT", css: "mode-replay", hint: "Geçmiş bir vakanın gerçek olayları yeniden oynatılıyor. Yeni hesaplama yapılmaz." },
  synthetic: { label: "SENTETİK DEMO · gerçek iş değildir", css: "mode-synthetic", hint: "Bütün departmanları göstermek için hazırlanmış örnek senaryo. Sonuçlar örnektir; teze girmez." },
};

export function nameOf(layout: Layout, roleId: string | null): string {
  if (!roleId) return "Sistem";
  return layout.agents.find((a) => a.role_id === roleId)?.display_name
    ?? layout.stations.find((s) => s.role_id === roleId)?.display_name
    ?? roleId;
}

export function renderMode(mode: Mode, detail = ""): void {
  const text = MODE_TEXT[mode];
  const badge = byId("mode-badge");
  badge.className = `mode-badge ${text.css}`;
  badge.textContent = detail ? `${text.label} · ${detail}` : text.label;
  byId("mode-hint").textContent = text.hint;
  for (const button of document.querySelectorAll<HTMLButtonElement>("[data-mode]")) {
    button.setAttribute("aria-pressed", String(button.dataset.mode === mode));
  }
}

export function renderActive(world: OfficeWorld, onSelect: (roleId: string) => void): void {
  const list = byId("active-list");
  const rows: HTMLElement[] = [];
  for (const [roleId, avatar] of world.avatars) {
    if (!avatar.isActive) continue;
    const doing = avatar.movement ?? (STATUS_LABELS[avatar.status] ?? avatar.status);
    rows.push(activeRow(world.layout, roleId, doing, avatar.summary, onSelect));
  }
  for (const [roleId, station] of world.stations) {
    if (!ACTIVE_STATUSES.has(station.status)) continue;
    rows.push(activeRow(world.layout, roleId, STATUS_LABELS[station.status] ?? station.status, station.summary, onSelect));
  }
  if (rows.length === 0) {
    list.replaceChildren(el("li", { className: "empty", text: "Şu an çalışan ajan yok. Muayene sekmesinden bir vaka aç ya da sentetik demoyu başlat." }));
  } else {
    list.replaceChildren(...rows);
  }
  byId("active-count").textContent = String(rows.length);
}

function activeRow(layout: Layout, roleId: string, doing: string, summary: string | null,
                   onSelect: (roleId: string) => void): HTMLElement {
  const button = el("button", { attrs: { type: "button" } },
    el("span", { className: "pulse", attrs: { "aria-hidden": "true" } }),
    el("span", { className: "who", text: nameOf(layout, roleId) }),
    el("span", { className: "what", text: doing }),
  );
  if (summary) button.append(el("small", { text: summary }));
  button.addEventListener("click", () => onSelect(roleId));
  return el("li", {}, button);
}

export function renderDepartments(world: OfficeWorld, onFocus: (id: string) => void): void {
  const list = byId("department-list");
  list.replaceChildren(...world.layout.departments.map((department) => {
    const members = world.layout.agents.filter((a) => a.department_id === department.department_id);
    const busy = members.filter((a) => world.avatars.get(a.role_id)?.isActive).length;
    const button = el("button", { attrs: { type: "button" } },
      el("span", { className: "swatch", attrs: { style: `background:${department.accent}`, "aria-hidden": "true" } }),
      el("span", { className: "who", text: department.name }),
      el("span", { className: busy ? "count busy" : "count", text: `${busy}/${members.length} çalışıyor` }),
    );
    button.title = department.description;
    button.addEventListener("click", () => onFocus(department.department_id));
    return el("li", {}, button);
  }));
}

export function renderAgentDetail(world: OfficeWorld, roleId: string | null): void {
  const box = byId("agent-detail");
  if (!roleId) {
    box.replaceChildren(el("p", { className: "muted", text: "Bir ajana tıkla: ne yaptığını, hangi departmanda olduğunu ve görevini burada gör." }));
    return;
  }
  const { layout } = world;
  const agent = layout.agents.find((a) => a.role_id === roleId);
  const station = layout.stations.find((s) => s.role_id === roleId);
  const avatar = world.avatars.get(roleId);
  const stationState = world.stations.get(roleId);
  const department = layout.departments.find((d) => d.department_id === (agent?.department_id ?? station?.department_id));
  const status = avatar?.status ?? stationState?.status ?? "idle";
  const summary = avatar?.summary ?? stationState?.summary ?? null;
  const since = agent?.active_from_sprint ?? station?.active_from_sprint ?? 2;
  box.replaceChildren(
    el("h3", { text: nameOf(layout, roleId) }),
    el("p", { className: "muted", text: `${department?.name ?? "Ortak alan"} · ${agent?.backend_role ?? (station?.kind === "server_rack" ? "Araç servisi (ajan değil)" : "İnsan kararı")}` }),
    el("p", { text: agent?.duty ?? station?.duty ?? "" }),
    el("p", {}, el("strong", { text: "Durum: " }), STATUS_LABELS[status] ?? status),
    el("p", {}, el("strong", { text: "Şu anki iş: " }), summary ?? "Yok"),
    el("p", { className: "muted", text: since > layout.current_sprint ? `Bu rol Sprint ${since}'te gerçek işe bağlanacak; şimdilik yalnız sentetik demoda hareket eder.` : "Bu rol şu an gerçek işte çalışıyor (kural tabanlı, LLM yok)." }),
  );
}

export function renderFeed(layout: Layout, entries: FeedEntry[], backlog: number): void {
  const list = byId("feed-list");
  if (entries.length === 0) {
    list.replaceChildren(el("li", { className: "empty", text: "Henüz olay yok." }));
  } else {
    list.replaceChildren(...entries.slice(-30).reverse().map(({ event }) => {
      const who = nameOf(layout, event.role_id);
      const target = event.target_role_id ? ` → ${nameOf(layout, event.target_role_id)}` : "";
      return el("li", { className: `feed-${event.mode} feed-${event.event_type}` },
        el("span", { className: "when", text: `#${event.seq} · ${formatTime(event.occurred_at)}` }),
        el("span", { className: "who", text: `${who}${target}` }),
        el("span", { text: event.summary }),
      );
    }));
  }
  byId("backlog").textContent = backlog > 0
    ? `Görsel oynatma ${backlog} olay geride (zaman damgaları gerçek zamandır)`
    : "Görsel oynatma güncel";
}
