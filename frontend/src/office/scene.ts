// 3D ofis sahnesi: tek oda, 4 masa, 4 avatar ve ortak pano (needs §28).
//
// Performans kuralları (needs §28.6, Intel tümleşik grafik):
// - Piksel oranı 1, gölge ve son işleme yok, tek ortam + tek yön ışığı.
// - Yalnız bir şey değiştiğinde çizilir (kamera hareketi, seçim, durum değişikliği).
// - Saniyede en fazla 30 kare; sekme görünmezken hiç çizilmez.

import * as THREE from "three";
import { OrbitControls } from "three/examples/jsm/controls/OrbitControls.js";
import { CSS2DObject, CSS2DRenderer } from "three/examples/jsm/renderers/CSS2DRenderer.js";

import { ROLE_STATUS_LABELS, type RoleState } from "../types";

const FRAME_INTERVAL_MS = 1000 / 30;
const CAMERA_HOME = new THREE.Vector3(0, 7.5, 9.5);
const CAMERA_TARGET = new THREE.Vector3(0, 0.6, 0);

interface AvatarParts {
  group: THREE.Group;
  materials: THREE.MeshStandardMaterial[];
  ring: THREE.Mesh;
  label: HTMLDivElement;
}

export interface OfficeSceneOptions {
  container: HTMLElement;
  onSelectRole: (roleId: string) => void;
  reducedMotion: boolean;
}

export class OfficeScene {
  private readonly renderer: THREE.WebGLRenderer;
  private readonly labelRenderer: CSS2DRenderer;
  private readonly scene = new THREE.Scene();
  private readonly camera: THREE.PerspectiveCamera;
  private readonly controls: OrbitControls;
  private readonly avatars = new Map<string, AvatarParts>();
  private readonly raycaster = new THREE.Raycaster();
  private readonly pointer = new THREE.Vector2();
  private boardTexture!: THREE.CanvasTexture;
  private boardCanvas!: HTMLCanvasElement;
  private dirty = true;
  private lastFrame = 0;
  private enabled = true;
  private frameHandle = 0;

  constructor(private readonly options: OfficeSceneOptions) {
    const { container } = options;
    this.renderer = new THREE.WebGLRenderer({ antialias: true, powerPreference: "low-power" });
    this.renderer.setPixelRatio(1);
    this.renderer.shadowMap.enabled = false;
    this.renderer.domElement.setAttribute("aria-hidden", "true");
    container.appendChild(this.renderer.domElement);

    this.labelRenderer = new CSS2DRenderer();
    this.labelRenderer.domElement.className = "label-layer";
    container.appendChild(this.labelRenderer.domElement);

    this.camera = new THREE.PerspectiveCamera(45, 1, 0.1, 100);
    this.camera.position.copy(CAMERA_HOME);

    this.controls = new OrbitControls(this.camera, this.labelRenderer.domElement);
    this.controls.target.copy(CAMERA_TARGET);
    this.controls.enableDamping = !options.reducedMotion;
    this.controls.enablePan = false;
    this.controls.minDistance = 6;
    this.controls.maxDistance = 16;
    this.controls.minPolarAngle = 0.35;
    this.controls.maxPolarAngle = 1.2;
    this.controls.addEventListener("change", () => this.requestRender());

    this.scene.background = new THREE.Color("#eef1f5");
    this.buildRoom();

    this.labelRenderer.domElement.addEventListener("click", (e) => this.handleClick(e));
    new ResizeObserver(() => this.resize()).observe(container);
    document.addEventListener("visibilitychange", () => this.requestRender());
    this.resize();
    this.loop(0);
  }

  // ---- sahne kurulumu -------------------------------------------------------------------

  private buildRoom(): void {
    this.scene.add(new THREE.AmbientLight("#ffffff", 1.6));
    const sun = new THREE.DirectionalLight("#ffffff", 1.4);
    sun.position.set(4, 10, 6);
    this.scene.add(sun);

    const floor = new THREE.Mesh(
      new THREE.PlaneGeometry(12, 10),
      new THREE.MeshStandardMaterial({ color: "#d9dde3" }),
    );
    floor.rotation.x = -Math.PI / 2;
    this.scene.add(floor);

    const wallMaterial = new THREE.MeshStandardMaterial({ color: "#f8f9fb" });
    const back = new THREE.Mesh(new THREE.BoxGeometry(12, 3.6, 0.15), wallMaterial);
    back.position.set(0, 1.8, -5);
    const left = new THREE.Mesh(new THREE.BoxGeometry(0.15, 3.6, 10), wallMaterial);
    left.position.set(-6, 1.8, 0);
    const right = left.clone();
    right.position.x = 6;
    this.scene.add(back, left, right);

    this.buildBoard();
  }

