// Ofiste yürüme yolları: avatar masasının arkasından kalkar, masanın yanından öne geçer,
// departman girişinden koridora çıkar, koridor boyunca hedef departmanın girişine yürür ve
// hedef masanın önüne gelir. Aynı departmandaki iki masa arasında koridora çıkılmaz.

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

/** `from` rolünün masasından `to` rolünün masasının önüne giden ara noktalar. */
export function planPath(layout: Layout, fromRole: string, toRole: string): Point[] {
  const a = spotOf(layout, fromRole);
  const b = spotOf(layout, toRole);
  const points: Point[] = [a.seat];
  if (!a.isStation) {
    const sideX = a.seat.x + SIDE_OFFSET;
    points.push({ x: sideX, z: a.seat.z }, { x: sideX, z: a.visitor.z });
  }
  if (a.departmentId !== null && a.departmentId === b.departmentId) {
    points.push(b.visitor);
    return dedupe(points);
  }
  const corridor = layout.corridor_z;
  points.push(
    { x: a.entrance.x, z: a.entrance.z },
    { x: a.entrance.x, z: corridor },
    { x: b.entrance.x, z: corridor },
    { x: b.entrance.x, z: b.entrance.z },
    { x: b.visitor.x, z: b.entrance.z },
    b.visitor,
  );
  return dedupe(points);
}

export function pathLength(points: Point[]): number {
  let total = 0;
  for (let i = 1; i < points.length; i += 1) {
    total += Math.hypot(points[i].x - points[i - 1].x, points[i].z - points[i - 1].z);
  }
  return total;
}
