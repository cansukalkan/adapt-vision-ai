// Ajanlar ofisi: departmanlara ayrılmış 3D sahne (DEC-002).
//
// Performans kuralları (needs §28.6): piksel oranı 1, gölge ve son işleme yok, saniyede en fazla
// 30 kare. Hiçbir şey hareket etmiyorsa sahne yeniden çizilmez; sekme görünmezken döngü durur.

import * as THREE from "three";
import { OrbitControls } from "three/examples/jsm/controls/OrbitControls.js";
import { CSS2DObject, CSS2DRenderer } from "three/examples/jsm/renderers/CSS2DRenderer.js";

import type { AgentDef, Department, Layout, StationDef } from "../shared/types";
import { STATUS_LABELS } from "../shared/types";
import { Avatar } from "./avatar";
import {
  OFFICE_COLORS, blackShelf, cityWindow, concreteTexture, deskFrame, fiddleTree, loungeSet, monstera, officeChair,
  printerStation, screenUiTexture, snakePlant, wallClock, waterCooler, workstation,
} from "./decor";
import { nextFrame } from "./frameCap";
import { SEAT_OFFSET, spotOf } from "./pathing";

const FULL_FPS = 30; // needs §28.6: 30 FPS tavanı
export const LOW_POWER_FPS = 12; // düşük güç modu (needs §28.6: 10–15 FPS)
const WALL_HEIGHT = 1.15;
/** Tüm ofisi gösteren kamera; zemin büyüdükçe orantılı uzaklaşır (28 × 21 m'de 0, 23, 21.5). */
function homeCamera(layout: Layout) {
  const { width, depth } = layout.floor;
  return { position: new THREE.Vector3(0, width * 0.8, depth * 0.98), target: new THREE.Vector3(0, 0, 0.9) };
}
const HAIR_COLORS = ["#2b2118", "#5a3825", "#1c1c1c", "#8d5524", "#3b2f2f", "#a0522d", "#222", "#6b4226", "#2e2e2e"];
/** Ekran rengi (doku ile çarpılır): boşta soluk, çalışırken mavi, hatada kırmızı. */
const SCREEN_IDLE = "#8d97a8";
const LIGHT_COLORS: Record<string, string> = {
  idle: "#adb5bd", assigned: "#4dabf7", running: "#40c057", waiting_tool: "#fab005",
  waiting_human: "#fab005", completed: "#2f9e44", failed: "#fa5252", paused: "#868e96",
};

interface Desk {
  light: THREE.MeshBasicMaterial;
  screen: THREE.MeshBasicMaterial;
}

interface Station {
  def: StationDef;
  group: THREE.Group;
  label: HTMLDivElement;
  leds: THREE.MeshBasicMaterial[];
  lamp: THREE.MeshBasicMaterial | null;
  status: string;
  summary: string | null;
  progress: { completed?: number; total?: number } | null;
}

export interface WorldCallbacks {
  onSelect: (roleId: string) => void;
  onSelectDepartment: (departmentId: string) => void;
}

export class OfficeWorld {
  readonly avatars = new Map<string, Avatar>();
  readonly stations = new Map<string, Station>();
  private readonly desks = new Map<string, Desk>();
  private readonly renderer: THREE.WebGLRenderer;
  private readonly labels: CSS2DRenderer;
  private readonly scene = new THREE.Scene();
  private readonly camera = new THREE.PerspectiveCamera(42, 1, 0.1, 200);
  private readonly home: ReturnType<typeof homeCamera>;
  private readonly controls: OrbitControls;
  private readonly raycaster = new THREE.Raycaster();
  private readonly floors: THREE.Mesh[] = [];
  private screenCanvas = document.createElement("canvas");
  private screenTexture!: THREE.CanvasTexture;
  private dirty = true;
  private lastFrame = 0;
  private frameMs = 1000 / FULL_FPS;
  private framesThisSecond = 0;
  private fpsWindowStart = 0;
  /** Son bir saniyede çizilen kare sayısı (ölçüm ve FPS sayacı için). */
  fps = 0;
  private lastTick = performance.now();
  private enabled = true;
  private cameraTween: { from: THREE.Vector3; to: THREE.Vector3; fromT: THREE.Vector3; toT: THREE.Vector3; t: number } | null = null;
  private blink = 0;
  onFrame: (now: number) => void = () => {};

