// İnsansı avatar: bacaklar, gövde, kollar, baş ve saç. Basit geometrilerle kodda üretilir.
//
// Hareketler yalnız dışarıdan verilen komutlarla başlar (durum değişikliği veya görev devri).
// Boşta duran avatar tamamen hareketsizdir; sahne o an hiç yeniden çizilmez.

import * as THREE from "three";
import { CSS2DObject } from "three/examples/jsm/renderers/CSS2DRenderer.js";

import { STATUS_LABELS } from "../shared/types";
import type { Point } from "../shared/types";

const WALK_SPEED = 4.2; // m/s (okunurluk için hızlandırılmış yürüme)
let walkFactor = 1; // kayıt oynatma hızına göre (2× oynatmada yürüyüş de hızlanır)

/** Bütün avatarların yürüme hızı çarpanı (1 = normal). */
export function setWalkSpeedFactor(factor: number): void {
  walkFactor = factor > 0 ? factor : 1;
}
const TURN_SPEED = 9; // rad/s
const DELIVER_SECONDS = 0.6;
const HOP_SECONDS = 0.6;
const AVATAR_SCALE = 1.2; // okunurluk için gerçek boyuttan biraz büyük
// Oturma duruşu: kalça sandalye yüksekliğine iner, bacaklar öne uzanır, eller klavyede.
const SIT_DROP = -0.4;
const SIT_LEG = -1.45;
const SIT_ARM = -0.55;

const sharedGeometry = {
  leg: new THREE.BoxGeometry(0.16, 0.78, 0.18),
  torso: new THREE.BoxGeometry(0.5, 0.62, 0.3),
  arm: new THREE.BoxGeometry(0.12, 0.6, 0.14),
  head: new THREE.SphereGeometry(0.2, 18, 14),
  hair: new THREE.SphereGeometry(0.21, 18, 10, 0, Math.PI * 2, 0, Math.PI / 2),
  folder: new THREE.BoxGeometry(0.32, 0.04, 0.24),
  ring: new THREE.RingGeometry(0.42, 0.52, 32),
};
const skinMaterial = new THREE.MeshLambertMaterial({ color: "#f1c9a5" });
const pantsMaterial = new THREE.MeshLambertMaterial({ color: "#2f3542" });
const folderMaterial = new THREE.MeshLambertMaterial({ color: "#f4d35e" });

type Action =
  | { kind: "walk"; points: THREE.Vector3[]; carry: boolean }
  | { kind: "pause"; seconds: number; deliver: boolean; onDone?: () => void }
  | { kind: "face"; angle: number };

function limb(geometry: THREE.BufferGeometry, material: THREE.Material, pivotY: number, x: number) {
  const pivot = new THREE.Group();
  pivot.position.set(x, pivotY, 0);
  const mesh = new THREE.Mesh(geometry, material);
  mesh.position.y = -(geometry as THREE.BoxGeometry).parameters.height / 2;
  pivot.add(mesh);
  return { pivot, mesh };
}

export interface AvatarInfo {
  roleId: string;
  name: string;
  shirt: string;
  hair: string;
  seat: Point;
  homeAngle: number;
  inactiveNote: string | null;
}

export class Avatar {
  readonly group = new THREE.Group();
  readonly label = document.createElement("div");
  status = "idle";
  summary: string | null = null;
  progress: { completed?: number; total?: number } | null = null;
  readonly meshes: THREE.Mesh[] = [];
  private readonly body = new THREE.Group();
  private readonly legs: THREE.Group[] = [];
  private readonly arms: THREE.Group[] = [];
  private readonly head: THREE.Mesh;
  private readonly folder: THREE.Mesh;
  private readonly ring: THREE.Mesh;
  private readonly materials: THREE.MeshLambertMaterial[] = [];
  private actions: Action[] = [];
  private carryingTo: string | null = null;
  private clock = 0;
  private hop = 0;
  private walkPhase = 0;
  private baseY = 0; // oturuyorsa SIT_DROP, ayaktaysa 0

