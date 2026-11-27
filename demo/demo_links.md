# Demo bağlantıları (scripts/demo_db.py prepare üretir)

| Senaryo | Vaka | Muayene | Ajanlar kaydı (1×) |
|---|---|---|---|
| Sahne 5 · Hakem demosu: metal somun ters | `case_508db7d29259` | http://127.0.0.1:8000/#vaka=case_508db7d29259 | http://127.0.0.1:8000/ajanlar/#kayit=case_508db7d29259&hiz=1 |
| Sahne 2 (yedek) · Fermuar ayrik dis | `case_07349abc65cb` | http://127.0.0.1:8000/#vaka=case_07349abc65cb | http://127.0.0.1:8000/ajanlar/#kayit=case_07349abc65cb&hiz=1 |
| Sahne 3 · Karanlik fayans (kalite rotasi) | `case_f934e77c0f2b` | http://127.0.0.1:8000/#vaka=case_f934e77c0f2b | http://127.0.0.1:8000/ajanlar/#kayit=case_f934e77c0f2b&hiz=1 |
| Sahne 3 · Metal somun cizik (sinira yakin) | `case_f7830a212cf9` | http://127.0.0.1:8000/#vaka=case_f7830a212cf9 | http://127.0.0.1:8000/ajanlar/#kayit=case_f7830a212cf9&hiz=1 |

Kurcalama demosu: `uv run python scripts/demo_tamper.py case_508db7d29259`
