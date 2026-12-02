# Demo bağlantıları (scripts/demo_db.py prepare üretir)

| Senaryo | Vaka | Muayene | Ajanlar kaydı (2×) |
|---|---|---|---|
| Sahne 5 · Hakem demosu: metal somun ters | `case_9ffc4064fb6c` | http://127.0.0.1:8000/#vaka=case_9ffc4064fb6c | http://127.0.0.1:8000/ajanlar/#kayit=case_9ffc4064fb6c&hiz=2 |
| Sahne 2 (yedek) · Fermuar ayrik dis | `case_b29408386ac3` | http://127.0.0.1:8000/#vaka=case_b29408386ac3 | http://127.0.0.1:8000/ajanlar/#kayit=case_b29408386ac3&hiz=2 |
| Sahne 3 · Karanlik fayans (kalite rotasi) | `case_40662d450555` | http://127.0.0.1:8000/#vaka=case_40662d450555 | http://127.0.0.1:8000/ajanlar/#kayit=case_40662d450555&hiz=2 |
| Sahne 3 · Metal somun cizik (sinira yakin) | `case_f8542f819860` | http://127.0.0.1:8000/#vaka=case_f8542f819860 | http://127.0.0.1:8000/ajanlar/#kayit=case_f8542f819860&hiz=2 |

Kurcalama demosu: `uv run python scripts/demo_tamper.py case_9ffc4064fb6c`
