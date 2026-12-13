# ruff: noqa: E501  (rapor ve HTML metin kalıpları)
"""Öncelik 7 / DEC-018 §3: 60 vakalık değerlendirici çalışması ve değerlendiriciler arası uyum.

Komutlar:
    uv run python scripts/rater_study.py prepare   # 60 vakalık seti ve tek dosyalık değerlendirme sayfasını üretir
    uv run python scripts/rater_study.py report    # demo/rater_study/ratings/*.json → kappa raporu

Set: 15 ürün × (2 sağlam + 2 kusurlu), ``dev_confirm``'den tohum 20261213 ile. Final test kullanılmaz.
Değerlendirici ``demo/rater_study/index.html``'i tarayıcıda açar (sunucu gerekmez). Her vakada önce
yalnız görüntüye bakıp karar verir (aşama 1), sonra modelin önerisi, skoru ve ısı haritası
gösterilir ve son kararını verir (aşama 2). Sonunda "Kararları indir" ile ``degerlendirme_D1.json``
gibi bir dosya iner; dosya ``demo/rater_study/ratings/`` klasörüne konur.

**Kararlar uydurulmaz.** Klasörde dosya yoksa rapor "bekleniyor" der.
"""

from __future__ import annotations

import itertools
import json
import random
import sys
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STUDY = ROOT / "demo" / "rater_study"
SET_FILE = STUDY / "set.json"
RATINGS = STUDY / "ratings"
OUT_MD = ROOT / "docs" / "results" / "rater_study.md"
OUT_JSON = ROOT / "docs" / "results" / "rater_study.json"
SEED = 20261213
PER_PRODUCT = {"good": 2, "defect": 2}
SIDE = 448
TR = {"bottle": "şişe", "cable": "kablo", "capsule": "kapsül", "carpet": "halı", "grid": "ızgara",
      "hazelnut": "fındık", "leather": "deri", "metal_nut": "metal somun", "pill": "hap", "screw": "vida",
      "tile": "fayans", "toothbrush": "diş fırçası", "transistor": "transistör", "wood": "ahşap", "zipper": "fermuar"}


def prepare() -> None:
    from PIL import Image

    from adapt_vision.agents.case_tools import RealCaseTools
    from adapt_vision.config import get_settings
    from adapt_vision.evaluation.model_search import labelled
    from adapt_vision.execution.worker import analyzer_paths
    from adapt_vision.vision.analyzer import REFERENCE_SCALE

    tools = RealCaseTools(analyzer_paths(get_settings()))
    analyzer = tools.analyzer
    rng = random.Random(SEED)
    items = []
    (STUDY / "img").mkdir(parents=True, exist_ok=True)
    RATINGS.mkdir(parents=True, exist_ok=True)
    for category in sorted(TR):
        rows = labelled(analyzer.guard, category, "dev_confirm")  # final test asla
        good = [r for r in rows if r[1] == 0]
        bad = [r for r in rows if r[1] == 1]
        chosen = rng.sample(good, PER_PRODUCT["good"]) + rng.sample(bad, PER_PRODUCT["defect"])
        bank = analyzer.bank_for(category)
        threshold = float(analyzer.decision_threshold(category)["value"])
        for path, label, defect in chosen:
            score, grid = bank.score(analyzer.features(path))
            with Image.open(path) as image:
                original = image.convert("RGB")
            _, overlay = analyzer.render(original, grid, threshold * REFERENCE_SCALE)
            items.append({"category": category, "path": path.relative_to(tools.paths.raw_root).as_posix(),
                          "y": label, "defect_type": defect, "score": round(float(score), 4),
                          "threshold": round(threshold, 4), "ratio": round(float(score) / threshold, 4),
                          "model_defect": float(score) > threshold,
                          "_original": original, "_overlay": overlay})
    rng.shuffle(items)
    for i, item in enumerate(items, start=1):
        item["id"] = f"v{i:02d}"
        for key, name in (("_original", "img"), ("_overlay", "heat")):
            picture = item.pop(key)
            picture.thumbnail((SIDE, SIDE))
            picture.save(STUDY / "img" / f"{item['id']}_{name}.jpg", quality=88)
    SET_FILE.write_text(json.dumps({"seed": SEED, "partition": "dev_confirm", "n": len(items),
                                    "model": tools.model_entry.get("version"),
                                    "items": items}, ensure_ascii=False, indent=1), encoding="utf-8")
    public = [{"id": x["id"], "product": TR[x["category"]], "score": x["score"], "ratio": x["ratio"],
               "model_defect": x["model_defect"]} for x in items]  # doğru cevap sayfada yok
    (STUDY / "index.html").write_text(PAGE.replace("__ITEMS__", json.dumps(public, ensure_ascii=False)),
                                      encoding="utf-8")
    print(f"{len(items)} vaka hazır: {STUDY / 'index.html'}")


