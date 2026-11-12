# Sprint 4B2 — Araçlar, MCP, Supervisor + Roller, Karar İzi Ekranı Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Ajan teşhis döngüsünü çalışır hâle getirmek. Kapsam:
- tek araç geçidi ve MCP sunucusu;
- deterministik Supervisor, koşullu roller ve karar izi kaydı;
- Streamlit ekranları: Ajan Karar İzi ve Deney Konsolu.

**Architecture:**
- **Araçlar:** `agents/tools.py` tek iş mantığıdır (izin, şema, hata → `ToolResult`). `agents/research_tools.py` salt okur araştırma araçlarıdır: göreli kalite sinyali, önbellekteki deney özeti, katalog. `interfaces/mcp_server.py` aynı geçidi MCP 2.x `MCPServer` ile sunar.
- **Roller:** `agents/roles.py` dört rol içerir: Data Reliability, Vision Analysis, Failure Analysis (LLM), Planner (LLM, katalogla sınırlı).
- **Supervisor:** `agents/supervisor.py` vaka gerçeklerini araçlardan alır, sinyal → TAG aktivasyonu yapar ve aktif rolleri bağımlılık sırasıyla koşturur. Failure → Planner aktarımı alt görevdir. Her rol için `AgentDecision` yazılır.
- **Arayüz:** `interfaces/trace_view.py` salt okur yükleyicilerdir; `interfaces/streamlit_app.py` iki ekran içerir.

**Tech Stack:** Python 3.12, `mcp` 2.3 (`MCPServer`, `Client`; extra `agents`), `streamlit` 1.67 (extra `ui`, `AppTest`), Pydantic 2 (`create_model` + `Literal` enum), pytest, ruff (≤ 100).

**Spec:**
- [ADR-011](../../decisions/ADR-011-agent-infrastructure.md) §1, §2, §8; [ADR-002](../../decisions/ADR-002-deterministic-orchestration.md)
- needs §10, §10.1, §17, §18, §20, §22 (H8 çıkış kapısı)
- S4B1 planı (arayüzler)

## Global Constraints

- Her komuttan önce: `export UV_PROJECT_ENVIRONMENT="C:/Users/cansu/.venvs/adapt-vision" VIRTUAL_ENV=`.
- Araçlar yalnız `dev_search` ve ortak deney önbelleğini okur. Fit başlatmaz; final test ve `dev_confirm` erişimi yoktur.
- MCP'de yalnız salt okur araçlar vardır; `promote_model`, `final_evaluate` ve `rollback` hiç kaydedilmez (ADR-011 §1).
- Supervisor LLM kullanmaz ve kapı geçemez (ADR-002).
- Planner yalnız dondurulmuş katalogdaki, aileye uygulanabilir D/M eylemlerini önerebilir. Bu, şemadaki `enum` ve ek bir kod süzgeciyle sağlanır.
- LLM kapalıyken (`gateway=None`) roller kural tabanlı fallback ile aynı şemayı üretir (ADR-005).
- Vaka başına en fazla 6 rol (TAG). Kod blokları `<!-- file: yol -->` ardından tam içeriktir.

## File Structure

| Dosya | Sorumluluk |
|---|---|
| `src/adapt_vision/execution/evaluator.py` | `cache_path(...)` (önbellek yolu tek yerde) |
| `src/adapt_vision/agents/tools.py` | `ToolSpec`, `ToolRegistry`, `ToolGateway` |
| `src/adapt_vision/agents/research_tools.py` | Araç argüman/çıktı modelleri, `ResearchContext`, `summarize_experiment`, `list_catalog`, `PERMISSIONS`, `build_research_tools` |
| `src/adapt_vision/interfaces/mcp_server.py` | `build_mcp_server(gateway, ...)` |
| `src/adapt_vision/agents/roles.py` | `CaseSpec`, `RoleContext`, `RoleOutput`, `call_tool`, 4 rol, `rule_hypotheses`, `plan_schema`, `default_roles` |
| `configs/prompts/failure_analysis.hypotheses/v1.json`, `configs/prompts/planner.candidates/v1.json` | Rol promptları |
| `configs/agents/tag_graph_v1.json` | `quality_flag` → `plan.experiment` eklenir |
| `src/adapt_vision/agents/supervisor.py` | `SUPERVISOR`, `PIPELINE`, `CaseResult`, `case_facts`, `run_case` |
| `src/adapt_vision/interfaces/trace_view.py` | `find_cases`, `load_case`, `find_policy_runs`, `policy_steps` |
| `src/adapt_vision/interfaces/streamlit_app.py` | Ajan Karar İzi + Deney Konsolu |
| `src/adapt_vision/interfaces/cli.py` | `agent-case`, `mcp-serve` |
| `tests/fixtures/agents.py` | `fake_tools`, `Scripted` |

---

### Task 1: Araç geçidi ve araştırma araçları

**Files:**
- Modify: `src/adapt_vision/execution/evaluator.py` (`cache_path` ekle, `path_for` onu kullansın)
- Create: `src/adapt_vision/agents/tools.py`, `src/adapt_vision/agents/research_tools.py`
- Test: `tests/unit/test_tools.py`, `tests/integration/test_research_tools.py`

**Interfaces:**
- Consumes:
  - `ToolCall`, `ToolResult`, `AdaptError` (S4B1)
  - `quality_signal` (S4A)
  - `error_profile`
  - `catalog_sha256`, `applicable`
- Produces:
  - `cache_path(cache_root, category, seed, config_key) -> Path`
  - `ToolSpec(name, description, input_model, handler, read_only=True)`
  - `ToolRegistry` ve metotları: `.register`, `.get`, `.specs`
  - `ToolGateway(registry, permissions, *, log=None)` ve metodu: `.call(call, *, caller_role, trace_id) -> ToolResult`
  - `QualitySignalArgs`, `ExperimentArgs`, `CatalogArgs`, `ConditionSummary`, `ExperimentSummary`, `CatalogEntry`, `CatalogListing`
  - `ResearchContext(contents, cache_root, catalog)`
  - `summarize_experiment(ctx, args)`, `list_catalog(ctx, args)`
  - `PERMISSIONS`, `build_research_tools(ctx) -> ToolRegistry`

- [ ] **Step 1: Write the failing tests**

<!-- file: tests/unit/test_tools.py -->
```python
import pytest
from pydantic import BaseModel, ConfigDict

from adapt_vision.agents.tools import ToolGateway, ToolRegistry, ToolSpec
from adapt_vision.domain.agents import ToolCall
from adapt_vision.storage.events import EventLog


class Args(BaseModel):
    model_config = ConfigDict(extra="forbid")
    x: int


class Out(BaseModel):
    y: int


def _missing(args):
    raise FileNotFoundError("metrics.json")


def _registry():
    reg = ToolRegistry()
    reg.register(ToolSpec("double", "iki kat", Args, lambda a: Out(y=2 * a.x)))
    reg.register(ToolSpec("missing", "eksik kanıt", Args, _missing))
    return reg


def _call(gw, tool, arguments, role="planner"):
    return gw.call(ToolCall(call_id=f"c_{tool}", tool=tool, arguments=arguments,
                            caller=f"{role}.v1"), caller_role=role, trace_id="t1")


def test_gateway_enforces_permissions_schema_and_structured_errors(tmp_path):
    """needs §17 / ADR-011 §7: izin, şema ve yapılandırılmış hata her çağrıda; olay kaydı."""
    log = EventLog(tmp_path / "tools.jsonl")
    gw = ToolGateway(_registry(), {"planner": frozenset({"double", "missing"})}, log=log)
    ok = _call(gw, "double", {"x": 2})
    assert ok.ok and ok.data == {"y": 4} and ok.duration_seconds >= 0
    cases = [("double", {"x": 2}, "judge", "PERMISSION_DENIED"),
             ("yok", {"x": 2}, "planner", "PERMISSION_DENIED"),
             ("double", {"x": "a"}, "planner", "INVALID_SCHEMA"),
             ("double", {"x": 1, "z": 0}, "planner", "INVALID_SCHEMA"),
             ("missing", {"x": 1}, "planner", "INSUFFICIENT_EVIDENCE")]
    for tool, args, role, code in cases:
        res = _call(gw, tool, args, role)
        assert not res.ok and res.error["code"] == code, (tool, role)
    events = log.read_all()
    assert len(events) == 6 and {e.event_type for e in events} == {"tool.call"}


def test_registry_rejects_duplicate_tools():
    reg = _registry()
    with pytest.raises(ValueError):
        reg.register(ToolSpec("double", "x", Args, lambda a: Out(y=0)))
```

<!-- file: tests/integration/test_research_tools.py -->
```python
from adapt_vision.agents.research_tools import PERMISSIONS, ResearchContext, build_research_tools
from adapt_vision.agents.tools import ToolGateway
from adapt_vision.data.corruptions import dev_conditions
from adapt_vision.domain.agents import ToolCall
from adapt_vision.execution.catalog import catalog_sha256, initial_config
from adapt_vision.execution.evaluator import CachedEvaluator
from tests.fixtures.experiments import CATALOG


def test_research_tools_read_cache_and_dev_search_only(contents, tmp_path):
    """needs §17: araçlar önbellekten okur, fit başlatmaz; sonuç yoksa INSUFFICIENT_EVIDENCE."""
    cfg, conds = initial_config("classic"), dev_conditions()[:2]
    CachedEvaluator(contents, category="bottle", seed=0, cache_root=tmp_path, conditions=conds,
                    n_bootstrap=50)(cfg)
    gw = ToolGateway(build_research_tools(ResearchContext(contents, tmp_path, CATALOG)),
                     PERMISSIONS)

    def call(tool, args, role="supervisor"):
        return gw.call(ToolCall(call_id=f"c_{tool}", tool=tool, arguments=args,
                                caller=f"{role}.v1"), caller_role=role, trace_id="t1")

    summary = call("experiment_summary", {"category": "bottle", "seed": 0,
                                          "config_key": cfg.key()})
    assert summary.ok and set(summary.data["conditions"]) == {"clean", *(c.name for c in conds)}
    assert all(v["false_negatives"] >= 0 for v in summary.data["conditions"].values())
    missing = call("experiment_summary", {"category": "bottle", "seed": 1,
                                          "config_key": cfg.key()})
    assert not missing.ok and missing.error["code"] == "INSUFFICIENT_EVIDENCE"
    quality = call("quality_signal", {"category": "bottle", "target": "lighting"})
    assert quality.ok and quality.data["status"] == "insufficient_samples"
    catalog = call("action_catalog", {"family": "classic"}, role="planner")
    assert catalog.ok and catalog.data["sha256"] == catalog_sha256(CATALOG)
    assert {a["id"] for a in catalog.data["actions"]} == {
        "d_illum_gain", "d_illum_flatfield", "d_aug_photometric", "d_resize_320"}
    denied = call("quality_signal", {"category": "bottle", "target": "lighting"}, role="planner")
    assert not denied.ok and denied.error["code"] == "PERMISSION_DENIED"
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `uv run pytest tests/unit/test_tools.py tests/integration/test_research_tools.py -q`
Expected: FAIL, `ModuleNotFoundError: adapt_vision.agents.tools`

- [ ] **Step 3: Write minimal implementation**

`src/adapt_vision/execution/evaluator.py` içinde `timeout_seconds`'ın altına ekle:

```python
def cache_path(cache_root: Path, category: str, seed: int, config_key: str) -> Path:
    """Ortak önbellek yolu: yapılandırma × kategori × seed (DEC-003 §4)."""
    return cache_root / category / f"seed{seed}" / config_key[:16]
