import { describe, expect, it } from "vitest";

import { bestSoFar, yDomain } from "./curve";

const c = (step_index: number, decision: string, auroc: number | null, wall_seconds: number) => ({
  step_index, label: `a${step_index}`, decision, auroc, wall_seconds,
});

describe("bestSoFar", () => {
  it("only accepted candidates raise the curve; cost accumulates for every candidate", () => {
    const points = bestSoFar(0.8, [c(1, "rejected", 0.9, 5), c(0, "accepted", 0.85, 10),
      c(2, "accepted", 0.88, 2.5)]);
    expect(points.map((p) => p.x)).toEqual([0, 10, 15, 17.5]);
    expect(points.map((p) => p.best)).toEqual([0.8, 0.85, 0.85, 0.88]);
    expect(points[0].candidate).toBeNull();
  });

  it("failed candidates without a score keep the incumbent", () => {
    expect(bestSoFar(0.7, [c(0, "failed", null, 3)]).at(-1)?.best).toBe(0.7);
  });
});

describe("yDomain", () => {
  it("covers baseline and every candidate score with padding", () => {
    const [lo, hi] = yDomain(bestSoFar(0.81, [c(0, "rejected", 0.775, 1), c(1, "accepted", 0.9, 1)]));
    expect(lo).toBeLessThanOrEqual(0.765);
    expect(hi).toBeGreaterThanOrEqual(0.91);
    expect(hi).toBeLessThanOrEqual(1);
  });
});
