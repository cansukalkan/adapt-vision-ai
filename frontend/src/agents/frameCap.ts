// FPS sınırı (needs §28.6: 30 FPS tavanı). Saf fonksiyon: test edilebilir.
//
// Eski kural "son kareden bu yana < 33,3 ms ise çizme; çizince zamanı sıfırla" idi. 60 Hz ekranda
// kare fırsatları 16,7 ms arayla gelir; ikinci fırsat zaman sapmasıyla 33,2 ms'ye düşünce kare bir
// sonrakine (50 ms) kayar ve ortalama ~24 FPS'e iner (gerçek ekranda 22–24 ölçüldü). Yeni kural:
// küçük bir tolerans tanır ve fazla süreyi bir sonraki kareye devreder; ortalama tavana oturur.

export const FRAME_TOLERANCE_MS = 2;

/** Dönüş: çizilecekse yeni "son kare" zamanı, çizilmeyecekse null. */
export function nextFrame(now: number, lastFrame: number, frameMs: number): number | null {
  const elapsed = now - lastFrame;
  if (elapsed < frameMs - FRAME_TOLERANCE_MS) return null;
  // Uzun bir duraklamadan sonra (sekme gizlendi vb.) birikmiş borç taşınmaz.
  if (elapsed > frameMs * 3) return now;
  // "Son kare" zamanı tam aralık sayısı kadar ilerler: sapma birikmez, tavan aşılmaz.
  const intervals = Math.max(1, Math.floor((elapsed + FRAME_TOLERANCE_MS) / frameMs));
  return lastFrame + intervals * frameMs;
}
