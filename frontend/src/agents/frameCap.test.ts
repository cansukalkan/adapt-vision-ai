import { describe, expect, it } from "vitest";
import { nextFrame } from "./frameCap";

/** 60 Hz ekranı ±0,4 ms sapmayla taklit eder ve 1 sn'de kaç kare çizildiğini sayar. */
function simulate(rule: (now: number, last: number) => number | null, seconds = 5): number {
  let last = 0;
  let frames = 0;
  let seed = 7;
  for (let i = 1; i <= 60 * seconds; i += 1) {
    seed = (seed * 1103515245 + 12345) % 2 ** 31;
    const jitter = ((seed / 2 ** 31) - 0.5) * 0.8;
    const now = i * (1000 / 60) + jitter;
    const next = rule(now, last);
    if (next !== null) { last = next; frames += 1; }
  }
  return frames / seconds;
}

describe("30 FPS sınırı (AC-28)", () => {
  const frameMs = 1000 / 30;

  it("eski kural 60 Hz ekranda 30'un belirgin altında kalır", () => {
    const old = (now: number, last: number) => (now - last < frameMs ? null : now);
    expect(simulate(old)).toBeLessThan(27);
  });

  it("yeni kural tavana oturur ama aşmaz", () => {
    const fps = simulate((now, last) => nextFrame(now, last, frameMs));
    expect(fps).toBeGreaterThanOrEqual(29.5);
    expect(fps).toBeLessThanOrEqual(30.5);
  });

  it("düşük güç profilinde (12 FPS) de tavana oturur", () => {
    const fps = simulate((now, last) => nextFrame(now, last, 1000 / 12));
    expect(fps).toBeGreaterThanOrEqual(11.5);
    expect(fps).toBeLessThanOrEqual(12.5);
  });

  it("uzun duraklamadan sonra borç taşımaz (art arda kare patlaması yok)", () => {
    expect(nextFrame(10_000, 1_000, frameMs)).toBe(10_000);
  });
});
