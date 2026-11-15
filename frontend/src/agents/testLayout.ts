// Testler için configs/office/layout.json'ın küçük bir kopyası (aynı kurallar, daha az ajan).

import type { Layout } from "../shared/types";

export const TEST_LAYOUT: Layout = {
  current_sprint: 2,
  floor: { width: 28, depth: 21 },
  corridor_z: -0.2,
  departments: [
    { department_id: "coordination", name: "Koordinasyon", color: "#fff", accent: "#00f",
      center: { x: 0, z: -6.6 }, size: { w: 8, d: 6 }, entrance: { x: 0, z: -3.4 }, description: "" },
    { department_id: "vision", name: "Görsel", color: "#fff", accent: "#f80",
      center: { x: 9.4, z: -6.6 }, size: { w: 8, d: 6 }, entrance: { x: 9.4, z: -3.4 }, description: "" },
    { department_id: "evidence", name: "Kanıt", color: "#fff", accent: "#f00",
      center: { x: 8.6, z: 6.4 }, size: { w: 9, d: 6 }, entrance: { x: 8.6, z: 3.0 }, description: "" },
  ],
  agents: [
    { role_id: "supervisor", display_name: "Koordinatör", department_id: "coordination",
      backend_role: "Supervisor", desk: { x: 0, z: -6.4 }, facing: "+z", shirt: "#00f",
      active_from_sprint: 2, duty: "" },
    { role_id: "vision_analyst", display_name: "Görsel Analist", department_id: "vision",
      backend_role: "Vision", desk: { x: 7.6, z: -6.4 }, facing: "+z", shirt: "#f80",
      active_from_sprint: 2, duty: "" },
    { role_id: "failure_analyst", display_name: "Hata Analisti", department_id: "vision",
      backend_role: "Failure", desk: { x: 11.2, z: -6.4 }, facing: "+z", shirt: "#f80",
      active_from_sprint: 3, duty: "" },
    { role_id: "validator", display_name: "Denetçi", department_id: "evidence",
      backend_role: "Validation", desk: { x: 8.6, z: 6.0 }, facing: "-z", shirt: "#f00",
      active_from_sprint: 2, duty: "" },
  ],
  stations: [
    { role_id: "human_review", display_name: "İnsan Onay Masası", department_id: null,
      kind: "review_desk", position: { x: 0, z: 6.6 }, active_from_sprint: 2, duty: "" },
  ],
};
