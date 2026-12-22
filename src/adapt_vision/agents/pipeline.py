"""Vaka zinciri (DEC-005, DEC-006): 28 ajanlık ofiste her alt rol gerçek bir adımı yürütür.

DEC-019 §4 ile kadro 30'dan 28'e indi (Kuyruk Sorumlusu → Koordinatör, Bakım Danışmanı →
Raporlayıcı).

Standart akış::

    claim        Koordinatör          işi sahiplendi, deneme sayısı
    intake       Koordinatör          vakayı kabul eder
    route        Yönlendirici         ilk rota (rule_router_v2)
    integrity    Bütünlük Denetçisi   varlık, parmak izi, açılabilirlik, boyut (engelleyici)
    split        Split Bekçisi        görüntü (veya demo kopyasının kaynağı) araştırmaya açık mı
    quality      Kalite Ölçümcüsü     bulanıklık, pozlama, kontrast
    duplicates   Tekrar Avcısı        eğitim görüntülerinin yakın tekrarı mı (sızıntı kontrolü)
    data         Veri Uzmanı          kalite bulgusunu yorumlar, izinli düzeltme önerir
    bank         Banka Sorumlusu      normal referans bankası
    features     Özellik Çıkarıcı     MobileNetV3 özellikleri
    match        Patch Eşleştirici    patch-NN skoru
    heatmap      Isı Haritası Uzmanı  ısı haritası ve bindirme
    lineage      Lineage Kayıtçısı    üretilen dosyaların özeti ve kaynağı
    vision       Görsel Analist       skoru referansla karşılaştırır (tahmin kaydı)
    route_review Yönlendirici         ek uzman gerekiyor mu
    schema       Şema Kapısı          mesajların şeması (1 düzeltme hakkı)
    permission   İzin Kapısı          önerilen eylemler izinli mi
    [budget      Bütçe Sorumlusu      ek aktivasyonlar sınır içinde mi]
    [reanalysis_* ve second_opinion   kalite / belirsiz rotası]
    validate     Denetçi              iddia sınırları ve son karar (açık / yetersiz kanıt)
    evidence     Kanıt Araştırmacısı  iddialar için onaylı koleksiyonda pasaj (BM25, LLM yok)
    claim_check  Denetçi              her iddianın dayanağı var mı (araç sonucu / pasaj)
    maintenance  Raporlayıcı          inceleme önceliği önerisi (komut değil)
    report       Raporlayıcı          vaka özeti
    finalize     Koordinatör          İnsan Onay Masası'na gönderir

Her adımın sonucu ``agent_results`` tablosuna olaylarıyla ve vaka durumuyla aynı
transaction'da yazılır. Rota, kayıtlı adım çıktılarından türetildiği için iş yarıda kalıp
yeniden başlarsa aynı rota kurulur ve tamamlanmış adımlar atlanır.
"""

from __future__ import annotations

import time
import uuid
from collections.abc import Callable
from pathlib import Path
from typing import Any

from pydantic import ValidationError
from sqlalchemy import func, select
from sqlalchemy.orm import Session, sessionmaker

from adapt_vision.agents import certification, router
from adapt_vision.agents.case_tools import CaseTools, artifact_lineage
from adapt_vision.agents.data_checks import FLAG_LABELS, check_integrity, check_quality
from adapt_vision.agents.judge import judge_case
from adapt_vision.agents.tools import ToolResult
from adapt_vision.agents.validator import validate_result
from adapt_vision.domain import tags
from adapt_vision.domain.errors import AppError
from adapt_vision.domain.messages import (
    MESSAGE_SCHEMA_VERSION,
    AgentMessage,
    load_permissions,
    new_message_id,
    permission_gate,
    schema_gate,
    signed_schema_gate,
)
from adapt_vision.domain.security import KeyStore
from adapt_vision.evidence.cache import ContextCache
from adapt_vision.evidence.claims import (
    attach_evidence,
    build_claims,
    check_claims,
    maintenance_advice,
)
from adapt_vision.evidence.search import SEARCH_VERSION, default_index
from adapt_vision.storage import jobs
from adapt_vision.storage.db import session_scope
from adapt_vision.storage.events import append_event
from adapt_vision.storage.health_repo import latest_health
from adapt_vision.storage.models import (
    AgentMessageRow,
    AgentResult,
    Asset,
    Case,
    Job,
    Prediction,
)

# Rol ataması görev dağıtım grafından gelir (TAG, DEC-011 §8): adımın istediği yetenek
# etiketini taşıyan tek rol adımı alır. Elle yazılmış rol eşlemesi yoktur.
ROLE_OF = tags.allocation("case")
BEFORE_GATES = [(s, ROLE_OF[s]) for s in (
    "claim", "intake", "route", "integrity", "split", "quality", "duplicates", "data", "bank",
    "features", "match", "heatmap", "lineage", "vision", "route_review", "schema",
    "permission")]
AFTER = [(s, ROLE_OF[s]) for s in (
    "validate", "triage", "evidence", "claim_check", "maintenance", "report", "judge",
    "finalize")]
