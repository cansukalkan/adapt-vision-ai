// Ajanlar sayfası: departmanlı 3D ofis ve canlı / gerçek kayıt / sentetik demo modları.
//
// Akış:
// - CANLI: açılışta backend'den anlık durum alınır (kim ne yapıyor). Sonra SSE ile gelen her
//   yeni olay yönetmene (Director) verilir; yönetmen olayları sırayla oynatır.
// - GERÇEK KAYIT: seçilen geçmiş vakanın olayları baştan oynatılır. Backend'de yeni iş başlamaz.
// - SENTETİK DEMO: tarayıcıdaki örnek senaryo; backend'e hiçbir şey yazılmaz.

import { type IconName, decorateHeading } from "../shared/icons";
import "../shared/shell.css";
import "./style.css";

import { api } from "../shared/api";
import { byId, el } from "../shared/dom";
import { setConnectionBadge, watchOfficeState } from "../shared/shell";
import { LiveFeed } from "../shared/stream";
import type { Case, Layout, OfficeEvent, OfficeState } from "../shared/types";
import { setWalkSpeedFactor } from "./avatar";
import { DEFAULT_DIRECTOR_OPTIONS, Director } from "./director";
import { type FeedEntry, type Mode, nameOf, renderActive, renderAgentDetail, renderDepartments, renderFeed, renderMode, renderTaskBoard } from "./panels";
import { planPath } from "./pathing";
import { buildSyntheticScenario } from "./synthetic";
import { OfficeWorld } from "./world";

const REPLAY_GAP_MS = 700;

let layout: Layout;
let world: OfficeWorld;
let mode: Mode = "live";
let director = new Director();
let selectedRole: string | null = null;
let workingOnly = false;
let liveLastSeq = 0;
let feed: FeedEntry[] = [];
let lastState: OfficeState | null = null;
let replayTitle = "";
let liveFeed: LiveFeed | null = null;
type View = "3d" | "low" | "2d";
let view: View = "3d";

function selectRole(roleId: string | null): void {
  selectedRole = roleId;
  world.setSelected(roleId);
  renderAgentDetail(world, roleId, feed);
}

function refreshPanels(): void {
  renderActive(world, (id) => selectRole(id));
  renderDepartments(world, (id) => world.focusDepartment(id));
  renderAgentDetail(world, selectedRole, feed);
  renderFeed(layout, feed, director.backlog);
  if (view === "2d") renderTaskBoard(world, (id) => selectRole(id));
  if (workingOnly) world.setWorkingOnly(true);
}

function updateStatusScreen(): void {
  const working = [...world.avatars.values()].filter((a) => a.isActive).length;
  const last = feed.at(-1)?.event;
  const modeLine = mode === "live" ? "CANLI" : mode === "replay" ? `GERÇEK KAYIT: ${replayTitle}` : "SENTETİK DEMO";
  const queue = lastState ? `Kuyruk: ${lastState.queue.queued} · Çalışan iş: ${lastState.queue.running}` : "Kuyruk: ?";
  world.setStatusScreen([
    `Ajan Ofisi · ${modeLine}`,
    `${queue} · Çalışan ajan: ${working}`,
    last ? `${nameOf(layout, last.role_id)}: ${last.summary}` : "Henüz olay yok",
    lastState && !lastState.worker.online && mode === "live" ? "Ajan süreci kapalı" : "",
  ]);
}

// ---- yönetmen komutlarını sahneye uygula ------------------------------------------------

let lastPanelRefresh = 0;
const PANEL_REFRESH_MS = 500;

function play(now: number): void {
  // Yürüyüş sürerken (ör. ajan masasına dönerken) paneller yarım saniyede bir yenilenir.
  const anyWalking = [...world.avatars.values()].some((a) => a.isWalking);
  if (anyWalking && now - lastPanelRefresh > PANEL_REFRESH_MS) {
    lastPanelRefresh = now;
    renderActive(world, (id) => selectRole(id));
    renderDepartments(world, (id) => world.focusDepartment(id));
  } else if (!anyWalking && lastPanelRefresh > 0) {
    lastPanelRefresh = 0;
    refreshPanels();
  }
  const command = director.next(now);
  if (!command) return;
  const { event } = command;
  feed.push({ event, playedAt: new Date() });
  if (feed.length > 200) feed = feed.slice(-200);
  if (command.kind === "status") {
    world.setStatus(command.roleId, command.status, event.summary, event.progress);
  } else if (command.kind === "handoff") {
    const path = planPath(layout, command.from, command.to);
    world.handoff(command.from, command.to, path, command.instant, () => {
      director.delivered(event.seq);
      refreshPanels();
    });
  }
  refreshPanels();
  updateStatusScreen();
}

// ---- modlar ------------------------------------------------------------------------------

