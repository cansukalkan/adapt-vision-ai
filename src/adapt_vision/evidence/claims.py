"""İddia–kaynak doğrulayıcı ve Bakım Danışmanı (needs §8.3, §13 "Kanıt/rapor", DEC-007).

Raporun her iddiası ya bir **araç sonucuna** (bu vakada ölçülen skor, kalite ölçümü) ya da
koleksiyondaki bir **pasaja** dayanmalıdır. Dayanağı olmayan iddia "desteksiz" işaretlenir ve
raporda öyle görünür; sistem onu doğruymuş gibi sunmaz.

Bakım Danışmanı yalnız **inceleme önceliği önerir**; operasyonel komut göndermez ve
olasılık/arıza teşhisi üretmez.
"""

from __future__ import annotations

from typing import Any

# Her iddia türü için kanıt sorgusu (koleksiyon İngilizcedir).
CLAIM_QUERIES = {
    "method": "nearest neighbor memory bank nominal patch features pretrained embeddings "
              "anomaly detection",
    "lighting": "lighting condition changes illumination robustness distribution shift",
    "blur": "blur sharpness image degradation robustness",
    "small_defect": "extremely small defects detection challenging",
}


def build_claims(case: dict[str, Any]) -> list[dict[str, Any]]:
    """Vakanın durumundan rapor iddiaları (ölçülen veya yöntem/koşul iddiaları)."""
    claims = [{"claim_id": "c_score", "kind": "measured",
               "text_tr": f"Skor {case['score']:.2f}, "
                          f"{case.get('reference_genitive', 'normal referans aralığının')} "
                          f"{'üstünde' if case['above'] else case.get('below_word', 'içinde')} "
                          f"(≤ "
                          f"{case['reference']:.2f}).",
               "tool_result_ids": case["score_result_ids"]},
              {"claim_id": "c_method", "kind": "literature", "topic": "method",
               "text_tr": "Önceden eğitilmiş ağ özellikleriyle normal bölgelere en yakın komşu "
                          "karşılaştırması, endüstriyel anomali tespitinde kullanılan bir "
                          "yöntemdir."}]
    flags = case.get("flags", [])
    if any(f in flags for f in ("underexposed", "overexposed", "low_contrast")):
        claims.append({"claim_id": "c_lighting", "kind": "literature", "topic": "lighting",
                       "text_tr": "Aydınlatma değişimi anomali tespit modellerinin "
                                  "dayanıklılığını sınayan gerçek bir dağılım kaymasıdır."})
    if "blur_warning" in flags:
        claims.append({"claim_id": "c_blur", "kind": "literature", "topic": "blur",
                       "text_tr": "Bulanıklık anomali skorunu güvenilmez kılabilir."})
    if case.get("verdict") == "insufficient_evidence":
        claims.append({"claim_id": "c_small", "kind": "literature", "topic": "small_defect",
                       "text_tr": "Çok küçük kusurlar güncel yöntemler için bile zordur; "
                                  "analizlerin çelişmesi bununla ilişkili olabilir."})
    return claims


# Pasaj, iddianın konusunu taşıyan en az bir terimi içermeli; genel bir kelime ("robustness")
# eşleşmesi başka konudaki bir pasajı yanlışlıkla destek yapmasın.
TOPIC_TERMS = {
    "method": {"nearest", "neighbor", "memory", "bank", "knn"},
    "lighting": {"lighting", "illumination"},
    "blur": {"blur", "blurry", "sharpnes", "defocu"},
    "small_defect": {"small"},
}


def attach_evidence(claims: list[dict[str, Any]], search) -> list[dict[str, Any]]:
    """Kanıt Araştırmacısı: literatür iddiaları için pasaj arar (bulamazsa boş bırakır)."""
    for claim in claims:
        if claim["kind"] == "literature":
            required = TOPIC_TERMS[claim["topic"]]
            claim["evidence"] = [hit for hit in search(CLAIM_QUERIES[claim["topic"]])
                                 if required & set(hit["matched_terms"])]
    return claims


def check_claims(claims: list[dict[str, Any]]) -> dict[str, Any]:
    """Denetçi: her iddianın dayanağı var mı?"""
    for claim in claims:
        if claim["kind"] == "measured":
            claim["supported"] = bool(claim.get("tool_result_ids"))
            claim["support"] = "araç sonucu"
        else:
            claim["supported"] = bool(claim.get("evidence"))
            claim["support"] = "pasaj" if claim["supported"] else "kanıt yok"
    supported = sum(c["supported"] for c in claims)
    return {"claims": claims, "supported": supported, "total": len(claims),
            "supported_ratio": round(supported / max(len(claims), 1), 3),
            "unsupported": [c["claim_id"] for c in claims if not c["supported"]]}


def maintenance_advice(verdict: str, above: bool, flags: list[str]) -> dict[str, Any]:
    """Bakım Danışmanı: inceleme önceliği önerisi (komut değil)."""
    if verdict == "insufficient_evidence":
        priority, text = "orta", ("Analizler çelişiyor: parçayı ayırıp ek fotoğraf (yakın çekim, "
                                  "farklı ışık) alın ve uzman görsel incelemesi isteyin.")
    elif above:
        priority, text = "yüksek", ("Normalden belirgin farklı bölge var: ısı haritasındaki "
                                    "bölgeye öncelikli uzman görsel incelemesi önerilir.")
    else:
        priority, text = "düşük", ("Normal referans aralığında: rutin örneklemeyle devam "
                                   "edilebilir; küçük kusurlar bu çözünürlükte kaçabilir.")
    if any(f in flags for f in ("underexposed", "overexposed", "low_contrast", "blur_warning")):
        text += " Görüntü kalitesi sorunlu; çekim koşulları düzeltilerek tekrar çekim önerilir."
    return {"priority": priority, "advice": text, "proposed_action": "none",
            "limits": "Öneridir; operasyonel komut gönderilmez. Arıza olasılığı veya kesin "
                      "neden iddia edilmez."}
