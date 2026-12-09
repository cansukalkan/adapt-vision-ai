// Ofis dekoru (modern açık ofis): cilalı beton zemin, beyaz duvarlar, şehir manzaralı pencereler,
// siyah metal ayaklı ahşap masalar, siyah ofis sandalyeleri, beyaz ekranlar, bitkiler, siyah raflar,
// oturma köşesi ve yazıcı. Hepsi kodla üretilir; geometri ve malzemeler paylaşılır, dokular bir kez
// çizilir (needs §28.6: hafif sahne, gölge yok).

import * as THREE from "three";

export const OFFICE_COLORS = {
  background: "#e9ecef",
  wall: "#f5f6f7",
  baseboard: "#3a3d42",
  metal: "#1f2226",
  frame: "#25282d",
  desk: "#c98a4b",
  corridor: "#cfd3d8",
  rugBase: "#e4e7ea",
};

// ---- paylaşılan malzemeler ----------------------------------------------------------------
const lambert = new Map<string, THREE.MeshLambertMaterial>();
/** Aynı renk için tek malzeme (bellek ve çizim maliyeti azalır). */
export function mat(color: string): THREE.MeshLambertMaterial {
  let m = lambert.get(color);
  if (!m) {
    m = new THREE.MeshLambertMaterial({ color });
    lambert.set(color, m);
  }
  return m;
}
const boxGeo = new Map<string, THREE.BoxGeometry>();
function box(w: number, h: number, d: number, material: THREE.Material): THREE.Mesh {
  const key = `${w}|${h}|${d}`;
  let g = boxGeo.get(key);
  if (!g) {
    g = new THREE.BoxGeometry(w, h, d);
    boxGeo.set(key, g);
  }
  return new THREE.Mesh(g, material);
}
function cyl(rt: number, rb: number, h: number, material: THREE.Material, seg = 14): THREE.Mesh {
  return new THREE.Mesh(new THREE.CylinderGeometry(rt, rb, h, seg), material);
}

// ---- dokular --------------------------------------------------------------------------------
/** Açık gri cilalı beton: hafif benek ve büyük plaka derzleri. */
export function concreteTexture(width: number, depth: number): THREE.CanvasTexture {
  const canvas = document.createElement("canvas");
  canvas.width = 512;
  canvas.height = 512;
  const ctx = canvas.getContext("2d")!;
  ctx.fillStyle = "#d8dbdf";
  ctx.fillRect(0, 0, 512, 512);
  let seed = 11;
  const rand = () => ((seed = (seed * 9301 + 49297) % 233280) / 233280);
  for (let i = 0; i < 2600; i += 1) {
    const v = 200 + Math.floor(rand() * 40);
    ctx.fillStyle = `rgba(${v}, ${v + 2}, ${v + 5}, ${0.25 + rand() * 0.35})`;
    ctx.fillRect(rand() * 512, rand() * 512, 1 + rand() * 3, 1 + rand() * 3);
  }
  for (let i = 0; i < 14; i += 1) { // yumuşak lekeler
    const g = ctx.createRadialGradient(rand() * 512, rand() * 512, 0, rand() * 512, rand() * 512, 120);
    g.addColorStop(0, "rgba(255,255,255,.10)");
    g.addColorStop(1, "rgba(255,255,255,0)");
    ctx.fillStyle = g;
    ctx.fillRect(0, 0, 512, 512);
  }
  ctx.strokeStyle = "rgba(120,126,134,.35)"; // plaka derzleri
  ctx.lineWidth = 2;
  ctx.strokeRect(1, 1, 510, 510);
  const texture = new THREE.CanvasTexture(canvas);
  texture.colorSpace = THREE.SRGBColorSpace;
  texture.wrapS = texture.wrapT = THREE.RepeatWrapping;
  texture.repeat.set(width / 4, depth / 4);
  texture.anisotropy = 4;
  return texture;
}