  constructor(private readonly container: HTMLElement, readonly layout: Layout,
              private readonly callbacks: WorldCallbacks) {
    this.renderer = new THREE.WebGLRenderer({ antialias: true, powerPreference: "low-power" });
    this.renderer.setPixelRatio(1);
    this.renderer.domElement.setAttribute("aria-hidden", "true");
    container.appendChild(this.renderer.domElement);
    this.labels = new CSS2DRenderer();
    this.labels.domElement.className = "label-layer";
    container.appendChild(this.labels.domElement);

    this.home = homeCamera(layout);
    this.camera.position.copy(this.home.position);
    this.controls = new OrbitControls(this.camera, this.labels.domElement);
    this.controls.target.copy(this.home.target);
    this.controls.enableDamping = true;
    this.controls.minDistance = 6;
    this.controls.maxDistance = layout.floor.width * 1.6;
    this.controls.maxPolarAngle = 1.25;
    this.controls.addEventListener("change", () => this.requestRender());

    this.scene.background = new THREE.Color(OFFICE_COLORS.background);
    this.buildRoom();
    for (const department of layout.departments) this.buildDepartment(department);
    layout.agents.forEach((agent, index) => this.buildAgent(agent, index));
    for (const station of layout.stations) this.buildStation(station);
    this.buildStatusScreen();

    this.labels.domElement.addEventListener("click", (event) => this.handleClick(event));
    new ResizeObserver(() => this.resize()).observe(container);
    document.addEventListener("visibilitychange", () => this.requestRender());
    this.resize();
    requestAnimationFrame(this.loop);
  }

  // ---- sahne -------------------------------------------------------------------------