function applySnapshot(state: OfficeState): void {
  world.resetAll();
  for (const agent of state.agents) {
    if (agent.status !== "idle") world.setStatus(agent.role_id, agent.status, agent.current_task, null);
  }
  liveLastSeq = Math.max(liveLastSeq, state.last_seq);
  director.reset(liveLastSeq);
}

async function enterLive(): Promise<void> {
  mode = "live";
  director = new Director(DEFAULT_DIRECTOR_OPTIONS);
  setWalkSpeedFactor(1);
  feed = [];
  renderMode("live");
  try {
    const state = await api.officeState();
    lastState = state;
    applySnapshot(state);
    const recent = await api.events(Math.max(0, state.last_seq - 15));
    feed = recent.events.map((event) => ({ event, playedAt: new Date() }));
  } catch {
    setConnectionBadge(false);
  }
  probe.lastSeq = Math.max(probe.lastSeq, liveLastSeq);
  refreshPanels();
  updateStatusScreen();
}

// Kayıt oynatma hızı (PB-52). Zaman damgaları her hızda olayın gerçek zamanıdır.
// Gerçek ekranda ölçüldü (releases/sprint-06/real_screen.json): 98 olaylık bir vaka 1×'te ~2,7 dk.
// 2× yürüyüşleri korur, hem beklemeleri hem yürümeyi hızlandırır (sunum için önerilen hız).
const REPLAY_SPEEDS: Record<string, { minGapMs: number; maxBacklog: number; walk: number }> = {
  "1": { minGapMs: REPLAY_GAP_MS, maxBacklog: 1000, walk: 1 }, // yürüyüşlerle, gerçekçi
  "2": { minGapMs: REPLAY_GAP_MS / 2, maxBacklog: 1000, walk: 2.5 }, // yürüyüşlerle, hızlı
  "4": { minGapMs: REPLAY_GAP_MS / 4, maxBacklog: 0, walk: 1 }, // yürüyüşler anlık
  anlik: { minGapMs: 0, maxBacklog: 0, walk: 1 }, // bütün kayıt hemen sonuç durumuna gelir
};
let replaySpeed = "1";

function applyReplaySpeed(): void {
  director.setOptions(REPLAY_SPEEDS[replaySpeed]);
  setWalkSpeedFactor(REPLAY_SPEEDS[replaySpeed].walk);
}

async function enterReplay(caseItem: Case): Promise<void> {
  mode = "replay";
  replayTitle = caseItem.title;
  director = new Director(REPLAY_SPEEDS[replaySpeed]);
  setWalkSpeedFactor(REPLAY_SPEEDS[replaySpeed].walk);
  feed = [];
  world.resetAll();
  renderMode("replay", caseItem.title);
  const page = await api.traceEvents(caseItem.id);
  // Kayıttaki olaylar özgün seq'leriyle oynatılır; yalnız görünüm modu "gerçek kayıt"tır.
  director.push(page.events.map((e) => ({ ...e, mode: "replay" as const })));
  refreshPanels();
  updateStatusScreen();
}

function enterSynthetic(): void {
  mode = "synthetic";
  director = new Director({ minGapMs: 650, maxBacklog: 1000 });
  setWalkSpeedFactor(1);
  feed = [];
  world.resetAll();
  renderMode("synthetic");
  director.push(buildSyntheticScenario(1));
  refreshPanels();
  updateStatusScreen();
}

// Otomatik tarayıcı testleri için salt-okunur durum (scripts/browser_reconnect_test.ps1).
const probe = { lastSeq: 0, received: 0, duplicates: 0, seen: new Set<number>() };
(window as unknown as { __adaptOffice: () => object }).__adaptOffice = () => ({
  lastSeq: probe.lastSeq, received: probe.received, duplicates: probe.duplicates, mode,
  badge: document.getElementById("connection-badge")?.textContent ?? "",
  working: [...world.avatars.values()].filter((a) => a.isActive).length,
});

function onLiveEvents(events: OfficeEvent[]): void {
  for (const event of events) {
    liveLastSeq = Math.max(liveLastSeq, event.seq);
    probe.received += 1;
    if (probe.seen.has(event.seq)) probe.duplicates += 1;
    probe.seen.add(event.seq);
    probe.lastSeq = liveLastSeq;
  }
  if (mode !== "live") return; // başka moddayken canlı olaylar sahneyi değiştirmez
  director.push(events.filter((e) => e.mode === "live"));
  renderFeed(layout, feed, director.backlog);
}

