// Ofiste yürüme yolları (DEC-006: departman başına iki sıra masa). Ayrıntı planPath'te.

import type { AgentDef, Layout, Point, StationDef } from "../shared/types";

export const SEAT_OFFSET = 0.85; // masanın arkası (ajanın durduğu yer)
export const VISITOR_OFFSET = 1.05; // masanın önü (ziyaretçinin durduğu yer)
export const SIDE_OFFSET = 1.3; // masanın yanından geçiş

export interface Spot {
  seat: Point;
  visitor: Point;
  entrance: Point;
  departmentId: string | null;
  isStation: boolean;
}

function facingSign(agent: AgentDef): number {
  return agent.facing === "+z" ? 1 : -1;
}

export function spotOf(layout: Layout, roleId: string): Spot {
  const agent = layout.agents.find((a) => a.role_id === roleId);
  if (agent) {
    const f = facingSign(agent);
    const department = layout.departments.find((d) => d.department_id === agent.department_id);
    return {
      seat: { x: agent.desk.x, z: agent.desk.z - f * SEAT_OFFSET },
      visitor: { x: agent.desk.x, z: agent.desk.z + f * VISITOR_OFFSET },
      entrance: department ? department.entrance : { x: agent.desk.x, z: layout.corridor_z },
      departmentId: agent.department_id,
      isStation: false,
    };
  }
  const station = layout.stations.find((s) => s.role_id === roleId) as StationDef | undefined;
  if (!station) throw new Error(`Yerleşimde bilinmeyen rol: ${roleId}`);
  const towardCorridor = Math.sign(layout.corridor_z - station.position.z) || 1;
  const visitor = { x: station.position.x, z: station.position.z + towardCorridor * 1.1 };
  const department = layout.departments.find((d) => d.department_id === station.department_id);
  return {
    seat: visitor,
    visitor,
    entrance: department ? department.entrance : { x: station.position.x, z: layout.corridor_z },
    departmentId: station.department_id,
    isStation: true,
  };
}

function dedupe(points: Point[]): Point[] {
  return points.filter((p, i) => i === 0 || Math.hypot(p.x - points[i - 1].x, p.z - points[i - 1].z) > 1e-6);
}

/** Rolün departmanının koridora bakan kenarı (departmansız istasyonda koridor). */
function edgeZ(layout: Layout, spot: Spot): number {
  return spot.departmentId === null ? layout.corridor_z : spot.entrance.z;
}

/** Masalar iki sıra olduğundan ajan kendi sütununun yan koridorunu kullanır. */
function aisleX(spot: Spot): number {
  return spot.isStation ? spot.visitor.x : spot.visitor.x + SIDE_OFFSET;
}

/** `from` rolünün masasından `to` rolünün masasının önüne giden ara noktalar.
 *
 * Çıkış: masanın arkası → yan koridor → departmanın ön kenarı. Varış: ön kenar → hedef
 * masanın yan koridoru → masanın önü. Farklı departmanlar arasında ana koridordan geçilir;
 * aynı departmanda ön kenar boyunca yürünür. Böylece yol hiçbir masanın üstünden geçmez.
 */
export function planPath(layout: Layout, fromRole: string, toRole: string): Point[] {
  const a = spotOf(layout, fromRole);
  const b = spotOf(layout, toRole);
  const ax = aisleX(a);
  const bx = aisleX(b);
  const aEdge = edgeZ(layout, a);
  const bEdge = edgeZ(layout, b);
  const points: Point[] = [a.seat, { x: ax, z: a.seat.z }, { x: ax, z: aEdge }];
  if (a.departmentId !== null && a.departmentId === b.departmentId) {
    points.push({ x: bx, z: bEdge });
  } else {
    const corridor = layout.corridor_z;
    points.push({ x: ax, z: corridor }, { x: bx, z: corridor }, { x: bx, z: bEdge });
  }
  points.push({ x: bx, z: b.visitor.z }, b.visitor);
  return dedupe(points);
}

export function pathLength(points: Point[]): number {
  let total = 0;
  for (let i = 1; i < points.length; i += 1) {
    total += Math.hypot(points[i].x - points[i - 1].x, points[i].z - points[i - 1].z);
  }
  return total;
}
