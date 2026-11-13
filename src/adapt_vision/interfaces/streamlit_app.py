"""ADAPT-Vision AI konsolu: Ajan Karar İzi ve Deney Konsolu (needs §18, FR-11; PB-29).

Çalıştırma: `scripts\arayuz.cmd` (çift tık) ya da
`uv run --extra ui streamlit run src/adapt_vision/interfaces/streamlit_app.py`.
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
