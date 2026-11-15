// Ofis uygulamasının giriş noktası: durumu tutar, backend'i düzenli yoklar ve ekranı günceller.
//
// Akış: açılışta anlık görüntü (rol durumları, görüntüler, vakalar) alınır; sonra her 2 saniyede
// "after_seq" imleciyle yalnız yeni olaylar istenir. Bağlantı koparsa rozet "BAĞLANTI YOK" olur,
// avatarlar soluklaşır ve son bilinen durum gösterilir. Bağlantı dönünce anlık görüntü yenilenir.

import "./style.css";

import { ApiError, api } from "./api";
import { applyEvents, emptyEventState, type EventState } from "./events/store";
import { OfficeScene } from "./office/scene";
import { openCaseDialog, renderAssetGrid, renderCaseList, setFormMessage } from "./panels/cases";
import { byId, formatTime } from "./panels/dom";
import { renderEventList } from "./panels/events";
import { renderRoleDetail, renderRoleList } from "./panels/roles";
import type { Asset, Case, RoleState } from "./types";

const POLL_INTERVAL_MS = 2000;
const RECENT_EVENTS_ON_START = 20;

interface AppState {
  connected: boolean | null; // null = henüz bilinmiyor
  lastContact: string | null;
  roles: RoleState[];
  assets: Asset[];
  cases: Case[];
  events: EventState;
  selectedRoleId: string | null;
  selectedAssetId: string | null;
  pendingKey: string | null; // aynı form gönderimi tekrarlanırsa aynı istek anahtarı kullanılır
  show3d: boolean;
}

const state: AppState = {
  connected: null,
  lastContact: null,
  roles: [],
  assets: [],
  cases: [],
  events: emptyEventState(),
  selectedRoleId: null,
  selectedAssetId: null,
  pendingKey: null,
  show3d: true,
};

const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
const office = new OfficeScene({
  container: byId("office-canvas"),
  reducedMotion,
  onSelectRole: (roleId) => selectRole(roleId),
});

// ---- ekranı çiz ---------------------------------------------------------------------------

function renderModeBadge(): void {
  const badge = byId("mode-badge");
  if (state.connected === null) {
    badge.className = "mode-badge mode-connecting";
    badge.textContent = "Bağlanıyor…";
  } else if (state.connected) {
    badge.className = "mode-badge mode-live";
    badge.textContent = `CANLI · gerçek backend verisi · ${state.lastContact ?? ""}`;
  } else {
    badge.className = "mode-badge mode-offline";
    badge.textContent = "BAĞLANTI YOK · son bilinen durum gösteriliyor";
  }
}

function renderRoles(): void {
  const connected = state.connected === true;
  office.setRoles(state.roles, connected, state.selectedRoleId);
  renderRoleList(state.roles, state.selectedRoleId, connected, selectRole);
  renderRoleDetail(state.roles.find((r) => r.role_id === state.selectedRoleId), connected);
}

function renderCases(): void {
  renderCaseList(state.cases, openCase);
  const waiting = state.cases.filter((c) => c.status === "created" || c.status === "queued").length;
  office.updateBoard(state.cases.length, waiting);
}

function renderAll(): void {
  renderModeBadge();
  renderRoles();
  renderAssetGrid(state.assets, state.selectedAssetId, selectAsset);
  renderCases();
  renderEventList(state.events.events);
}

// ---- kullanıcı eylemleri ------------------------------------------------------------------

function selectRole(roleId: string): void {
  state.selectedRoleId = roleId;
  renderRoles();
}

function selectAsset(assetId: string): void {
  state.selectedAssetId = assetId;
  state.pendingKey = null;
  renderAssetGrid(state.assets, state.selectedAssetId, selectAsset);
}

function openCase(caseId: string): void {
  const item = state.cases.find((c) => c.id === caseId);
  if (item) openCaseDialog(item);
}

byId<HTMLFormElement>("new-case-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  if (!state.selectedAssetId) return;
  const button = byId<HTMLButtonElement>("create-case");
  const titleInput = byId<HTMLInputElement>("case-title");
  state.pendingKey ??= crypto.randomUUID();
  button.disabled = true;
  setFormMessage("Kaydediliyor…");
  try {
    const created = await api.createCase({
      asset_id: state.selectedAssetId,
      title: titleInput.value.trim() || undefined,
      idempotency_key: state.pendingKey,
    });
    state.pendingKey = null;
    titleInput.value = "";
    setFormMessage(`Vaka kaydedildi: ${created.title}`, "ok");
    await refreshCases();
    await pollEvents();
  } catch (error) {
    // Anahtar korunur: kullanıcı tekrar denerse aynı vaka iki kez oluşmaz.
    setFormMessage(error instanceof ApiError ? error.message : "Beklenmeyen hata", "error");
  } finally {
    button.disabled = state.selectedAssetId === null;
  }
});

byId("reset-camera").addEventListener("click", () => office.resetCamera());
byId("toggle-3d").addEventListener("click", () => {
  state.show3d = !state.show3d;
  office.setEnabled(state.show3d);
  const toggle = byId("toggle-3d");
  toggle.textContent = state.show3d ? "3D görünümü kapat" : "3D görünümü aç";
  toggle.setAttribute("aria-pressed", String(state.show3d));
  byId("office-off-note").hidden = state.show3d;
});

// ---- backend ile eşitleme -----------------------------------------------------------------

function markContact(ok: boolean): void {
  const wasConnected = state.connected;
  state.connected = ok;
  if (ok) state.lastContact = formatTime(new Date().toISOString());
  if (wasConnected !== ok) renderRoles();
  renderModeBadge();
}

async function refreshCases(): Promise<void> {
  state.cases = await api.cases();
  renderCases();
}

async function loadSnapshot(): Promise<void> {
  const [office, assets, cases] = await Promise.all([api.officeState(), api.assets(), api.cases()]);
  state.roles = office.roles;
  state.assets = assets;
  state.cases = cases;
  state.selectedRoleId ??= office.roles[0]?.role_id ?? null;
  if (state.events.lastSeq === 0) {
    state.events = { ...state.events, lastSeq: Math.max(0, office.last_seq - RECENT_EVENTS_ON_START) };
  }
  renderAll();
}

async function pollEvents(): Promise<void> {
  const page = await api.events(state.events.lastSeq);
  const { state: next, added } = applyEvents(state.events, page.events, page.last_seq);
  state.events = next;
  if (added.length > 0) {
    renderEventList(state.events.events);
    if (added.some((e) => e.role_id !== null)) {
      state.roles = (await api.officeState()).roles;
      renderRoles();
    }
    if (added.some((e) => e.event_type.startsWith("case_"))) await refreshCases();
  }
  if (next.hasMore) await pollEvents();
}

async function tick(): Promise<void> {
  try {
    if (state.connected !== true) await loadSnapshot();
    await pollEvents();
    markContact(true);
  } catch {
    markContact(false);
  } finally {
    window.setTimeout(() => void tick(), POLL_INTERVAL_MS);
  }
}

// Paylaşılabilir bağlantılar: #rol=<rol_id> rolü seçer, #vaka=<vaka_id> vaka ayrıntısını açar.
function applyLocationHash(): void {
  const params = new URLSearchParams(window.location.hash.slice(1));
  const roleId = params.get("rol");
  if (roleId && state.roles.some((r) => r.role_id === roleId)) selectRole(roleId);
  const caseId = params.get("vaka");
  if (caseId) openCase(caseId);
}
window.addEventListener("hashchange", applyLocationHash);

renderAll();
void tick().then(applyLocationHash);