```

`CachedEvaluator.path_for` gövdesini şununla değiştir:

```python
        return cache_path(self.cache_root, self.category, self.seed, config.key())
```

<!-- file: src/adapt_vision/agents/tools.py -->
```python
"""Araç kaydı ve geçidi (needs §17, §20; ADR-011 §1, §7).

Araçlar tek yerde tanımlanır; ajanlar ve MCP sunucusu aynı `ToolGateway`'den geçer (tek iş
mantığı, needs §17). Geçit her çağrıda şunları yapar:
- çağıranın rolünü izin tablosuna karşı denetler (zero trust);
- girdiyi şemayla doğrular;
- süreyi ölçer;
- hatayı yapılandırılmış `ToolResult`'a çevirir.

Eksik dosya ya da anahtar `INSUFFICIENT_EVIDENCE` olur. Beklenmeyen istisna bir hatadır ve
yükseltilir. Her çağrı olay günlüğüne yazılır.
"""

from __future__ import annotations

import time
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import Any

from pydantic import BaseModel, ValidationError

from adapt_vision.domain.agents import ToolCall, ToolResult
from adapt_vision.domain.errors import AdaptError, ErrorCode
from adapt_vision.storage.events import EventLog, make_event


@dataclass(frozen=True)
class ToolSpec:
    name: str
    description: str
    input_model: type[BaseModel]
    handler: Callable[[Any], BaseModel]
    read_only: bool = True


class ToolRegistry:
    def __init__(self) -> None:
        self._specs: dict[str, ToolSpec] = {}

    def register(self, spec: ToolSpec) -> None:
        if spec.name in self._specs:
            raise ValueError(f"araç zaten kayıtlı: {spec.name}")
        self._specs[spec.name] = spec

    def get(self, name: str) -> ToolSpec | None:
        return self._specs.get(name)

    def specs(self) -> list[ToolSpec]:
        return list(self._specs.values())


class ToolGateway:
    def __init__(self, registry: ToolRegistry, permissions: Mapping[str, frozenset[str]], *,
                 log: EventLog | None = None) -> None:
        self.registry, self.permissions, self.log = registry, permissions, log

    def _run(self, call: ToolCall, caller_role: str) -> BaseModel:
        spec = self.registry.get(call.tool)
        if spec is None:
            raise AdaptError(ErrorCode.PERMISSION_DENIED, f"bilinmeyen araç: {call.tool}")
        if call.tool not in self.permissions.get(caller_role, frozenset()):
            raise AdaptError(ErrorCode.PERMISSION_DENIED,
                             f"{caller_role} bu aracı çağıramaz: {call.tool}")
        try:
            args = spec.input_model.model_validate(call.arguments)
        except ValidationError as exc:
            raise AdaptError(ErrorCode.INVALID_SCHEMA,
                             str(exc).splitlines()[0][:300]) from exc
        try:
            return spec.handler(args)
        except (FileNotFoundError, KeyError) as exc:
            raise AdaptError(ErrorCode.INSUFFICIENT_EVIDENCE, type(exc).__name__) from exc

    def call(self, call: ToolCall, *, caller_role: str, trace_id: str) -> ToolResult:
        start = time.perf_counter()
        try:
            out = self._run(call, caller_role)
            result = ToolResult(call_id=call.call_id, tool=call.tool, ok=True,
                                data=out.model_dump(mode="json"),
                                duration_seconds=time.perf_counter() - start)
        except AdaptError as exc:
            result = ToolResult(call_id=call.call_id, tool=call.tool, ok=False,
                                error=exc.to_dict(), duration_seconds=time.perf_counter() - start)
        if self.log is not None:
            self.log.append(make_event("tool.call", trace_id, call.call_id, attributes={
                "tool": call.tool, "caller": call.caller, "caller_role": caller_role,
                "ok": result.ok, "code": (result.error or {}).get("code"),
                "duration_seconds": result.duration_seconds}))
        return result
```

<!-- file: src/adapt_vision/agents/research_tools.py -->
```python
"""Araştırma döngüsü araçları (needs §17, §5.3; DEC-003 §4, DEC-004 §1).

Araçlar yalnız dev_search verisini ve ortak deney önbelleğini okur; pahalı fit başlatmaz (deneyi
Runner koşar). Sonucu olmayan deney `INSUFFICIENT_EVIDENCE` döner. dev_confirm ve final test
erişimi yoktur. Araçların hepsi salt okurdur ve MCP üzerinden de sunulur (ADR-011 §1).
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

import pandas as pd
from pydantic import BaseModel, ConfigDict, Field

from adapt_vision.agents.tools import ToolRegistry, ToolSpec
from adapt_vision.analysis.error_profile import error_profile
from adapt_vision.data.bundle import BundleContents
from adapt_vision.domain.actions import ActionCatalog
from adapt_vision.domain.base import Sha256
from adapt_vision.domain.enums import ActionFamily
from adapt_vision.domain.errors import AdaptError, ArtifactMismatch, ErrorCode
from adapt_vision.domain.policy import QualitySignal, Target
from adapt_vision.domain.vision import ModelFamily
from adapt_vision.execution.catalog import applicable, catalog_sha256
from adapt_vision.execution.evaluator import cache_path
from adapt_vision.execution.quality_signal import quality_signal


class _Model(BaseModel):
    model_config = ConfigDict(extra="forbid")


class QualitySignalArgs(_Model):
    category: str
    target: Target


class ExperimentArgs(_Model):
    category: str
    seed: int = Field(ge=0)
    config_key: Sha256


class CatalogArgs(_Model):
    family: ModelFamily


class ConditionSummary(_Model):
    image_auroc: float | None
    false_negatives: int
    false_positives: int


class ExperimentSummary(_Model):
    config_key: str
    family: str
    status: str
    threshold: float | None
    conditions: dict[str, ConditionSummary]


class CatalogEntry(_Model):
    id: str
    family: str
    description: str
    upper_gpu_seconds: float | None


class CatalogListing(_Model):
    version: str
    sha256: str
    actions: list[CatalogEntry]


@dataclass(frozen=True)
class ResearchContext:
    contents: BundleContents | None
    cache_root: Path
    catalog: ActionCatalog


def summarize_experiment(ctx: ResearchContext, args: ExperimentArgs) -> ExperimentSummary:
    run_dir = cache_path(ctx.cache_root, args.category, args.seed, args.config_key)
    path = run_dir / "metrics.json"
    if not path.exists():
        raise AdaptError(ErrorCode.INSUFFICIENT_EVIDENCE, "deney sonucu önbellekte yok",
                         {"category": args.category, "seed": args.seed})
    metrics = json.loads(path.read_text(encoding="utf-8"))
    if metrics.get("config_key") != args.config_key:
        raise ArtifactMismatch("önbellekteki yapılandırma anahtarı farklı")
    threshold = metrics.get("threshold")
    conditions: dict[str, ConditionSummary] = {}
    if metrics.get("status") == "ok":
        for name, res in metrics.get("results", {}).items():
            fn = fp = 0
            preds = run_dir / "conditions" / name / "predictions.parquet"
            if threshold is not None and preds.exists():
                profile = error_profile(pd.read_parquet(preds), threshold)
                fn, fp = int(profile.fn.sum()), int(profile.fp.sum())
            conditions[name] = ConditionSummary(image_auroc=res.get("image_auroc"),
                                                false_negatives=fn, false_positives=fp)
    return ExperimentSummary(config_key=args.config_key, family=str(metrics.get("family")),
                             status=str(metrics.get("status")), threshold=threshold,
                             conditions=conditions)


def list_catalog(ctx: ResearchContext, args: CatalogArgs) -> CatalogListing:
    actions = [CatalogEntry(id=a.id, family=a.family.value, description=a.description,
                            upper_gpu_seconds=a.upper_cost.get("gpu_seconds"))
               for a in ctx.catalog.actions
               if a.family in (ActionFamily.DATA, ActionFamily.MODEL)
               and applicable(a, args.family)]
    return CatalogListing(version=ctx.catalog.version, sha256=catalog_sha256(ctx.catalog),
                          actions=actions)


def _signal(ctx: ResearchContext, args: QualitySignalArgs) -> QualitySignal:
    if ctx.contents is None:
        raise AdaptError(ErrorCode.INSUFFICIENT_EVIDENCE, "araştırma paketi yüklü değil")
    return quality_signal(ctx.contents, category=args.category, target=args.target)


READ_TOOLS = frozenset({"quality_signal", "experiment_summary", "action_catalog"})
PERMISSIONS: dict[str, frozenset[str]] = {
    "supervisor": READ_TOOLS,
    "data_reliability": frozenset({"quality_signal"}),
    "vision_analysis": frozenset({"experiment_summary"}),
    "failure_analysis": frozenset({"experiment_summary"}),
    "planner": frozenset({"action_catalog"}),
    "mcp_client": READ_TOOLS,
}


def build_research_tools(ctx: ResearchContext) -> ToolRegistry:
    reg = ToolRegistry()
    reg.register(ToolSpec("quality_signal",
                          "Hedef koşulun göreli kalite sinyali: dev_search ↔ temiz hâli "
                          "(DEC-004 §1).", QualitySignalArgs, lambda a: _signal(ctx, a)))
    reg.register(ToolSpec("experiment_summary",
                          "Önbellekteki deneyin koşul başına AUROC ve FN/FP sayıları "
                          "(yalnız dev_search).", ExperimentArgs,
                          lambda a: summarize_experiment(ctx, a)))
    reg.register(ToolSpec("action_catalog",
                          "Dondurulmuş katalogda aileye uygulanabilir D/M eylemleri "
                          "(DEC-003 §3).", CatalogArgs, lambda a: list_catalog(ctx, a)))
    return reg
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `uv run pytest tests/unit/test_tools.py tests/integration/test_research_tools.py tests/unit/test_evaluator.py -q`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add src/adapt_vision/execution/evaluator.py src/adapt_vision/agents/tools.py src/adapt_vision/agents/research_tools.py tests/unit/test_tools.py tests/integration/test_research_tools.py
git commit -m "feat(agents): tek araç geçidi ve salt okur araştırma araçları (PB-48, needs §17)"
```

---

### Task 2: MCP sunucusu

**Files:**
- Create: `src/adapt_vision/interfaces/mcp_server.py`
- Test: `tests/integration/test_mcp_server.py`

**Interfaces:**
- Consumes: `ToolGateway`, `ToolSpec.read_only` (Task 1)
- Produces: `build_mcp_server(gateway, *, caller_role="mcp_client", trace_id="mcp") -> MCPServer`

- [ ] **Step 1: Write the failing test**

<!-- file: tests/integration/test_mcp_server.py -->
```python
import asyncio

import pytest

from adapt_vision.agents.research_tools import PERMISSIONS, ResearchContext, build_research_tools
from adapt_vision.agents.tools import ToolGateway
from adapt_vision.data.corruptions import dev_conditions
from adapt_vision.domain.agents import ToolCall
from adapt_vision.execution.catalog import initial_config
from adapt_vision.execution.evaluator import CachedEvaluator
from tests.fixtures.experiments import CATALOG

mcp = pytest.importorskip("mcp")


def test_mcp_exposes_read_only_tools_through_the_same_gateway(contents, tmp_path):
    """ADR-011 §1: tek iş mantığı; MCP aynı ToolGateway'den geçer; yazma/terfi araçları yok."""
    from adapt_vision.interfaces.mcp_server import build_mcp_server

    cfg = initial_config("classic")
    CachedEvaluator(contents, category="bottle", seed=0, cache_root=tmp_path,
                    conditions=dev_conditions()[:1], n_bootstrap=50)(cfg)
    gw = ToolGateway(build_research_tools(ResearchContext(contents, tmp_path, CATALOG)),
                     PERMISSIONS)
    args = {"category": "bottle", "seed": 0, "config_key": cfg.key()}

    async def main():
        async with mcp.Client(build_mcp_server(gw)) as client:
            names = {t.name for t in (await client.list_tools()).tools}
            good = await client.call_tool("experiment_summary", {"arguments": args})
            bad = await client.call_tool("experiment_summary",
                                         {"arguments": {**args, "config_key": "x"}})
            return names, good, bad

    names, good, bad = asyncio.run(main())
    assert names == {"quality_signal", "experiment_summary", "action_catalog"}
    direct = gw.call(ToolCall(call_id="d", tool="experiment_summary", arguments=args,
                              caller="supervisor.v1"), caller_role="supervisor", trace_id="t")
    assert not good.is_error and good.structured_content["data"] == direct.data
    assert bad.structured_content["ok"] is False
    assert bad.structured_content["error"]["code"] == "INVALID_SCHEMA"