async function loadReplayOptions(preselect: string | null): Promise<void> {
  const select = byId<HTMLSelectElement>("replay-select");
  try {
    const cases = await api.cases();
    const playable = cases.filter((c) => c.status !== "created");
    select.replaceChildren(
      el("option", { text: playable.length ? "Kaydı oynatılacak vakayı seç…" : "Oynatılacak vaka yok", attrs: { value: "" } }),
      ...playable.map((c) => el("option", { text: `${c.title} · ${c.status_label}`, attrs: { value: c.id } })),
    );
    select.onchange = () => {
      const chosen = playable.find((c) => c.id === select.value);
      if (chosen) void enterReplay(chosen);
    };
    const wanted = playable.find((c) => c.id === preselect);
    if (wanted) {
      select.value = wanted.id;
      await enterReplay(wanted);
    }
  } catch {
    select.replaceChildren(el("option", { text: "Vaka listesi alınamadı", attrs: { value: "" } }));
  }
}

// ---- başlangıç ---------------------------------------------------------------------------

async function start(): Promise<void> {
  setConnectionBadge(null);
  const sideIcons: [IconName, string][] = [["activity", "ok"], ["user", ""], ["building", "violet"], ["rss", "teal"]];
  document.querySelectorAll(".sidebar .card > h2").forEach((h, i) => {
    const [name, tone] = sideIcons[i] ?? ["list", ""];
    decorateHeading(h, name, tone);
  });
  try {
    layout = await api.layout();
  } catch {
    setConnectionBadge(false);
    byId("office-canvas").replaceChildren(el("p", { className: "office-error", text: "Ofis yerleşimi yüklenemedi: sunucuya ulaşılamıyor. 'uv run adapt serve' açık mı?" }));
    return;
  }
  world = new OfficeWorld(byId("office-canvas"), layout, {
    onSelect: (id) => selectRole(id),
    onSelectDepartment: (id) => world.focusDepartment(id),
  });
  world.onFrame = (now) => play(now);

  byId("mode-live").addEventListener("click", () => void enterLive());
  byId("mode-synthetic").addEventListener("click", () => enterSynthetic());
  byId("reset-camera").addEventListener("click", () => world.focusDepartment(null));
  const workingButton = byId<HTMLButtonElement>("working-only");
  workingButton.addEventListener("click", () => {
    workingOnly = !workingOnly;
    workingButton.setAttribute("aria-pressed", String(workingOnly));
    world.setWorkingOnly(workingOnly);
  });
  // Görünüm: 3D (30 FPS) · düşük güç (12 FPS) · 2D görev panosu (3D çizimi tamamen durur).
  // Görünümü değiştirmek ajanların işini etkilemez; worker arka planda çalışmaya devam eder.
  const setView = (next: View) => {
    view = next;
    world.setEnabled(next !== "2d");
    world.setLowPower(next === "low");
    byId("task-board").hidden = next !== "2d";
    for (const button of document.querySelectorAll<HTMLButtonElement>("[data-view]")) {
      button.setAttribute("aria-pressed", String(button.dataset.view === next));
    }
    try { localStorage.setItem("adapt.view", next); } catch { /* tarayıcı izin vermezse önemli değil */ }
    refreshPanels();
  };
  for (const button of document.querySelectorAll<HTMLButtonElement>("[data-view]")) {
    button.addEventListener("click", () => setView(button.dataset.view as View));
  }
  const fpsBadge = byId("fps-badge");
  window.setInterval(() => {
    fpsBadge.textContent = view === "2d" ? "2D · 3D çizimi kapalı" : `${world.fps} FPS (sınır ${view === "low" ? 12 : 30})`;
    (window as unknown as { __adaptFps?: number }).__adaptFps = view === "2d" ? 0 : world.fps;
  }, 1000);

  const params = new URLSearchParams(window.location.hash.slice(1));
  const speedSelect = byId<HTMLSelectElement>("replay-speed");
  const wantedSpeed = params.get("hiz");
  if (wantedSpeed && wantedSpeed in REPLAY_SPEEDS) {
    replaySpeed = wantedSpeed;
    speedSelect.value = wantedSpeed;
  }
  speedSelect.addEventListener("change", () => {
    replaySpeed = speedSelect.value;
    if (mode === "replay") applyReplaySpeed();
  });
  let savedView: string | null = null;
  try { savedView = localStorage.getItem("adapt.view"); } catch { savedView = null; }
  const wantedView = params.get("gorunum") ?? savedView;
  if (wantedView === "2d" || wantedView === "low" || wantedView === "3d") setView(wantedView);
  await enterLive();
  liveFeed = new LiveFeed(liveLastSeq, {
    onEvents: onLiveEvents,
    onConnection: (connected, transport) => setConnectionBadge(connected, transport === "ws" ? "anlık akış · WebSocket" : transport === "sse" ? "anlık akış · SSE" : "yoklama"),
  });
  liveFeed.start();
  watchOfficeState((state) => {
    if (state) lastState = state;
    updateStatusScreen();
  });
  if (params.get("demo") === "sentetik") enterSynthetic();
  await loadReplayOptions(params.get("kayit"));
  const focus = params.get("departman");
  if (focus) world.focusDepartment(focus);
  const role = params.get("rol");
  if (role) selectRole(role);
}

void start();