  private buildRoom(): void {
    // Gün ışığı: nötr beyaz, pencere tarafından hafif sıcak
    this.scene.add(new THREE.HemisphereLight("#ffffff", "#c9ccd1", 2.2));
    const sun = new THREE.DirectionalLight("#fff8ee", 1.3);
    sun.position.set(-8, 14, 10);
    this.scene.add(sun);

    const { width, depth } = this.layout.floor;
    const floor = new THREE.Mesh(new THREE.PlaneGeometry(width, depth),
      new THREE.MeshLambertMaterial({ map: concreteTexture(width, depth) }));
    floor.rotation.x = -Math.PI / 2;
    this.scene.add(floor);

    // Koridor: bir ton koyu beton şerit
    const corridor = new THREE.Mesh(new THREE.PlaneGeometry(width - 1, 3.2),
      new THREE.MeshLambertMaterial({ color: OFFICE_COLORS.corridor, transparent: true, opacity: 0.55 }));
    corridor.rotation.x = -Math.PI / 2;
    corridor.position.set(0, 0.006, this.layout.corridor_z);
    this.scene.add(corridor);
    this.addSign({ x: -12.4, z: this.layout.corridor_z }, "Koridor", "#495057", 0.3, "corridor-sign");

    // Beyaz duvarlar, koyu süpürgelik
    const wall = new THREE.MeshLambertMaterial({ color: OFFICE_COLORS.wall });
    const base = new THREE.MeshLambertMaterial({ color: OFFICE_COLORS.baseboard });
    const back = new THREE.Mesh(new THREE.BoxGeometry(width, 3.2, 0.2), wall);
    back.position.set(0, 1.6, -depth / 2);
    const left = new THREE.Mesh(new THREE.BoxGeometry(0.2, 3.2, depth), wall);
    left.position.set(-width / 2, 1.6, 0);
    const right = left.clone();
    right.position.x = width / 2;
    const backBase = new THREE.Mesh(new THREE.BoxGeometry(width, 0.12, 0.24), base);
    backBase.position.set(0, 0.06, -depth / 2 + 0.02);
    const leftBase = new THREE.Mesh(new THREE.BoxGeometry(0.24, 0.12, depth), base);
    leftBase.position.set(-width / 2 + 0.02, 0.06, 0);
    const rightBase = leftBase.clone();
    rightBase.position.x = width / 2 - 0.02;
    this.scene.add(back, left, right, backBase, leftBase, rightBase);

    // Şehir manzaralı büyük pencereler: arka duvarda (durum ekranının iki yanında) ve yan duvarlarda
    const backZ = -depth / 2 + 0.11;
    for (const x of [-12.6, -7.6, 7.6, 12.6]) {
      const w = cityWindow(4.2, 2.3);
      w.position.set(x, 1.75, backZ);
      this.scene.add(w);
    }
    for (const side of [-1, 1]) {
      for (const z of [-7.2, 7.2]) {
        const w = cityWindow(6.0, 2.3);
        w.position.set(side * (width / 2 - 0.11), 1.75, z);
        w.rotation.y = side === -1 ? Math.PI / 2 : -Math.PI / 2;
        this.scene.add(w);
      }
    }

    // Koridor uçları: solda oturma köşesi ve raf, sağda yazıcı, raf ve su sebili
    const cz = this.layout.corridor_z;
    const lounge = loungeSet();
    lounge.position.set(-width / 2 + 1.7, 0, cz);
    this.scene.add(lounge);
    for (const side of [-1, 1]) {
      const shelf = blackShelf();
      shelf.position.set(side * (width / 2 - 0.3), 0, cz + (side === -1 ? -1.25 : 0.9));
      shelf.rotation.y = side === -1 ? Math.PI / 2 : -Math.PI / 2;
      this.scene.add(shelf);
    }
    const printer = printerStation();
    printer.position.set(width / 2 - 0.45, 0, cz - 0.9);
    printer.rotation.y = -Math.PI / 2;
    const cooler = waterCooler();
    cooler.position.set(width / 2 - 1.5, 0, cz - 1.25);
    this.scene.add(printer, cooler);

    // Büyük saksı bitkileri: oda köşeleri, departman araları ve koridor kenarları
    const plants: [() => THREE.Group, number, number][] = [
      // oda köşeleri
      [() => fiddleTree(1.6), -width / 2 + 0.8, -depth / 2 + 0.8],
      [() => monstera(1.7), width / 2 - 0.9, -depth / 2 + 0.9],
      [() => snakePlant(1.5), -width / 2 + 0.7, depth / 2 - 0.7],
      [() => fiddleTree(1.6), width / 2 - 0.8, depth / 2 - 0.8],
      // arka sıradaki departmanların arası (duvar dibi ve koridor kenarı)
      [() => snakePlant(1.4), -5.75, -depth / 2 + 0.7],
      [() => snakePlant(1.4), 5.75, -depth / 2 + 0.7],
      [() => monstera(1.4), -5.75, -2.4],
      [() => monstera(1.4), 5.75, -2.4],
      // ön sıra: onay masasının iki yanı ve duvar dibi (yürüyüş yollarının dışında)
      [() => fiddleTree(1.4), -2.6, depth / 2 - 0.9],
      [() => fiddleTree(1.4), 3.6, depth / 2 - 0.9],
      [() => snakePlant(1.3), 4.6, 2.5],
      // koridor uçları
      [() => snakePlant(1.3), -width / 2 + 3.4, this.layout.corridor_z + 1.3],
      [() => monstera(1.3), width / 2 - 2.8, this.layout.corridor_z + 1.3],
    ];
    for (const [make, x, z] of plants) {
      const plant = make();
      plant.position.set(x, 0, z);
      this.scene.add(plant);
    }
    const clock = wallClock();
    clock.position.set(-4.4, 2.55, backZ + 0.02);
    this.scene.add(clock);
  }

  private addSign(at: { x: number; z: number }, text: string, color: string, y: number, className = "dept-sign"): HTMLDivElement {
    const element = document.createElement("div");
    element.className = className;
    element.textContent = text;
    element.style.setProperty("--accent", color);
    const object = new CSS2DObject(element);
    object.position.set(at.x, y, at.z);
    this.scene.add(object);
    return element;
  }