# ---- uyum ölçüleri ---------------------------------------------------------------------------

def cohen_kappa(a: list[int], b: list[int]) -> float | None:
    n = len(a)
    if n == 0:
        return None
    po = sum(x == y for x, y in zip(a, b, strict=True)) / n
    pa, pb = sum(a) / n, sum(b) / n
    pe = pa * pb + (1 - pa) * (1 - pb)
    return None if pe == 1 else (po - pe) / (1 - pe)


def fleiss_kappa(table: list[list[int]]) -> float | None:
    """table[i] = [sağlam diyen sayısı, kusurlu diyen sayısı] (her satırda aynı değerlendirici sayısı)."""
    if not table:
        return None
    n = sum(table[0])
    if n < 2:
        return None
    big_n = len(table)
    p_j = [sum(row[j] for row in table) / (big_n * n) for j in range(2)]
    p_i = [(sum(c * c for c in row) - n) / (n * (n - 1)) for row in table]
    p_bar, pe = sum(p_i) / big_n, sum(p * p for p in p_j)
    return None if pe == 1 else (p_bar - pe) / (1 - pe)


def landis_koch(k: float | None) -> str:
    if k is None:
        return "—"
    for limit, word in ((0, "zayıf"), (0.2, "çok hafif"), (0.4, "hafif"), (0.6, "orta"), (0.8, "makul")):
        if k <= limit:
            return word
    return "neredeyse tam"


def f(x, n=3) -> str:
    return "—" if x is None else f"{x:.{n}f}".replace(".", ",")


