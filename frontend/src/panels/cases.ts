// Vaka panelleri: görüntü seçimi + vaka oluşturma, vaka listesi ve vaka ayrıntısı.

import type { Asset, Case } from "../types";
import { byId, describeAsset, el, formatTime } from "./dom";

export function renderAssetGrid(
  assets: Asset[],
  selectedAssetId: string | null,
  onSelect: (assetId: string) => void,
): void {
  const grid = byId("asset-grid");
  if (assets.length === 0) {
    grid.replaceChildren(
      el("p", {
        className: "empty",
        text: "Görüntü listesi yok. Sunucu kapalı olabilir ya da demo görüntüleri henüz kaydedilmemiş ('uv run adapt db seed').",
      }),
    );
    (byId("create-case") as HTMLButtonElement).disabled = true;
    return;
  }
  grid.replaceChildren(
    ...assets.map((asset) => {
      const label = describeAsset(asset);
      const option = el(
        "button",
        {
          className: "asset-option",
          attrs: {
            type: "button",
            role: "radio",
            "aria-checked": String(asset.id === selectedAssetId),
            "aria-label": label,
          },
        },
        el("img", { attrs: { src: asset.image_url, alt: "", loading: "lazy" } }),
        el("span", { text: label }),
      );
      option.addEventListener("click", () => onSelect(asset.id));
      return option;
    }),
  );
  (byId("create-case") as HTMLButtonElement).disabled = selectedAssetId === null;
}

export function renderCaseList(cases: Case[], onOpen: (caseId: string) => void): void {
  const list = byId("case-list");
  if (cases.length === 0) {
    list.replaceChildren(el("li", { className: "empty", text: "Henüz vaka yok. Yukarıdan bir görüntü seçip vaka oluştur." }));
    return;
  }
  list.replaceChildren(
    ...cases.map((item) => {
      const button = el(
        "button",
        { attrs: { type: "button" } },
        el("img", { attrs: { src: item.asset.image_url, alt: "", loading: "lazy" } }),
        el(
          "div",
          {},
          el("div", { className: "title", text: item.title }),
          el("div", { className: "meta", text: `${describeAsset(item.asset)} · ${formatTime(item.created_at)}` }),
          el("span", { className: "pill", text: item.status_label }),
        ),
      );
      button.addEventListener("click", () => onOpen(item.id));
      return el("li", {}, button);
    }),
  );
}

export function openCaseDialog(item: Case): void {
  const body = byId("case-dialog-body");
  const row = (label: string, value: string) => [el("dt", { text: label }), el("dd", { text: value })];
  body.replaceChildren(
    el(
      "div",
      { className: "case-detail" },
      el("h2", { text: item.title, attrs: { id: "case-dialog-title" } }),
      el("p", { className: "muted", text: `Vaka kimliği: ${item.id}` }),
      el("img", { attrs: { src: item.asset.image_url, alt: `İncelenen görüntü: ${describeAsset(item.asset)}` } }),
      el(
        "p",
        { className: "notice" },
        `Analiz sonucu: ${item.status_label}. `,
        "Görsel model (ısı haritası ve anomali skoru) Sprint 2'de eklenecek. Bu ekranda henüz hiçbir model çıktısı yok.",
      ),
      el(
        "dl",
        {},
        ...row("Durum", item.status_label),
        ...row("Oluşturulma", formatTime(item.created_at)),
        ...row("Görüntü", describeAsset(item.asset)),
        ...row("Boyut", `${item.asset.width} × ${item.asset.height} piksel`),
        ...row("Kaynak", "MVTec AD (CC BY-NC-SA 4.0)"),
        ...row("SHA-256", item.asset.sha256),
        ...row("Not", item.note ?? "—"),
      ),
      el("p", {
        className: "muted",
        text: "Veri setindeki kusurlu/normal etiketi yalnız demo bilgisidir; modelin vardığı bir sonuç değildir.",
      }),
    ),
  );
  (byId("case-dialog") as HTMLDialogElement).showModal();
}

export function setFormMessage(text: string, kind: "ok" | "error" | "" = ""): void {
  const message = byId("form-message");
  message.textContent = text;
  message.className = `form-message ${kind}`;
}
