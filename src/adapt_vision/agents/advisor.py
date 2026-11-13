"""Ajan vakasını politika danışmanına çevirir (B3/B4/B5; DEC-005).

Her danışma, incumbent yapılandırması için bir `run_case` döngüsüdür. Kip, ajan düzenini seçer:
- `single`: B3, tek LLM ajanı. Uzman ve Judge yoktur.
- `static`: B4, planlama uzmanlarının sabit kümesi her turda çalışır (dinamik routing yok);
  Judge vardır. Küme veri, görsel, hata ve plan rolleridir. Kanıt Araştırması plan üretmez ve
  rapor istendiğinde gerekir. Böylece TAG rol sınırı (6) aşılmaz ve Planner hiç düşmez.
- `dynamic`: B5, TAG grafına göre yalnız gerekli uzmanlar çalışır; Judge vardır.

LLM tokenları politika koşusunun bütçe defterinden düşülür (`AdviceRequest.ledger`). Vaka
çıktıları `out_root/case_NN/` altına yazılır; arayüz bunları Ajan Karar İzi'nde gösterir.
"""

from __future__ import annotations

import itertools
from collections.abc import Callable
from datetime import datetime
from pathlib import Path
from typing import Literal

from adapt_vision.agents.gateway import LLMGateway
from adapt_vision.agents.judge import Judge
from adapt_vision.agents.roles import CaseSpec, Role, SingleAgent, default_roles
from adapt_vision.agents.routing import TagGraph
from adapt_vision.agents.supervisor import SecurityContext, run_case
from adapt_vision.agents.tools import ToolGateway
from adapt_vision.domain.vision import ModelFamily
from adapt_vision.policies.agentic import Advice, AdviceRequest, Advisor
from adapt_vision.storage.events import EventLog

AdvisorMode = Literal["single", "static", "dynamic"]
STATIC_EXCLUDED = frozenset({"evidence_research"})


def _layout(mode: AdvisorMode) -> tuple[dict[str, Role], bool, Role | None]:
    if mode == "single":
        return {"single_agent": SingleAgent()}, True, None
    if mode == "static":
        roles = {k: v for k, v in default_roles().items() if k not in STATIC_EXCLUDED}
        return roles, True, Judge()
    if mode == "dynamic":
        return dict(default_roles()), False, Judge()
    raise ValueError(f"bilinmeyen danışman kipi: {mode}")


def case_advisor(mode: AdvisorMode, *, category: str, target: str, seed: int,
                 family: ModelFamily, tools: ToolGateway, graph: TagGraph, out_root: Path,
                 gateway: LLMGateway | None = None, security: SecurityContext | None = None,
                 clock: Callable[[], datetime] | None = None) -> Advisor:
    _layout(mode)  # kip erken doğrulanır
    counter = itertools.count(1)

    def advise(request: AdviceRequest) -> Advice:
        roles, static, judge = _layout(mode)
        out = out_root / f"case_{next(counter):02d}"
        out.mkdir(parents=True, exist_ok=True)
        (out / "trace.jsonl").unlink(missing_ok=True)
        spec = CaseSpec(category=category, target=target, seed=seed, family=family,
                        config_key=request.config_key)
        result = run_case(spec, roles=roles, tools=tools, graph=graph, out_dir=out,
                          log=EventLog(out / "trace.jsonl"), gateway=gateway,
                          ledger=request.ledger, static=static, judge=judge,
                          security=security, clock=clock)
        return Advice(tuple(result.state.get("plan", []) or ()), str(result.state.get("status")),
                      result.case_id)

    return advise