let cityTexture: THREE.CanvasTexture | null = null;
/** Pencereden görünen şehir: açık gökyüzü, uzak binalar ve ağaç tepeleri. */
function cityViewTexture(): THREE.CanvasTexture {
  if (cityTexture) return cityTexture;
  const canvas = document.createElement("canvas");
  canvas.width = 512;
  canvas.height = 256;
  const ctx = canvas.getContext("2d")!;
  const sky = ctx.createLinearGradient(0, 0, 0, 256);
  sky.addColorStop(0, "#cfe6f3");
  sky.addColorStop(1, "#eef6fa");
  ctx.fillStyle = sky;
  ctx.fillRect(0, 0, 512, 256);
  let seed = 5;
  const rand = () => ((seed = (seed * 9301 + 49297) % 233280) / 233280);
  for (let layer = 0; layer < 2; layer += 1) {
    let x = 0;
    while (x < 512) {
      const w = 30 + rand() * 50;
      const h = (layer ? 70 : 120) + rand() * (layer ? 60 : 90);
      ctx.fillStyle = layer ? "#c6d3dc" : "#dbe4ea";
      ctx.fillRect(x, 256 - h - (layer ? 0 : 20), w, h);
      ctx.fillStyle = layer ? "#b3c3cf" : "#cad7df";
      for (let wy = 256 - h + 8; wy < 236; wy += 14) {
        for (let wx = x + 6; wx < x + w - 6; wx += 10) ctx.fillRect(wx, wy, 5, 7);
      }
      x += w + 4;
    }
  }
  ctx.fillStyle = "#9cc47a"; // ağaç tepeleri
  for (let i = 0; i < 18; i += 1) {
    ctx.beginPath();
    ctx.arc(rand() * 512, 238 + rand() * 12, 16 + rand() * 18, 0, Math.PI * 2);
    ctx.fill();
  }
  cityTexture = new THREE.CanvasTexture(canvas);
  cityTexture.colorSpace = THREE.SRGBColorSpace;
  return cityTexture;
}

let screenTexture: THREE.CanvasTexture | null = null;
/** Bilgisayar ekranı: pencere çubuğu, satırlar ve küçük grafik (bütün masalarda ortak doku). */
export function screenUiTexture(): THREE.CanvasTexture {
  if (screenTexture) return screenTexture;
  const canvas = document.createElement("canvas");
  canvas.width = 256;
  canvas.height = 160;
  const ctx = canvas.getContext("2d")!;
  ctx.fillStyle = "#f1f5fb";
  ctx.fillRect(0, 0, 256, 160);
  ctx.fillStyle = "#2f54eb";
  ctx.fillRect(0, 0, 256, 18);
  ctx.fillStyle = "#dbe3f0";
  ctx.fillRect(0, 18, 58, 142);
  ctx.fillStyle = "#9aa8bf";
  for (let i = 0; i < 6; i += 1) ctx.fillRect(8, 30 + i * 20, 40, 6);
  ctx.fillStyle = "#c3cede";
  for (let i = 0; i < 4; i += 1) ctx.fillRect(70, 30 + i * 14, 120 - i * 18, 6);
  ctx.strokeStyle = "#2f9e44";
  ctx.lineWidth = 4;
  ctx.beginPath();
  [[70, 140], [100, 118], [130, 126], [160, 98], [190, 104], [230, 84]].forEach(([x, y], i) =>
    i ? ctx.lineTo(x, y) : ctx.moveTo(x, y));
  ctx.stroke();
  screenTexture = new THREE.CanvasTexture(canvas);
  screenTexture.colorSpace = THREE.SRGBColorSpace;
  return screenTexture;
}

