"""Vaka zincirindeki alt rollerin gerçek araçları (DEC-006).

Görsel analiz tek parça değil, aşamalara bölünmüş ve her aşama ayrı bir ajanın işidir:

    bank      Banka Sorumlusu      normal bankayı kurar / önbellekten yükler
    features  Özellik Çıkarıcı     MobileNetV3 özellikleri (dosya özetiyle önbelleklenir)
    match     Patch Eşleştirici    patch-NN skoru ve mesafe haritası
    heatmap   Isı Haritası Uzmanı  ısı haritası ve bindirme dosyaları

Aşamalar önbellek üzerinden bağlanır: özellikler diske yazılır, sonraki aşama aynı dosyayı
okur. Böylece iş yarıda kalırsa her aşama bağımsız olarak yeniden çalıştırılabilir ve sonuç
aynı olur.

``variant``: Veri Uzmanı'nın izinli düzeltmesi (``illum_norm``). Düzeltme yalnız sorgu
görüntüsüne uygulanır; normal banka değişmez.
"""

from __future__ import annotations

import json
import uuid
from collections.abc import Callable
from pathlib import Path
from typing import Any, Protocol

from PIL import Image

from adapt_vision.data.phash import distance, thumbnail_vector
from adapt_vision.experiments.conditions import illum_norm
from adapt_vision.files import sha256_file
from adapt_vision.vision.analyzer import REFERENCE_SCALE, Analyzer, AnalyzerPaths
from adapt_vision.vision.bank import cached_features
from adapt_vision.vision.classic import ClassicEncoder
from adapt_vision.vision.encoder import letterbox
from adapt_vision.vision.heatmap import render

Progress = Callable[[int, int], None]
VARIANTS = {"illum_norm": illum_norm}


def _vector(path: Path):
    with Image.open(path) as image:
        return thumbnail_vector(image)


class CaseTools(Protocol):
    def split_check(self, path: Path, source_path: str | None = None) -> dict[str, Any]: ...
    def duplicates(self, path: Path, category: str,
                   calibration: dict[str, Any] | None) -> dict[str, Any]: ...
    def bank(self, category: str, progress: Progress) -> dict[str, Any]: ...
    def features(self, path: Path, category: str, variant: str | None) -> dict[str, Any]: ...
    def match(self, path: Path, category: str, variant: str | None) -> dict[str, Any]: ...
    def heatmap(self, path: Path, category: str) -> dict[str, Any]: ...
    def classic(self, path: Path, category: str) -> dict[str, Any]: ...
    def error_profile(self, category: str) -> dict[str, Any]: ...
    def apply_feedback(self, category: str, image: str) -> dict[str, Any]: ...
    def image_guard(self, path: Path, category: str) -> dict[str, Any]: ...