```

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run pytest tests/integration/test_mcp_server.py -q`
Expected: FAIL, `ModuleNotFoundError: adapt_vision.interfaces.mcp_server`

- [ ] **Step 3: Write minimal implementation**

<!-- file: src/adapt_vision/interfaces/mcp_server.py -->
```python
"""MCP sunucusu: salt okur araştırma araçları (ADR-011 §1; needs §17, §20).

Araçlar `ToolGateway` üzerinden çağrılır; izin, şema ve hata dönüşümü ajanlarla aynıdır (tek
iş mantığı). Yalnız `read_only` araçlar sunulur. Terfi, rollback ve final değerlendirme
araçları kayıtta hiç yoktur. Her araç tek bir `arguments` nesnesi alır; girdi şeması
açıklamada verilir. Sonuç `ToolResult` biçiminde yapılandırılmış içeriktir. Hata da yapılandırılmış
döner; istisna istemciye sızmaz. Çalıştırma: `adapt mcp-serve` (stdio).
"""

from __future__ import annotations

import json
import uuid
from collections.abc import Callable
from typing import Any

from mcp.server.mcpserver import MCPServer

from adapt_vision.agents.tools import ToolGateway, ToolSpec
from adapt_vision.domain.agents import ToolCall


def _handler(gateway: ToolGateway, spec: ToolSpec, caller_role: str,
             trace_id: str) -> Callable[[dict[str, Any]], dict[str, Any]]:
    def run(arguments: dict[str, Any]) -> dict[str, Any]:
        call = ToolCall(call_id=f"mcp_{uuid.uuid4().hex}", tool=spec.name, arguments=arguments,
                        caller=caller_role)
        return gateway.call(call, caller_role=caller_role, trace_id=trace_id).model_dump(
            mode="json")

    run.__doc__ = spec.description
    return run


def build_mcp_server(gateway: ToolGateway, *, caller_role: str = "mcp_client",
                     trace_id: str = "mcp") -> MCPServer:
    server = MCPServer("adapt-vision", instructions=(
        "ADAPT-Vision AI araştırma araçları: yalnız dev_search ve deney önbelleği okunur. "
        "Final test, terfi ve rollback bu sunucuda yoktur."))
    for spec in gateway.registry.specs():
        if not spec.read_only:
            continue
        schema = json.dumps(spec.input_model.model_json_schema(), ensure_ascii=False)
        server.add_tool(_handler(gateway, spec, caller_role, trace_id), name=spec.name,
                        description=f"{spec.description}\n\n`arguments` şeması: {schema}",
                        structured_output=True)
    return server
```

- [ ] **Step 4: Run test to verify it passes**

Run: `uv run pytest tests/integration/test_mcp_server.py -q`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add pyproject.toml uv.lock src/adapt_vision/interfaces/mcp_server.py tests/integration/test_mcp_server.py
git commit -m "feat(interfaces): MCP 2.x sunucusu, aynı araç geçidi üzerinden (PB-48, ADR-011 §1)"
```

---

### Task 3: Roller, promptlar ve TAG güncellemesi

**Files:**
- Create: `src/adapt_vision/agents/roles.py`, `configs/prompts/failure_analysis.hypotheses/v1.json`, `configs/prompts/planner.candidates/v1.json`, `tests/fixtures/agents.py`
- Modify: `configs/agents/tag_graph_v1.json` (`quality_flag` sinyaline `plan.experiment`), `tests/unit/test_routing.py` (kalite senaryosu beklentisi)
- Test: `tests/unit/test_roles.py`

**Interfaces:**
- Consumes:
  - `ToolGateway` (Task 1)
  - `LLMGateway`, `LLMCallRecord` (S4B1)
  - `rule_order` (S4A)
  - `target_conditions` (S4A)
- Produces:
  - `CaseSpec(category, target, seed, config_key, family="patchcore", report_requested=False)` ve `.case_id()`
  - `RoleContext(spec, tools, gateway, trace_id, state, ledger=None)`
  - `RoleOutput(patch, rationale, tool_call_ids=(), llm_record=None, hypotheses=())`
  - `Role` protokolü: `card`, `handle(ctx)`
  - `make_card(role, caps, tier, input_schema, output_schema)`
  - `call_tool(tools, agent, tool, arguments, trace_id)`
  - `Hypothesis`, `HypothesisSet`, `rule_hypotheses(spec, summary, quality)`, `plan_schema(allowed)`
  - Roller: `DataReliability`, `VisionAnalysis`, `FailureAnalysis`, `Planner`
  - `default_roles()`

- [ ] **Step 1: Write fixtures and the failing test**

<!-- file: tests/fixtures/agents.py -->
```python
"""Sahte araçlar ve senaryolu LLM istemcisi (rol ve Supervisor testleri)."""

from pathlib import Path

from adapt_vision.agents.research_tools import (
    PERMISSIONS,
    CatalogArgs,
    ConditionSummary,
    ExperimentArgs,
    ExperimentSummary,
    QualitySignalArgs,
    ResearchContext,
    list_catalog,
)
from adapt_vision.agents.tools import ToolGateway, ToolRegistry, ToolSpec
from adapt_vision.domain.errors import AdaptError, ErrorCode
from adapt_vision.domain.policy import QualitySignal
from tests.fixtures.experiments import CATALOG

CONDITIONS = ("clean", "lighting_s1", "lighting_s2")


def fake_tools(*, quality="no_drift", feats=(), fn=0, fp=0, auroc=0.9, evidence=True,
               log=None):
    reg = ToolRegistry()

    def summary(args):
        if not evidence:
            raise AdaptError(ErrorCode.INSUFFICIENT_EVIDENCE, "deney sonucu önbellekte yok")
        return ExperimentSummary(config_key=args.config_key, family="patchcore", status="ok",
                                 threshold=0.5, conditions={
                                     n: ConditionSummary(image_auroc=auroc, false_negatives=fn,
                                                         false_positives=fp)
                                     for n in CONDITIONS})

    reg.register(ToolSpec("quality_signal", "q", QualitySignalArgs, lambda a: QualitySignal(
        target=a.target, status=quality, drifted_features=feats, n_images=53)))
    reg.register(ToolSpec("experiment_summary", "e", ExperimentArgs, summary))
    reg.register(ToolSpec("action_catalog", "c", CatalogArgs, lambda a: list_catalog(
        ResearchContext(None, Path("."), CATALOG), a)))
    return ToolGateway(reg, PERMISSIONS, log=log)


class Scripted:
    """Model başına sıralı yanıt/istisna listesi döndüren LLM istemcisi."""

    def __init__(self, script):
        self.script = {m: list(items) for m, items in script.items()}
        self.calls = []

    def complete(self, *, model, system, user, schema, max_tokens, effort):
        self.calls.append((model, user, schema))
        item = self.script[model].pop(0)
        if isinstance(item, Exception):
            raise item
        return item
```

<!-- file: tests/unit/test_roles.py -->
```python
import json

from adapt_vision.agents.gateway import LLMGateway
from adapt_vision.agents.llm import LLMResponse
from adapt_vision.agents.models import ModelRouter
from adapt_vision.agents.prompts import PromptRegistry
from adapt_vision.agents.roles import (
    CaseSpec,
    DataReliability,
    FailureAnalysis,
    Planner,
    RoleContext,
    default_roles,
)
from adapt_vision.domain.agents import LLMUsage
from tests.fixtures.agents import Scripted, fake_tools
from tests.fixtures.experiments import ROOT

SPEC = CaseSpec(category="capsule", target="lighting", seed=0, config_key="a" * 64)
PROMPTS = PromptRegistry(ROOT / "configs" / "prompts")
ROUTER = ModelRouter.load(ROOT / "configs" / "agents" / "models.json")
DRIFT = {"quality": "drift", "feats": ("brightness_mean",)}


def ctx(tools, *, gateway=None, state=None):
    return RoleContext(spec=SPEC, tools=tools, gateway=gateway, trace_id="t1",
                       state=state or {})


def reply(payload, model="claude-opus-5-5"):
    return LLMResponse(json.dumps(payload), LLMUsage(input_tokens=50, output_tokens=20), model,
                       "end_turn")