// ---- yapı ----------------------------------------------------------------------------------
/** İnce siyah çerçeveli, şehir manzaralı büyük pencere (ön yüzü +z). */
export function cityWindow(width: number, height: number): THREE.Group {
  const group = new THREE.Group();
  const view = new THREE.Mesh(new THREE.PlaneGeometry(width, height), new THREE.MeshBasicMaterial({ map: cityViewTexture() }));
  group.add(view);
  const frame = mat(OFFICE_COLORS.frame);
  const t = 0.07;
  const bars: [number, number, number, number][] = [
    [0, height / 2, width + t, t], [0, -height / 2, width + t, t], [-width / 2, 0, t, height], [width / 2, 0, t, height],
  ];
  const panes = Math.max(2, Math.round(width / 1.3));
  for (let i = 1; i < panes; i += 1) bars.push([-width / 2 + (width * i) / panes, 0, 0.04, height]);
  for (const [x, y, w, h] of bars) {
    const bar = box(w, h, 0.06, frame);
    bar.position.set(x, y, 0.03);
    group.add(bar);
  }
  return group;
}

/** Duvar saati (siyah çerçeve). */
export function wallClock(): THREE.Group {
  const group = new THREE.Group();
  const rim = cyl(0.4, 0.4, 0.06, mat(OFFICE_COLORS.frame), 28);
  rim.rotation.x = Math.PI / 2;
  const face = new THREE.Mesh(new THREE.CircleGeometry(0.34, 28), new THREE.MeshBasicMaterial({ color: "#fbfbfb" }));
  face.position.z = 0.035;
  const hand = new THREE.MeshBasicMaterial({ color: "#1f2226" });
  const hour = box(0.035, 0.18, 0.01, hand);
  hour.position.set(0.05, 0.06, 0.045);
  hour.rotation.z = -0.7;
  const minute = box(0.025, 0.28, 0.01, hand);
  minute.position.set(-0.06, 0.11, 0.05);
  minute.rotation.z = 0.5;
  group.add(rim, face, hour, minute);
  return group;
}

// ---- mobilya -------------------------------------------------------------------------------
/** Ahşap üst tabla, iki yanda siyah metal çerçeve ayak (masa yerel ekseninde, 1,7 × 0,85). */
export function deskFrame(): THREE.Group {
  const group = new THREE.Group();
  const top = box(1.7, 0.06, 0.85, mat(OFFICE_COLORS.desk));
  top.position.y = 0.76;
  group.add(top);
  const metal = mat(OFFICE_COLORS.metal);
  for (const x of [-0.8, 0.8]) {
    for (const z of [-0.37, 0.37]) {
      const post = box(0.05, 0.73, 0.05, metal);
      post.position.set(x, 0.365, z);
      group.add(post);
    }
    const foot = box(0.05, 0.04, 0.8, metal);
    foot.position.set(x, 0.02, 0);
    const rail = box(0.05, 0.04, 0.8, metal);
    rail.position.set(x, 0.71, 0);
    group.add(foot, rail);
  }
  return group;
}

/** Siyah ofis sandalyesi: koltuk, sırt, kolçak, gaz piston ve beş kollu ayak (önü +z). */
export function officeChair(): THREE.Group {
  const group = new THREE.Group();
  const black = mat("#26292e");
  const seat = box(0.52, 0.09, 0.5, black);
  seat.position.y = 0.48;
  const back = box(0.48, 0.56, 0.07, black);
  back.position.set(0, 0.82, -0.25);
  back.rotation.x = -0.1;
  const post = cyl(0.03, 0.03, 0.32, mat("#8a8f96"), 8);
  post.position.y = 0.28;
  group.add(seat, back, post);
  for (const x of [-0.28, 0.28]) {
    const arm = box(0.05, 0.04, 0.32, black);
    arm.position.set(x, 0.66, -0.02);
    const armPost = box(0.04, 0.16, 0.04, black);
    armPost.position.set(x, 0.58, -0.05);
    group.add(arm, armPost);
  }
  for (let i = 0; i < 5; i += 1) {
    const leg = box(0.05, 0.04, 0.3, black);
    const a = (i / 5) * Math.PI * 2;
    leg.position.set(Math.sin(a) * 0.15, 0.06, Math.cos(a) * 0.15);
    leg.rotation.y = a;
    group.add(leg);
  }
  return group;
}