class RealCaseTools:
    def __init__(self, paths: AnalyzerPaths, config=None):
        from adapt_vision.vision import registry

        self.paths = paths
        entry = {"type": "patchnn"} if config is not None else registry.active_entry()
        self.model_entry = entry
        self.patchcore = entry["type"] == "patchcore"
        if self.patchcore:  # v3 (DEC-010): PatchCore + dev_search'te kalibre edilmiş eşik
            from adapt_vision.vision.patchcore_case import PatchCoreAnalyzer

            self.model_config = None
            self.analyzer = PatchCoreAnalyzer(paths, entry["candidate"], entry["thresholds"],
                                              entry.get("bank_extras"))
        else:
            self.model_config = config or registry.active_config()
            self.analyzer = Analyzer(paths, registry.bank_config(self.model_config),
                                     registry.encoder_for(self.model_config))
        self._classic: Analyzer | None = None
        self.registry_path = registry.REGISTRY_PATH
        self._train_vectors: dict[str, list[tuple[str, Any]]] = {}
        self._image_guard = None

    def _variant(self, name: str | None):
        return (name, VARIANTS[name]) if name else None

    def _features(self, path: Path, variant: str | None = None):
        if self.patchcore:
            return self.analyzer.features(path, self._variant(variant))
        return cached_features(self.analyzer.encoder, path, self.paths.cache_dir,
                               self._variant(variant))

    def _boundary(self, category: str, bank) -> tuple[float, str, dict[str, Any] | None]:
        """Karar sınırı: v3'te kalibre edilmiş eşik; v1'de normal referans üst sınırı."""
        calibrated = (self.analyzer.decision_threshold(category) if self.patchcore else None)
        if calibrated:
            return float(calibrated["value"]), calibrated["source"], calibrated
        return float(bank.normal_reference_max), "normal_reference_max", None

    def split_check(self, path: Path, source_path: str | None = None) -> dict[str, Any]:
        """Görüntünün (demo veya türetilmiş kopyaysa kaynağının) araştırmaya açık bölümde
        olduğunu doğrular."""
        source = source_path or self._fixture_sources().get(self._project_relative(path))
        checked = self.paths.raw_root / source if source else path
        partition = self.analyzer.guard.assert_research_access(checked)  # final test → hata
        return {"partition": partition, "checked_path": source or self._project_relative(path),
                "demo_copy": source is not None}

    def _project_relative(self, path: Path) -> str:
        try:
            return path.resolve().relative_to(self.paths.project_root.resolve()).as_posix()
        except ValueError:
            return path.as_posix()

    def _fixture_sources(self) -> dict[str, str]:
        """Demo kopyasının yolu → ham veri yolu (fixtures + varsa vaka galerisi)."""
        mapping: dict[str, str] = {}
        gallery = getattr(self.paths, "gallery_file", None)
        for index in (self.paths.fixtures_file, gallery):
            if index is None or not Path(index).is_file():
                continue
            data = json.loads(Path(index).read_text(encoding="utf-8"))
            root = data["root"].rstrip("/")
            mapping.update({f"{root}/{f['path']}": f["source_path"] for f in data["fixtures"]})
        return mapping

    def duplicates(self, path: Path, category: str,
                   calibration: dict[str, Any] | None) -> dict[str, Any]:
        if not calibration or not calibration.get("reliable", False):
            return {"checked": False, "reason": "Yakın tekrar ölçüsü bu kategoride güvenilir "
                    "değil (veri sağlığı taraması); kontrol yapılmadı."}
        threshold = float(calibration["threshold"])
        if category not in self._train_vectors:
            self._train_vectors[category] = [
                (p.relative_to(self.paths.raw_root).as_posix(), _vector(p))
                for p in self.analyzer.train_paths(category)]
        query = _vector(path)
        nearest = min(((distance(query, v), name) for name, v in self._train_vectors[category]),
                      default=(float("inf"), None))
        return {"checked": True, "threshold": threshold, "nearest_distance": round(nearest[0], 5),
                "nearest_train_image": nearest[1], "duplicate": nearest[0] <= threshold,
                "compared": len(self._train_vectors[category])}

    def image_guard(self, path: Path, category: str) -> dict[str, Any]:
        """Görüntü Bekçisi (DEC-021 §A, ürüne alma DEC-022): normal çekime benziyor mu,
        eğitim kopyası mı? Yalnız PatchCore özellikleriyle çalışır."""
        if not self.patchcore:
            return {"checked": False, "flags": [],
                    "reason": "Bekçi yalnız PatchCore özellikleriyle çalışır."}
        if self._image_guard is None:
            from adapt_vision.vision.image_guard import CONFIG_PATH, ImageGuard

            self._image_guard = ImageGuard(
                lambda p: self.analyzer.features(p), lambda c: self.analyzer.train_paths(c),
                self.paths.cache_dir, self.analyzer.encoder.version,
                Path(self.paths.project_root) / CONFIG_PATH)
        return self._image_guard.check(path, category)

    def bank(self, category: str, progress: Progress) -> dict[str, Any]:
        bank = self.analyzer.bank_for(category, progress)
        registered = (self.model_entry.get("banks") or {}).get(category) or {}
        return {"bank": bank.meta, "normal_reference_max": round(bank.normal_reference_max, 4),
                "reference_scores": [round(s, 4) for s in bank.reference_scores],
                "model_version": f"{bank.meta['encoder']}+{bank.meta['bank_version']}",
                "provenance": {"registry_version": self.model_entry.get("version"),
                               "bank_key": registered.get("bank_key"),
                               "bank_sha256": registered.get("content_sha256")
                               or registered.get("sha256")}}

    def features(self, path: Path, category: str, variant: str | None) -> dict[str, Any]:
        self.analyzer.guard.assert_research_access(path)
        features = self._features(path, variant)
        return {"shape": list(features.shape), "variant": variant,
                "encoder": self.analyzer.encoder.version}

    def match(self, path: Path, category: str, variant: str | None) -> dict[str, Any]:
        features = self._features(path, variant)
        bank = self.analyzer.bank_for(category)
        score, grid = bank.score(features)
        reference = bank.normal_reference_max
        boundary, source, calibrated = self._boundary(category, bank)
        result = {"score": round(score, 4), "normal_reference_max": round(reference, 4),
                  "decision_threshold": round(boundary, 4), "threshold_source": source,
                  # oran karar sınırına göredir (v1'de sınır = normal referans üst sınırı)
                  "ratio_to_reference": round(score / max(boundary, 1e-9), 4),
                  "predicted_defect": score > boundary, "variant": variant,
                  "model_name": "PatchCore (v3)" if self.patchcore else "MobileNetV3",
                  "grid_max_position": [int(i) for i in divmod(int(grid.argmax()),
                                                               grid.shape[1])],
                  "grid_shape": [int(grid.shape[0]), int(grid.shape[1])]}
        if calibrated:
            result["model_metrics"] = {k: v for k, v in calibrated.items()
                                       if k not in ("value", "source")}
        return result

    def heatmap(self, path: Path, category: str) -> dict[str, Any]:
        features = self._features(path)
        bank = self.analyzer.bank_for(category)
        _, grid = bank.score(features)
        with Image.open(path) as image:
            original = image.convert("RGB")
        boundary, _, _ = self._boundary(category, bank)
        if self.patchcore:
            heat, overlay = self.analyzer.render(original, grid, boundary * REFERENCE_SCALE)
        else:
            _, box = letterbox(original)
            heat, overlay = render(original, grid, box, boundary * REFERENCE_SCALE)
        out_dir = self.paths.artifacts_dir / "heatmaps"
        out_dir.mkdir(parents=True, exist_ok=True)
        stem = uuid.uuid4().hex[:12]
        heat_path, overlay_path = out_dir / f"{stem}_heat.png", out_dir / f"{stem}_overlay.png"
        heat.save(heat_path)
        overlay.save(overlay_path)
        root = self.paths.project_root
        return {"heatmap_uri": heat_path.relative_to(root).as_posix(),
                "overlay_uri": overlay_path.relative_to(root).as_posix()}

    def _view_features(self, path: Path, view):
        """Bir dönüşüm kopyasının özellikleri (özgün görüntü normal önbelleği kullanır)."""
        from adapt_vision.vision import tta

        if view.name == "original":
            return self._features(path)
        variant = (f"{tta.TTA_VERSION}_{view.name}", view.apply)
        if self.patchcore:
            return self.analyzer.features(path, variant)
        return cached_features(self.analyzer.encoder, path, self.paths.cache_dir, variant)

    def consistency_scores(self, path: Path, category: str) -> dict[str, Any]:
        """Dönüşüm kopyalarının skorları (dosya yazmaz). İlk kopya özgün görüntüdür."""
        from adapt_vision.vision import tta

        self.analyzer.guard.assert_research_access(path)  # final test → hata
        bank = self.analyzer.bank_for(category)
        boundary, _, _ = self._boundary(category, bank)
        views = tta.views_for(category)
        scores = [float(bank.score(self._view_features(path, v))[0]) for v in views]
        return {"views": [v.name for v in views], "labels": [v.label for v in views],
                "scores": scores, "threshold": boundary}

    def consistency_evidence(self, path: Path, category: str) -> dict[str, Any]:
        """"Ek kanıt iste": dönüşüm altında tutarlılık (gerçek başka açı DEĞİL; vision/tta.py).
        Her kopya için skor, karar ve kopyanın kendi ısı haritası bindirmesi üretilir."""
        from adapt_vision.vision import tta

        self.analyzer.guard.assert_research_access(path)
        bank = self.analyzer.bank_for(category)
        boundary, source, _ = self._boundary(category, bank)
        out_dir = self.paths.artifacts_dir / "heatmaps"
        out_dir.mkdir(parents=True, exist_ok=True)
        stem = uuid.uuid4().hex[:12]
        root = self.paths.project_root
        with Image.open(path) as image:
            original = image.convert("RGB")
        items, scores = [], []
        for view in tta.views_for(category):
            score, grid = bank.score(self._view_features(path, view))
            shown = view.apply(original)
            if self.patchcore:
                _, overlay = self.analyzer.render(shown, grid, boundary * REFERENCE_SCALE)
            else:
                _, box = letterbox(shown)
                _, overlay = render(shown, grid, box, boundary * REFERENCE_SCALE)
            overlay_path = out_dir / f"{stem}_tta_{view.name}.png"
            overlay.save(overlay_path)
            scores.append(float(score))
            items.append({"name": view.name, "label": view.label, "score": round(float(score), 4),
                          "ratio": round(float(score) / max(boundary, 1e-9), 4),
                          "defect": float(score) > boundary,
                          "overlay_uri": overlay_path.relative_to(root).as_posix()})
        summary = tta.summarize(scores, boundary)
        return {"version": tta.TTA_VERSION, "category": category, "threshold_source": source,
                "views": items, "orientation_note": tta.orientation_note(category),
                "disclaimer": ("Bu kopyalar aynı fotoğrafın dönüştürülmüş hâlleridir; nesnenin "
                               "başka açıdan çekilmiş görüntüsü değildir (MVTec AD tek görüntü)."),
                **{k: (round(v, 4) if isinstance(v, float) else v) for k, v in summary.items()},
                "verdict_text": tta.verdict_text(summary)}

    def classic(self, path: Path, category: str) -> dict[str, Any]:
        if self._classic is None:
            self._classic = Analyzer(self.paths, encoder=ClassicEncoder())
        score, _ = self._classic.score_map(path, category, 8)
        reference = self._classic.bank_for(category).normal_reference_max
        return {"model": "classic", "score": round(score, 4),
                "normal_reference_max": round(reference, 4),
                "above_reference": score > reference,
                "ratio_to_reference": round(score / max(reference, 1e-9), 4)}

    def apply_feedback(self, category: str, image: str) -> dict[str, Any]:
        """Geri besleme (DEC-018 §2): insan onaylı sağlam görüntüyü bankaya ekler, eşiği
        ``dev_search``'te yeniden seçer, yeni sürüm açar; ``dev_confirm`` güvenlik kapısını
        geçerse etkinleştirir. Final test görüntüsü hiçbir aşamada kullanılmaz."""
        from adapt_vision.domain.errors import AppError, ErrorCode
        from adapt_vision.evaluation.model_search import labelled
        from adapt_vision.evaluation.thresholds import threshold_metrics, youden_threshold
        from adapt_vision.vision import registry
        from adapt_vision.vision.patchcore_case import PatchCoreAnalyzer

        if not self.patchcore:
            raise AppError(ErrorCode.INVALID_SCHEMA,
                           "Geri besleme yalnız PatchCore (v3) modelinde çalışır.", 409)
        root = self.paths.project_root
        source = self._fixture_sources().get(image)  # demo kopyası → ham veri kaynağı
        target = self.paths.raw_root / source if source else root / image
        partition = self.analyzer.guard.assert_research_access(target)  # final test → hata
        relative = target.resolve().relative_to(root.resolve()).as_posix()
        data = registry.load(self.registry_path)
        base = data["active"]
        entry = data["versions"][base]
        extras = {k: list(v) for k, v in entry.get("bank_extras", {}).items()}
        if relative in extras.get(category, []):
            raise AppError(ErrorCode.IDEMPOTENCY_CONFLICT, "Bu görüntü zaten bankada.", 409)
        extras[category] = sorted({*extras.get(category, []), relative})
        new = PatchCoreAnalyzer(self.paths, entry["candidate"], entry["thresholds"], extras)
        excluded = {(root / p).resolve() for p in extras[category]}

        def rows(part: str) -> list[tuple[Path, int]]:
            return [(p, y) for p, y, _ in labelled(new.guard, category, part)
                    if p.resolve() not in excluded]

        def scores(analyzer, items) -> list[float]:
            bank = analyzer.bank_for(category)
            return [bank.score(analyzer.features(p))[0] for p, _ in items]

        search, confirm = rows("dev_search"), rows("dev_confirm")
        threshold = youden_threshold([y for _, y in search], scores(new, search))
        old = entry["thresholds"][category]
        labels = [y for _, y in confirm]
        before = threshold_metrics(labels, scores(self.analyzer, confirm), float(old["value"]))
        after = threshold_metrics(labels, scores(new, confirm), threshold)
        promoted = after["balanced_accuracy"] >= before["balanced_accuracy"]
        family = base.split("-gb")[0]
        version = f"{family}-gb{sum(v.startswith(family + '-gb') for v in data['versions']) + 1}"
        thresholds = {k: dict(v) for k, v in entry["thresholds"].items()}
        thresholds[category] = {
            "value": threshold, "source": "dev_search_youden_feedback", "preregistered": "DEC-018",
            "previous": float(old["value"]), "n_bank_extras": len(extras[category]),
            "dev_confirm": {"balanced_accuracy": after["balanced_accuracy"],
                            "specificity": after["specificity"], "recall": after["recall"],
                            "n": len(labels)}}
        registry.register_patchcore(
            version, entry["candidate"], thresholds,
            f"{base} + insan onaylı {len(extras[category])} sağlam görüntü ({category}); "
            "DEC-018 geri besleme", self.paths, root, self.registry_path, extras, base)
        if promoted:
            registry.promote(version, None, root, self.registry_path)
            self.analyzer = new
            self.model_entry = registry.active_entry(self.registry_path)
        gate = (f"dev_confirm dengeli doğruluk {before['balanced_accuracy']:.3f} → "
                f"{after['balanced_accuracy']:.3f}")
        return {"version": version, "parent": base, "promoted": promoted,
                "category": category, "image": relative, "partition": partition,
                "threshold_before": float(old["value"]), "threshold_after": threshold,
                "dev_confirm_before": before, "dev_confirm_after": after,
                "n_bank_extras": len(extras[category]),
                "summary": (f"{version} kaydedildi ve etkinleştirildi ({gate})." if promoted else
                            f"{version} kaydedildi ama etkinleştirilmedi: güvenlik kapısı "
                            f"geçilemedi ({gate}).")}

    def _patchcore_error_profile(self, category: str) -> dict[str, Any]:
        """Hata Analisti için v3'ün dev_search'teki en zayıf kusur türleri (DEC-010 araması)."""
        report = self.paths.project_root / "reports" / "model_search" / "v3_search.json"
        if not report.is_file():
            return {"available": False}
        cells = json.loads(report.read_text(encoding="utf-8"))["cells"]
        cell = next((c for c in cells if c["candidate"] == self.model_entry["candidate"]
                     and c["category"] == category), None)
        if cell is None:
            return {"available": False}
        by_type = _defect_aurocs(cell["scores"]["dev_search"])
        weakest = sorted(by_type, key=by_type.get)[:2]
        return {"available": True, "partition": "dev_search",
                "image_auroc": cell["dev_search"]["auroc"],
                "weakest_defect_types": {k: round(by_type[k], 3) for k in weakest}}

    def error_profile(self, category: str) -> dict[str, Any]:
        if self.patchcore:
            return self._patchcore_error_profile(category)
        name = f"{category}_mobilenet_dev_search.json"
        report = self.paths.project_root / "reports" / "dev" / name
        if not report.is_file():
            return {"available": False}
        data = json.loads(report.read_text(encoding="utf-8"))
        by_type = {k: v["auroc"] for k, v in data.get("by_defect_type", {}).items()
                   if v.get("auroc") is not None}
        weakest = sorted(by_type, key=by_type.get)[:2]
        return {"available": True, "partition": data.get("partition"),
                "image_auroc": data.get("image", {}).get("auroc"),
                "weakest_defect_types": {k: round(by_type[k], 3) for k in weakest}}


def _defect_aurocs(rows: list[dict[str, Any]]) -> dict[str, float]:
    from adapt_vision.evaluation.metrics import image_metrics

    normals = [r for r in rows if r["defect"] == "good"]
    result = {}
    for defect in sorted({r["defect"] for r in rows} - {"good"}):
        chosen = normals + [r for r in rows if r["defect"] == defect]
        auroc = image_metrics([r["y"] for r in chosen], [r["s"] for r in chosen])["auroc"]
        if auroc is not None:
            result[defect] = auroc
    return result


def artifact_lineage(project_root: Path, source: Path, uris: list[str],
                     model_version: str) -> dict[str, Any]:
    """Lineage Kayıtçısı: üretilen dosyaların özeti ve kaynağı."""
    return {"source_sha256": sha256_file(source), "model_version": model_version,
            "artifacts": [{"uri": u, "sha256": sha256_file(project_root / u)} for u in uris]}
