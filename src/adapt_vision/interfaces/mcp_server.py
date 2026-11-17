"""MCP sunucusu (Model Context Protocol, DEC-011 §1).

ADAPT-Vision araçlarını, MCP destekleyen herhangi bir istemciye standart biçimde açar.
Örnek istemciler: Claude Desktop, IDE eklentileri, başka ajan çerçeveleri. Çalıştırma:

    uv run adapt mcp                      # stdio; API http://127.0.0.1:8000 açık olmalı

Kurallar:
- Araçlar doğrudan veri tabanına değil, **mevcut API'ye** gider. Böylece split kapısı, şema ve
  izin kapıları, imzalar ve Hakem aynen uygulanır; MCP yeni bir arka kapı açmaz.
- Tek yazma aracı ``create_case``'tir ve açık onay (``confirm=true``) ister. Vaka açmak ajan
  zincirini başlatır; son karar yine İnsan Onay Masası'ndadır.
- ``search_evidence`` yalnız lisansı doğrulanmış koleksiyondan getirir; metin üretmez.
"""

from __future__ import annotations

from typing import Any

import httpx
from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError

from adapt_vision import __version__

INSTRUCTIONS = (
    "ADAPT-Vision AI: endüstriyel görsel muayene. Görüntüleri listele (list_assets), vaka aç "
    "(create_case, confirm=true gerekir), sonucu izle (case_status). Model kararı, karar eşiği ve "
    "Hakem'in DoD denetimi case_status'ta gelir. Skor bir arıza olasılığı değildir; son kararı "
    "insan verir."
)


def _check(response: httpx.Response) -> Any:
    if response.status_code >= 400:
        try:
            error = response.json().get("error", {})
        except ValueError:
            error = {}
        raise ToolError(error.get("message") or f"API hatası (HTTP {response.status_code})")
    return response.json()


def build_server(http: httpx.Client) -> MCPServer:
    server = MCPServer(name="adapt-vision", title="ADAPT-Vision AI", version=__version__,
                       instructions=INSTRUCTIONS)

    @server.tool(description="Muayene galerisindeki görüntüler (isteğe bağlı ürün ve durum "
                             "filtresi). Dönüş: id, ürün, kusur türü, veri seti etiketi.")
    def list_assets(category: str | None = None, defect_only: bool | None = None) -> dict:
        assets = _check(http.get("/api/assets"))
        rows = [{"id": a["id"], "category": a["category"], "defect_type": a["defect_type"],
                 "is_anomaly": a["is_anomaly"]} for a in assets
                if (category is None or a["category"] == category)
                and (defect_only is None or a["is_anomaly"] == defect_only)]
        return {"count": len(rows), "assets": rows}

    @server.tool(description="Bir görüntü için vaka açar ve ajan zincirini başlatır. Yazma "
                             "işlemidir: confirm=true olmadan çalışmaz.")
    def create_case(asset_id: str, confirm: bool = False, title: str | None = None,
                    idempotency_key: str | None = None) -> dict:
        if not confirm:
            return {"created": False,
                    "reason": "Vaka açmak ajan zincirini başlatır; onaylıyorsanız confirm=true "
                              "ile yeniden çağırın."}
        body = {"asset_id": asset_id, **({"title": title} if title else {}),
                **({"idempotency_key": idempotency_key} if idempotency_key else {})}
        case = _check(http.post("/api/cases", json=body))
        return {"created": True, "case_id": case["id"], "status": case["status"],
                "status_label": case["status_label"]}

    @server.tool(description="Vakanın durumu: model kararı, skor, karar eşiği, ölçülmüş "
                             "başarı, Hakem (DoD) sonucu ve ajan izi özeti.")
    def case_status(case_id: str) -> dict:
        case = _check(http.get(f"/api/cases/{case_id}"))
        analysis = case.get("analysis") or {}
        judge = case.get("judge") or {}
        return {
            "case_id": case["id"], "status": case["status"], "status_label": case["status_label"],
            "asset": {k: case["asset"][k] for k in ("category", "defect_type", "is_anomaly")},
            "score": analysis.get("score"), "decision_threshold": analysis.get(
                "decision_threshold"), "threshold_source": analysis.get("threshold_source"),
            "predicted_defect": analysis.get("predicted_defect"),
            "model_version": analysis.get("model_version"),
            "route": (case.get("route") or {}).get("route"),
            "judge": {"passed": judge.get("passed"), "score": judge.get("score"),
                      "failed": judge.get("critical_failed")} if judge else None,
            "steps": len(case.get("trail") or []), "notes": analysis.get("notes", []),
        }

    @server.tool(description="Lisansı doğrulanmış kanıt koleksiyonunda karma arama "
                             "(BM25 + TF-IDF). Pasaj olduğu gibi döner; metin üretilmez.")
    def search_evidence(query: str, limit: int = 3) -> dict:
        from adapt_vision.evidence.search import default_index

        index = default_index()
        hits = index.search(query, max(1, min(limit, 10)))
        return {"index_version": index.index_version, "results": [
            {k: h[k] for k in ("passage_id", "title", "url", "location", "text", "license",
                               "score", "matched_terms")} for h in hits]}

    @server.tool(description="Etkin muayene modelinin bir üründe ölçülmüş başarısı (karar "
                             "eşiği, geliştirme ve varsa final metrikleri).")
    def model_quality(category: str) -> dict:
        summary = _check(http.get("/api/project/summary"))
        from adapt_vision.vision import registry

        entry = registry.active_entry()
        threshold = (entry.get("thresholds") or {}).get(category)
        return {"active_version": summary["models"].get("active"),
                "encoder": summary["models"].get("encoder"),
                "category": category, "threshold": threshold}

    @server.tool(description="Proje özeti: veri bölümleri, galeri, ajanlar, final sonuçları.")
    def project_summary() -> dict:
        return _check(http.get("/api/project/summary"))

    @server.tool(description="A2A ajan kartları: rol, departman, yetenek etiketleri, izinli "
                             "eylemler, imza anahtarı parmak izi.")
    def agent_cards() -> dict:
        return _check(http.get("/api/a2a/agents"))

    @server.tool(description="Bir vakanın A2A görevleri ve yaşam döngüsü ihlalleri.")
    def case_tasks(case_id: str) -> dict:
        return _check(http.get("/api/a2a/tasks", params={"trace_id": case_id}))

    @server.resource("adapt://graph/case", name="case-graph", mime_type="application/json",
                     description="Vaka zincirinin görev dağıtım grafı (TAG)")
    def case_graph() -> dict:
        return _check(http.get("/api/a2a/graph/case"))

    return server


def run_stdio(api_url: str) -> None:
    with httpx.Client(base_url=api_url, timeout=30) as http:
        build_server(http).run("stdio")
