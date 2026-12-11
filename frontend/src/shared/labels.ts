// Veri seti adlarının Türkçe karşılıkları (yalnız gösterim için; API İngilizce kimlik kullanır).

export const CATEGORY_TR: Record<string, string> = {
  capsule: "Kapsül", metal_nut: "Metal somun", tile: "Fayans", zipper: "Fermuar",
  pill: "Hap", screw: "Vida", bottle: "Şişe", cable: "Kablo", carpet: "Halı", grid: "Izgara",
  hazelnut: "Fındık", leather: "Deri", toothbrush: "Diş fırçası", transistor: "Transistör", wood: "Ahşap",
};

export const DEFECT_TR: Record<string, string> = {
  good: "sağlam", crack: "çatlak", faulty_imprint: "hatalı baskı", poke: "delik", scratch: "çizik",
  squeeze: "ezilme", bent: "eğilme", color: "renk hatası", flip: "ters dönmüş",
  glue_strip: "yapışkan şerit", gray_stroke: "gri leke", oil: "yağ lekesi", rough: "pürüzlü yüzey",
  broken_teeth: "kırık diş", combined: "birden çok kusur", fabric_border: "kumaş kenarı hatası",
  fabric_interior: "kumaş iç hatası", split_teeth: "ayrık diş", squeezed_teeth: "ezik diş",
  broken_large: "büyük kırık", broken_small: "küçük kırık", contamination: "kirlenme",
  bent_wire: "eğik tel", cable_swap: "kablo yer değişimi", cut_inner_insulation: "iç yalıtım kesiği",
  cut_outer_insulation: "dış yalıtım kesiği", missing_cable: "eksik kablo", missing_wire: "eksik tel",
  poke_insulation: "yalıtımda delik", cut: "kesik", hole: "delik", metal_contamination: "metal kirlenmesi",
  thread: "iplik", broken: "kırık", glue: "yapışkan", print: "baskı", fold: "kıvrım",
  pill_type: "farklı hap türü", manipulated_front: "bozuk ön yüz", scratch_head: "baş çiziği",
  scratch_neck: "boyun çiziği", thread_side: "yan diş hatası", thread_top: "üst diş hatası",
  defective: "kusurlu", bent_lead: "eğik bacak", cut_lead: "kesik bacak", damaged_case: "hasarlı gövde",
  misplaced: "yanlış yerleşim", liquid: "sıvı lekesi",
};

export function categoryName(id: string | null | undefined): string {
  if (!id) return "bilinmiyor";
  return CATEGORY_TR[id] ?? id;
}

export function defectName(id: string | null | undefined): string {
  if (!id) return "?";
  return DEFECT_TR[id] ?? id.replace(/_/g, " ");
}
