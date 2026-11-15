// Rol paneli: 2D erişilebilir rol listesi (3D'nin yerine de geçer) ve seçili rolün ayrıntısı.

import { ROLE_STATUS_LABELS, type RoleState } from "../types";
import { byId, el } from "./dom";

export function renderRoleList(
  roles: RoleState[],
  selectedRoleId: string | null,
  connected: boolean,
  onSelect: (roleId: string) => void,
): void {
  const list = byId("role-list");
  if (roles.length === 0) {
    const text = connected
      ? "Roller yükleniyor…"
      : "Sunucuya ulaşılamadığı için roller yüklenemedi. 'uv run adapt serve' açık mı?";
    list.replaceChildren(el("li", { className: "empty", text }));
    return;
  }
  list.replaceChildren(
    ...roles.map((role) => {
      const status = connected ? (ROLE_STATUS_LABELS[role.status] ?? role.status) : "Bağlantı yok";
      const button = el(
        "button",
        { attrs: { type: "button", "aria-pressed": String(role.role_id === selectedRoleId) } },
        el("span", { className: "dot", attrs: { style: `background:${role.color}`, "aria-hidden": "true" } }),
        el("span", { className: "name", text: role.display_name }),
        el("span", { className: `status status-${connected ? role.status : "offline"}`, text: status }),
      );
      button.addEventListener("click", () => onSelect(role.role_id));
      return el("li", {}, button);
    }),
  );
}

export function renderRoleDetail(role: RoleState | undefined, connected: boolean): void {
  const box = byId("role-detail");
  if (!role) {
    box.replaceChildren(el("p", { className: "muted", text: "Ayrıntı görmek için bir rol seç." }));
    return;
  }
  const statusText = connected ? (ROLE_STATUS_LABELS[role.status] ?? role.status) : "Bağlantı yok (son bilinen durum)";
  box.replaceChildren(
    el("p", {}, el("strong", { text: role.display_name })),
    el("p", { text: role.description }),
    el("p", { text: `Durum: ${statusText}` }),
    el("p", { text: `Şu anki görev: ${role.current_task ?? "Yok"}` }),
    el("p", { className: "muted", text: `Temsil ettiği backend rolleri: ${role.backend_roles.join(", ")}` }),
    el("p", {
      className: "muted",
      text: "Sprint 1: Ajanlar henüz çalışmıyor; bu yüzden roller \"Boşta\" görünür. Gerçek ajan görevleri Sprint 4'te bağlanacak.",
    }),
  );
}