  private buildDepartment(department: Department): void {
    const { center, size } = department;
    // Departman halısı: kendi rengi, beton tonuyla yumuşatılır.
    const rug = new THREE.Color(department.color).lerp(new THREE.Color(OFFICE_COLORS.rugBase), 0.35);
    const zone = new THREE.Mesh(new THREE.PlaneGeometry(size.w, size.d), new THREE.MeshLambertMaterial({ color: rug }));
    zone.rotation.x = -Math.PI / 2;
    zone.position.set(center.x, 0.012, center.z);
    zone.userData.departmentId = department.department_id;
    this.floors.push(zone);
    this.scene.add(zone);

    const isBackRow = center.z < this.layout.corridor_z;
    const farZ = center.z + (isBackRow ? -size.d / 2 : size.d / 2);
    const glass = new THREE.MeshLambertMaterial({ color: "#dee6f0", transparent: true, opacity: isBackRow ? 0.9 : 0.35 });
    const trim = new THREE.MeshLambertMaterial({ color: department.accent });
    const walls: [number, number, number, number][] = [
      [center.x, farZ, size.w, 0.12], // dış duvar
      [center.x - size.w / 2, center.z, 0.12, size.d], // sol
      [center.x + size.w / 2, center.z, 0.12, size.d], // sağ
    ];
    for (const [x, z, w, d] of walls) {
      const wall = new THREE.Mesh(new THREE.BoxGeometry(w, WALL_HEIGHT, d), glass);
      wall.position.set(x, WALL_HEIGHT / 2, z);
      const top = new THREE.Mesh(new THREE.BoxGeometry(w + 0.02, 0.08, d + 0.02), trim);
      top.position.set(x, WALL_HEIGHT + 0.04, z);
      this.scene.add(wall, top);
    }
    // Köşelerde saksı bitkileri (departmana göre değişen türler)
    const kinds = [snakePlant, monstera, fiddleTree];
    const k = this.layout.departments.indexOf(department);
    for (const sx of [-1, 1]) {
      const plant = kinds[(k + (sx === 1 ? 1 : 0)) % kinds.length](1.25);
      plant.position.set(center.x + sx * (size.w / 2 - 0.55), 0, farZ + (isBackRow ? 0.55 : -0.55));
      this.scene.add(plant);
    }
    // Tabela departmanın koridora açılan kenarında, yere yakın durur (ajan etiketleriyle çakışmaz).
    // Arka sırada koridor kenarında, ön sırada kameraya yakın kenarda (ajan etiketlerinden uzak).
    const signZ = isBackRow ? center.z + size.d / 2 - 0.2 : center.z + size.d / 2 - 0.25;
    const sign = this.addSign({ x: center.x, z: signZ }, department.name, department.accent, 0.15);
    sign.dataset.departmentId = department.department_id;
    sign.addEventListener("click", () => this.callbacks.onSelectDepartment(department.department_id));
  }

  private buildAgent(agent: AgentDef, index: number): void {
    const f = agent.facing === "+z" ? 1 : -1;
    const desk = new THREE.Group();
    // Siyah metal ayaklı ahşap masa ve bilgisayar seti (ekran ajana bakar); her iki masadan birinde bitki
    desk.add(deskFrame());
    const screen = new THREE.MeshBasicMaterial({ map: screenUiTexture(), color: SCREEN_IDLE });
    desk.add(workstation(screen, index % 2 === 0));
    const light = new THREE.MeshBasicMaterial({ color: LIGHT_COLORS.idle });
    const lamp = new THREE.Mesh(new THREE.SphereGeometry(0.06, 12, 10), light);
    lamp.position.set(0.72, 0.84, 0.3);
    desk.add(lamp);

    // Siyah ofis sandalyesi (ajan bu sandalyeye oturur)
    const chair = officeChair();
    chair.position.set(0, 0, -SEAT_OFFSET - 0.05);
    desk.add(chair);

    desk.position.set(agent.desk.x, 0, agent.desk.z);
    desk.rotation.y = f === 1 ? 0 : Math.PI;
    this.scene.add(desk);
    this.desks.set(agent.role_id, { light, screen });

    const spot = spotOf(this.layout, agent.role_id);
    const inactive = agent.active_from_sprint > this.layout.current_sprint ? `Sprint ${agent.active_from_sprint}'te` : null;
    const avatar = new Avatar({
      roleId: agent.role_id, name: agent.display_name, shirt: agent.shirt,
      hair: HAIR_COLORS[index % HAIR_COLORS.length], seat: spot.seat,
      homeAngle: f === 1 ? 0 : Math.PI, inactiveNote: inactive,
    });
    this.avatars.set(agent.role_id, avatar);
    this.scene.add(avatar.group);
  }