/**
 * Masa üstü bilgisayar seti: beyaz tek parça ekran (ön yüzü ajana bakar), klavye, fare, kupa,
 * masa altında çöp kutusu. Ekran malzemesi durum rengini taşır (çalışıyor = mavi, hata = kırmızı).
 */
export function workstation(screen: THREE.MeshBasicMaterial, withPlant: boolean): THREE.Group {
  const group = new THREE.Group();
  const silver = mat("#e6e8eb");
  const monitor = box(0.84, 0.54, 0.04, silver);
  monitor.position.set(0, 1.18, 0.2);
  const chin = box(0.84, 0.1, 0.045, mat("#d6d9dd"));
  chin.position.set(0, 0.88, 0.2);
  const face = new THREE.Mesh(new THREE.PlaneGeometry(0.76, 0.44), screen);
  face.position.set(0, 1.2, 0.178);
  face.rotation.y = Math.PI; // ajana bakar
  const neck = box(0.16, 0.2, 0.03, silver);
  neck.position.set(0, 0.86, 0.25);
  neck.rotation.x = 0.25;
  const foot = box(0.26, 0.015, 0.2, silver);
  foot.position.set(0, 0.795, 0.24);
  const keyboard = box(0.5, 0.02, 0.16, mat("#f4f5f6"));
  keyboard.position.set(-0.04, 0.8, -0.14);
  const keys = box(0.46, 0.006, 0.12, mat("#dcdfe3"));
  keys.position.set(-0.04, 0.813, -0.14);
  const mouse = box(0.07, 0.025, 0.11, mat("#f4f5f6"));
  mouse.position.set(0.34, 0.8, -0.14);
  const mug = cyl(0.045, 0.04, 0.1, mat("#f7f7f7"), 12);
  mug.position.set(-0.62, 0.84, -0.12);
  const bin = cyl(0.15, 0.12, 0.34, mat("#6c7178"), 14);
  bin.position.set(0.55, 0.17, 0.12);
  const paper = new THREE.Mesh(new THREE.IcosahedronGeometry(0.1, 0), mat("#fbfbfb"));
  paper.position.set(0.55, 0.33, 0.12);
  group.add(monitor, chin, face, neck, foot, keyboard, keys, mouse, mug, bin, paper);
  if (withPlant) {
    const plant = succulent();
    plant.position.set(0.62, 0.79, 0.22);
    group.add(plant);
  }
  return group;
}

// ---- bitkiler ------------------------------------------------------------------------------
const LEAF_GREENS = ["#2f7d3b", "#3d8f45", "#4f9e4f", "#2a6b35"];
function pot(radius: number, height: number, color = "#f7f7f5"): THREE.Mesh {
  const p = cyl(radius, radius * 0.78, height, mat(color), 16);
  p.position.y = height / 2;
  return p;
}
function soil(radius: number, y: number): THREE.Mesh {
  const s = new THREE.Mesh(new THREE.CircleGeometry(radius * 0.92, 14), mat("#4a3a2c"));
  s.rotation.x = -Math.PI / 2;
  s.position.y = y + 0.002;
  return s;
}

/** Masa üstü küçük sukulent / paşa kılıcı. */
export function succulent(): THREE.Group {
  const group = new THREE.Group();
  group.add(pot(0.06, 0.09), soil(0.06, 0.09));
  for (let i = 0; i < 6; i += 1) {
    const leaf = new THREE.Mesh(new THREE.ConeGeometry(0.022, 0.2 + (i % 3) * 0.04, 6), mat(LEAF_GREENS[i % 4]));
    const a = (i / 6) * Math.PI * 2;
    leaf.position.set(Math.sin(a) * 0.025, 0.18, Math.cos(a) * 0.025);
    leaf.rotation.set(Math.cos(a) * 0.25, 0, -Math.sin(a) * 0.25);
    group.add(leaf);
  }
  return group;
}