  private buildBoard(): void {
    this.boardCanvas = document.createElement("canvas");
    this.boardCanvas.width = 512;
    this.boardCanvas.height = 256;
    this.boardTexture = new THREE.CanvasTexture(this.boardCanvas);
    this.boardTexture.colorSpace = THREE.SRGBColorSpace;
    const board = new THREE.Mesh(
      new THREE.PlaneGeometry(4, 2),
      new THREE.MeshBasicMaterial({ map: this.boardTexture }),
    );
    board.position.set(0, 2.45, -4.9);
    this.scene.add(board);
    this.updateBoard(0, 0);
  }

  private buildDesk(role: RoleState): THREE.Group {
    const desk = new THREE.Group();
    const wood = new THREE.MeshStandardMaterial({ color: "#b08968" });
    const top = new THREE.Mesh(new THREE.BoxGeometry(1.8, 0.08, 0.9), wood);
    top.position.y = 0.75;
    desk.add(top);
    for (const [x, z] of [[-0.8, -0.38], [0.8, -0.38], [-0.8, 0.38], [0.8, 0.38]]) {
      const leg = new THREE.Mesh(new THREE.BoxGeometry(0.06, 0.75, 0.06), wood);
      leg.position.set(x, 0.375, z);
      desk.add(leg);
    }
    const screen = new THREE.Mesh(
      new THREE.BoxGeometry(0.8, 0.5, 0.05),
      new THREE.MeshStandardMaterial({ color: "#343a40" }),
    );
    screen.position.set(0, 1.1, 0.25);
    desk.add(screen);
    desk.position.set(role.desk.x, 0, role.desk.z);
    // Grubun +z ekseni odanın merkezine döner; ekran masanın merkeze yakın kenarındadır,
    // avatar ise masanın dış tarafında oturup ekrana (ve odaya) bakar.
    desk.lookAt(0, 0, 0);
    return desk;
  }

  private buildAvatar(role: RoleState): AvatarParts {
    const group = new THREE.Group();
    group.userData.roleId = role.role_id;
    const color = new THREE.Color(role.color);
    const bodyMaterial = new THREE.MeshStandardMaterial({ color, transparent: true });
    const headMaterial = new THREE.MeshStandardMaterial({ color: "#f1d3b3", transparent: true });
    const body = new THREE.Mesh(new THREE.CylinderGeometry(0.28, 0.34, 1.0, 16), bodyMaterial);
    body.position.y = 0.5;
    const head = new THREE.Mesh(new THREE.SphereGeometry(0.24, 16, 12), headMaterial);
    head.position.y = 1.25;
    const ring = new THREE.Mesh(
      new THREE.RingGeometry(0.45, 0.55, 32),
      new THREE.MeshBasicMaterial({ color: "#ffd43b", side: THREE.DoubleSide }),
    );
    ring.rotation.x = -Math.PI / 2;
    ring.position.y = 0.02;
    ring.visible = false;
    for (const mesh of [body, head]) mesh.userData.roleId = role.role_id;
    group.add(body, head, ring);

    const label = document.createElement("div");
    label.className = "avatar-label";
    const labelObject = new CSS2DObject(label);
    labelObject.position.set(0, 1.75, 0);
    group.add(labelObject);

    // Avatar masanın dış tarafında durur (merkezden uzak kenar).
    const toCenter = new THREE.Vector2(-role.desk.x, -role.desk.z).normalize();
    group.position.set(role.desk.x - toCenter.x * 0.85, 0, role.desk.z - toCenter.y * 0.85);
    return { group, materials: [bodyMaterial, headMaterial], ring, label };
  }

  // ---- dışarıya açık işlemler -----------------------------------------------------------