def test_repo_prompts_render_with_role_variables():
    """ADR-011 §3: sürümlü promptlar; rollerin verdiği değişkenlerle birebir."""
    assert PROMPTS.get("failure_analysis.hypotheses").variables == {
        "category", "target", "summary", "quality"}
    assert PROMPTS.get("planner.candidates").variables == {
        "target", "quality", "hypotheses", "catalog"}
    assert set(default_roles()) == {"data_reliability", "vision_analysis", "failure_analysis",
                                    "planner"}


def test_data_reliability_reports_relative_drift():
    out = DataReliability().handle(ctx(fake_tools(**DRIFT)))
    assert out.patch["quality_findings"]["status"] == "drift" and len(out.tool_call_ids) == 1
    assert "brightness_mean" in out.rationale


def test_failure_analysis_rule_fallback_separates_data_and_model_hypotheses():
    """needs §10: veri/model ayrımı kesin teşhis değildir; iki aile de aday olabilir."""
    state = {"quality_findings": {"status": "drift", "drifted_features": ["brightness_mean"]}}
    out = FailureAnalysis().handle(ctx(fake_tools(fn=2), state=state))
    kinds = [h["kind"] for h in out.patch["hypotheses"]]
    assert kinds == ["data", "model"] and out.llm_record is None
    assert all(h["uncertainty"] for h in out.patch["hypotheses"])


def test_planner_rule_fallback_follows_quality_signal_and_catalog():
    state = {"quality_findings": {"schema_version": "1.0", "target": "lighting",
                                  "status": "drift", "drifted_features": ["brightness_mean"],
                                  "per_condition": {}, "n_images": 53}}
    out = Planner().handle(ctx(fake_tools(), state=state))
    ids = [c["action_id"] for c in out.patch["experiment_candidates"]]
    assert ids[:2] == ["d_illum_gain", "d_illum_flatfield"] and len(ids) == 3


def test_planner_llm_choice_is_constrained_to_catalog():
    """needs §10: serbest öneri yürütülmez; şema enum + kod süzgeci; uydurma → kural fallback."""
    good = Scripted({"claude-opus-5-5": [reply({"candidates": [
        {"action_id": "m_pc_neighbors_3", "rationale": "komşu sayısı"}]})]})
    out = Planner().handle(ctx(fake_tools(), gateway=LLMGateway(good, ROUTER, PROMPTS)))
    assert [c["action_id"] for c in out.patch["experiment_candidates"]] == ["m_pc_neighbors_3"]
    assert out.llm_record.status == "ok"
    enum = good.calls[0][2]["$defs"]["PlannedAction"]["properties"]["action_id"]["enum"]
    assert "m_pc_neighbors_3" in enum and "a_quality_profile" not in enum
    fake = reply({"candidates": [{"action_id": "rm -rf /", "rationale": "x"}]})
    bad = Scripted({"claude-opus-5-5": [fake, fake], "claude-sonnet-5-5": [fake, fake]})
    out = Planner().handle(ctx(fake_tools(), gateway=LLMGateway(bad, ROUTER, PROMPTS)))
    assert out.llm_record.status == "rule_fallback"
    assert all(c["action_id"] != "rm -rf /" for c in out.patch["experiment_candidates"])
```

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run pytest tests/unit/test_roles.py -q`
Expected: FAIL, `ModuleNotFoundError: adapt_vision.agents.roles`

- [ ] **Step 3: Write prompts, roles and the TAG change**

<!-- file: configs/prompts/failure_analysis.hypotheses/v1.json -->
```json
{
  "prompt_id": "failure_analysis.hypotheses",
  "version": "v1",
  "role": "failure_analysis",
  "system": "Endüstriyel görsel anomali tespiti araştırmasında hata analizi ajanısın. Yalnız verilen geliştirme (dev_search) özetlerine dayan; final test verisi yoktur ve istenmez. Kesin neden iddia etme; her hipotezin belirsizliğini açıkça yaz. Hipotez türü veri kaynaklı (data), model kaynaklı (model) ya da ikisi (both) olabilir; veri ve model etkileri birbirini etkileyebilir. En fazla 4 hipotez üret ve her birinde ilgili koşul adlarını listele. Yanıtı yalnız verilen JSON şemasına uygun döndür.",
  "user": "Kategori: $category\nHedef koşul: $target\nİncumbent deney özeti (koşul başına image-AUROC, yanlış negatif ve yanlış pozitif sayısı):\n$summary\nGöreli kalite sinyali (hedef koşul ↔ temiz):\n$quality"
}
```

<!-- file: configs/prompts/planner.candidates/v1.json -->
```json
{
  "prompt_id": "planner.candidates",
  "version": "v1",
  "role": "planner",
  "system": "Deney planlayıcı ajansın. Yalnız verilen dondurulmuş katalogdaki eylem kimliklerini önerebilirsin; serbest kod, yeni eylem veya eşik değişikliği öneremezsin. Hipotezlere ve kalite sinyaline göre en fazla 3 adayı öncelik sırasıyla ver ve her biri için tek cümlelik gerekçe yaz. Bütçe, kabul ve durma kararları kod tarafındaki kapıların işidir; başarı tahmini veya olasılık yazma. Yanıtı yalnız verilen JSON şemasına uygun döndür.",
  "user": "Hedef koşul: $target\nGöreli kalite sinyali:\n$quality\nHipotezler:\n$hypotheses\nKatalog (uygulanabilir eylemler):\n$catalog"
}
```