/** Uzun paşa kılıcı (sansevieria): beyaz saksıda dik, sivri yapraklar. */
export function snakePlant(scale = 1): THREE.Group {
  const group = new THREE.Group();
  group.add(pot(0.22, 0.36), soil(0.22, 0.36));
  for (let i = 0; i < 9; i += 1) {
    const h = 0.75 + ((i * 37) % 5) * 0.09;
    const leaf = new THREE.Mesh(new THREE.ConeGeometry(0.05, h, 4), mat(LEAF_GREENS[i % 4]));
    const a = (i / 9) * Math.PI * 2;
    const r = 0.06 + (i % 2) * 0.05;
    leaf.position.set(Math.sin(a) * r, 0.36 + h / 2, Math.cos(a) * r);
    leaf.rotation.set(Math.cos(a) * 0.16, a, -Math.sin(a) * 0.16);
    leaf.scale.set(1, 1, 0.35);
    group.add(leaf);
  }
  group.scale.setScalar(scale);
  return group;
}

/** Kauçuk / keman yapraklı incir ağacı: gövde ve yaprak kümeleri. */
export function fiddleTree(scale = 1): THREE.Group {
  const group = new THREE.Group();
  group.add(pot(0.26, 0.42), soil(0.26, 0.42));
  const trunk = cyl(0.035, 0.05, 1.1, mat("#6b4a2e"), 8);
  trunk.position.y = 0.95;
  group.add(trunk);
  const clusters: [number, number, number, number][] = [
    [0, 1.75, 0, 0.42], [0.22, 1.45, 0.1, 0.32], [-0.2, 1.38, -0.08, 0.3], [0.08, 1.2, -0.2, 0.26], [-0.1, 1.95, 0.12, 0.28],
  ];
  clusters.forEach(([x, y, z, r], i) => {
    const leaves = new THREE.Mesh(new THREE.IcosahedronGeometry(r, 1), mat(LEAF_GREENS[i % 4]));
    leaves.position.set(x, y, z);
    leaves.scale.set(1, 0.85, 1);
    group.add(leaves);
  });
  group.scale.setScalar(scale);
  return group;
}

/** Monstera: alçak, geniş, yassı yapraklar. */
export function monstera(scale = 1): THREE.Group {
  const group = new THREE.Group();
  group.add(pot(0.24, 0.34, "#e9e4dc"), soil(0.24, 0.34));
  for (let i = 0; i < 8; i += 1) {
    const a = (i / 8) * Math.PI * 2;
    const stem = cyl(0.012, 0.012, 0.5, mat("#3d7a3f"), 5);
    stem.position.set(Math.sin(a) * 0.12, 0.55, Math.cos(a) * 0.12);
    stem.rotation.set(Math.cos(a) * 0.6, 0, -Math.sin(a) * 0.6);
    const leaf = new THREE.Mesh(new THREE.SphereGeometry(0.2, 10, 6), mat(LEAF_GREENS[i % 4]));
    leaf.position.set(Math.sin(a) * 0.32, 0.72 + (i % 3) * 0.08, Math.cos(a) * 0.32);
    leaf.scale.set(1, 0.18, 0.75);
    leaf.rotation.y = a;
    leaf.rotation.x = 0.35;
    group.add(stem, leaf);
  }
  group.scale.setScalar(scale);
  return group;
}