  constructor(readonly info: AvatarInfo) {
    const shirt = new THREE.MeshLambertMaterial({ color: info.shirt, transparent: true });
    const hair = new THREE.MeshLambertMaterial({ color: info.hair, transparent: true });
    const skin = skinMaterial.clone();
    skin.transparent = true;
    const pants = pantsMaterial.clone();
    pants.transparent = true;
    this.materials.push(shirt, hair, skin, pants);

    for (const x of [-0.11, 0.11]) {
      const leg = limb(sharedGeometry.leg, pants, 0.8, x);
      this.legs.push(leg.pivot);
      this.meshes.push(leg.mesh);
      this.body.add(leg.pivot);
    }
    const torso = new THREE.Mesh(sharedGeometry.torso, shirt);
    torso.position.y = 1.11;
    this.body.add(torso);
    this.meshes.push(torso);
    for (const x of [-0.32, 0.32]) {
      const arm = limb(sharedGeometry.arm, shirt, 1.38, x);
      this.arms.push(arm.pivot);
      this.meshes.push(arm.mesh);
      this.body.add(arm.pivot);
    }
    this.head = new THREE.Mesh(sharedGeometry.head, skin);
    this.head.position.y = 1.64;
    const hairMesh = new THREE.Mesh(sharedGeometry.hair, hair);
    hairMesh.position.y = 1.66;
    this.body.add(this.head, hairMesh);
    this.meshes.push(this.head, hairMesh);

    this.folder = new THREE.Mesh(sharedGeometry.folder, folderMaterial);
    this.folder.position.set(0, 1.05, 0.28);
    this.folder.visible = false;
    this.body.add(this.folder);

    this.ring = new THREE.Mesh(sharedGeometry.ring,
      new THREE.MeshBasicMaterial({ color: "#ffd43b", side: THREE.DoubleSide }));
    this.ring.rotation.x = -Math.PI / 2;
    this.ring.position.y = 0.02;
    this.ring.visible = false;

    for (const mesh of this.meshes) mesh.userData.roleId = info.roleId;
    this.group.add(this.body, this.ring);
    this.group.position.set(info.seat.x, 0, info.seat.z);
    this.group.rotation.y = info.homeAngle;

    // Etiket, sıfır boyutlu bir sarmalayıcının ÜSTÜNE oturur; böylece avatarın başını kapatmaz.
    this.label.className = "agent-label";
    const anchor = document.createElement("div");
    anchor.className = "label-anchor";
    anchor.append(this.label);
    const labelObject = new CSS2DObject(anchor);
    labelObject.position.set(0, 2.0, 0);
    this.group.add(labelObject);
    this.body.scale.setScalar(AVATAR_SCALE);
    this.sit();
    this.renderLabel();
  }

  // ---- durum ---------------------------------------------------------------------------

  setStatus(status: string, summary: string | null, progress: Avatar["progress"]): void {
    const becameDone = status === "completed" && this.status !== "completed";
    this.status = status;
    this.summary = summary;
    this.progress = progress ?? null;
    if (becameDone) this.hop = HOP_SECONDS;
    this.renderLabel();
  }

  setSelected(selected: boolean): void {
    this.ring.visible = selected;
    this.label.classList.toggle("selected", selected);
    this.renderLabel();
  }

  setDimmed(dimmed: boolean): void {
    for (const material of this.materials) material.opacity = dimmed ? 0.18 : 1;
    this.label.classList.toggle("dimmed", dimmed);
  }

  get isWalking(): boolean {
    return this.actions.length > 0;
  }

  /** Panelde gösterilecek hareket açıklaması (yürümüyorsa null). */
  get movement(): string | null {
    if (!this.isWalking) return null;
    return this.carryingTo ? `Dosyayı götürüyor → ${this.carryingTo}` : "Masasına dönüyor";
  }

  get isActive(): boolean {
    return this.isWalking || ["assigned", "running", "waiting_tool", "waiting_human"].includes(this.status);
  }

  get animating(): boolean {
    return this.isWalking || this.status === "running" || this.hop > 0;
  }

  private renderLabel(): void {
    this.label.replaceChildren();
    const name = document.createElement("strong");
    name.textContent = this.info.name;
    const chip = document.createElement("span");
    const icon = this.status === "waiting_tool" ? "⏳ " : this.status === "waiting_human" ? "✋ " : "";
    if (this.carryingTo) {
      chip.className = "status status-carrying";
      chip.textContent = `📁 → ${this.carryingTo}`;
    } else if (this.status === "idle" && this.info.inactiveNote) {
      // Henüz gerçek işe bağlanmamış rol: tek, kısa bir not (ayrıntı yan panelde).
      chip.className = "status status-inactive";
      chip.textContent = this.info.inactiveNote;
    } else {
      chip.className = `status status-${this.status}`;
      chip.textContent = icon + (STATUS_LABELS[this.status] ?? this.status);
    }
    // 30 ajanlık ofiste boştaki ajanın etiketi küçük kalır; çalışan veya seçili olan tam görünür.
    this.label.classList.toggle("compact", !this.isActive && !this.ring.visible && this.hop <= 0);
    this.label.append(name, chip);
    if (this.summary && ["assigned", "running", "waiting_tool", "waiting_human"].includes(this.status)) {
      const task = document.createElement("small");
      task.className = "task";
      task.textContent = this.summary;
      this.label.append(task);
    }
    if (this.progress?.total) {
      const bar = document.createElement("div");
      bar.className = "progress";
      const fill = document.createElement("div");
      fill.style.width = `${Math.round(((this.progress.completed ?? 0) / this.progress.total) * 100)}%`;
      bar.append(fill);
      this.label.append(bar);
    }
  }

  // ---- hareket -------------------------------------------------------------------------