<!-- file: src/adapt_vision/agents/roles.py -->
```python
"""Koşullu uzman roller (needs §10; ADR-002, ADR-005, ADR-009 §2, ADR-011 §2).

Roller öneri üretir; durumu Supervisor uygular (ADR-011 §2).
- **Deterministik roller:** Data Reliability ve Vision Analysis yalnız araç kullanır.
- **LLM'e danışan roller:** Failure Analysis ve Planner. LLM yoksa ya da zincir başarısız olursa,
  kural tabanlı fallback aynı şemayı üretir (ADR-005).
- **Planner sınırı:** yalnız dondurulmuş katalogdaki, aileye uygulanabilir eylemleri önerebilir.
  Şema `enum` ile sınırlanır; ayrıca kodla süzülür (needs §10: serbest öneri yürütülmez).
"""

from __future__ import annotations

import json
import uuid
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any, Literal, Protocol

from pydantic import BaseModel, ConfigDict, Field, create_model

from adapt_vision.agents.gateway import LLMGateway
from adapt_vision.agents.tools import ToolGateway
from adapt_vision.domain.agents import AgentCard, LLMCallRecord, RoleId, Tier, ToolCall, ToolResult
from adapt_vision.domain.base import DomainModel, Identifier, Sha256
from adapt_vision.domain.errors import AdaptError, ErrorCode
from adapt_vision.domain.policy import QualitySignal, Target
from adapt_vision.domain.vision import ModelFamily
from adapt_vision.execution.budget import BudgetLedger
from adapt_vision.policies.objective import target_conditions
from adapt_vision.policies.rule import rule_order
from adapt_vision.storage.hashing import content_id

MAX_CANDIDATES = 3


class CaseSpec(DomainModel):
    category: Identifier
    target: Target
    seed: int = Field(ge=0)
    config_key: Sha256
    family: ModelFamily = "patchcore"
    report_requested: bool = False

    def case_id(self) -> str:
        return content_id("case", self.category, self.target, str(self.seed), self.family,
                          self.config_key, str(self.report_requested))


@dataclass(frozen=True)
class RoleContext:
    spec: CaseSpec
    tools: ToolGateway
    gateway: LLMGateway | None
    trace_id: str
    state: Mapping[str, Any]
    ledger: BudgetLedger | None = None


@dataclass(frozen=True)
class RoleOutput:
    patch: dict[str, Any]
    rationale: str
    tool_call_ids: tuple[str, ...] = ()
    llm_record: LLMCallRecord | None = None
    hypotheses: tuple[str, ...] = ()


class Role(Protocol):
    card: AgentCard

    def handle(self, ctx: RoleContext) -> RoleOutput: ...


def make_card(role: RoleId, caps: tuple[str, ...], tier: Tier, input_schema: str,
              output_schema: str) -> AgentCard:
    return AgentCard(id=f"{role}.v1", role=role, version="1", tier=tier, capabilities=caps,
                     input_schema=input_schema, output_schema=output_schema)


def call_tool(tools: ToolGateway, agent: AgentCard, tool: str, arguments: dict[str, Any],
              trace_id: str) -> ToolResult:
    call = ToolCall(call_id=f"tool_{uuid.uuid4().hex}", tool=tool, arguments=arguments,
                    caller=agent.id)
    return tools.call(call, caller_role=agent.role, trace_id=trace_id)


def _require(result: ToolResult) -> dict[str, Any]:
    if not result.ok:
        error = result.error or {}
        raise AdaptError(ErrorCode(error.get("code", ErrorCode.INSUFFICIENT_EVIDENCE)),
                         str(error.get("message", "araç başarısız")), error.get("details"))
    return result.data or {}


def _experiment_args(spec: CaseSpec) -> dict[str, Any]:
    return {"category": spec.category, "seed": spec.seed, "config_key": spec.config_key}


def _dump(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True) if value else "yok"


def _ask(ctx: RoleContext, agent: AgentCard, prompt_id: str, variables: dict[str, str],
         schema: type[BaseModel],
         fallback: Callable[[], BaseModel]) -> tuple[Any, LLMCallRecord | None]:
    if ctx.gateway is None:
        return fallback(), None
    outcome = ctx.gateway.call(role=agent.role, tier=agent.tier, prompt_id=prompt_id,
                               variables=variables, schema=schema, trace_id=ctx.trace_id,
                               ledger=ctx.ledger, fallback=fallback)
    return outcome.output, outcome.record


def _source(record: LLMCallRecord | None) -> str:
    return record.status if record is not None else "LLM kapalı: kural"


class DataReliability:
    card = make_card("data_reliability", ("quality.drift", "quality.profile"), "none",
                     "quality_signal_args", "quality_signal")

    def handle(self, ctx: RoleContext) -> RoleOutput:
        res = call_tool(ctx.tools, self.card, "quality_signal",
                        {"category": ctx.spec.category, "target": ctx.spec.target}, ctx.trace_id)
        data = _require(res)
        drifted = ", ".join(data["drifted_features"]) or "-"
        return RoleOutput({"quality_findings": data},
                          f"göreli drift: {data['status']} [{drifted}]", (res.call_id,))


class VisionAnalysis:
    card = make_card("vision_analysis", ("vision.heatmap", "vision.score"), "none",
                     "experiment_args", "experiment_summary")

    def handle(self, ctx: RoleContext) -> RoleOutput:
        res = call_tool(ctx.tools, self.card, "experiment_summary", _experiment_args(ctx.spec),
                        ctx.trace_id)
        data = _require(res)
        conds = {n: data["conditions"][n] for n in target_conditions(ctx.spec.target)
                 if n in data["conditions"]}
        scores = ", ".join(f"{n}={c['image_auroc']:.3f}" if c["image_auroc"] is not None
                           else f"{n}=–" for n, c in conds.items())
        return RoleOutput({"vision_findings": {"target_conditions": conds,
                                               "threshold": data["threshold"]}},
                          f"hedef koşul AUROC: {scores}", (res.call_id,))


class Hypothesis(BaseModel):
    model_config = ConfigDict(extra="forbid")
    statement: str
    kind: Literal["data", "model", "both"]
    conditions: list[str]
    uncertainty: str


class HypothesisSet(BaseModel):
    model_config = ConfigDict(extra="forbid")
    hypotheses: list[Hypothesis]


def rule_hypotheses(spec: CaseSpec, summary: Mapping[str, Any],
                    quality: Mapping[str, Any] | None) -> HypothesisSet:
    conds = [n for n in target_conditions(spec.target) if n in summary["conditions"]]
    out: list[Hypothesis] = []
    if quality and quality.get("status") == "drift":
        feats = ", ".join(quality.get("drifted_features", [])) or "kalite"
        out.append(Hypothesis(statement=f"Hedef koşulda {feats} kayması hataların veri kaynaklı "
                                        "olabileceğini düşündürüyor.", kind="data",
                              conditions=conds, uncertainty="Kural tabanlı tarama; nedensel "
                                                            "teşhis değildir."))
    errors = sum(summary["conditions"][n]["false_negatives"]
                 + summary["conditions"][n]["false_positives"] for n in conds)
    if errors:
        out.append(Hypothesis(statement=f"Hedef koşullarda {errors} hatalı sınıflama var; model "
                                        "yapılandırması duyarlılığı sınırlıyor olabilir.",
                              kind="model", conditions=conds,
                              uncertainty="Kural tabanlı; veri ve model etkileri ayrıştırılmadı."))
    if not out:
        out.append(Hypothesis(statement="Belirgin hata veya kalite kayması yok.", kind="both",
                              conditions=conds, uncertainty="Örnek sayısı küçük olabilir."))
    return HypothesisSet(hypotheses=out)


class FailureAnalysis:
    card = make_card("failure_analysis", ("failure.fp_fn", "failure.hypothesis"), "reasoning",
                     "experiment_summary", "hypothesis_set")
    prompt_id = "failure_analysis.hypotheses"

    def handle(self, ctx: RoleContext) -> RoleOutput:
        res = call_tool(ctx.tools, self.card, "experiment_summary", _experiment_args(ctx.spec),
                        ctx.trace_id)
        summary = _require(res)
        quality = ctx.state.get("quality_findings")

        def fallback() -> HypothesisSet:
            return rule_hypotheses(ctx.spec, summary, quality)

        found, record = _ask(ctx, self.card, self.prompt_id, {
            "category": ctx.spec.category, "target": ctx.spec.target,
            "summary": _dump(summary), "quality": _dump(quality)}, HypothesisSet, fallback)
        hyps = found if found.hypotheses else fallback()
        items = hyps.model_dump(mode="json")["hypotheses"][:4]
        return RoleOutput({"hypotheses": items},
                          f"{len(items)} hipotez ({_source(record)})", (res.call_id,), record,
                          tuple(h["statement"] for h in items))


def plan_schema(allowed: Sequence[str]) -> type[BaseModel]:
    action_id = Literal[tuple(allowed)]  # type: ignore[valid-type]
    item = create_model("PlannedAction", __config__=ConfigDict(extra="forbid"),
                        action_id=(action_id, ...), rationale=(str, ...))
    return create_model("CandidatePlan", __config__=ConfigDict(extra="forbid"),
                        candidates=(list[item], ...))  # type: ignore[valid-type]


class Planner:
    card = make_card("planner", ("plan.experiment",), "reasoning", "catalog_listing",
                     "candidate_plan")
    prompt_id = "planner.candidates"

    def handle(self, ctx: RoleContext) -> RoleOutput:
        res = call_tool(ctx.tools, self.card, "action_catalog", {"family": ctx.spec.family},
                        ctx.trace_id)
        listing = _require(res)
        allowed = [a["id"] for a in listing["actions"]]
        if not allowed:
            return RoleOutput({"experiment_candidates": []}, "uygulanabilir eylem yok",
                              (res.call_id,))
        schema = plan_schema(allowed)
        quality = ctx.state.get("quality_findings")
        signal = (QualitySignal.model_validate(quality) if quality else
                  QualitySignal(target=ctx.spec.target, status="not_applicable", n_images=0))

        def fallback() -> BaseModel:
            order = [a for a in rule_order(signal) if a in allowed]
            order += [a for a in allowed if a not in order]
            return schema(candidates=[{"action_id": a, "rationale": "kural (B6 sırası, DEC-004)"}
                                      for a in order[:MAX_CANDIDATES]])

        plan, record = _ask(ctx, self.card, self.prompt_id, {
            "target": ctx.spec.target, "quality": _dump(quality),
            "hypotheses": _dump(ctx.state.get("hypotheses")),
            "catalog": _dump(listing["actions"])}, schema, fallback)
        items: list[dict[str, str]] = []
        for c in plan.candidates:
            if c.action_id in allowed and all(i["action_id"] != c.action_id for i in items):
                items.append({"action_id": c.action_id, "rationale": c.rationale})
        if not items:
            items = [{"action_id": c.action_id, "rationale": c.rationale}
                     for c in fallback().candidates]
        items = items[:MAX_CANDIDATES]
        chosen = ", ".join(i["action_id"] for i in items)
        return RoleOutput({"experiment_candidates": items},
                          f"{len(items)} aday: {chosen} ({_source(record)})", (res.call_id,),
                          record)


def default_roles() -> dict[RoleId, Role]:
    return {"data_reliability": DataReliability(), "vision_analysis": VisionAnalysis(),
            "failure_analysis": FailureAnalysis(), "planner": Planner()}
```

`configs/agents/tag_graph_v1.json` içinde `"quality_flag": ["quality.drift", "quality.profile"]` satırını şununla değiştir:

```json
    "quality_flag": ["quality.drift", "quality.profile", "plan.experiment"],
```

`tests/unit/test_routing.py` içinde kalite senaryosu beklentisini güncelle:

```python
    assert quality.active == ("supervisor.v1", "data_reliability.v1", "planner.v1")
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `uv run pytest tests/unit/test_roles.py tests/unit/test_routing.py -q`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add src/adapt_vision/agents/roles.py configs/prompts configs/agents/tag_graph_v1.json tests/fixtures/agents.py tests/unit/test_roles.py tests/unit/test_routing.py
git commit -m "feat(agents): koşullu roller, rol promptları v1, kalite sinyalinde planlayıcı (PB-27)"
```

---

### Task 4: Supervisor ve karar izi

**Files:**
- Create: `src/adapt_vision/agents/supervisor.py`
- Test: `tests/unit/test_supervisor.py`

**Interfaces:**
- Consumes:
  - `AgentRegistry`, `MessageBus`, `envelope`, `CaseState`, `TaskBoard`, `TagGraph`, `derive_signals`, `CaseFacts` (S4B1)
  - roller (Task 3)
  - `ToolGateway` (Task 1)
- Produces:
  - `SUPERVISOR: AgentCard`, `PIPELINE`
  - `CaseResult(case_id, signals, activation, decisions, state, state_version)`
  - `case_facts(spec, tools, trace_id) -> tuple[CaseFacts, tuple[str, ...]]`
  - `run_case(spec, *, roles, tools, graph, out_dir, log, gateway=None, ledger=None, static=False, clock=None) -> CaseResult`
  - Çıktılar: `case.json`, `decisions.jsonl`, `case_state.json`; olaylar `log`'a yazılır

- [ ] **Step 1: Write the failing test**

<!-- file: tests/unit/test_supervisor.py -->
```python
import json

import pytest

from adapt_vision.agents.roles import CaseSpec, default_roles
from adapt_vision.agents.routing import TagGraph
from adapt_vision.agents.supervisor import run_case
from adapt_vision.domain.errors import AdaptError, ErrorCode
from adapt_vision.storage.events import EventLog
from tests.fixtures.agents import fake_tools
from tests.fixtures.experiments import ROOT

GRAPH = TagGraph.load(ROOT / "configs" / "agents" / "tag_graph_v1.json")
SPEC = CaseSpec(category="capsule", target="lighting", seed=0, config_key="a" * 64)


def run(out, tools_kw=None, **kw):
    log = EventLog(out / "trace.jsonl")
    tools = fake_tools(log=log, **(tools_kw or {}))
    return run_case(SPEC, roles=default_roles(), tools=tools, graph=GRAPH, out_dir=out,
                    log=log, **kw), log


def test_three_scenarios_route_differently(tmp_path):
    """S4 çıkış kapısı (needs §22 H8): farklı senaryolarda en az 3 farklı yönlendirme izi."""
    clean, _ = run(tmp_path / "clean")
    quality, _ = run(tmp_path / "quality", {"quality": "drift", "feats": ("brightness_mean",)})
    failure, _ = run(tmp_path / "failure", {"fn": 2})
    assert clean.activation.active == ("supervisor.v1", "vision_analysis.v1")
    assert clean.state["status"] == "no_action" and clean.state["plan"] == []
    assert quality.activation.active == ("supervisor.v1", "data_reliability.v1", "planner.v1")
    assert quality.state["plan"][0] == "d_illum_gain"
    assert failure.activation.active == ("supervisor.v1", "failure_analysis.v1", "planner.v1")
    assert failure.state["plan"][0] == "m_pc_coreset_025"
    assert len({clean.activation.active, quality.activation.active,
                failure.activation.active}) == 3


def test_trace_records_every_decision_handoff_and_skip(tmp_path):
    """needs §10.1: her karar, çağrılmayan alternatif ve gerekçesi kaydedilir; A2A aktarımı."""
    res, log = run(tmp_path, {"quality": "drift", "feats": ("blur_laplacian_var",), "fn": 1})
    assert set(res.signals) == {"quality_flag", "dev_failure"}
    active = {d.agent_id for d in res.decisions if d.activated}
    assert active == {"supervisor.v1", "data_reliability.v1", "failure_analysis.v1",
                      "planner.v1"}
    skipped = [d for d in res.decisions if not d.activated]
    assert [d.agent_id for d in skipped] == ["vision_analysis.v1"]
    assert skipped[0].reason == "gerekli yetenek yok"
    sup = next(d for d in res.decisions if d.agent_id == "supervisor.v1")
    assert sup.alternatives == ("vision_analysis.v1",) and sup.output["status"] == "planned"
    assert res.state["plan"][0] == "d_resize_320"
    events = log.read_all()
    senders = [(e.attributes["sender"], e.attributes["recipient"]) for e in events
               if e.event_type == "a2a.message"]
    assert ("failure_analysis.v1", "planner.v1") in senders
    assert {e.event_type for e in events} == {"a2a.message", "tool.call"}
    lines = (tmp_path / "decisions.jsonl").read_text(encoding="utf-8").splitlines()
    assert len(lines) == len(res.decisions)
    saved = json.loads((tmp_path / "case_state.json").read_text(encoding="utf-8"))
    assert saved["version"] == res.state_version and saved["state"]["plan"] == res.state["plan"]
    case = json.loads((tmp_path / "case.json").read_text(encoding="utf-8"))
    assert case["case_id"] == res.case_id and case["signals"] == list(res.signals)


def test_static_ablation_runs_every_registered_role(tmp_path):
    """needs §12.3: 'dinamik routing yok' aynı rolleri her döngüde çalıştırır."""
    res, _ = run(tmp_path, static=True)
    assert len(res.activation.active) == 5 and not res.activation.skipped


def test_missing_incumbent_evidence_stops_the_case(tmp_path):
    with pytest.raises(AdaptError) as err:
        run(tmp_path, {"evidence": False})
    assert err.value.code is ErrorCode.INSUFFICIENT_EVIDENCE
```

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run pytest tests/unit/test_supervisor.py -q`
Expected: FAIL, `ModuleNotFoundError: adapt_vision.agents.supervisor`

- [ ] **Step 3: Write minimal implementation**

<!-- file: src/adapt_vision/agents/supervisor.py -->
```python
"""Supervisor: deterministik durum makinesi ve koşullu rol aktivasyonu.

needs §10, §10.1; ADR-002. Bir döngü dört adımdır:
1. Vaka gerçekleri araçlardan okunur: göreli kalite sinyali ve incumbent deney özeti.
2. Sinyaller türetilir. TAG grafı hangi rollerin aktive edileceğini ve çağrılmayan rollerin
   nedenini verir.
3. Aktif roller bağımlılık sırasıyla (`PIPELINE`) görev alır. Her rol öneri gönderir;
   Supervisor durumu sürüm denetimiyle uygular. Failure Analysis → Planner aktarımı bir alt
   görevdir (A2A).
4. Her rol için `AgentDecision` yazılır: aktif mi atlandı mı, gerekçe, çıktı, LLM ve araç
   çağrıları.

Supervisor LLM kullanmaz; LLM rol seçemez ve kapı geçemez (ADR-002). Çıktılar `case.json`,
`decisions.jsonl` ve `case_state.json`'dır. Olaylar (mesaj, araç, LLM) çağıranın verdiği
`log`'a yazılır.
"""

