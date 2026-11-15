// Canlı olay akışı istemcisi.
//
// Önce Server-Sent Events (/api/office/stream) kullanılır: olay veri tabanına yazıldığı anda gelir.
// Bağlantı koparsa tarayıcı 2 saniyede bir yeniden bağlanır ve "Last-Event-ID" ile son olaydan
// devam eder. SSE uzun süre açılamazsa 2 saniyelik yoklamaya (/api/office/events) geçilir.

import { api } from "./api";
import type { OfficeEvent } from "./types";

const FALLBACK_AFTER_MS = 6000;
const POLL_MS = 2000;

export interface FeedHandlers {
  onEvents: (events: OfficeEvent[]) => void;
  onConnection: (connected: boolean, transport: "sse" | "poll") => void;
}

export class LiveFeed {
  private source: EventSource | null = null;
  private lastSeq: number;
  private pollTimer = 0;
  private fallbackTimer = 0;
  private stopped = false;

  constructor(afterSeq: number, private readonly handlers: FeedHandlers) {
    this.lastSeq = afterSeq;
  }

  start(): void {
    this.stopped = false;
    this.openSse();
  }

  stop(): void {
    this.stopped = true;
    this.source?.close();
    this.source = null;
    window.clearTimeout(this.pollTimer);
    window.clearTimeout(this.fallbackTimer);
  }

  private openSse(): void {
    // "?yoklama=1": SSE yerine yalnız yoklama (ekran görüntüsü araçları açık kalan akışı bekler).
    const pollOnly = new URLSearchParams(window.location.search).has("yoklama");
    if (typeof EventSource === "undefined" || pollOnly) {
      if (pollOnly) {
        this.pollTimer = window.setTimeout(() => void this.pollLoop(), POLL_MS);
        return;
      }
      this.poll();
      return;
    }
    const source = new EventSource(`/api/office/stream?after_seq=${this.lastSeq}`);
    this.source = source;
    source.onopen = () => {
      window.clearTimeout(this.fallbackTimer);
      window.clearTimeout(this.pollTimer);
      this.handlers.onConnection(true, "sse");
    };
    source.addEventListener("office", (message) => {
      const event = JSON.parse((message as MessageEvent<string>).data) as OfficeEvent;
      this.lastSeq = Math.max(this.lastSeq, event.seq);
      this.handlers.onEvents([event]);
    });
    source.onerror = () => {
      this.handlers.onConnection(false, "sse");
      window.clearTimeout(this.fallbackTimer);
      this.fallbackTimer = window.setTimeout(() => {
        if (this.stopped || source.readyState === EventSource.OPEN) return;
        source.close();
        this.poll();
      }, FALLBACK_AFTER_MS);
    };
  }

  /** Yalnız yoklama modu: SSE'ye hiç geçmeden 2 saniyede bir yeni olayları ister. */
  private async pollLoop(): Promise<void> {
    if (this.stopped) return;
    try {
      const page = await api.events(this.lastSeq);
      if (page.events.length) {
        this.lastSeq = Math.max(this.lastSeq, ...page.events.map((e) => e.seq));
        this.handlers.onEvents(page.events);
      }
      this.handlers.onConnection(true, "poll");
    } catch {
      this.handlers.onConnection(false, "poll");
    }
    this.pollTimer = window.setTimeout(() => void this.pollLoop(), POLL_MS);
  }

  private async poll(): Promise<void> {
    if (this.stopped) return;
    try {
      const page = await api.events(this.lastSeq);
      if (page.events.length) {
        this.lastSeq = Math.max(this.lastSeq, ...page.events.map((e) => e.seq));
        this.handlers.onEvents(page.events);
      }
      this.handlers.onConnection(true, "poll");
      // Sunucu döndüyse yeniden anlık akışa geçmeyi dene.
      this.openSse();
      return;
    } catch {
      this.handlers.onConnection(false, "poll");
    }
    this.pollTimer = window.setTimeout(() => void this.poll(), POLL_MS);
  }
}
