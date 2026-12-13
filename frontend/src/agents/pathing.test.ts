import { describe, expect, it } from "vitest";

import layoutJson from "../../../configs/office/layout.json";
import type { Layout, Point } from "../shared/types";
import { planPath, spotOf } from "./pathing";
import { TEST_LAYOUT } from "./testLayout";

const LAYOUT = layoutJson as unknown as Layout;
const DESK_HALF = { x: 0.85, z: 0.43 };

/** İki nokta arasındaki doğru parçası bir masa dikdörtgenini kesiyor mu? (örnekleme ile) */
function crossesDesk(p: Point, q: Point, desk: Point): boolean {
  for (let t = 0; t <= 1; t += 0.02) {
    const x = p.x + (q.x - p.x) * t;
    const z = p.z + (q.z - p.z) * t;
    if (Math.abs(x - desk.x) < DESK_HALF.x && Math.abs(z - desk.z) < DESK_HALF.z) return true;
  }
  return false;
}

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
  it("farklı departmanlar arasında ana koridordan geçer", () => {
    const path = planPath(TEST_LAYOUT, "supervisor", "validator");
    expect(path.filter((p) => p.z === TEST_LAYOUT.corridor_z)).toHaveLength(2);
    expect(path[0]).toEqual(spotOf(TEST_LAYOUT, "supervisor").seat);
    expect(path.at(-1)).toEqual(spotOf(TEST_LAYOUT, "validator").visitor);
  });

  it("aynı departmandaki iki masa arasında ana koridora çıkmaz", () => {
    const path = planPath(TEST_LAYOUT, "vision_analyst", "failure_analyst");
    expect(path.some((p) => p.z === TEST_LAYOUT.corridor_z)).toBe(false);
    expect(path.at(-1)).toEqual(spotOf(TEST_LAYOUT, "failure_analyst").visitor);
  });

  it("art arda tekrar eden nokta üretmez", () => {
    const path = planPath(TEST_LAYOUT, "supervisor", "vision_analyst");
    for (let i = 1; i < path.length; i += 1) expect(path[i]).not.toEqual(path[i - 1]);
  });

  it("gerçek 28 ajanlık yerleşimde hiçbir yol başka bir masanın üstünden geçmez", () => {
    const roles = [...LAYOUT.agents.map((a) => a.role_id), ...LAYOUT.stations.map((s) => s.role_id)];
    expect(LAYOUT.agents).toHaveLength(28);
    for (const from of roles) {
      for (const to of roles) {
        if (from === to) continue;
        const path = planPath(LAYOUT, from, to);
        for (const agent of LAYOUT.agents) {
          if (agent.role_id === from || agent.role_id === to) continue;
          for (let i = 1; i < path.length; i += 1) {
            if (crossesDesk(path[i - 1], path[i], agent.desk)) {
              throw new Error(`${from} → ${to} yolu ${agent.role_id} masasından geçiyor`);
            }
          }
        }
      }
    }
  });
});
