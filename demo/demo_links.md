# Demo bağlantıları (scripts/demo_db.py prepare üretir)

| Senaryo | Vaka | Muayene | Ajanlar kaydı (2×) |
|---|---|---|---|
| Sahne 5 · Hakem demosu: metal somun ters | `case_cd62b4859b07` | http://127.0.0.1:8000/#vaka=case_cd62b4859b07 | http://127.0.0.1:8000/ajanlar/#kayit=case_cd62b4859b07&hiz=2 |
| Sahne 2 (yedek) · Fermuar ayrik dis | `case_efe69beadd3c` | http://127.0.0.1:8000/#vaka=case_efe69beadd3c | http://127.0.0.1:8000/ajanlar/#kayit=case_efe69beadd3c&hiz=2 |
| Sahne 3 · Karanlik fayans (kalite rotasi) | `case_923564effdaa` | http://127.0.0.1:8000/#vaka=case_923564effdaa | http://127.0.0.1:8000/ajanlar/#kayit=case_923564effdaa&hiz=2 |
| Sahne 3 · Metal somun cizik (sinira yakin) | `case_bddbe86775c1` | http://127.0.0.1:8000/#vaka=case_bddbe86775c1 | http://127.0.0.1:8000/ajanlar/#kayit=case_bddbe86775c1&hiz=2 |

Kurcalama demosu: `uv run python scripts/demo_tamper.py case_cd62b4859b07`