  setRoles(roles: RoleState[], connected: boolean, selectedRoleId: string | null): void {
    for (const role of roles) {
      let avatar = this.avatars.get(role.role_id);
      if (!avatar) {
        this.scene.add(this.buildDesk(role));
        avatar = this.buildAvatar(role);
        this.avatars.set(role.role_id, avatar);
        this.scene.add(avatar.group);
      }
      const status = connected ? (ROLE_STATUS_LABELS[role.status] ?? role.status) : "Bağlantı yok";
      avatar.label.innerHTML = "";
      const name = document.createElement("strong");
      name.textContent = role.display_name;
      const badge = document.createElement("span");
      badge.className = `status status-${connected ? role.status : "offline"}`;
      badge.textContent = status;
      avatar.label.append(name, badge);
      avatar.label.classList.toggle("selected", role.role_id === selectedRoleId);
      avatar.ring.visible = role.role_id === selectedRoleId;
      for (const material of avatar.materials) material.opacity = connected ? 1 : 0.35;
    }
    this.requestRender();
  }

  updateBoard(totalCases: number, waitingCases: number): void {
    const ctx = this.boardCanvas.getContext("2d");
    if (!ctx) return;
    ctx.fillStyle = "#1f3b2c";
    ctx.fillRect(0, 0, 512, 256);
    ctx.strokeStyle = "#8d6e4f";
    ctx.lineWidth = 14;
    ctx.strokeRect(0, 0, 512, 256);
    ctx.fillStyle = "#f8f9fa";
    ctx.font = "bold 40px system-ui, sans-serif";
    ctx.textAlign = "center";
    ctx.fillText("Ortak Pano", 256, 60);
    ctx.font = "30px system-ui, sans-serif";
    ctx.fillText(`Vaka sayısı: ${totalCases}`, 256, 112);
    ctx.fillText(`Analiz bekleyen: ${waitingCases}`, 256, 156);
    this.boardTexture.needsUpdate = true;
    this.requestRender();
  }

  setEnabled(enabled: boolean): void {
    this.enabled = enabled;
    this.renderer.domElement.style.visibility = enabled ? "visible" : "hidden";
    this.labelRenderer.domElement.style.visibility = enabled ? "visible" : "hidden";
    this.requestRender();
  }

  resetCamera(): void {
    this.camera.position.copy(CAMERA_HOME);
    this.controls.target.copy(CAMERA_TARGET);
    this.controls.update();
    this.requestRender();
  }

  requestRender(): void {
    this.dirty = true;
  }

  // ---- iç işler ------------------------------------------------------------------------

  private handleClick(event: MouseEvent): void {
    const rect = this.renderer.domElement.getBoundingClientRect();
    this.pointer.set(
      ((event.clientX - rect.left) / rect.width) * 2 - 1,
      -((event.clientY - rect.top) / rect.height) * 2 + 1,
    );
    this.raycaster.setFromCamera(this.pointer, this.camera);
    const targets = [...this.avatars.values()].map((a) => a.group);
    const hit = this.raycaster.intersectObjects(targets, true).find((h) => h.object.userData.roleId);
    if (hit) this.options.onSelectRole(hit.object.userData.roleId as string);
  }

  private resize(): void {
    const { clientWidth: width, clientHeight: height } = this.options.container;
    if (width === 0 || height === 0) return;
    this.renderer.setSize(width, height, false);
    this.renderer.domElement.style.width = `${width}px`;
    this.renderer.domElement.style.height = `${height}px`;
    this.labelRenderer.setSize(width, height);
    this.camera.aspect = width / height;
    this.camera.updateProjectionMatrix();
    this.requestRender();
  }

  private loop = (time: number): void => {
    this.frameHandle = requestAnimationFrame(this.loop);
    if (document.hidden || !this.enabled) return;
    if (time - this.lastFrame < FRAME_INTERVAL_MS) return;
    // Sönümleme (damping) hareketi sürerken controls.update() true döner.
    const moving = this.controls.update();
    if (!this.dirty && !moving) return;
    this.lastFrame = time;
    this.dirty = false;
    this.renderer.render(this.scene, this.camera);
    this.labelRenderer.render(this.scene, this.camera);
  };

  dispose(): void {
    cancelAnimationFrame(this.frameHandle);
    this.controls.dispose();
    this.renderer.dispose();
  }
}
