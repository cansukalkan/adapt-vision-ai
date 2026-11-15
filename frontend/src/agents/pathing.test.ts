import { describe, expect, it } from "vitest";

import { planPath, spotOf } from "./pathing";
import { TEST_LAYOUT } from "./testLayout";

describe("spotOf", () => {
  it("koridora bakan masada ajan arkada, ziyaretçi önde durur", () => {
    const back = spotOf(TEST_LAYOUT, "supervisor");
    expect(back.seat.z).toBeLessThan(-6.4);
    expect(back.visitor.z).toBeGreaterThan(-6.4);
    const front = spotOf(TEST_LAYOUT, "validator");
    expect(front.seat.z).toBeGreaterThan(6.0);
    expect(front.visitor.z).toBeLessThan(6.0);
  });

  it("istasyonun ziyaret noktası koridor tarafındadır", () => {
    const desk = spotOf(TEST_LAYOUT, "human_review");
    expect(desk.visitor.z).toBeLessThan(6.6);
    expect(desk.isStation).toBe(true);
  });

  it("bilinmeyen rol için hata verir", () => {
    expect(() => spotOf(TEST_LAYOUT, "yok")).toThrow();
  });
});

describe("planPath", () => {
  it("farklı departmanlar arasında koridordan geçer", () => {
    const path = planPath(TEST_LAYOUT, "supervisor", "validator");
    const corridor = path.filter((p) => p.z === TEST_LAYOUT.corridor_z);
    expect(corridor).toHaveLength(2);
    expect(path[0]).toEqual(spotOf(TEST_LAYOUT, "supervisor").seat);
    expect(path.at(-1)).toEqual(spotOf(TEST_LAYOUT, "validator").visitor);
  });

  it("aynı departmandaki iki masa arasında koridora çıkmaz", () => {
    const path = planPath(TEST_LAYOUT, "vision_analyst", "failure_analyst");
    expect(path.some((p) => p.z === TEST_LAYOUT.corridor_z)).toBe(false);
    expect(path.at(-1)).toEqual(spotOf(TEST_LAYOUT, "failure_analyst").visitor);
  });

  it("art arda tekrar eden nokta üretmez", () => {
    const path = planPath(TEST_LAYOUT, "supervisor", "vision_analyst");
    for (let i = 1; i < path.length; i += 1) {
      expect(path[i]).not.toEqual(path[i - 1]);
    }
  });
});