  private buildStation(def: StationDef): void {
    const group = new THREE.Group();
    group.position.set(def.position.x, 0, def.position.z);
    const leds: THREE.MeshBasicMaterial[] = [];
    let lamp: THREE.MeshBasicMaterial | null = null;
    const label = document.createElement("div");
    label.className = "agent-label station";
    if (def.kind === "server_rack") {
      const rack = new THREE.Mesh(new THREE.BoxGeometry(1.0, 2.0, 0.8),
        new THREE.MeshLambertMaterial({ color: "#343a40" }));
      rack.position.y = 1.0;
      rack.userData.roleId = def.role_id;
      group.add(rack);
      // LED'ler hem koridor tarafında hem kameraya bakan tarafta.
      for (const side of [-1, 1]) {
        for (let row = 0; row < 6; row += 1) {
          for (let col = 0; col < 3; col += 1) {
            const material = new THREE.MeshBasicMaterial({ color: "#495057" });
            const led = new THREE.Mesh(new THREE.PlaneGeometry(0.1, 0.05), material);
            led.position.set(-0.25 + col * 0.25, 0.4 + row * 0.27, side * 0.41);
            led.rotation.y = side === -1 ? Math.PI : 0;
            group.add(led);
            leds.push(material);
          }
        }
      }
    } else {
      const wood = new THREE.MeshLambertMaterial({ color: "#8d6e63" });
      const counter = new THREE.Mesh(new THREE.BoxGeometry(2.6, 1.0, 0.9), wood);
      counter.position.y = 0.5;
      counter.userData.roleId = def.role_id;
      lamp = new THREE.MeshBasicMaterial({ color: "#868e96" });
      const bulb = new THREE.Mesh(new THREE.SphereGeometry(0.18, 16, 12), lamp);
      bulb.position.set(0.9, 1.35, 0);
      const pole = new THREE.Mesh(new THREE.CylinderGeometry(0.03, 0.03, 0.4, 8), wood);
      pole.position.set(0.9, 1.15, 0);
      const stamp = new THREE.Mesh(new THREE.BoxGeometry(0.4, 0.05, 0.3),
        new THREE.MeshLambertMaterial({ color: "#f8f9fa" }));
      stamp.position.set(-0.5, 1.03, 0);
      group.add(counter, bulb, pole, stamp);
    }
    const anchor = document.createElement("div");
    anchor.className = "label-anchor";
    anchor.append(label);
    const labelObject = new CSS2DObject(anchor);
    labelObject.position.set(0, def.kind === "server_rack" ? 2.2 : 1.6, 0);
    group.add(labelObject);
    this.scene.add(group);
    const station: Station = { def, group, label, leds, lamp, status: "idle", summary: null, progress: null };
    this.stations.set(def.role_id, station);
    this.renderStationLabel(station);
  }

  private renderStationLabel(station: Station): void {
    station.label.replaceChildren();
    const name = document.createElement("strong");
    name.textContent = station.def.display_name;
    const chip = document.createElement("span");
    const inactive = station.status === "idle" && station.def.active_from_sprint > this.layout.current_sprint;
    chip.className = inactive ? "status status-inactive" : `status status-${station.status}`;
    chip.textContent = inactive ? `Sprint ${station.def.active_from_sprint}'te`
      : STATUS_LABELS[station.status] ?? station.status;
    station.label.append(name, chip);
    if (station.summary && ["assigned", "running", "waiting_tool", "waiting_human"].includes(station.status)) {
      const task = document.createElement("small");
      task.className = "task";
      task.textContent = station.summary;
      station.label.append(task);
    }
    if (station.lamp) {
      station.lamp.color.set(station.status === "waiting_human" ? "#ffd43b" : "#868e96");
    }
  }