STEPS = tuple(s for s, _ in BEFORE_GATES + AFTER)  # standart rota
STEP_TITLES = {
    "claim": "İş kuyruktan sahipleniliyor",
    "intake": "Vaka kabul ediliyor",
    "route": "İlk rota kuralla belirleniyor",
    "integrity": "Parmak izi, açılabilirlik ve boyut kontrol ediliyor",
    "split": "Görüntünün araştırmaya açık bölümde olduğu doğrulanıyor",
    "quality": "Bulanıklık, pozlama ve kontrast ölçülüyor",
    "duplicates": "Eğitim görüntülerinin yakın tekrarı mı bakılıyor",
    "data": "Kalite bulgusu yorumlanıyor",
    "bank": "Normal referans bankası hazırlanıyor",
    "features": "MobileNetV3 özellikleri çıkarılıyor",
    "match": "Bölgeler en yakın normal bölgeyle eşleştiriliyor",
    "heatmap": "Isı haritası çiziliyor",
    "lineage": "Üretilen dosyaların özeti ve kaynağı yazılıyor",
    "vision": "Skor normal referansla karşılaştırılıyor",
    "route_review": "Ek uzman gerekiyor mu karar veriliyor",
    "schema": "Ajan mesajlarının şeması denetleniyor",
    "permission": "Önerilen eylemlerin izni denetleniyor",
    "budget": "Ek uzman aktivasyonları bütçeyle karşılaştırılıyor",
    "reanalysis_features": "Işık normalizasyonlu görüntünün özellikleri çıkarılıyor",
    "reanalysis_match": "Işık normalizasyonlu görüntü eşleştiriliyor",
    "reanalysis": "İki analiz karşılaştırılıyor",
    "second_opinion": "Klasik modelle ikinci görüş alınıyor",
    "validate": "Sonucun iddia sınırları ve son karar denetleniyor",
    "triage": "Vaka insana mı gidecek, otomatik mi geçecek karar veriliyor",
    "evidence": "Rapor iddiaları için onaylı koleksiyonda kanıt aranıyor",
    "claim_check": "Her iddianın dayanağı (araç sonucu veya pasaj) denetleniyor",
    "maintenance": "İnceleme önceliği önerisi hazırlanıyor",
    "report": "Vaka özeti yazılıyor",
    "judge": "Hakem tamamlanma kriterlerini (DoD) bağımsız denetliyor",
    "finalize": "Sonuç İnsan Onay Masası'na gönderiliyor",
}
STEP_ACTIONS = {  # adımın mesajındaki eylem (izin kapısı bunlara bakar)
    "claim": "claim_job", "intake": "route_case", "route": "call_role",
    "integrity": "none", "split": "none", "quality": "flag_quality",
    "duplicates": "flag_duplicate", "bank": "build_bank", "features": "extract_features",
    "match": "score_patches", "heatmap": "render_heatmap", "lineage": "register_version",
    "vision": "report_finding", "route_review": "call_role", "schema": "accept_message",
    "permission": "accept_action", "budget": "allow_activation",
    "reanalysis_features": "extract_features", "reanalysis_match": "score_patches",
    "reanalysis": "report_finding", "second_opinion": "second_opinion_classic",
    "validate": "accept_result", "triage": "call_role", "evidence": "search_evidence",
    "claim_check": "check_claims",
    "maintenance": "recommend_inspection", "report": "write_report", "judge": "judge_case",
    "finalize": "close_case",
}
ACTION_OWNERS = {"request_reanalysis_illum_norm": "data_reliability",
                 "second_opinion_classic": "failure_analyst"}
LEASE_SECONDS = 120


class _Stop(Exception):
    def __init__(self, outcome: str):
        self.outcome = outcome