from __future__ import annotations

import json
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from adapt_vision.agents.bus import AgentRegistry, MessageBus, envelope
from adapt_vision.agents.gateway import LLMGateway
from adapt_vision.agents.roles import CaseSpec, Role, RoleContext, call_tool, make_card
from adapt_vision.agents.routing import Activation, CaseFacts, TagGraph, derive_signals
from adapt_vision.agents.state import CaseState, TaskBoard
from adapt_vision.agents.tools import ToolGateway
from adapt_vision.domain.agents import AgentCard, AgentDecision, AgentTask, RoleId
from adapt_vision.domain.errors import AdaptError, ErrorCode
from adapt_vision.execution.budget import BudgetLedger
from adapt_vision.policies.objective import target_conditions
from adapt_vision.storage.atomic import json_bytes, replace_bytes_atomic
from adapt_vision.storage.events import EventLog

SUPERVISOR = make_card("supervisor", ("orchestrate.route",), "none", "case_spec", "case_result")
PIPELINE: tuple[RoleId, ...] = ("data_reliability", "vision_analysis", "failure_analysis",
                                "planner")


@dataclass(frozen=True)
class CaseResult:
    case_id: str
    signals: tuple[str, ...]
    activation: Activation
    decisions: tuple[AgentDecision, ...]
    state: dict[str, Any]
    state_version: int


def case_facts(spec: CaseSpec, tools: ToolGateway,
               trace_id: str) -> tuple[CaseFacts, tuple[str, ...]]:
    quality = call_tool(tools, SUPERVISOR, "quality_signal",
                        {"category": spec.category, "target": spec.target}, trace_id)
    summary = call_tool(tools, SUPERVISOR, "experiment_summary",
                        {"category": spec.category, "seed": spec.seed,
                         "config_key": spec.config_key}, trace_id)
    if not summary.ok:
        error = summary.error or {}
        raise AdaptError(ErrorCode(error.get("code", ErrorCode.INSUFFICIENT_EVIDENCE)),
                         "incumbent deney özeti alınamadı", {"error": error})
    conditions = (summary.data or {})["conditions"]
    names = [n for n in target_conditions(spec.target) if n in conditions]
    facts = CaseFacts(
        quality_status=(quality.data or {}).get("status") if quality.ok else None,
        false_negatives=sum(conditions[n]["false_negatives"] for n in names),
        false_positives=sum(conditions[n]["false_positives"] for n in names),
        report_requested=spec.report_requested)
    return facts, (quality.call_id, summary.call_id)


def _write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    text = "".join(json.dumps(r, sort_keys=True, ensure_ascii=False) + "\n" for r in rows)
    replace_bytes_atomic(path, text.encode("utf-8"))


def run_case(
    spec: CaseSpec,
    *,
    roles: Mapping[str, Role],
    tools: ToolGateway,
    graph: TagGraph,
    out_dir: Path,
    log: EventLog,
    gateway: LLMGateway | None = None,
    ledger: BudgetLedger | None = None,
    static: bool = False,
    clock: Callable[[], datetime] | None = None,
) -> CaseResult:
    now = clock or (lambda: datetime.now(UTC))
    case_id = trace_id = spec.case_id()
    registry = AgentRegistry()
    registry.register(SUPERVISOR)
    for role in roles.values():
        registry.register(role.card)
    bus = MessageBus(registry, graph, log=log)
    state, board = CaseState(case_id), TaskBoard(clock=now)
    decisions: list[AgentDecision] = []

    def decide(agent: AgentCard, activated: bool, reason: str, **fields: Any) -> None:
        decisions.append(AgentDecision(id=f"dec_{case_id}_{len(decisions) + 1}",
                                       trace_id=trace_id, case_id=case_id, role=agent.role,
                                       agent_id=agent.id, activated=activated, reason=reason,
                                       decided_at=now(), **fields))

    def own(patch: dict[str, Any]) -> None:
        state.apply(envelope(SUPERVISOR, SUPERVISOR.id, kind="proposal", case_id=case_id,
                             trace_id=trace_id, clock=now, state_version=state.version,
                             payload={"patch": patch}))

    facts, fact_calls = case_facts(spec, tools, trace_id)
    signals = derive_signals(facts)
    activation = graph.activate(signals, registry.cards(), static=static)
    own({"activation": {"signals": list(activation.signals), "facts": facts.model_dump(
        mode="json"), "active": list(activation.active), "reasons": activation.reasons,
        "skipped": activation.skipped}})
    for agent_id, reason in activation.skipped.items():
        decide(registry.get(agent_id), False, reason)

    planner = roles.get("planner")
    planner_active = planner is not None and planner.card.id in activation.active
    failure_task: AgentTask | None = None
    for role_id in PIPELINE:
        role = roles.get(role_id)
        if role is None or role.card.id not in activation.active:
            continue
        if role_id == "planner" and failure_task is not None:
            task = board.handoff(failure_task.task_id, to=role.card.id,
                                 capability="plan.experiment")
            requester = registry.get(failure_task.recipient)
        else:
            task = board.create(case_id=case_id, sender=SUPERVISOR.id, recipient=role.card.id,
                                capability=role.card.capabilities[0])
            requester = SUPERVISOR
        bus.send(envelope(requester, role.card.id, kind="request", case_id=case_id,
                          trace_id=trace_id, clock=now, task_id=task.task_id))
        bus.receive(role.card.id)
        board.transition(task.task_id, "working")
        out = role.handle(RoleContext(spec=spec, tools=tools, gateway=gateway,
                                      trace_id=trace_id, state=state.snapshot(), ledger=ledger))
        proposal = envelope(role.card, SUPERVISOR.id, kind="proposal", case_id=case_id,
                            trace_id=trace_id, clock=now, task_id=task.task_id,
                            state_version=state.version, payload={"patch": out.patch},
                            tool_result_ids=out.tool_call_ids, hypotheses=out.hypotheses)
        bus.send(proposal)
        bus.receive(SUPERVISOR.id)
        state.apply(proposal)
        if role_id == "failure_analysis" and planner_active:
            failure_task = board.get(task.task_id)
        else:
            board.transition(task.task_id, "completed", result_ref=f"state@{state.version}")
        record = out.llm_record
        costs = ({"llm_input_tokens": float(record.usage.virtual_input_tokens),
                  "llm_output_tokens": float(record.usage.output_tokens)} if record else {})
        decide(role.card, True, f"{activation.reasons[role.card.id]} | {out.rationale}",
               output=out.patch, llm_call_id=record.call_id if record else None,
               tool_call_ids=out.tool_call_ids, costs=costs,
               input_refs=(f"state@{proposal.state_version}",))
    if failure_task is not None:
        board.transition(failure_task.task_id, "working")
        board.transition(failure_task.task_id, "completed", result_ref=f"state@{state.version}")

    plan = [c["action_id"] for c in state.get("experiment_candidates", []) or []]
    status = "planned" if plan else "no_action"
    own({"status": status, "plan": plan})
    decide(SUPERVISOR, True, activation.reasons[SUPERVISOR.id],
           output={"status": status, "plan": plan}, tool_call_ids=fact_calls,
           alternatives=tuple(sorted(activation.skipped)))

    out_dir.mkdir(parents=True, exist_ok=True)
    replace_bytes_atomic(out_dir / "case.json", json_bytes({
        "case_id": case_id, "spec": spec.model_dump(mode="json"),
        "facts": facts.model_dump(mode="json"), "signals": list(activation.signals),
        "active": list(activation.active), "reasons": activation.reasons,
        "skipped": activation.skipped, "static": static}))
    _write_jsonl(out_dir / "decisions.jsonl", [d.model_dump(mode="json") for d in decisions])
    replace_bytes_atomic(out_dir / "case_state.json",
                         json_bytes({"version": state.version, "state": state.snapshot()}))
    return CaseResult(case_id, activation.signals, activation, tuple(decisions),
                      state.snapshot(), state.version)
