import { describe, expect, it } from "vitest";
import { describeAsset } from "./dom";
import { categoryName, defectName } from "./labels";

describe("Türkçe etiketler", () => {
  it("bilinen adları çevirir, bilinmeyeni okunur bırakır", () => {
    expect(categoryName("metal_nut")).toBe("Metal somun");
    expect(defectName("squeezed_teeth")).toBe("ezik diş");
    expect(defectName("new_defect")).toBe("new defect");
    expect(categoryName(null)).toBe("bilinmiyor");
  });

  it("görüntü açıklaması ürün ve kusuru Türkçe verir", () => {
    expect(describeAsset({ category: "capsule", is_anomaly: false, defect_type: "good" })).toBe("Kapsül · sağlam");
    expect(describeAsset({ category: "tile", is_anomaly: true, defect_type: "oil" })).toBe("Fayans · kusurlu: yağ lekesi");
  });
});
