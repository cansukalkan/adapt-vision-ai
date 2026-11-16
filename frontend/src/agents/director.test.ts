import { describe, expect, it } from "vitest";

import type { OfficeEvent } from "../shared/types";
import { Director } from "./director";

function ev(seq: number, over: Partial<OfficeEvent> = {}): OfficeEvent {
  return {
    seq, event_id: `evt_${seq}`, schema_version: "1.0", trace_id: "case_x", session_id: null,
    run_id: null, task_id: null, role_id: "supervisor", target_role_id: null,
    event_type: "tool_started", status: "running", occurred_at: "2026-11-15T09:00:00Z",
    summary: `olay ${seq}`, progress: null, artifact_refs: [], cost_delta: null, error_code: null,
    mode: "live", ...over,
  };
}

const handoff = (seq: number) =>
  ev(seq, { event_type: "handoff", role_id: "supervisor", target_role_id: "validator", status: null });

describe("Director", () => {
  it("olayları sırayla ve aralarında en az minGap bırakarak verir", () => {
    const director = new Director({ minGapMs: 100, maxBacklog: 10 });
    director.push([ev(2), ev(1)]);
    expect(director.next(0)?.event.seq).toBe(1);
    expect(director.next(50)).toBeNull();
    expect(director.next(100)?.event.seq).toBe(2);
  });

  it("görev devri teslim edilene kadar sonraki olayları bekletir", () => {
    const director = new Director({ minGapMs: 0, maxBacklog: 10 });
    director.push([handoff(1), ev(2, { role_id: "validator" })]);
    const first = director.next(0);
    expect(first).toMatchObject({ kind: "handoff", from: "supervisor", to: "validator", instant: false });
    expect(director.next(1000)).toBeNull();
    director.delivered(1);
    expect(director.next(1000)).toMatchObject({ kind: "status", roleId: "validator", status: "running" });
  });

  it("tekrar gelen ve eski olayları atlar", () => {
    const director = new Director({ minGapMs: 0, maxBacklog: 10 });
    expect(director.push([ev(1), ev(2)])).toBe(2);
    expect(director.push([ev(2), ev(1)])).toBe(0);
    expect(director.backlog).toBe(2);
  });

  it("birikme çok artarsa yürüyüşleri anlık yapar", () => {
    const director = new Director({ minGapMs: 0, maxBacklog: 2 });
    director.push([handoff(1), ev(2), ev(3), ev(4)]);
    const command = director.next(0);
    expect(command).toMatchObject({ kind: "handoff", instant: true });
    expect(director.isWaiting).toBe(false);
  });

  it("rolü olmayan olayları not olarak verir", () => {
    const director = new Director({ minGapMs: 0, maxBacklog: 10 });
    director.push([ev(1, { role_id: null, event_type: "case_created" })]);
    expect(director.next(0)).toMatchObject({ kind: "note" });
  });

  it("sıfırlanınca verilen seq'e kadar olanları bir daha oynatmaz", () => {
    const director = new Director({ minGapMs: 0, maxBacklog: 10 });
    director.push([ev(1), ev(2)]);
    director.reset(5);
    expect(director.push([ev(4), ev(6)])).toBe(1);
    expect(director.next(0)?.event.seq).toBe(6);
  });
});


describe("oynatma hızı", () => {
  it("anında modda bütün olaylar beklemeden ve yürüyüşsüz oynatılır, sıra değişmez", () => {
    const director = new Director({ minGapMs: 650, maxBacklog: 1000 });
    director.push([
      ev(1, { event_type: "handoff", role_id: "a", target_role_id: "b" }),
      ev(2, { event_type: "tool_started", role_id: "b", status: "running" }),
      ev(3, { event_type: "handoff", role_id: "b", target_role_id: "c" }),
    ]);
    director.setOptions({ minGapMs: 0, maxBacklog: 0 });
    const commands = [director.next(0), director.next(0), director.next(0)];
    expect(commands.map((c) => c?.event.seq)).toEqual([1, 2, 3]);
    expect(commands.filter((c) => c?.kind === "handoff").every((c) => c?.kind === "handoff" && c.instant)).toBe(true);
    expect(director.isWaiting).toBe(false);
  });
});