```

- [ ] **Step 4: Run test to verify it passes**

Run: `uv run pytest tests/unit/test_supervisor.py -q`
Expected: PASS (4 test)

- [ ] **Step 5: Commit**

```bash
git add src/adapt_vision/agents/supervisor.py tests/unit/test_supervisor.py
git commit -m "feat(agents): Supervisor durum makinesi, koşullu roller ve karar izi (PB-27, S4 çıkış kapısı)"
```

---

### Task 5: Karar izi ekranı, deney konsolu ve CLI

**Files:**
- Create: `src/adapt_vision/interfaces/trace_view.py`, `src/adapt_vision/interfaces/streamlit_app.py`
- Modify: `src/adapt_vision/interfaces/cli.py` (`agent-case`, `mcp-serve`)
- Test: `tests/unit/test_trace_view.py`, `tests/integration/test_streamlit_app.py`, `tests/integration/test_agent_case_cli.py`

**Interfaces:**
- Consumes:
  - `run_case` (Task 4)
  - `run_policy`, `NoAdaptation`, `Evaluation` (S4A)
  - `EventLog.read_all`
- Produces:
  - `find_cases(root) -> list[Path]`
  - `CaseView(case, decisions, events, state)`
  - `load_case(path) -> CaseView`
  - `find_policy_runs(root) -> pd.DataFrame`
  - `policy_steps(path) -> pd.DataFrame`
  - `adapt agent-case`, `adapt mcp-serve`

- [ ] **Step 1: Write the failing tests**

<!-- file: tests/unit/test_trace_view.py -->
```python
from adapt_vision.agents.roles import CaseSpec, default_roles
from adapt_vision.agents.routing import TagGraph
from adapt_vision.agents.supervisor import run_case
from adapt_vision.domain.policy import PolicyRunSpec
from adapt_vision.domain.resources import ResourceUsage
from adapt_vision.execution.catalog import catalog_sha256
from adapt_vision.execution.evaluator import Evaluation
from adapt_vision.interfaces.trace_view import (
    find_cases,
    find_policy_runs,
    load_case,
    policy_steps,
)
from adapt_vision.policies.fixed import NoAdaptation
from adapt_vision.policies.runner import run_policy
from adapt_vision.storage.events import EventLog
from tests.fixtures.agents import fake_tools
from tests.fixtures.experiments import CATALOG, ROOT


def make_case(out):
    log = EventLog(out / "trace.jsonl")
    spec = CaseSpec(category="capsule", target="lighting", seed=0, config_key="a" * 64)
    graph = TagGraph.load(ROOT / "configs" / "agents" / "tag_graph_v1.json")
    return run_case(spec, roles=default_roles(), tools=fake_tools(fn=1, log=log), graph=graph,
                    out_dir=out, log=log)


def make_policy_run(out):
    def evaluate(config, timeout=None):
        return Evaluation({"status": "ok", "config_key": config.key(),
                           "results": {"clean": {"image_auroc": 0.9}},
                           "resources": ResourceUsage(device="cpu").model_dump(mode="json")},
                          cache_hit=False)

    spec = PolicyRunSpec(policy_id="e0", family="patchcore", category="capsule", target="clean",
                         seed=0, catalog_sha256=catalog_sha256(CATALOG),
                         budget={"gpu_seconds": 7200.0})
    return run_policy(spec, NoAdaptation(), catalog=CATALOG, evaluate=evaluate, out_dir=out)


def test_loaders_read_cases_and_policy_runs(tmp_path):
    """needs §18 / FR-11: karar izi ve deney konsolu yalnız kayıtlı çıktıları okur."""
    res = make_case(tmp_path / "cases" / "c1")
    make_policy_run(tmp_path / "policies" / "e0")
    assert find_cases(tmp_path) == [tmp_path / "cases" / "c1"]
    view = load_case(tmp_path / "cases" / "c1")
    assert view.case["case_id"] == res.case_id and len(view.decisions) == len(res.decisions)
    assert {"role", "agent_id", "activated", "reason"} <= set(view.decisions.columns)
    assert {"a2a.message", "tool.call"} <= set(view.events.event_type)
    assert view.state["status"] == "planned"
    runs = find_policy_runs(tmp_path)
    assert list(runs.policy) == ["e0"] and runs.stop_reason.iloc[0] == "policy_stop"
    assert policy_steps(runs.path.iloc[0]).empty
```

<!-- file: tests/integration/test_streamlit_app.py -->
```python
from pathlib import Path

import pytest

from tests.unit.test_trace_view import make_case, make_policy_run

APP = Path(__file__).resolve().parents[2] / "src" / "adapt_vision" / "interfaces" / \
    "streamlit_app.py"


def test_streamlit_app_renders_trace_and_console(tmp_path, monkeypatch):
    """needs §18: Ajan Karar İzi + Deney Konsolu ekranları hatasız çizilir."""
    testing = pytest.importorskip("streamlit.testing.v1")
    make_case(tmp_path / "cases" / "c1")
    make_policy_run(tmp_path / "policies" / "e0")
    monkeypatch.setenv("ADAPT_RUNS_ROOT", str(tmp_path))
    at = testing.AppTest.from_file(str(APP), default_timeout=60)
    at.run()
    assert not at.exception
    assert any("capsule" in s.value for s in at.subheader)
    assert len(at.dataframe) >= 3


def test_streamlit_app_handles_empty_root(tmp_path, monkeypatch):
    testing = pytest.importorskip("streamlit.testing.v1")
    monkeypatch.setenv("ADAPT_RUNS_ROOT", str(tmp_path / "yok"))
    at = testing.AppTest.from_file(str(APP), default_timeout=60)
    at.run()
    assert not at.exception and len(at.info) == 2
```

<!-- file: tests/integration/test_agent_case_cli.py -->
```python
import json

from typer.testing import CliRunner

from adapt_vision.data.corruptions import dev_conditions
from adapt_vision.execution.catalog import initial_config
from adapt_vision.execution.evaluator import CachedEvaluator
from adapt_vision.interfaces.cli import app
from tests.fixtures.experiments import ROOT


def test_agent_case_cli_runs_rule_mode_on_cached_incumbent(contents, tmp_path):
    """needs §10.1: gerçek araçlarla bir teşhis döngüsü; LLM kapalı (kural fallback)."""
    CachedEvaluator(contents, category="bottle", seed=0, cache_root=tmp_path / "cache",
                    conditions=dev_conditions(), n_bootstrap=50)(initial_config("classic"))
    result = CliRunner().invoke(app, [
        "agent-case", "--bundle-dir", str(contents.root.parent), "--category", "bottle",
        "--target", "lighting", "--family", "classic", "--cache-dir", str(tmp_path / "cache"),
        "--catalog", str(ROOT / "configs" / "action_catalog_v1.json"),
        "--config-dir", str(ROOT / "configs"), "--out", str(tmp_path / "case")])
    assert result.exit_code == 0, result.output
    summary = json.loads(result.output)
    assert summary["active"][0] == "supervisor.v1" and summary["case_id"].startswith("case_")
    assert (tmp_path / "case" / "decisions.jsonl").is_file()
    assert set(summary["plan"]) <= {"d_illum_gain", "d_illum_flatfield", "d_aug_photometric",
                                    "d_resize_320"}
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `uv run pytest tests/unit/test_trace_view.py tests/integration/test_streamlit_app.py tests/integration/test_agent_case_cli.py -q`
Expected: FAIL, `ModuleNotFoundError: adapt_vision.interfaces.trace_view`

- [ ] **Step 3: Write loaders, app and CLI**

<!-- file: src/adapt_vision/interfaces/trace_view.py -->
```python
"""Karar izi ve deney konsolu için salt okur yükleyiciler (needs §18, FR-11; PB-29).

Ekranlar yalnız kayıtlı çıktıları okur; deney başlatmaz, veri değiştirmez. Vaka dizini `case.json`
dosyasıyla, politika koşusu `result.json` dosyasıyla tanınır.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pandas as pd

from adapt_vision.storage.events import EventLog

DECISION_COLUMNS = ["role", "agent_id", "activated", "reason", "llm_call_id", "decided_at"]


@dataclass(frozen=True)
class CaseView:
    case: dict[str, Any]
    decisions: pd.DataFrame
    events: pd.DataFrame
    state: dict[str, Any]


def find_cases(root: Path) -> list[Path]:
    return sorted(p.parent for p in root.rglob("case.json"))


def load_case(path: Path) -> CaseView:
    case = json.loads((path / "case.json").read_text(encoding="utf-8"))
    rows = [json.loads(line) for line in
            (path / "decisions.jsonl").read_text(encoding="utf-8").splitlines() if line]
    decisions = pd.DataFrame(rows).reindex(columns=DECISION_COLUMNS)
    events = pd.DataFrame([{"occurred_at": e.occurred_at, "event_type": e.event_type,
                            "entity_id": e.entity_id, **e.attributes}
                           for e in EventLog(path / "trace.jsonl").read_all()])
    state = json.loads((path / "case_state.json").read_text(encoding="utf-8"))["state"]
    return CaseView(case, decisions, events, state)


def find_policy_runs(root: Path) -> pd.DataFrame:
    rows = []
    for path in sorted(root.rglob("result.json")):
        r = json.loads(path.read_text(encoding="utf-8"))
        if "stop_reason" not in r or "spec" not in r:
            continue
        spec = r["spec"]
        rows.append({"path": str(path), "policy": spec["policy_id"], "category": spec["category"],
                     "target": spec["target"], "seed": spec["seed"], "n_fits": r["n_fits"],
                     "stop_reason": r["stop_reason"], "initial_q": r["initial_q"],
                     "incumbent_q": r["incumbent_q"],
                     "gpu_seconds": r["spent"].get("gpu_seconds", 0.0)})
    return pd.DataFrame(rows, columns=["path", "policy", "category", "target", "seed", "n_fits",
                                       "stop_reason", "initial_q", "incumbent_q", "gpu_seconds"])


def policy_steps(path: str | Path) -> pd.DataFrame:
    r = json.loads(Path(path).read_text(encoding="utf-8"))
    return pd.DataFrame([{"step": s["step"], "kind": s["kind"],
                          "actions": ", ".join(s["action_ids"]), "status": s["status"],
                          "q_target": s["q_target"], "incumbent_q": s["incumbent_q"],
                          "cache_hit": s["cache_hit"], "rationale": s["rationale"]}
                         for s in r["steps"]])
```

