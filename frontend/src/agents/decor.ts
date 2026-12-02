// Ofis dekoru: ahşap parke, bej duvarlar, pencereler, kitaplık, saat ve masa üstü bilgisayarlar.
// Hepsi düşük poligonlu ve dokular bir kez üretilir (needs §28.6: hafif sahne, gölge yok).

import * as THREE from "three";

export const OFFICE_COLORS = {
  background: "#efe6d8",
  wall: "#efe2cf",
  baseboard: "#7a5536",
  frame: "#6b4a31",
  glass: "#cfe6f5",
  sky: "#e8f3fb",
  desk: "#b8895a",
  deskLeg: "#7d5a3c",
  runner: "#9c7656",
  runnerEdge: "#7a5536",
  beige: "#e9dcc6",
};

/** Ahşap parke dokusu: farklı tonlarda yatay tahtalar. */
export function parquetTexture(width: number, depth: number): THREE.CanvasTexture {
  const canvas = document.createElement("canvas");
  canvas.width = 512;
  canvas.height = 512;
  const ctx = canvas.getContext("2d")!;
  const tones = ["#c9a27a", "#c19870", "#cfa982", "#bb9169", "#c6a078", "#d2ad86"];
  const rowH = 64;
  let seed = 7;
  const rand = () => ((seed = (seed * 9301 + 49297) % 233280) / 233280);
  for (let y = 0; y < 512; y += rowH) {
    let x = -Math.floor(rand() * 200);
    while (x < 512) {
      const w = 180 + Math.floor(rand() * 160);
      ctx.fillStyle = tones[Math.floor(rand() * tones.length)];
      ctx.fillRect(x, y, w, rowH);
      ctx.strokeStyle = "rgba(90, 60, 35, .10)"; // damar
      for (let k = 0; k < 4; k += 1) {
        ctx.beginPath();
        const gy = y + 10 + rand() * (rowH - 20);
        ctx.moveTo(x + 6, gy);
        ctx.bezierCurveTo(x + w * 0.3, gy + 4, x + w * 0.6, gy - 4, x + w - 6, gy);
        ctx.stroke();
      }
      ctx.fillStyle = "rgba(80, 52, 30, .35)"; // tahta ek yeri
      ctx.fillRect(x + w - 2, y, 2, rowH);
      x += w;
    }
    ctx.fillStyle = "rgba(80, 52, 30, .4)";
    ctx.fillRect(0, y + rowH - 2, 512, 2);
  }
  const texture = new THREE.CanvasTexture(canvas);
  texture.colorSpace = THREE.SRGBColorSpace;
  texture.wrapS = texture.wrapT = THREE.RepeatWrapping;
  texture.repeat.set(width / 5, depth / 5);
  texture.anisotropy = 4;
  return texture;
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

const mat = (color: string) => new THREE.MeshLambertMaterial({ color });
const box = (w: number, h: number, d: number, material: THREE.Material) => new THREE.Mesh(new THREE.BoxGeometry(w, h, d), material);

/** Duvardaki ahşap çerçeveli pencere. `facing` pencerenin odaya bakan yönüdür. */
export function windowMesh(width: number, height: number): THREE.Group {
  const group = new THREE.Group();
  const frame = mat(OFFICE_COLORS.frame);
  const glass = new THREE.MeshBasicMaterial({ color: OFFICE_COLORS.glass });
  const pane = new THREE.Mesh(new THREE.PlaneGeometry(width, height), glass);
  const sky = new THREE.Mesh(new THREE.PlaneGeometry(width, height * 0.45), new THREE.MeshBasicMaterial({ color: OFFICE_COLORS.sky }));
  sky.position.set(0, height * 0.275, 0.002);
  group.add(pane, sky);
  const t = 0.1;
  for (const [x, y, w, h] of [
    [0, height / 2, width + t, t], [0, -height / 2, width + t, t], // üst / alt
    [-width / 2, 0, t, height], [width / 2, 0, t, height], // yanlar
    [0, 0, 0.06, height], [0, height * 0.05, width, 0.05], // kayıtlar
  ] as const) {
    const bar = box(w, h, 0.08, frame);
    bar.position.set(x, y, 0.03);
    group.add(bar);
  }
  const sill = box(width + 0.3, 0.07, 0.22, frame);
  sill.position.set(0, -height / 2 - 0.06, 0.1);
  group.add(sill);
  return group;
}

/** Renkli kitaplarla ahşap kitaplık (sırtı duvara dayalı, ön yüzü +z). */
export function bookshelf(): THREE.Group {
  const group = new THREE.Group();
  const wood = mat("#8a6142");
  const body = box(1.6, 2.0, 0.42, wood);
  body.position.y = 1.0;
  group.add(body);
  const inner = box(1.46, 1.86, 0.02, mat("#5e412c"));
  inner.position.set(0, 1.0, 0.2);
  group.add(inner);
  const colors = ["#a33b2e", "#2f5d8a", "#d0a248", "#3e7a4f", "#6d4c8c", "#c26a3d", "#e7dcc6"];
  for (let shelf = 0; shelf < 4; shelf += 1) {
    const y = 0.18 + shelf * 0.46;
    const plank = box(1.5, 0.04, 0.38, wood);
    plank.position.set(0, y, 0.02);
    group.add(plank);
    let x = -0.66;
    let k = shelf * 3;
    while (x < 0.6) {
      const w = 0.07 + ((k * 37) % 5) * 0.012;
      const h = 0.26 + ((k * 53) % 4) * 0.03;
      const book = box(w, h, 0.26, mat(colors[k % colors.length]));
      book.position.set(x + w / 2, y + 0.02 + h / 2, 0.06);
      group.add(book);
      x += w + 0.012;
      k += 1;
    }
  }
  return group;
}

/** Su sebili. */
export function waterCooler(): THREE.Group {
  const group = new THREE.Group();
  const base = box(0.45, 1.0, 0.45, mat("#e8e4dc"));
  base.position.y = 0.5;
  const bottle = new THREE.Mesh(new THREE.CylinderGeometry(0.17, 0.17, 0.45, 14),
    new THREE.MeshLambertMaterial({ color: "#9fd3f2", transparent: true, opacity: 0.85 }));
  bottle.position.y = 1.25;
  group.add(base, bottle);
  return group;
}

/** Duvar saati. */
export function wallClock(): THREE.Group {
  const group = new THREE.Group();
  const rim = new THREE.Mesh(new THREE.CylinderGeometry(0.42, 0.42, 0.06, 28), mat(OFFICE_COLORS.frame));
  rim.rotation.x = Math.PI / 2;
  const face = new THREE.Mesh(new THREE.CircleGeometry(0.36, 28), new THREE.MeshBasicMaterial({ color: "#fbf7ef" }));
  face.position.z = 0.035;
  const hand = new THREE.MeshBasicMaterial({ color: "#2b2118" });
  const hour = box(0.04, 0.2, 0.01, hand);
  hour.position.set(0.05, 0.07, 0.045);
  hour.rotation.z = -0.7;
  const minute = box(0.03, 0.3, 0.01, hand);
  minute.position.set(-0.06, 0.12, 0.05);
  minute.rotation.z = 0.5;
  group.add(rim, face, hour, minute);
  return group;
}

/**
 * Masa üstü bilgisayar seti: ekran (ön yüzü ajana bakar), klavye, fare, kupa ve masa altı kasa.
 * Ekran malzemesi durum rengini taşır (çalışıyor = mavi, hata = kırmızı).
 */
export function workstation(screen: THREE.MeshBasicMaterial): THREE.Group {
  const group = new THREE.Group();
  const shell = mat("#23272e");
  const monitor = box(0.86, 0.52, 0.05, shell);
  monitor.position.set(0, 1.16, 0.2);
  const face = new THREE.Mesh(new THREE.PlaneGeometry(0.78, 0.45), screen);
  face.position.set(0, 1.16, 0.172);
  face.rotation.y = Math.PI; // ajana bakar
  const neck = box(0.07, 0.24, 0.05, shell);
  neck.position.set(0, 0.9, 0.24);
  const foot = box(0.32, 0.02, 0.2, shell);
  foot.position.set(0, 0.8, 0.22);
  const logo = new THREE.Mesh(new THREE.CircleGeometry(0.04, 16), new THREE.MeshBasicMaterial({ color: "#8fa3c7" }));
  logo.position.set(0, 1.18, 0.226); // arka yüzde küçük ışıklı logo
  const keyboard = box(0.52, 0.025, 0.17, mat("#e9ecef"));
  keyboard.position.set(-0.04, 0.81, -0.14);
  const keys = box(0.48, 0.006, 0.13, mat("#ced4da"));
  keys.position.set(-0.04, 0.826, -0.14);
  const mouse = box(0.07, 0.03, 0.11, mat("#dee2e6"));
  mouse.position.set(0.34, 0.81, -0.14);
  const mug = new THREE.Mesh(new THREE.CylinderGeometry(0.05, 0.045, 0.11, 12), mat("#f1ece4"));
  mug.position.set(-0.6, 0.855, -0.05);
  const coffee = new THREE.Mesh(new THREE.CircleGeometry(0.042, 12), mat("#5b3a24"));
  coffee.rotation.x = -Math.PI / 2;
  coffee.position.set(-0.6, 0.905, -0.05);
  const tower = box(0.22, 0.48, 0.48, shell);
  tower.position.set(0.6, 0.25, 0.05);
  const power = new THREE.Mesh(new THREE.CircleGeometry(0.018, 10), new THREE.MeshBasicMaterial({ color: "#74c0fc" }));
  power.position.set(0.6, 0.42, 0.292);
  group.add(monitor, face, neck, foot, logo, keyboard, keys, mouse, mug, coffee, tower, power);
  return group;
}