def report() -> None:
    study = json.loads(SET_FILE.read_text(encoding="utf-8"))
    truth = {x["id"]: x for x in study["items"]}
    files = sorted(RATINGS.glob("*.json"))
    raters = {}
    for file in files:
        data = json.loads(file.read_text(encoding="utf-8"))
        answers = {r["id"]: r for r in data["ratings"] if r["id"] in truth and r.get("stage1") and r.get("stage2")}
        raters[data["rater"]] = answers
    L = ["# İnsan Döngüde: Değerlendirici Çalışması (Öncelik 7, DEC-018 §3)\n",
         "- **Tarih:** " + datetime.now(UTC).strftime("%d.%m.%Y"),
         f"- **Set:** {study['n']} vaka = 15 ürün × (2 sağlam + 2 kusurlu), `dev_confirm`, tohum {study['seed']}. **Final test kullanılmadı.**",
         "- **Protokol:** her vakada önce yalnız görüntü (aşama 1), sonra modelin önerisi + skoru + ısı haritası (aşama 2).",
         "- **Araç:** `demo/rater_study/index.html` (sunucusuz), karar dosyaları `demo/rater_study/ratings/`.\n"]
    model_right = sum(x["model_defect"] == bool(x["y"]) for x in truth.values())
    L.append(f"Modelin (v3) bu sette doğruluğu: **{model_right}/{len(truth)}**.\n")
    out = {"n_items": len(truth), "model_correct": model_right, "raters": {}, "pairs": [], "fleiss": {}}
    if len(raters) == 0:
        L += ["## Durum: kararlar bekleniyor\n",
              "Henüz hiçbir değerlendirici dosyası yok. Sonuç **uydurulmadı**; dosyalar gelince `report` komutu bu sayfayı yeniden yazar."]
    else:
        L += ["## Değerlendirici başına\n",
              "| Değerlendirici | Tamamlanan | Doğruluk aşama 1 (yalnız görüntü) | Doğruluk aşama 2 (model destekli) | Modelle uyum (aşama 2) | Fikir değiştirme | Doğruya / yanlışa |",
              "|---|---|---|---|---|---|---|"]
        for name, ans in sorted(raters.items()):
            ids = sorted(ans)
            s1 = [ans[i]["stage1"] == "defect" for i in ids]
            s2 = [ans[i]["stage2"] == "defect" for i in ids]
            y = [bool(truth[i]["y"]) for i in ids]
            m = [truth[i]["model_defect"] for i in ids]
            changed = [a != b for a, b in zip(s1, s2, strict=True)]
            to_right = sum(c and b == t for c, b, t in zip(changed, s2, y, strict=True))
            row = {"n": len(ids), "acc1": sum(a == t for a, t in zip(s1, y, strict=True)) / len(ids),
                   "acc2": sum(a == t for a, t in zip(s2, y, strict=True)) / len(ids),
                   "agree_model": sum(a == b for a, b in zip(s2, m, strict=True)) / len(ids),
                   "changed": sum(changed), "to_right": to_right, "to_wrong": sum(changed) - to_right}
            out["raters"][name] = row
            L.append(f"| {name} | {row['n']}/{len(truth)} | {f(row['acc1'])} | {f(row['acc2'])} | {f(row['agree_model'])} | "
                     f"{row['changed']} | {row['to_right']} / {row['to_wrong']} |")
        L += ["", "## Değerlendiriciler arası uyum (Cohen's kappa)\n",
              "| Çift | Ortak vaka | Kappa aşama 1 | Kappa aşama 2 | Yorum (aşama 2, Landis–Koch) |", "|---|---|---|---|---|"]
        for a, b in itertools.combinations(sorted(raters), 2):
            ids = sorted(set(raters[a]) & set(raters[b]))
            k1 = cohen_kappa([raters[a][i]["stage1"] == "defect" for i in ids], [raters[b][i]["stage1"] == "defect" for i in ids])
            k2 = cohen_kappa([raters[a][i]["stage2"] == "defect" for i in ids], [raters[b][i]["stage2"] == "defect" for i in ids])
            out["pairs"].append({"a": a, "b": b, "n": len(ids), "kappa1": k1, "kappa2": k2})
            L.append(f"| {a} – {b} | {len(ids)} | {f(k1)} | {f(k2)} | {landis_koch(k2)} |")
        if len(raters) >= 3:
            common = sorted(set.intersection(*(set(r) for r in raters.values())))
            for stage in ("stage1", "stage2"):
                table = []
                for i in common:
                    votes = [raters[r][i][stage] == "defect" for r in raters]
                    table.append([votes.count(False), votes.count(True)])
                out["fleiss"][stage] = fleiss_kappa(table)
            L += ["", f"**Fleiss kappa** ({len(raters)} değerlendirici, {len(common)} ortak vaka): aşama 1 {f(out['fleiss']['stage1'])}, "
                  f"aşama 2 {f(out['fleiss']['stage2'])} ({landis_koch(out['fleiss']['stage2'])})."]
        if len(raters) == 1:
            L += ["", "Kappa için en az 2 değerlendirici gerekir."]
    L += ["", "## Nasıl okunmalı\n",
          "- **Kappa** iki kişinin şans eseri beklenenin ötesinde ne kadar uyuştuğunu ölçer: 0 = şans düzeyi, 1 = tam uyum. Landis–Koch: 0–0,20 çok hafif, 0,21–0,40 hafif, 0,41–0,60 orta, 0,61–0,80 makul, 0,81+ neredeyse tam.",
          "- **Aşama 2'de kappa artarsa** model önerisi insanları ortak bir karara çekiyor demektir; bu, doğruluk da artıyorsa yararlı, artmıyorsa **otomasyon yanlılığı** işaretidir.",
          "- **Fikir değiştirme \"yanlışa\"** sayısı, insanın modele gereğinden çok güvendiği vakalardır."]
    OUT_MD.write_text("\n".join(L) + "\n", encoding="utf-8")
    OUT_JSON.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{len(raters)} değerlendirici · rapor: {OUT_MD}")