<!-- file: src/adapt_vision/interfaces/streamlit_app.py -->
```python
"""ADAPT-Vision AI konsolu: Ajan Karar İzi ve Deney Konsolu (needs §18, FR-11; PB-29).

Çalıştırma: `uv run --extra ui streamlit run src/adapt_vision/interfaces/streamlit_app.py`.
Kök dizin `ADAPT_RUNS_ROOT` ortam değişkeninden ya da kenar çubuğundan seçilir. Ekranlar yalnız
kayıtlı çıktıları okur; deney başlatmaz, veri değiştirmez.
"""

import os
from pathlib import Path

import streamlit as st

from adapt_vision.interfaces.trace_view import (
    find_cases,
    find_policy_runs,
    load_case,
    policy_steps,
)

st.set_page_config(page_title="ADAPT-Vision AI", layout="wide")
root = Path(st.sidebar.text_input("Çıktı kökü", os.environ.get("ADAPT_RUNS_ROOT", "runs")))
trace_tab, console_tab = st.tabs(["Ajan Karar İzi", "Deney Konsolu"])

with trace_tab:
    cases = find_cases(root) if root.exists() else []
    if not cases:
        st.info("Bu kökte ajan vakası yok (case.json).")
    else:
        choice = st.selectbox("Vaka", cases, format_func=lambda p: p.name)
        view = load_case(choice)
        spec = view.case["spec"]
        st.subheader(f"{spec['category']} · hedef {spec['target']} · seed {spec['seed']}")
        st.markdown(f"**Sinyaller:** {', '.join(view.case['signals'])} · "
                    f"**Durum:** {view.state.get('status')} · "
                    f"**Plan:** {', '.join(view.state.get('plan', [])) or '—'}")
        st.markdown("#### Rol aktivasyonu ve gerekçeler")
        st.dataframe(view.decisions[["role", "agent_id", "activated", "reason"]],
                     hide_index=True)
        st.markdown("#### Vaka gerçekleri")
        st.json(view.case["facts"])
        st.markdown("#### Olay akışı (mesaj, araç, LLM)")
        st.dataframe(view.events, hide_index=True)

with console_tab:
    runs = find_policy_runs(root) if root.exists() else None
    if runs is None or runs.empty:
        st.info("Bu kökte politika koşusu yok (result.json).")
    else:
        st.dataframe(runs.drop(columns=["path"]), hide_index=True)
        pick = st.selectbox("Koşu", runs.path.tolist(),
                            format_func=lambda p: Path(p).parent.name)
        st.dataframe(policy_steps(pick), hide_index=True)
```

`src/adapt_vision/interfaces/cli.py` sonuna ekle:

```python
@app.command("agent-case")
def agent_case_cmd(
    bundle_dir: Annotated[Path, typer.Option(help="Açılmış araştırma paketi dizini")],
    category: Annotated[str, typer.Option(help="Kategori")],
    target: Annotated[str, typer.Option(help="clean | lighting | blur | resolution")],
    cache_dir: Annotated[Path, typer.Option(help="Ortak deney önbelleği")],
    out: Annotated[Path, typer.Option(help="Vaka çıktı dizini")],
    catalog: Annotated[Path, typer.Option(help="Dondurulmuş katalog")] = Path(
        "configs/action_catalog_v1.json"),
    config_dir: Annotated[Path, typer.Option(help="configs/ kökü")] = Path("configs"),
    family: Annotated[str, typer.Option(help="Model ailesi")] = "patchcore",
    seed: Annotated[int, typer.Option(help="Tohum")] = 0,
    config_key: Annotated[str | None, typer.Option(help="Incumbent (varsayılan E0)")] = None,
    llm: Annotated[str, typer.Option(help="rule | replay | anthropic")] = "rule",
    replay_dir: Annotated[Path | None, typer.Option(help="LLM yanıt kaydı dizini")] = None,
    static: Annotated[bool, typer.Option(help="Ablation: dinamik routing yok")] = False,
) -> None:
    """Bir ajan teşhis döngüsü: sinyaller, koşullu roller, karar izi (needs §10.1)."""
    from adapt_vision.agents.gateway import LLMGateway
    from adapt_vision.agents.llm import AnthropicClient, ReplayClient
    from adapt_vision.agents.models import ModelRouter
    from adapt_vision.agents.prompts import PromptRegistry
    from adapt_vision.agents.research_tools import (
        PERMISSIONS,
        ResearchContext,
        build_research_tools,
    )
    from adapt_vision.agents.roles import CaseSpec, default_roles
    from adapt_vision.agents.routing import TagGraph
    from adapt_vision.agents.supervisor import run_case
    from adapt_vision.agents.tools import ToolGateway
    from adapt_vision.data.bundle import open_bundle
    from adapt_vision.domain.actions import ActionCatalog
    from adapt_vision.execution.catalog import initial_config
    from adapt_vision.storage.events import EventLog

    if llm not in ("rule", "replay", "anthropic"):
        raise typer.BadParameter(f"bilinmeyen LLM kipi: {llm}")
    if llm != "rule" and replay_dir is None:
        raise typer.BadParameter("--replay-dir gerekli (yanıtlar yeniden üretim için saklanır)")
    out.mkdir(parents=True, exist_ok=True)
    (out / "trace.jsonl").unlink(missing_ok=True)
    log = EventLog(out / "trace.jsonl")
    frozen = ActionCatalog.model_validate_json(catalog.read_text(encoding="utf-8"))
    tools = ToolGateway(build_research_tools(ResearchContext(open_bundle(bundle_dir), cache_dir,
                                                             frozen)), PERMISSIONS, log=log)
    gateway = None
    if llm != "rule":
        router = ModelRouter.load(config_dir / "agents" / "models.json")
        inner = (AnthropicClient(server_side_fallback=router.config.server_side_fallback)
                 if llm == "anthropic" else None)
        gateway = LLMGateway(ReplayClient(replay_dir, inner), router,
                             PromptRegistry(config_dir / "prompts"), log=log)
    spec = CaseSpec(category=category, target=target, seed=seed, family=family,
                    config_key=config_key or initial_config(family).key())
    result = run_case(spec, roles=default_roles(), tools=tools,
                      graph=TagGraph.load(config_dir / "agents" / "tag_graph_v1.json"),
                      out_dir=out, log=log, gateway=gateway, static=static)
    typer.echo(json.dumps({"case_id": result.case_id, "signals": list(result.signals),
                           "active": list(result.activation.active),
                           "skipped": result.activation.skipped,
                           "plan": result.state.get("plan", [])}, indent=2, ensure_ascii=False))


@app.command("mcp-serve")
def mcp_serve_cmd(
    bundle_dir: Annotated[Path, typer.Option(help="Açılmış araştırma paketi dizini")],
    cache_dir: Annotated[Path, typer.Option(help="Ortak deney önbelleği")],
    catalog: Annotated[Path, typer.Option(help="Dondurulmuş katalog")] = Path(
        "configs/action_catalog_v1.json"),
) -> None:
    """MCP sunucusu (stdio): salt okur araştırma araçları (ADR-011 §1)."""
    from adapt_vision.agents.research_tools import (
        PERMISSIONS,
        ResearchContext,
        build_research_tools,
    )
    from adapt_vision.agents.tools import ToolGateway
    from adapt_vision.data.bundle import open_bundle
    from adapt_vision.domain.actions import ActionCatalog
    from adapt_vision.interfaces.mcp_server import build_mcp_server

    frozen = ActionCatalog.model_validate_json(catalog.read_text(encoding="utf-8"))
    gateway = ToolGateway(build_research_tools(ResearchContext(open_bundle(bundle_dir),
                                                               cache_dir, frozen)), PERMISSIONS)
    build_mcp_server(gateway).run("stdio")
```

- [ ] **Step 4: Run tests and the full suite**

Run: `uv run pytest tests/unit/test_trace_view.py tests/integration/test_streamlit_app.py tests/integration/test_agent_case_cli.py -q && uv run pytest -q && uv run ruff check .`
Expected: PASS; ruff temiz.

- [ ] **Step 5: Commit**

```bash
git add src/adapt_vision/interfaces tests/unit/test_trace_view.py tests/integration/test_streamlit_app.py tests/integration/test_agent_case_cli.py
git commit -m "feat(interfaces): Ajan Karar İzi + Deney Konsolu (Streamlit), agent-case ve mcp-serve (PB-29)"
```

---

### Task 6: Belgeler ve backlog

**Files:**
- Modify: `docs/decisions/ADR-011-agent-infrastructure.md` (S4B2 uygulama notu), `docs/scrum/product_backlog.md` (PB-48, PB-27, PB-29 → done)

- [ ] **Step 1: ADR-011'e S4B2 uygulama notu**

Not şunları kaydeder:
- **MCP yolu:** ajanlar araçları MCP istemcisi yerine doğrudan aynı `ToolGateway` ile çağırır. MCP 2.x istemcisi asenkrondur; deney döngüsü eşzamanlı ve deterministiktir. İş mantığı, izin ve şema denetimi tek yerdedir. MCP sunucusu aynı geçidi sarar ve iki yolun aynı sonucu verdiği testle kanıtlanır (`test_mcp_server`). §1'deki "ajanlar MCP istemci oturumuyla erişir" cümlesinden sapmadır.
- **MCP 2.x:** `MCPServer` kullanılır. Araçlar tek `arguments` nesnesi alır; şema açıklamadadır.
- **TAG:** `quality_flag` sinyali artık `plan.experiment` de gerektirir. Kalite kaymasında Planner veri eylemi önerir.
- **Rol kapsamı:** S4'te dört rol vardır. Evidence Research, Maintenance Support ve Judge S5'tedir (PB-28/50).

- [ ] **Step 2: Backlog**

PB-48, PB-27 ve PB-29 durumunu `done` yap.

- [ ] **Step 3: Commit**

```bash
git add docs/decisions/ADR-011-agent-infrastructure.md docs/scrum/product_backlog.md
git commit -m "docs: ADR-011 S4B2 uygulama notu; PB-48/27/29 done"
```

---

## Self-Review

**1. Kapsam:**

| Gereksinim | Task |
|---|---|
| PB-48 ToolSpec kaydı, ToolGateway, izin + şema + yapılandırılmış hata | 1 |
| PB-48 MCP sunucusu (in-memory test + stdio CLI), yalnız salt okur | 2, 5 |
| PB-27 koşullu roller, rol promptları, kural fallback, katalog sınırı | 3 |
| PB-27 Supervisor durum makinesi, A2A aktarımı, karar izi, statik ablation | 4 |
| S4 çıkış kapısı: ≥3 farklı yönlendirme izi | 4 (`test_three_scenarios_route_differently`) |
| PB-29 Ajan Karar İzi + Deney Konsolu | 5 |

**2. Yer tutucu taraması:** TBD/TODO yok. Var olan dosyalara yapılan eklemeler (evaluator, cli, tag graph, routing testi, ADR, backlog), yerleriyle birlikte yazıldı.

**3. Tip tutarlılığı:**
- `PERMISSIONS` anahtarları `RoleId` değerleri ve `mcp_client`'tır; `call_tool` `caller_role=agent.role` geçirir.
- `ExperimentSummary.conditions[n].false_negatives` → `case_facts` ve `rule_hypotheses`.
- `QualitySignal` dökümü → `Planner`, `QualitySignal.model_validate` ile geri okur.
- `CaseResult.activation.active` ↔ `Activation.active` (tuple).
