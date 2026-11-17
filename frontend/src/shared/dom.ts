// Küçük DOM yardımcıları. Kullanıcıdan/sunucudan gelen her metin textContent ile yazılır
// (HTML olarak yorumlanmaz), böylece sayfaya istenmeyen kod sızamaz.

import { categoryName, defectName } from "./labels";

export function el<K extends keyof HTMLElementTagNameMap>(
  tag: K,
  props: { className?: string; text?: string; attrs?: Record<string, string> } = {},
  ...children: (Node | string)[]
): HTMLElementTagNameMap[K] {
  const node = document.createElement(tag);
  if (props.className) node.className = props.className;
  if (props.text !== undefined) node.textContent = props.text;
  for (const [key, value] of Object.entries(props.attrs ?? {})) node.setAttribute(key, value);
  for (const child of children) node.append(child);
  return node;
}

export function byId<T extends HTMLElement = HTMLElement>(id: string): T {
  const node = document.getElementById(id);
  if (!node) throw new Error(`Sayfada #${id} bulunamadı`);
  return node as T;
}

export function formatTime(iso: string): string {
  return new Date(iso).toLocaleString("tr-TR", {
    day: "2-digit", month: "2-digit", hour: "2-digit", minute: "2-digit", second: "2-digit",
  });
}

export function describeAsset(asset: { category: string | null; is_anomaly: boolean | null; defect_type: string | null }): string {
  const category = categoryName(asset.category);
  if (asset.is_anomaly === false) return `${category} · sağlam`;
  return `${category} · kusurlu: ${defectName(asset.defect_type)}`;
}