  private buildStatusScreen(): void {
    const coordination = this.layout.departments.find((d) => d.department_id === "coordination");
    if (!coordination) return;
    this.screenCanvas.width = 1024;
    this.screenCanvas.height = 384;
    this.screenTexture = new THREE.CanvasTexture(this.screenCanvas);
    this.screenTexture.colorSpace = THREE.SRGBColorSpace;
    const frame = new THREE.Mesh(new THREE.BoxGeometry(5.4, 2.1, 0.12),
      new THREE.MeshLambertMaterial({ color: "#1f2933" }));
    const z = -this.layout.floor.depth / 2 + 0.2; // odanın arka duvarı
    frame.position.set(coordination.center.x, 2.15, z);
    const panel = new THREE.Mesh(new THREE.PlaneGeometry(5.1, 1.9), new THREE.MeshBasicMaterial({ map: this.screenTexture }));
    panel.position.set(coordination.center.x, 2.15, z + 0.07);
    this.scene.add(frame, panel);
    this.setStatusScreen(["Ajan Ofisi", "Bağlanıyor…"]);
  }

  setStatusScreen(lines: string[]): void {
    if (!this.screenTexture) return;
    const ctx = this.screenCanvas.getContext("2d");
    if (!ctx) return;
    ctx.fillStyle = "#0b3d2e";
    ctx.fillRect(0, 0, 1024, 384);
    ctx.fillStyle = "#e6fcf5";
    ctx.textAlign = "left";
    lines.slice(0, 4).forEach((line, i) => {
      ctx.font = i === 0 ? "bold 64px system-ui, sans-serif" : "40px system-ui, sans-serif";
      ctx.fillText(line.length > 46 ? `${line.slice(0, 45)}…` : line, 40, 90 + i * 88);
    });
    this.screenTexture.needsUpdate = true;
    this.requestRender();
  }

  // ---- durum ve hareket --------------------------------------------------------------

  setStatus(roleId: string, status: string, summary: string | null,
            progress: { completed?: number; total?: number } | null): void {
    const avatar = this.avatars.get(roleId);
    if (avatar) {
      avatar.setStatus(status, summary, progress);
      const desk = this.desks.get(roleId);
      if (desk) {
        desk.light.color.set(LIGHT_COLORS[status] ?? LIGHT_COLORS.idle);
        desk.screen.color.set(status === "running" ? "#9fd0ff" : status === "failed" ? "#ff9b9b" : SCREEN_IDLE);
      }
    }
    const station = this.stations.get(roleId);
    if (station) {
      station.status = status;
      station.summary = summary;
      station.progress = progress;
      this.renderStationLabel(station);
    }
    this.requestRender();
  }

  /** `from` ajanı dosyayı `to` rolüne yürüyerek götürür. Teslim anında onDelivered çağrılır. */
  handoff(from: string, to: string, path: { x: number; z: number }[], instant: boolean, onDelivered: () => void): void {
    const avatar = this.avatars.get(from);
    const receiver = () => {
      this.avatars.get(to)?.receive();
      onDelivered();
    };
    if (!avatar || instant) {
      receiver();
      return;
    }
    const targetName = this.layout.agents.find((a) => a.role_id === to)?.display_name
      ?? this.layout.stations.find((st) => st.role_id === to)?.display_name ?? to;
    avatar.deliver(path, targetName, receiver);
    this.requestRender();
  }

  resetAll(): void {
    for (const [roleId, avatar] of this.avatars) {
      avatar.resetPosition();
      this.setStatus(roleId, "idle", null, null);
    }
    for (const roleId of this.stations.keys()) this.setStatus(roleId, "idle", null, null);
  }

  setSelected(roleId: string | null): void {
    for (const [id, avatar] of this.avatars) avatar.setSelected(id === roleId);
    for (const [id, station] of this.stations) station.label.classList.toggle("selected", id === roleId);
    this.requestRender();
  }

  setWorkingOnly(on: boolean): void {
    for (const avatar of this.avatars.values()) avatar.setDimmed(on && !avatar.isActive);
    for (const station of this.stations.values()) {
      station.label.classList.toggle("dimmed", on && !["running", "waiting_human"].includes(station.status));
    }
    this.requestRender();
  }

