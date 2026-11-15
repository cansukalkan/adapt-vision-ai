import { readFileSync } from "node:fs";
import { describe, expect, it } from "vitest";

import type { Layout } from "../shared/types";
import { SYNTHETIC_TRACE, buildSyntheticScenario } from "./synthetic";

const layout = JSON.parse(
  readFileSync(new URL("../../../configs/office/layout.json", import.meta.url), "utf-8"),
) as Layout;

describe("sentetik demo senaryosu", () => {
  const events = buildSyntheticScenario(1);

  it("her olay sentetik olarak işaretlidir ve gerçek vakaya bağlı değildir", () => {
    expect(events.every((e) => e.mode === "synthetic" && e.trace_id === SYNTHETIC_TRACE)).toBe(true);
  });

  it("yerleşimdeki bütün ajanları ve istasyonları çalıştırır", () => {
    const roles = new Set(events.flatMap((e) => [e.role_id, e.target_role_id]).filter(Boolean));
    const expected = [...layout.agents.map((a) => a.role_id), ...layout.stations.map((s) => s.role_id)];
    for (const role of expected) expect(roles.has(role)).toBe(true);
  });

  it("görev devri alan rol, sonrasında kendi işini gerçekten yapar", () => {
    events.forEach((event, index) => {
      if (event.event_type !== "handoff") return;
      const later = events.slice(index + 1);
      expect(later.some((e) => e.role_id === event.target_role_id && e.status)).toBe(true);
    });
  });

  it("seq numaraları artan sıradadır", () => {
    const seqs = events.map((e) => e.seq);
    expect(seqs).toEqual([...seqs].sort((a, b) => a - b));
  });
});
