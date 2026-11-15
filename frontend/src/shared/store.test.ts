import { describe, expect, it } from "vitest";

import type { OfficeEvent } from "./types";
import { MAX_KEPT_EVENTS, applyEvents, emptyEventState } from "./store";

function ev(seq: number, id = `evt_${seq}`): OfficeEvent {
  return {
    seq,
    event_id: id,
    schema_version: "1.0",
    trace_id: "case_x",
    session_id: null,
    run_id: null,
    task_id: null,
    role_id: null,
    target_role_id: null,
    event_type: "case_created",
    status: "created",
    occurred_at: "2026-11-15T09:00:00Z",
    summary: `olay ${seq}`,
    progress: null,
    artifact_refs: [],
    cost_delta: null,
    error_code: null,
    mode: "live",
  };
}

describe("applyEvents", () => {
  it("olayları seq sırasına koyar ve imleci ilerletir", () => {
    const { state, added } = applyEvents(emptyEventState(), [ev(2), ev(1)], 2);
    expect(added.map((e) => e.seq)).toEqual([1, 2]);
    expect(state.lastSeq).toBe(2);
    expect(state.hasMore).toBe(false);
  });

  it("aynı olay tekrar gelirse yok sayar", () => {
    const first = applyEvents(emptyEventState(), [ev(1)], 1).state;
    const { state, added } = applyEvents(first, [ev(1), ev(1)], 1);
    expect(added).toEqual([]);
    expect(state.events).toHaveLength(1);
  });

  it("sırası geride kalmış eski olay durumu ezmez", () => {
    const first = applyEvents(emptyEventState(), [ev(5)], 5).state;
    const { state, added } = applyEvents(first, [ev(3, "evt_gec")], 5);
    expect(added).toEqual([]);
    expect(state.lastSeq).toBe(5);
  });

  it("geri alınmış transaction'ların bıraktığı seq boşluğunu kayıp saymaz", () => {
    const { state } = applyEvents(emptyEventState(), [ev(1), ev(4)], 4);
    expect(state.lastSeq).toBe(4);
    expect(state.hasMore).toBe(false);
  });

  it("sunucu daha ileri bir seq bildiriyorsa devamını ister", () => {
    const { state } = applyEvents(emptyEventState(), [ev(1), ev(2)], 9);
    expect(state.hasMore).toBe(true);
  });

  it("yalnız son olayları tutar", () => {
    const many = Array.from({ length: MAX_KEPT_EVENTS + 10 }, (_, i) => ev(i + 1));
    const { state } = applyEvents(emptyEventState(), many, many.length);
    expect(state.events).toHaveLength(MAX_KEPT_EVENTS);
    expect(state.events.at(-1)?.seq).toBe(many.length);
  });
});
