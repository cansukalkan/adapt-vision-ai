// Olay deposu: backend'den gelen olayları sırayla ve tekrarsız biriktirir.
//
// Kurallar (needs §28.3):
// - Backend yetkilidir; arayüz durum uydurmaz.
// - Aynı olay iki kez gelirse yok sayılır: seq'i zaten işlenmiş son seq'ten büyük olmayan
//   her olay (tekrar ya da sırası geride kalmış eski olay) atlanır.
// - Sunucu daha ileri bir seq bildiriyorsa (sayfa dolu geldiyse) devamı istenir.
//
// Not: seq numaralarında boşluk olabilir (geri alınan transaction'lar numara tüketir);
// bu yüzden "boşluk = kayıp olay" sayılmaz. Eksik veri, sunucunun bildirdiği last_seq ile anlaşılır.

import type { OfficeEvent } from "../types";

export const MAX_KEPT_EVENTS = 50;

export interface EventState {
  lastSeq: number;
  events: OfficeEvent[]; // en yeni sonda, en fazla MAX_KEPT_EVENTS
  hasMore: boolean;
}

export function emptyEventState(): EventState {
  return { lastSeq: 0, events: [], hasMore: false };
}

export function applyEvents(
  state: EventState,
  incoming: OfficeEvent[],
  serverLastSeq: number,
): { state: EventState; added: OfficeEvent[] } {
  const added: OfficeEvent[] = [];
  let lastSeq = state.lastSeq;
  for (const event of [...incoming].sort((a, b) => a.seq - b.seq)) {
    if (event.seq <= lastSeq) continue;
    lastSeq = event.seq;
    added.push(event);
  }
  const events = [...state.events, ...added].slice(-MAX_KEPT_EVENTS);
  return { state: { lastSeq, events, hasMore: serverLastSeq > lastSeq }, added };
}