/** Siyah metal raf: klasörler, kitaplar ve üstünde küçük bitki (ön yüzü +z). */
export function blackShelf(): THREE.Group {
  const group = new THREE.Group();
  const metal = mat(OFFICE_COLORS.metal);
  for (const x of [-0.78, 0.78]) {
    for (const z of [-0.17, 0.17]) {
      const post = box(0.04, 1.8, 0.04, metal);
      post.position.set(x, 0.9, z);
      group.add(post);
    }
  }
  const colors = ["#b4382f", "#f2f2f0", "#5d6670", "#2f5d8a", "#d4a548", "#3f7a52", "#e4e0d8"];
  for (let s = 0; s < 4; s += 1) {
    const y = 0.1 + s * 0.52;
    const plank = box(1.6, 0.03, 0.38, metal);
    plank.position.set(0, y, 0);
    group.add(plank);
    if (s === 3) continue;
    let x = -0.7;
    let k = s * 4;
    while (x < 0.62) {
      const w = 0.07 + ((k * 31) % 4) * 0.012;
      const h = 0.32 + ((k * 17) % 3) * 0.04;
      const binder = box(w, h, 0.28, mat(colors[k % colors.length]));
      binder.position.set(x + w / 2, y + 0.015 + h / 2, 0.02);
      group.add(binder);
      x += w + 0.01;
      k += 1;
    }
  }
  const plant = succulent();
  plant.scale.setScalar(1.6);
  plant.position.set(0.45, 1.68, 0);
  group.add(plant);
  return group;
}

/** Oturma köşesi: ahşap çerçeveli iki siyah koltuk ve küçük ahşap sehpa (bitkili). */
export function loungeSet(): THREE.Group {
  const group = new THREE.Group();
  const wood = mat(OFFICE_COLORS.desk);
  const cushion = mat("#2b2e33");
  for (const [x, rot] of [[-0.75, Math.PI / 2], [0.75, -Math.PI / 2]] as const) {
    const chair = new THREE.Group();
    const seat = box(0.7, 0.14, 0.62, cushion);
    seat.position.y = 0.38;
    const back = box(0.7, 0.5, 0.12, cushion);
    back.position.set(0, 0.68, -0.28);
    chair.add(seat, back);
    for (const sx of [-0.37, 0.37]) {
      const arm = box(0.06, 0.06, 0.66, wood);
      arm.position.set(sx, 0.56, 0);
      chair.add(arm);
      for (const sz of [-0.28, 0.28]) {
        const leg = box(0.05, 0.56, 0.05, wood);
        leg.position.set(sx, 0.28, sz);
        chair.add(leg);
      }
    }
    chair.position.set(x, 0, 0);
    chair.rotation.y = rot;
    group.add(chair);
  }
  const table = box(0.7, 0.05, 0.55, wood);
  table.position.y = 0.45;
  group.add(table);
  for (const [lx, lz] of [[-0.3, -0.22], [0.3, -0.22], [-0.3, 0.22], [0.3, 0.22]]) {
    const leg = box(0.04, 0.45, 0.04, mat(OFFICE_COLORS.metal));
    leg.position.set(lx, 0.225, lz);
    group.add(leg);
  }
  const plant = succulent();
  plant.scale.setScalar(1.4);
  plant.position.set(0, 0.475, 0);
  group.add(plant);
  return group;
}

/** Ahşap dolap üstünde ofis yazıcısı. */
export function printerStation(): THREE.Group {
  const group = new THREE.Group();
  const cabinet = box(0.9, 0.62, 0.55, mat(OFFICE_COLORS.desk));
  cabinet.position.y = 0.31;
  const body = box(0.62, 0.34, 0.46, mat("#eceef0"));
  body.position.y = 0.79;
  const lid = box(0.62, 0.06, 0.46, mat("#3a3d42"));
  lid.position.y = 0.99;
  const tray = box(0.4, 0.02, 0.2, mat("#ffffff"));
  tray.position.set(0, 0.72, 0.3);
  group.add(cabinet, body, lid, tray);
  return group;
}

/** Su sebili. */
export function waterCooler(): THREE.Group {
  const group = new THREE.Group();
  const base = box(0.42, 1.0, 0.42, mat("#eef0f2"));
  base.position.y = 0.5;
  const bottle = cyl(0.16, 0.16, 0.44, new THREE.MeshLambertMaterial({ color: "#a9d6f0", transparent: true, opacity: 0.85 }));
  bottle.position.y = 1.24;
  group.add(base, bottle);
  return group;
}