class CasePipeline:
    def __init__(self, session_factory: sessionmaker[Session], project_root: Path,
                 tools: CaseTools, worker_id: str,
                 evidence_search: Callable[[str], list[dict[str, Any]]] | None = None,
                 keystore: KeyStore | None = None, auto_route: bool = True,
                 audit_rate: float = certification.AUDIT_RATE):
        self.factory = session_factory
        self.audit_rate = audit_rate  # DEC-021 §B
        self.auto_route = auto_route  # DEC-018 §1
        if evidence_search is None:
            # RAG + CAG (DEC-011 §4–5): karma dizin, iki katmanlı bağlam önbelleğiyle
            index = default_index()
            self.context_cache = ContextCache(index.search, index.index_version,
                                              session_factory)
            evidence_search = self.context_cache.search
        else:
            self.context_cache = None
        self.evidence_search = evidence_search
        self.root = project_root
        self.tools = tools
        self.worker_id = worker_id
        # Ajan kimlikleri: her rolün Ed25519 anahtarı (eksikse üretilir, DEC-011 §7)
        self.keystore = keystore or KeyStore()
        self.keystore.ensure(load_permissions())

    # ---- kayıt ve olaylar ---------------------------------------------------------------

    def _event(self, session: Session, job: Job, **kwargs: Any) -> None:
        append_event(session, trace_id=job.case_id, run_id=job.id, **kwargs)

    def _set_case(self, session: Session, case_id: str, status: str) -> None:
        case = session.get(Case, case_id)
        case.status = status
        case.updated_at = func.clock_timestamp()

    def _message(self, job: Job, step: str, role: str, result: ToolResult) -> dict[str, Any]:
        return {"message_id": new_message_id(), "trace_id": job.case_id, "case_id": job.case_id,
                "role": role, "schema_version": MESSAGE_SCHEMA_VERSION,
                "proposed_action": result.output.get("proposed_action",
                                                     STEP_ACTIONS.get(step, "none")),
                "hypotheses": result.output.get("hypotheses", []),
                "uncertainties": result.output.get("uncertainties", []),
                "evidence_ids": result.output.get("evidence_ids", []),
                "note": result.summary[:2000]}

    def _begin(self, job: Job, step: str, role: str, previous: str | None) -> float:
        with session_scope(self.factory) as session:
            jobs.heartbeat(session, job.id, self.worker_id, LEASE_SECONDS)
            if previous and previous != role:
                self._event(session, job, event_type="handoff", role_id=previous,
                            target_role_id=role, summary=f"Görev devredildi: {STEP_TITLES[step]}")
                self._event(session, job, event_type="task_assigned", role_id=role,
                            status="assigned", summary=f"Görev alındı: {STEP_TITLES[step]}")
            self._event(session, job, event_type="tool_started", role_id=role, status="running",
                        summary=STEP_TITLES[step], task_id=f"{job.id}:{step}")
            if step == "intake":
                self._set_case(session, job.case_id, "analyzing")
        return time.perf_counter()

    def _complete(self, job: Job, step: str, role: str, result: ToolResult, started: float,
                  extra: Callable[[Session], None] | None = None,
                  gate_message: bool = False) -> None:
        elapsed = int((time.perf_counter() - started) * 1000)
        with session_scope(self.factory) as session:
            jobs.heartbeat(session, job.id, self.worker_id, LEASE_SECONDS)
            output = {**result.output, "summary": result.summary, "flags": result.flags}
            status = "completed" if result.ok else "failed"
            if not result.ok:
                output["error_code"] = result.error_code
            row = AgentResult(id=f"res_{uuid.uuid4().hex[:12]}", job_id=job.id,
                              case_id=job.case_id, step=step, role_id=role, status=status,
                              output=output, duration_ms=elapsed)
            session.add(row)
            session.flush()
            if gate_message:  # kapılardan sonraki adımların mesajı yerinde denetlenir
                raw = self._message(job, step, role, result)
                raw["tool_result_ids"] = [row.id]
                self._store_message(session, job, step, raw)
            if result.ok:
                self._event(session, job, event_type="tool_completed", role_id=role,
                            status="completed", summary=result.summary,
                            task_id=f"{job.id}:{step}", cost_delta={"wall_ms": elapsed})
                if extra:
                    extra(session)
                return
            self._event(session, job, event_type="tool_failed", role_id=role, status="failed",
                        summary=result.summary, error_code=result.error_code,
                        task_id=f"{job.id}:{step}")
            self._event(session, job, event_type="chain_stopped", role_id="supervisor",
                        status="failed", error_code=result.error_code,
                        summary=f"Zincir durduruldu: {result.summary}")
            self._set_case(session, job.case_id, "failed")
            jobs.finish(session, job.id, self.worker_id, "failed", result.error_code)
        raise _Stop("failed")

    def _store_message(self, session: Session, job: Job, step: str,
                       raw: dict[str, Any]) -> tuple[str, list[str]]:
        role = raw.get("role") or "?"
        # Gönderici mesajı şemanın tam biçimine getirir (varsayılan alanlar dahil) ve öyle
        # imzalar; şemaya uymayan ham mesaj olduğu gibi imzalanır (kapı onu yakalar).
        try:
            raw = AgentMessage.model_validate(raw).model_dump()
        except ValidationError:
            pass
        sent = self.keystore.sign(role, raw) if role in self.keystore.public_keys() else raw
        gate, _ = signed_schema_gate(sent, self.keystore)
        notes = list(gate.notes)
        verdict = gate.gate
        if gate.message is None and verdict == "rejected":
            self._event(session, job, event_type="tool_failed", role_id="schema_gatekeeper",
                        status="failed", error_code="SIGNATURE_INVALID", summary=notes[0])
        if gate.message is not None:
            allowed = permission_gate(gate.message)
            if allowed.gate == "rejected":
                verdict, notes = "rejected", notes + allowed.notes
                self._event(session, job, event_type="tool_failed",
                            role_id="permission_gatekeeper", status="failed",
                            error_code="PERMISSION_DENIED", summary=allowed.notes[0])
        session.add(AgentMessageRow(
            message_id=(gate.message.message_id if gate.message else new_message_id()),
            trace_id=job.case_id, job_id=job.id, case_id=job.case_id, step=step,
            role=raw.get("role") or "?", schema_version=MESSAGE_SCHEMA_VERSION,
            # Gönderilen imzalı mesaj olduğu gibi saklanır; Hakem imzayı sonradan yeniden doğrular.
            body=sent, gate=verdict,
            gate_notes=notes))
        return verdict, notes

    # ---- araç çağrısı (1 otomatik tekrar, needs §10.1) ---------------------------------

    @staticmethod
    def _call(fn: Callable[[], dict[str, Any]], summary: Callable[[dict[str, Any]], str],
              flags: list[str] | None = None) -> ToolResult:
        last: Exception | None = None
        for attempt in range(2):
            try:
                output = fn()
                if attempt:
                    output = {**output, "retried": True}
                return ToolResult(True, summary(output), output, flags=flags or [])
            except AppError as exc:  # izin/split ihlali tekrar edilmez
                return ToolResult(False, exc.message, {}, exc.code.value)
            except Exception as exc:  # noqa: BLE001 — araç hatası bir kez tekrar edilir
                last = exc
        return ToolResult(False, f"Araç iki denemede de başarısız: {last}", {}, "TOOL_ERROR")

    # ---- adımlar ------------------------------------------------------------------------

    def _run_step(self, step: str, job: Job, case: Case, asset: Asset,
                  done: dict[str, dict[str, Any]]) -> tuple[ToolResult, Callable | None]:
        path = self.root / asset.raw_uri
        category = asset.category
        if step == "claim":
            return ToolResult(True, f"İş sahiplenildi (deneme {job.attempts}).",
                              {"job_id": job.id, "attempt": job.attempts,
                               "worker": self.worker_id}), None
        if step == "intake":
            return ToolResult(True, f"Vaka kabul edildi: {case.title or case.id}.",
                              {"category": category, "llm_used": False}), None
        if step == "route":
            first = [r for s, r in BEFORE_GATES if s not in ("claim", "intake", "route")]
            return ToolResult(True, "İlk rota: veri kontrolleri → görsel analiz → kapılar. Ek "
                              "uzmanlar görsel bulgudan sonra seçilecek.",
                              {"router": router.ROUTER_VERSION, "route": first}), None
        if step == "integrity":
            return check_integrity(self.root, asset), None
        if step == "split":
            return self._call(lambda: self.tools.split_check(path, asset.source_path),
                              lambda o: f"Araştırmaya açık bölüm: {o['partition'] or 'demo'}"
                              + (" (demo kopyası, kaynağı denetlendi)" if o.get("demo_copy")
                                 else "")), None
        if step == "quality":
            return check_quality(self.root, asset), None
        if step == "duplicates":
            calibration = self._calibration(category)
            return self._call(lambda: self.tools.duplicates(path, category, calibration),
                              _duplicate_summary), None
        if step == "data":
            flags = done["quality"].get("flags", [])
            fixable = [f for f in flags if f in router.FIXABLE_FLAGS]
            if fixable:
                labels = ", ".join(FLAG_LABELS[f] for f in fixable)
                return ToolResult(True, f"{labels.capitalize()}: ışık normalizasyonuyla yeniden "
                                  "analiz öneriliyor.",
                                  {"proposed_action": "request_reanalysis_illum_norm",
                                   "hypotheses": [f"Görüntüde {labels} var; skor bundan "
                                                  "etkilenebilir."]}, flags=flags), None
            if "blur_warning" in flags:
                return ToolResult(True, "Görüntü bulanık; izinli düzeltme yok, sonuç belirsiz "
                                  "sayılacak.", {"proposed_action": "mark_uncertain",
                                                 "uncertainties": ["bulanıklık"]},
                                  flags=flags), None
            return ToolResult(True, "Görüntü kalitesi analize uygun; düzeltme gerekmiyor.",
                              {"proposed_action": "none"}), None
        if step == "bank":
            return self._call(lambda: self.tools.bank(category, self._progress(job)),
                              lambda o: f"Banka hazır: {o['bank'].get('n_bank_images', '?')} "
                              f"normal görüntü, referans ≤ {o['normal_reference_max']:.2f}"), None
        if step in ("features", "reanalysis_features"):
            variant = "illum_norm" if step == "reanalysis_features" else None
            return self._call(lambda: self.tools.features(path, category, variant),
                              lambda o: f"Özellikler çıkarıldı ({'×'.join(map(str, o['shape']))})"
                              + (" · ışık normalizasyonlu" if variant else "")), None
        if step in ("match", "reanalysis_match"):
            variant = "illum_norm" if step == "reanalysis_match" else None
            return self._call(lambda: self.tools.match(path, category, variant),
                              lambda o: f"Skor {o['score']:.2f} · "
                              f"{router.boundary_label(o)} ≤ {router.boundary(o):.2f} "
                              f"(oran {o['ratio_to_reference']:.2f})"
                              + (" · ışık normalizasyonlu" if variant else "")), None
        if step == "heatmap":
            return self._call(lambda: self.tools.heatmap(path, category),
                              lambda o: "Isı haritası ve bindirme dosyaları üretildi."), None
        if step == "lineage":
            uris = [done["heatmap"]["heatmap_uri"], done["heatmap"]["overlay_uri"]]
            return self._call(lambda: artifact_lineage(self.root, path, uris,
                                                       done["bank"]["model_version"]),
                              lambda o: f"{len(o['artifacts'])} dosyanın özeti ve kaynağı "
                              "kaydedildi."), None
        if step == "vision":
            analysis = self._analysis(done)
            above = analysis["score"] > router.boundary(analysis)
            summary = (f"Skor {analysis['score']:.2f}, {router.boundary_genitive(analysis)} "
                       f"{'ÜSTÜNDE' if above else router.below_word(analysis)} (≤ "
                       f"{router.boundary(analysis):.2f})"
                       + (f" → model kararı: {'KUSURLU' if above else 'sağlam'}"
                          if analysis.get("threshold_source") not in (None,
                                                                       "normal_reference_max")
                          else "") + ".")

            def save_prediction(session: Session, data=analysis) -> None:
                session.add(Prediction(
                    id=f"pred_{uuid.uuid4().hex[:12]}", case_id=job.case_id, asset_id=asset.id,
                    model_version=data["model_version"], score=data["score"],
                    normal_reference_max=data["normal_reference_max"],
                    heatmap_uri=data["heatmap_uri"], overlay_uri=data["overlay_uri"],
                    details={"bank": data.get("bank"),
                             "reference_scores": data.get("reference_scores"),
                             "grid_max_position": data.get("grid_max_position"),
                             "grid_shape": data.get("grid_shape"),
                             "decision_threshold": data.get("decision_threshold"),
                             "threshold_source": data.get("threshold_source"),
                             "model_metrics": data.get("model_metrics"),
                             "provenance": data.get("provenance")}))

            return ToolResult(True, summary, {**analysis, "proposed_action": "report_finding",
                                              "hypotheses": [summary]}), save_prediction
        if step == "route_review":
            plan = router.plan_after_vision(done["quality"].get("flags", []),
                                            done["match"]["ratio_to_reference"])
            names = ", ".join(sorted({r for _, r in plan.optional_steps})) or "yok"
            return ToolResult(True, f"Rota: {plan.route}. Ek uzman: {names}. "
                              + " ".join(plan.reasons), plan.to_dict()), None
        if step == "schema":
            return self._gate_messages(job, done), None
        if step == "permission":
            return self._gate_actions(done), None
        if step == "budget":
            plan = self._approved_plan(done)
            ok, why = router.within_budget(plan)
            return ToolResult(True, ("Bütçe uygun: " if ok else "Bütçe aşılıyor, ek uzmanlar "
                                     "çağrılmayacak: ") + why,
                              {"approved": ok, "detail": why,
                               "proposed_action": "allow_activation" if ok
                               else "deny_activation"}), None
        if step == "reanalysis":
            first, second = done["match"], done["reanalysis_match"]
            change = second["score"] - first["score"]
            return ToolResult(True, f"Işık normalizasyonuyla skor {first['score']:.2f} → "
                              f"{second['score']:.2f} ({change:+.2f}); iki skor da kayıtlı.",
                              {"first": first, "second": second,
                               "proposed_action": "report_finding"}), None
        if step == "second_opinion":
            def opinion() -> dict[str, Any]:
                return {"classic": self.tools.classic(path, category),
                        "error_profile": self.tools.error_profile(category)}

            return self._call(opinion, _opinion_summary), None
        if step == "validate":
            return self._validate(done), None
        if step == "triage":
            def decide() -> dict[str, Any]:
                classic = done.get("second_opinion", {}).get("classic")
                if classic is None:  # çelişki için klasik model her vakada (ucuz) çağrılır
                    classic = self.tools.classic(path, category)
                # DEC-022: Görüntü Bekçisi yönlendirmeye girer (R1d)
                checker = getattr(self.tools, "image_guard", None)
                try:
                    guard = checker(path, category) if checker else None
                except Exception as exc:  # bekçi çalışamazsa vaka sessizce geçmez
                    guard = {"checked": False, "flags": ["error"],
                             "reason": f"Bekçi çalışamadı: {type(exc).__name__}"}
                routed = router.triage(done["vision"], classic,
                                       done["validate"].get("verdict", {}),
                                       done["quality"].get("flags", []), self.auto_route,
                                       bool(done.get("duplicates", {}).get("duplicate")), guard)
                routed["guard"] = guard
                # DEC-021 §B: otomatik karar alan vaka rastgele denetime seçilebilir
                routed["audit"] = (routed["route"] == "auto"
                                   and certification.audit_selected(job.case_id,
                                                                    self.audit_rate))
                return routed

            return self._call(decide, _triage_summary), None
        if step == "evidence":
            return self._evidence(job, done), None
        if step == "claim_check":
            checked = check_claims(done["evidence"]["claims"])
            missing = ", ".join(checked["unsupported"]) or "yok"
            return ToolResult(True, f"{checked['supported']}/{checked['total']} iddia "
                              f"dayanaklı; desteksiz: {missing}.", checked), None
        if step == "maintenance":
            verdict = done["validate"]["verdict"]
            advice = maintenance_advice(verdict["status"], verdict["reference_position"] == "above",
                                        done["quality"].get("flags", []))
            return ToolResult(True, f"Öncelik {advice['priority']}: {advice['advice']}",
                              advice), None
        if step == "report":
            return self._report(done), None
        if step == "judge":
            planned = [s for s, _ in self._plan(done) if s not in ("judge", "finalize")]
            with session_scope(self.factory) as session:
                report = judge_case(session, job.id, job.case_id, planned, done,
                                    self.keystore, self.root)
            failed = [c["title"] for c in report["checks"] if c["critical"] and not c["ok"]]
            ok_count = sum(c["ok"] for c in report["checks"])
            summary = (f"DoD karşılandı: {ok_count}/{len(report['checks'])} kriter geçti."
                       if report["passed"] else
                       f"DoD KARŞILANMADI ({ok_count}/{len(report['checks'])}): "
                       + "; ".join(failed))
            return ToolResult(True, summary, {**report, "proposed_action": "judge_case"}), None
        if step == "finalize":
            verdict = done["validate"].get("verdict", {})
            insufficient = verdict.get("status") == "insufficient_evidence"
            judged = done.get("judge", {})
            dod_failed = judged.get("passed") is False
            triaged = done.get("triage", {})
            auto = triaged.get("route") == "auto" and not dod_failed and not insufficient

            def auto_close(session: Session) -> None:
                self._set_case(session, job.case_id, "auto_decided")
                word = "kusurlu" if triaged.get("decision") == "defect" else "sağlam"
                audit = (" Rastgele denetime seçildi: lütfen inceleyip onayla ya da reddet."
                         if triaged.get("audit") else "")
                self._event(session, job, event_type="auto_decided", role_id="router",
                            status="completed",
                            summary=f"Net vaka: otomatik karar \"{word}\". İnsan kuyruğuna "
                                    "girmedi; istersen açıp düzeltebilirsin." + audit)
                jobs.finish(session, job.id, self.worker_id, "completed")

            if auto:
                return ToolResult(True, "Sonuç toplandı; net vaka otomatik karar aldı "
                                  "(İnsan Onay Masası kuyruğuna girmedi)."), auto_close

            def to_review(session: Session) -> None:
                self._set_case(session, job.case_id,
                               "needs_evidence" if dod_failed else "awaiting_review")
                self._event(session, job, event_type="review_requested", role_id="human_review",
                            status="waiting_human",
                            summary=("Hakem: tamamlanma kriterleri karşılanmadı; ek kanıt "
                                     "gerekli, kararı sen ver" if dod_failed else
                                     "Yetersiz kanıt: ek fotoğraf veya uzman incelemesi gerekli; "
                                     "kararı sen ver" if insufficient
                                     else "Vaka insan incelemesine hazır: kararı sen ver"))
                jobs.finish(session, job.id, self.worker_id, "completed")

            return ToolResult(True, "Sonuç toplandı; vaka İnsan Onay Masası'na gönderildi."
                              + (" (Hakem: DoD karşılanmadı)" if dod_failed else
                                 " (yetersiz kanıt notuyla)" if insufficient else "")), to_review
        raise ValueError(f"Bilinmeyen adım: {step}")

    def _calibration(self, category: str) -> dict[str, Any] | None:
        with session_scope(self.factory) as session:
            run, _ = latest_health(session, category)
            if run is None:
                return None
            summary = run.summary
        calibration = summary.get("near_duplicate_calibration") or {}
        near = summary.get("near_duplicate") or {}
        if "threshold" not in calibration:
            return None
        return {"threshold": calibration["threshold"], "reliable": near.get("reliable", False)}

    def _progress(self, job: Job) -> Callable[[int, int], None]:
        last = {"done": -1}

        def progress(done: int, total: int) -> None:
            if done == last["done"]:
                return
            last["done"] = done
            with session_scope(self.factory) as session:
                jobs.heartbeat(session, job.id, self.worker_id, LEASE_SECONDS)
                self._event(session, job, event_type="tool_progress", role_id="bank_keeper",
                            status="running", task_id=f"{job.id}:bank",
                            summary=f"Normal referans bankası: {done}/{total} görüntü",
                            progress={"completed": done, "total": total, "unit": "görüntü"})

        return progress

    @staticmethod
    def _analysis(done: dict[str, dict[str, Any]]) -> dict[str, Any]:
        bank, match, heat = done["bank"], done["match"], done["heatmap"]
        return {"score": match["score"], "normal_reference_max": match["normal_reference_max"],
                "ratio_to_reference": match["ratio_to_reference"],
                "decision_threshold": match.get("decision_threshold"),
                "threshold_source": match.get("threshold_source"),
                "model_metrics": match.get("model_metrics"),
                "model_name": match.get("model_name", "MobileNetV3"),
                "reference_scores": bank["reference_scores"],
                "heatmap_uri": heat["heatmap_uri"], "overlay_uri": heat["overlay_uri"],
                "model_version": bank["model_version"], "bank": bank["bank"],
                "grid_max_position": match.get("grid_max_position"),
                "grid_shape": match.get("grid_shape"),
                "provenance": bank.get("provenance")}

    def _gate_messages(self, job: Job, done: dict[str, dict[str, Any]]) -> ToolResult:
        """Şema Kapısı: kapıya kadarki bütün adımların mesajını kurar, denetler ve yazar."""
        counts = {"accepted": 0, "corrected": 0, "rejected": 0, "fallback": 0}
        with session_scope(self.factory) as session:
            results = {r.step: r for r in session.scalars(
                select(AgentResult).where(AgentResult.job_id == job.id))}
            stored = set(session.scalars(select(AgentMessageRow.step).where(
                AgentMessageRow.job_id == job.id)))
            for step, role in BEFORE_GATES:
                if step in ("schema", "permission") or step in stored or step not in results:
                    continue
                output = results[step].output
                result = ToolResult(True, output.get("summary", ""), output)
                raw = self._message(job, step, role, result)
                raw["tool_result_ids"] = [results[step].id]
                verdict, _ = self._store_message(session, job, step, raw)
                counts[verdict] += 1
        total = sum(counts.values())
        return ToolResult(True, f"{total} mesaj denetlendi: {counts['accepted']} geçerli, "
                          f"{counts['corrected']} düzeltildi, {counts['fallback']} fallback, "
                          f"{counts['rejected']} izin reddi.", {"counts": counts})

    def _gate_actions(self, done: dict[str, dict[str, Any]]) -> ToolResult:
        """İzin Kapısı: yönlendiricinin istediği ek eylemler, sahibi rolün listesinde mi?"""
        plan = done["route_review"]
        decisions = []
        for action in plan.get("proposed_actions", []):
            role = ACTION_OWNERS.get(action, "?")
            gate = schema_gate({"message_id": new_message_id(), "trace_id": "gate",
                                "role": role, "proposed_action": action})
            verdict = permission_gate(gate.message) if gate.message else gate
            decisions.append({"action": action, "role": role, "allowed": verdict.gate ==
                              "accepted", "notes": verdict.notes})
        allowed = [d["action"] for d in decisions if d["allowed"]]
        denied = [d["action"] for d in decisions if not d["allowed"]]
        summary = ("Önerilen ek eylem yok." if not decisions else
                   f"İzinli: {', '.join(allowed) or 'yok'}"
                   + (f"; reddedildi: {', '.join(denied)}" if denied else ""))
        return ToolResult(True, summary, {"decisions": decisions, "allowed": allowed,
                                          "denied": denied})

    @staticmethod
    def _approved_plan(done: dict[str, dict[str, Any]]) -> router.Plan:
        review = done["route_review"]
        allowed = set(done.get("permission", {}).get("allowed", []))
        steps: list[tuple[str, str]] = []
        lookup = dict(router.REANALYSIS_STEPS + router.SECOND_OPINION_STEPS)
        for step in review.get("optional_steps", []):
            needs = ("request_reanalysis_illum_norm" if step.startswith("reanalysis")
                     else "second_opinion_classic")
            if needs in allowed:
                steps.append((step, lookup[step]))
        return router.Plan(route=review.get("route", "standart"), optional_steps=steps)

    def _validate(self, done: dict[str, dict[str, Any]]) -> ToolResult:
        analysis = done["vision"]
        checked = validate_result(self.root, analysis)
        if not checked.ok:
            return checked
        verdict = router.verdict(analysis, done.get("reanalysis_match"),
                                 done.get("second_opinion", {}).get("classic"),
                                 done["quality"].get("flags", []))
        if verdict["status"] == "insufficient_evidence":
            summary = ("Yetersiz kanıt: analizler birbirini tutmuyor. Kesin karar üretilmedi; "
                       "ek fotoğraf veya uzman incelemesi istenecek.")
            action = "abstain"
        else:
            summary = checked.summary
            action = "accept_result"
        return ToolResult(True, summary, {**checked.output, "verdict": verdict,
                                          "proposed_action": action,
                                          "uncertainties": verdict["uncertainties"]})

    def _evidence(self, job: Job, done: dict[str, dict[str, Any]]) -> ToolResult:
        """Kanıt Araştırmacısı: iddiaları kurar ve literatür iddiaları için pasaj arar."""
        with session_scope(self.factory) as session:
            ids = list(session.scalars(select(AgentResult.id).where(
                AgentResult.job_id == job.id, AgentResult.step.in_(("match", "vision")))))
        verdict = done["validate"]["verdict"]
        case = {"score": done["vision"]["score"],
                "reference": router.boundary(done["vision"]),
                "reference_genitive": router.boundary_genitive(done["vision"]),
                "below_word": router.below_word(done["vision"]),
                "above": verdict["reference_position"] == "above", "score_result_ids": ids,
                "flags": done["quality"].get("flags", []), "verdict": verdict["status"]}
        claims = attach_evidence(build_claims(case), self.evidence_search)
        literature = [c for c in claims if c["kind"] == "literature"]
        found = sum(bool(c["evidence"]) for c in literature)
        return ToolResult(True, f"{len(literature)} literatür iddiasının {found} tanesi için "
                          "onaylı koleksiyonda pasaj bulundu; bulunamayana kaynak uydurulmadı.",
                          {"claims": claims, "collection": "evidence_v1",
                           "search": SEARCH_VERSION,
                           "index_version": (self.context_cache.index_version
                                             if self.context_cache else None),
                           "context_cache": (dict(self.context_cache.stats)
                                             if self.context_cache else None),
                           "evidence_ids": sorted({e["passage_id"] for c in literature
                                                   for e in c["evidence"]})})

    def _report(self, done: dict[str, dict[str, Any]]) -> ToolResult:
        review = done["route_review"]
        verdict = done["validate"]["verdict"]
        extra = [s for s in ("reanalysis", "second_opinion") if s in done]
        text = (f"Rota {review['route']}; skor {done['vision']['score']:.2f} / "
                f"{router.boundary_label(done['vision'])} "
                f"{router.boundary(done['vision']):.2f}; karar "
                f"{'yetersiz kanıt' if verdict['status'] == 'insufficient_evidence' else 'açık'}"
                + (f"; ek adımlar: {', '.join(extra)}" if extra else "") + ".")
        checked = done["claim_check"]
        advice = done["maintenance"]
        text += (f" Dayanaklı iddia {checked['supported']}/{checked['total']}; öneri: "
                 f"{advice['priority']} öncelik.")
        return ToolResult(True, f"Rapor: {text}",
                          {"route": review["route"], "verdict": verdict["status"],
                           "called": review.get("called", []),
                           "not_called": review.get("not_called", []), "extra_steps": extra,
                           "claims_supported": checked["supported"],
                           "claims_total": checked["total"], "priority": advice["priority"]})

    # ---- ana akış -----------------------------------------------------------------------

    def _plan(self, done: dict[str, dict[str, Any]]) -> list[tuple[str, str]]:
        steps = list(BEFORE_GATES)
        if "permission" in done:
            plan = self._approved_plan(done)
            if plan.optional_steps:
                steps.append(("budget", ROLE_OF["budget"]))
                if done.get("budget", {}).get("approved", True):
                    steps += plan.optional_steps
        return steps + AFTER

    def run(self, job: Job, stop_after: str | None = None,
            should_stop: Callable[[], bool] | None = None) -> str:
        """İşi yürütür. Dönüş: ``completed`` | ``failed`` | ``paused`` | ``interrupted``.

        ``should_stop`` her adımdan sonra sorulur; doğruysa iş kuyruğa geri bırakılır (paused).
        ``stop_after`` yalnız testler içindir: worker'ın o adımdan sonra çöktüğünü taklit eder.
        """
        with session_scope(self.factory) as session:
            case = session.get(Case, job.case_id)
            asset = session.get(Asset, case.asset_id)
            done = {r.step: dict(r.output) for r in session.scalars(
                select(AgentResult).where(AgentResult.job_id == job.id))}
            roles = {r.step: r.role_id for r in session.scalars(
                select(AgentResult).where(AgentResult.job_id == job.id))}
            session.expunge(case)
            session.expunge(asset)
        previous: str | None = None
        try:
            index = 0
            while True:
                plan = self._plan(done)
                if index >= len(plan):
                    break
                step, role = plan[index]
                index += 1
                if step in done:
                    previous = roles.get(step, role)
                    continue
                started = self._begin(job, step, role, previous)
                result, extra = self._run_step(step, job, case, asset, done)
                after_gates = step not in dict(BEFORE_GATES)
                self._complete(job, step, role, result, started, extra, gate_message=after_gates)
                done[step] = {**result.output, "summary": result.summary, "flags": result.flags}
                roles[step] = role
                previous = role
                if stop_after == step:
                    return "interrupted"
                if should_stop and should_stop() and step != "finalize":
                    with session_scope(self.factory) as session:
                        jobs.release(session, job.id, self.worker_id)
                    return "paused"
        except _Stop as stop:
            return stop.outcome
        return "completed"