PAGE = """<!doctype html>
<html lang="tr"><head><meta charset="utf-8"><title>ADAPT-Vision · Değerlendirici çalışması</title>
<meta name="viewport" content="width=device-width,initial-scale=1">
<style>
:root{--bg:#0f1720;--card:#17212c;--line:#2a3846;--ink:#e8eef4;--mute:#9fb0c0;--ok:#2fae6b;--bad:#d9534f;--acc:#3b82f6}
*{box-sizing:border-box}body{margin:0;font:15px/1.5 system-ui,Segoe UI,sans-serif;background:var(--bg);color:var(--ink)}
main{max-width:1000px;margin:0 auto;padding:24px}h1{font-size:20px;margin:0 0 4px}.mute{color:var(--mute)}
.card{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:18px;margin-top:16px}
.pics{display:grid;grid-template-columns:1fr 1fr;gap:12px}.pics img{width:100%;border-radius:8px;background:#000}
.pics figure{margin:0}.pics figcaption{color:var(--mute);font-size:13px;margin-top:4px}
button{font:inherit;padding:10px 18px;border-radius:8px;border:1px solid var(--line);background:#223040;color:var(--ink);cursor:pointer}
button.ok{background:var(--ok);border-color:var(--ok)}button.bad{background:var(--bad);border-color:var(--bad)}
button:disabled{opacity:.4;cursor:default}.row{display:flex;gap:10px;align-items:center;flex-wrap:wrap;margin-top:12px}
.bar{height:6px;background:var(--line);border-radius:3px;overflow:hidden}.bar i{display:block;height:100%;background:var(--acc)}
input{font:inherit;padding:8px;border-radius:8px;border:1px solid var(--line);background:#0b1118;color:var(--ink)}
.ai{border-left:3px solid var(--acc);padding-left:12px}.hidden{display:none}
</style></head><body><main>
<h1>Değerlendirici çalışması</h1>
<div class="mute">60 ürün görüntüsü. Her görüntüde önce yalnız fotoğrafa bakıp karar verin; sonra modelin önerisi gösterilir ve son kararınızı verirsiniz. Kararlar bu tarayıcıda saklanır; bitince "Kararları indir"e basın.</div>
<div class="card" id="who"><label>Değerlendirici kodu (isim yazmayın, ör. D1): <input id="rater" maxlength="8" value="D1"></label>
<div class="row"><button id="start" class="ok">Başla / devam et</button></div></div>
<div class="card hidden" id="task">
 <div class="row" style="justify-content:space-between"><b id="title"></b><span class="mute" id="count"></span></div>
 <div class="bar"><i id="progress"></i></div>
 <div class="pics" style="margin-top:12px"><figure><img id="img" alt="ürün görüntüsü"><figcaption>Fotoğraf</figcaption></figure>
 <figure id="heatfig" class="hidden"><img id="heat" alt="modelin ısı haritası"><figcaption>Modelin ısı haritası (kırmızı = normalden en farklı bölge)</figcaption></figure></div>
 <div id="stage1"><p><b>Aşama 1:</b> Yalnız fotoğrafa bakarak bu ürün sizce nasıl?</p>
  <div class="row"><button class="ok" data-s1="normal">Sağlam</button><button class="bad" data-s1="defect">Kusurlu</button></div></div>
 <div id="stage2" class="hidden"><p class="ai" id="aitext"></p><p><b>Aşama 2:</b> Modelin önerisini gördükten sonra son kararınız?</p>
  <div class="row"><button class="ok" data-s2="normal">Sağlam</button><button class="bad" data-s2="defect">Kusurlu</button></div></div>
 <div class="row"><button id="prev">← Öncekini yeniden yap</button><span class="mute" id="saved"></span></div>
</div>
<div class="card hidden" id="done"><b>Bitti, teşekkürler.</b> <div class="row"><button class="ok" id="download">Kararları indir</button></div>
<p class="mute">İnen dosyayı (degerlendirme_KOD.json) çalışmayı yürüten kişiye gönderin.</p></div>
<div class="row"><button id="download2">Kararları indir (yarım kalsa da)</button></div>
</main><script>
const ITEMS = __ITEMS__;
let rater = "", idx = 0, store = {};
const $ = id => document.getElementById(id);
function key(){ return "adapt_rater_" + rater; }
function save(){ localStorage.setItem(key(), JSON.stringify(store)); $("saved").textContent = "kaydedildi"; }
function load(){ try { store = JSON.parse(localStorage.getItem(key()) || "{}"); } catch { store = {}; } }
function firstOpen(){ const i = ITEMS.findIndex(x => !(store[x.id] && store[x.id].stage2)); return i < 0 ? ITEMS.length : i; }
function show(){
  if (idx >= ITEMS.length) { $("task").classList.add("hidden"); $("done").classList.remove("hidden"); return; }
  $("done").classList.add("hidden"); $("task").classList.remove("hidden");
  const it = ITEMS[idx], st = store[it.id] || {};
  $("title").textContent = "Ürün: " + it.product; $("count").textContent = (idx + 1) + " / " + ITEMS.length;
  $("progress").style.width = (100 * Object.values(store).filter(r => r.stage2).length / ITEMS.length) + "%";
  $("img").src = "img/" + it.id + "_img.jpg"; $("heat").src = "img/" + it.id + "_heat.jpg";
  const revealed = !!st.stage1;
  $("heatfig").classList.toggle("hidden", !revealed); $("stage2").classList.toggle("hidden", !revealed);
  $("stage1").querySelectorAll("button").forEach(b => b.disabled = revealed);
  $("aitext").textContent = "Model önerisi: " + (it.model_defect ? "KUSURLU" : "SAĞLAM") +
    " · skor / karar eşiği = " + it.ratio.toFixed(2) + " (1'in üstü kusurlu demek; 0,85–1,15 sınıra yakın)";
  $("saved").textContent = "";
}
document.querySelectorAll("[data-s1]").forEach(b => b.onclick = () => {
  const it = ITEMS[idx]; store[it.id] = {id: it.id, stage1: b.dataset.s1, t1: new Date().toISOString()}; save(); show(); });
document.querySelectorAll("[data-s2]").forEach(b => b.onclick = () => {
  const it = ITEMS[idx]; Object.assign(store[it.id], {stage2: b.dataset.s2, t2: new Date().toISOString()}); save(); idx++; show(); });
$("prev").onclick = () => { if (idx > 0) { idx--; const it = ITEMS[idx]; delete store[it.id]; save(); show(); } };
$("start").onclick = () => { rater = ($("rater").value || "D1").replace(/[^A-Za-z0-9]/g, "").slice(0, 8) || "D1";
  load(); idx = firstOpen(); $("who").classList.add("hidden"); show(); };
function download(){
  const blob = new Blob([JSON.stringify({rater, study: "DEC-018", exported_at: new Date().toISOString(),
    ratings: Object.values(store)}, null, 1)], {type: "application/json"});
  const a = document.createElement("a"); a.href = URL.createObjectURL(blob); a.download = "degerlendirme_" + rater + ".json"; a.click(); }
$("download").onclick = download; $("download2").onclick = download;
</script></body></html>
"""


def main() -> None:
    command = sys.argv[1] if len(sys.argv) > 1 else "report"
    {"prepare": prepare, "report": report}[command]()


if __name__ == "__main__":
    main()
