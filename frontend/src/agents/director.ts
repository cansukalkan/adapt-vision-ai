// Yönetmen: gelen olayları ofiste sırayla oynatılacak komutlara çevirir.
//
// Neden gerekli? Gerçek ajan adımları milisaniyeler içinde biter; ekrana aynı anda düşerse
// izleyici kimin ne yaptığını göremez. Yönetmen olayları **özgün sırasıyla** oynatır:
// - Her olay arasında en az `minGapMs` bekler.
// - Görev devri (handoff) bir yürüyüş animasyonudur; teslim tamamlanana kadar sonraki olaylar bekler.
//   Böylece alıcı ajan, dosya eline geçmeden "çalışıyor" görünmez.
// - Bekleyen olay sayısı `maxBacklog`'u aşarsa yürüyüşler anlık yapılır (görüntü gerçeğin çok
//   gerisinde kalmasın diye). Paneldeki zaman damgaları her zaman olayın gerçek zamanıdır.
//
// Yönetmen durum uydurmaz: her komut tek bir gerçek (veya etiketli sentetik/kayıt) olaydan gelir.

import type { OfficeEvent } from "../shared/types";

export type Command =
  | { kind: "status"; roleId: string; status: string; event: OfficeEvent }
  | { kind: "handoff"; from: string; to: string; instant: boolean; event: OfficeEvent }
  | { kind: "note"; event: OfficeEvent };

export interface DirectorOptions {
  minGapMs: number;
  maxBacklog: number;
}

export const DEFAULT_DIRECTOR_OPTIONS: DirectorOptions = { minGapMs: 450, maxBacklog: 25 };

export class Director {
  private queue: OfficeEvent[] = [];
  private lastSeq = 0;
  private nextAt = 0;
  private waitingFor: number | null = null;

  constructor(private options: DirectorOptions = DEFAULT_DIRECTOR_OPTIONS) {}

  /** Oynatma hızını değiştirir (kayıt oynatma: 1× / 4× / anında). Sıra ve olaylar değişmez. */
  setOptions(options: DirectorOptions): void {
    this.options = options;
    this.nextAt = 0;
  }

  /** Olayları kuyruğa ekler. Daha önce görülen (seq ≤ son seq) olaylar atlanır. */
  push(events: OfficeEvent[]): number {
    let added = 0;
    for (const event of [...events].sort((a, b) => a.seq - b.seq)) {
      if (event.seq <= this.lastSeq) continue;
      this.lastSeq = event.seq;
      this.queue.push(event);
      added += 1;
    }
    return added;
  }

  /** Şimdi oynatılacak komut varsa döndürür. */
  next(now: number): Command | null {
    if (this.waitingFor !== null || now < this.nextAt || this.queue.length === 0) return null;
    const event = this.queue.shift() as OfficeEvent;
    this.nextAt = now + this.options.minGapMs;
    if (event.event_type === "handoff" && event.role_id && event.target_role_id) {
      const instant = this.queue.length >= this.options.maxBacklog;
      if (!instant) this.waitingFor = event.seq;
      return { kind: "handoff", from: event.role_id, to: event.target_role_id, instant, event };
    }
    if (event.role_id && event.status) {
      return { kind: "status", roleId: event.role_id, status: event.status, event };
    }
    return { kind: "note", event };
  }

  /** Görev devri animasyonu teslim noktasına ulaşınca çağrılır. */
  delivered(seq: number): void {
    if (this.waitingFor === seq) this.waitingFor = null;
  }

  get backlog(): number {
    return this.queue.length;
  }

  get isWaiting(): boolean {
    return this.waitingFor !== null;
  }

  /** Mod değişince her şeyi sıfırlar. `afterSeq` verilirse eski olaylar bir daha oynatılmaz. */
  reset(afterSeq = 0): void {
    this.queue = [];
    this.lastSeq = afterSeq;
    this.nextAt = 0;
    this.waitingFor = null;
  }
}