def _duplicate_summary(output: dict[str, Any]) -> str:
    if not output.get("checked"):
        return output.get("reason", "Kontrol yapılmadı.")
    if output["duplicate"]:
        return (f"UYARI: eğitim görüntüsü {output['nearest_train_image']} ile neredeyse aynı "
                f"(mesafe {output['nearest_distance']} ≤ eşik {output['threshold']}).")
    return (f"Yakın tekrar yok: {output['compared']} eğitim görüntüsünün en yakını "
            f"{output['nearest_distance']} (eşik {output['threshold']}).")


def _triage_summary(output: dict[str, Any]) -> str:
    if output["route"] == "auto":
        word = "kusurlu" if output["decision"] == "defect" else "sağlam"
        return f"Otomatik karar ({word}): " + " ".join(output["reasons"])
    return "İnsana gidiyor: " + " ".join(output["reasons"])


def _opinion_summary(output: dict[str, Any]) -> str:
    classic = output["classic"]
    profile = output["error_profile"]
    text = (f"Klasik model skoru {classic['score']:.3f}, referansının "
            f"{'üstünde' if classic['above_reference'] else 'içinde'} "
            f"(≤ {classic['normal_reference_max']:.3f}).")
    if profile.get("available") and profile.get("weakest_defect_types"):
        weak = ", ".join(f"{k} ({v:.2f})" for k, v in profile["weakest_defect_types"].items())
        text += f" Geliştirme ölçümünde en zayıf kusur türleri: {weak}."
    return text
