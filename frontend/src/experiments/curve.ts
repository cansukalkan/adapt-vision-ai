// "Şimdiye kadarki en iyi" kalite–maliyet eğrisi (needs §12: best-so-far vs harcanan süre).
// Saf fonksiyon: çizimden ayrı test edilir.

export interface CurveCandidate {
  step_index: number;
  label: string;
  decision: string;
  auroc: number | null;
  wall_seconds: number | null;
  nominal_seconds?: number | null;
}

export interface CurvePoint {
  x: number; // birikmiş harcanan süre (sn)
  best: number; // o ana kadar kabul edilmiş en iyi AUROC
  candidate: CurveCandidate | null; // null: başlangıç noktası
}

/** ``nominal``: x ekseni nominal maliyet (Sprint 5, önbellekten bağımsız); yoksa gerçek süre. */
export function bestSoFar(baseline: number, candidates: CurveCandidate[], nominal = false): CurvePoint[] {
  const points: CurvePoint[] = [{ x: 0, best: baseline, candidate: null }];
  let spent = 0;
  let best = baseline;
  for (const c of [...candidates].sort((a, b) => a.step_index - b.step_index)) {
    spent += (nominal ? c.nominal_seconds : c.wall_seconds) ?? 0;
    if (c.decision === "accepted" && c.auroc !== null) best = c.auroc;
    points.push({ x: Math.round(spent * 100) / 100, best, candidate: c });
  }
  return points;
}

/** Eksen için yuvarlanmış [alt, üst] aralığı; başlangıç ve bütün aday puanlarını içerir. */
export function yDomain(points: CurvePoint[]): [number, number] {
  const values = points.flatMap((p) => [p.best, p.candidate?.auroc ?? p.best]);
  const lo = Math.floor((Math.min(...values) - 0.01) * 50) / 50;
  const hi = Math.ceil((Math.max(...values) + 0.01) * 50) / 50;
  return [Math.max(0, lo), Math.min(1, hi)];
}