  /** Masadan hedefe dosyayla yürür, teslim eder (onDelivered), sonra masasına döner. */
  deliver(path: Point[], targetName: string, onDelivered: () => void): void {
    const points = path.map((p) => new THREE.Vector3(p.x, 0, p.z));
    this.carryingTo = targetName;
    this.renderLabel();
    this.actions.push(
      { kind: "walk", points: points.slice(1), carry: true },
      { kind: "pause", seconds: DELIVER_SECONDS, deliver: true, onDone: () => {
        this.carryingTo = null;
        this.renderLabel();
        onDelivered();
      } },
      { kind: "walk", points: [...points].reverse().slice(1), carry: false },
      { kind: "face", angle: this.info.homeAngle },
    );
  }

  /** Animasyonları atlayıp ajanı masasına koyar (mod değişiminde). */
  resetPosition(): void {
    this.actions = [];
    this.carryingTo = null;
    this.group.position.set(this.info.seat.x, 0, this.info.seat.z);
    this.group.rotation.y = this.info.homeAngle;
    this.folder.visible = false;
    this.sit();
  }

  receive(): void {
    this.hop = HOP_SECONDS * 0.6;
  }

  /** Masada oturma duruşu. Dönüş: duruş bu çağrıda değişti mi. */
  private sit(arms = SIT_ARM): boolean {
    const changed = this.legs[0].rotation.x !== SIT_LEG || this.arms[0].rotation.x !== arms
      || this.arms[1].rotation.x !== arms || this.baseY !== SIT_DROP;
    this.legs.forEach((leg) => (leg.rotation.x = SIT_LEG));
    this.arms.forEach((arm) => (arm.rotation.x = arms));
    this.baseY = SIT_DROP;
    return changed;
  }

  private stand(): void {
    this.baseY = 0;
  }

  private pose(legSwing: number, armSwing: number): void {
    this.legs[0].rotation.x = legSwing;
    this.legs[1].rotation.x = -legSwing;
    this.arms[0].rotation.x = -armSwing;
    this.arms[1].rotation.x = armSwing;
  }

  private turnTowards(angle: number, dt: number): boolean {
    let delta = angle - this.group.rotation.y;
    delta = Math.atan2(Math.sin(delta), Math.cos(delta));
    const step = TURN_SPEED * dt;
    if (Math.abs(delta) <= step) {
      this.group.rotation.y = angle;
      return true;
    }
    this.group.rotation.y += Math.sign(delta) * step;
    return false;
  }

  /** Her karede çağrılır. Dönüş: bu karede bir şey değişti mi (yeniden çizim gerekli mi). */
  update(dt: number): boolean {
    this.clock += dt;
    let changed = false;
    const action = this.actions[0];
    if (action?.kind === "walk") {
      this.stand();
      this.folder.visible = action.carry;
      const target = action.points[0];
      if (!target) {
        this.actions.shift();
      } else {
        const position = this.group.position;
        const toTarget = target.clone().sub(position);
        const distance = toTarget.length();
        this.turnTowards(Math.atan2(toTarget.x, toTarget.z), dt);
        const step = WALK_SPEED * walkFactor * dt;
        if (distance <= step) {
          position.copy(target);
          action.points.shift();
        } else {
          position.add(toTarget.multiplyScalar(step / distance));
        }
        this.walkPhase += dt * 9;
        const swing = Math.sin(this.walkPhase) * 0.55;
        this.pose(swing, action.carry ? 0.25 : swing * 0.8);
        if (action.carry) this.arms.forEach((arm) => (arm.rotation.x = -1.1));
      }
      changed = true;
    } else if (action?.kind === "pause") {
      this.stand();
      action.seconds -= dt;
      this.pose(0, 0);
      if (action.deliver) this.arms.forEach((arm) => (arm.rotation.x = -1.4));
      if (action.seconds <= 0) {
        this.folder.visible = false;
        this.actions.shift();
        action.onDone?.();
      }
      changed = true;
    } else if (action?.kind === "face") {
      this.stand();
      this.pose(0, 0);
      if (this.turnTowards(action.angle, dt)) this.actions.shift();
      changed = true;
    } else if (this.status === "running") {
      // Klavyede yazma: kollar hızlı ve küçük hareket eder, baş hafifçe sallanır.
      const t = this.clock * 14;
      this.sit();
      this.arms[0].rotation.x = -0.9 + Math.sin(t) * 0.12;
      this.arms[1].rotation.x = -0.9 + Math.sin(t + 1.7) * 0.12;
      this.head.rotation.x = 0.18 + Math.sin(this.clock * 2.2) * 0.05;
      changed = true;
    } else {
      // Masada: oturur (yürüyüşten döndüğünde yeniden oturur).
      changed = this.sit() || changed;
      if (this.head.rotation.x !== 0) {
        this.head.rotation.x = 0;
        changed = true;
      }
    }
    if (this.hop > 0) {
      this.hop = Math.max(0, this.hop - dt);
      this.body.position.y = this.baseY + Math.sin((1 - this.hop / HOP_SECONDS) * Math.PI) * 0.22;
      if (this.hop === 0) this.renderLabel(); // sevinç zıplaması bitti: etiket küçülür
      changed = true;
    } else if (this.body.position.y !== this.baseY) {
      this.body.position.y = this.baseY;
      changed = true;
    }
    return changed;
  }
}