  focusDepartment(departmentId: string | null): void {
    const department = this.layout.departments.find((d) => d.department_id === departmentId);
    const target = department ? new THREE.Vector3(department.center.x, 0, department.center.z) : this.home.target.clone();
    const position = department
      ? target.clone().add(new THREE.Vector3(0, 8.5, department.center.z < 0 ? 8.5 : 9.5))
      : this.home.position.clone();
    this.cameraTween = { from: this.camera.position.clone(), to: position, fromT: this.controls.target.clone(), toT: target, t: 0 };
    this.requestRender();
  }

  setEnabled(enabled: boolean): void {
    this.enabled = enabled;
    this.renderer.domElement.style.visibility = enabled ? "visible" : "hidden";
    this.labels.domElement.style.visibility = enabled ? "visible" : "hidden";
    this.requestRender();
  }

  /** Kare sınırı: normal 30, düşük güç 12 FPS. Hareketsiz sahnede zaten çizim yapılmaz. */
  setLowPower(low: boolean): void {
    this.frameMs = 1000 / (low ? LOW_POWER_FPS : FULL_FPS);
    this.requestRender();
  }

  requestRender(): void {
    this.dirty = true;
  }

  // ---- iç işler ----------------------------------------------------------------------

  private handleClick(event: MouseEvent): void {
    const rect = this.renderer.domElement.getBoundingClientRect();
    const pointer = new THREE.Vector2(((event.clientX - rect.left) / rect.width) * 2 - 1,
      -((event.clientY - rect.top) / rect.height) * 2 + 1);
    this.raycaster.setFromCamera(pointer, this.camera);
    const targets: THREE.Object3D[] = [...[...this.avatars.values()].flatMap((a) => a.meshes),
      ...[...this.stations.values()].map((s) => s.group), ...this.floors];
    const hit = this.raycaster.intersectObjects(targets, true)[0];
    if (!hit) return;
    if (hit.object.userData.roleId) this.callbacks.onSelect(hit.object.userData.roleId as string);
    else if (hit.object.userData.departmentId) this.callbacks.onSelectDepartment(hit.object.userData.departmentId as string);
  }

  private resize(): void {
    const { clientWidth: width, clientHeight: height } = this.container;
    if (!width || !height) return;
    this.renderer.setSize(width, height, false);
    this.renderer.domElement.style.width = `${width}px`;
    this.renderer.domElement.style.height = `${height}px`;
    this.labels.setSize(width, height);
    this.camera.aspect = width / height;
    this.camera.updateProjectionMatrix();
    this.requestRender();
  }

  private loop = (now: number): void => {
    requestAnimationFrame(this.loop);
    if (now - this.fpsWindowStart >= 1000) {
      this.fps = this.framesThisSecond;
      this.framesThisSecond = 0;
      this.fpsWindowStart = now;
    }
    const dt = Math.min((now - this.lastTick) / 1000, 0.1);
    this.lastTick = now;
    this.onFrame(now);
    if (document.hidden || !this.enabled) return;
    let changed = false;
    for (const avatar of this.avatars.values()) changed = avatar.update(dt) || changed;
    const rack = [...this.stations.values()].find((s) => s.def.kind === "server_rack");
    if (rack && rack.status === "running") {
      this.blink += dt;
      rack.leds.forEach((led, i) => led.color.set(Math.sin(this.blink * 8 + i * 1.7) > 0 ? "#69db7c" : "#2b8a3e"));
      changed = true;
    }
    if (this.cameraTween) {
      const tween = this.cameraTween;
      tween.t = Math.min(1, tween.t + dt / 0.9);
      const k = tween.t * tween.t * (3 - 2 * tween.t);
      this.camera.position.lerpVectors(tween.from, tween.to, k);
      this.controls.target.lerpVectors(tween.fromT, tween.toT, k);
      if (tween.t >= 1) this.cameraTween = null;
      changed = true;
    }
    const moving = this.controls.update();
    if (!(changed || moving || this.dirty)) return;
    const next = nextFrame(now, this.lastFrame, this.frameMs);  // 30 FPS tavanı (AC-28)
    if (next === null) return;
    this.lastFrame = next;
    this.framesThisSecond += 1;
    this.dirty = false;
    this.renderer.render(this.scene, this.camera);
    this.labels.render(this.scene, this.camera);
  };
}
