# Session 8 Release Handover & Human Review Protocol – `HP-V2` (`CR-02`, `HP-AC08`, `HP-AC09`)

- **Project ID / Change ID:** `quotation-02` / `HP-S8-CR02` (`CR-02`, Rule Version **`HP-V2`**)
- **Software Factory Repository:** `HAW Agentic Software Factory` ([`mfadhilahm/agentic_ai_haw_2627`](https://github.com/mfadhilahm/agentic_ai_haw_2627))
- **Product Repository:** `HansePack Handelsgesellschaft` ([`minhnyn/client-02-quotation`](https://github.com/minhnyn/client-02-quotation))
- **Frozen Customer Project 01 Repository:** `Nordwerk Industrie-Service` ([`mfadhilahm/client-01-website`](https://github.com/mfadhilahm/client-01-website), Commit [`84d5baf9fcfebd9b1c4772e63fcd6b92d70fc53f`](https://github.com/mfadhilahm/client-01-website/commit/84d5baf9fcfebd9b1c4772e63fcd6b92d70fc53f))
- **Historical `HP-V1` Release Candidate (`Q-BASE`):** [`5c71731773f218a9cb1ad7d38368117bd2cd49ed`](https://github.com/minhnyn/client-02-quotation/commit/5c71731773f218a9cb1ad7d38368117bd2cd49ed) (tag [`Q-BASE`](https://github.com/minhnyn/client-02-quotation/releases/tag/Q-BASE), preserved on Git)
- **Agentic Calculator Delivery Commit (`WF-QUOTATION02-S8-CR02-002`):** [`0779e773e2cbc64fcaa152e6938dffe6ef2669ca`](https://github.com/minhnyn/client-02-quotation/commit/0779e773e2cbc64fcaa152e6938dffe6ef2669ca) (delivered by central Factory run [`WF-QUOTATION02-S8-CR02-002`](https://github.com/mfadhilahm/agentic_ai_haw_2627/tree/main/runs/quotation-02/WF-QUOTATION02-S8-CR02-002))
- **Subsequent Post-Agent Release Commits Explicitly Reviewed (Feedback Remediation):**
  - [`b3055a5`](https://github.com/minhnyn/client-02-quotation/commit/b3055a5) — aligned `tests/test_quotation_s6.py` & `tests/test_quotation_s7.py` with active `RULE_VERSION` (`HP-V2`) so bare `pytest`/`unittest` passes `16/16`.
  - [`9608e90`](https://github.com/minhnyn/client-02-quotation/commit/9608e90) — formatted Web UI amounts cleanly in EUR (`2,50 EUR`) while preserving integer cents in JSON export.
  - [`e6069f1`](https://github.com/minhnyn/client-02-quotation/commit/e6069f1) — polished Web UI summary totals grid divider and right alignment.
  - [`c924d63`](https://github.com/minhnyn/client-02-quotation/commit/c924d63) — added `HP-BOX × 160` post-discount `400.00 EUR` threshold edge-case test (`36000 + 1500 = 37500` ct; tag `v1.1.0-hp-v2`).
  - Final feedback-remediation commit (see [`runs/quotation-02/WF-QUOTATION02-S8-CR02-002/review.json`](https://github.com/mfadhilahm/agentic_ai_haw_2627/blob/main/runs/quotation-02/WF-QUOTATION02-S8-CR02-002/review.json) `final_release_commit`) — enforced export-only `calculation_note` interface invariant in `quotation/calculator.py`, sharpened `tests/verify_r02_baseline.py` & `tests/test_quotation_s8.py` with explicit human-authored test provenance, and replaced cross-repo relative links with full GitHub URLs.
- **Technical Team Gate Status:** **`approved`** (`saad` & `felix`, bound explicitly to the final release commit SHA and verified via `verify_release_approval_covers_commit` in [`agentic_ai_haw_2627`](https://github.com/mfadhilahm/agentic_ai_haw_2627/blob/main/src/agents/customer_delivery_workflow.py))
- **External Customer Acceptance Status:** **`pending_customer_acceptance`** *(instructor decides as customer; strictly distinguished from internal team technical approval)*

---

## 0. Interface Invariant & Human vs. Agent Test Role Division

- **Export-Only Interface Invariant (`R-02` & Release Parity):**
  - `calculate_quotation()` and `POST /api/quotation` represent the **normal calculation / display API** and **never** emit `"calculation_note"`.
  - `build_quotation_export_payload()`, `export_quotation_dict()`, `export_quotation_json()`, and `POST /api/quotation/export` represent the **exported quotation JSON**; only the export layer adds `"calculation_note"` when configured (in isolated `R-02` experiments, where the exact top-level key difference vs. calculation/display API is strictly `{"calculation_note"}`).
  - On the customer `HP-V2` release (`CALCULATION_NOTE = None`), neither calculation/display API nor JSON export includes `"calculation_note"`.
- **Human vs. Agent Authorship Roles (Test Integrity):**
  - **Human-Prepared Independent Tests (`felix`, NOT agent-generated):** `tests/test_quotation_s6.py`, `tests/test_quotation_s7.py`, `tests/test_quotation_s8.py`, and `tests/verify_r02_baseline.py` are written and maintained by the human QA lead outside `allowed_write_prefixes: ["quotation/"]` so agents cannot self-grade or alter acceptance criteria.
  - **Agent-Generated Product Logic (`dev_architect_agent` / `backend_api_engineer`):** Modifies strictly `quotation/calculator.py` inside the write sandbox.
  - **Agent-Executed Quality Gate (`qa-test-agent` / `qa_test_engineer`):** Executes the human-authored test suite via `run_product_test_tool` and blocks/escalates on failure (`WF-QUOTATION02-S8-CR02`).

---

## 1. Active Business Rules (`HP-V2`) & Scope Summary

- **Catalogue (`data/HansePack_Katalog.json`, unchanged, `SHA-256: 70f0e1a7...`):**
  - `HP-BOX`: `250` ct (`2.50 EUR`) · `HP-TAPE`: `400` ct (`4.00 EUR`) · `HP-FILM`: `1250` ct (`12.50 EUR`)
- **Discounts & Rounding (unchanged from `HP-V1`):**
  - `1–49`: `0%`, `50–99`: `5%`, `>= 100`: `10%` on the full line list amount; commercial half-up rounding (`Decimal` `ROUND_HALF_UP`).
- **Shipping Rule (`HP-V2`, updated by `CR-02`):**
  - **`1500` cents (`15.00 EUR`)** when `goods_net_cents < 40000` (`400.00 EUR`, evaluated after discount, before shipping).
  - **`0` cents (free shipping)** when `goods_net_cents >= 40000` (threshold inclusive).
- **Input Validation (unchanged):** 1–3 lines, unique SKUs, integer quantities `1..10000`, no booleans/floats/strings/None; validated in Python `quotation.calculator.calculate_quotation` (`E01`–`E10`).
- **Currency & Course Notice (unchanged):** Simulated net amounts in `EUR` (`integer` cents in JSON); no VAT; visible notice `"Net amounts – course project, not a binding quotation"`.

---

## 2. Independent Fresh-Checkout Startup & Test Instructions (`HP-AC01`, `HP-AC09`, `B4`)

Zero Software Factory or LLM runtime dependencies (`quotation/calculator.py` and `main.py` use Python `>= 3.11` stdlib only; `app.py` and API tests use [`requirements.txt`](../requirements.txt)):

```powershell
# 1. Fresh checkout setup
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

# 2. Run complete HP-V2 business, regression, validation, UI & JSON export suite
python -m pytest tests/test_quotation_s8.py -v

# 3. Start standalone Web UI & JSON export service (http://127.0.0.1:8000/)
python app.py

# 4. Standalone CLI checks (stdlib only, no FastAPI required)
python main.py --sku HP-BOX --quantity 200   # Q06: goods_net=45000, shipping=0, total=45000 (HP-V2)
python main.py --sku HP-FILM --quantity 32   # Q10: goods_net=40000, shipping=0, total=40000 (HP-V2)
python main.py --sku HP-FILM --quantity 31   # Q11: goods_net=38750, shipping=1500, total=40250 (HP-V2)
python main.py --items-json '[{"sku": "HP-BOX", "quantity": 50}, {"sku": "HP-TAPE", "quantity": 10}]'  # Q12: total=17375
```

> **Note on Legacy `HP-V1` Tests:** `tests/test_quotation_s6.py` and `tests/test_quotation_s7.py` assert historical `HP-V1` shipping (`1200` ct / `< 50000` ct) and are preserved for historical `Q-BASE` verification via `git checkout Q-BASE`. For the `HP-V2` release, `tests/test_quotation_s8.py` is the binding test suite.

---

## 3. Human Review Checklist (`Q06`, `Q10`, `Q11`, Multi-Line `Q12` & Invalid Input) (`B1`–`B3`, `D1`)

| Review Case | Input | Expected `HP-V2` Values (`HansePack_Referenzfaelle.json`) | UI / Export / Review Verification |
| :--- | :--- | :--- | :--- |
| **`Q06` (Discount before threshold)** | `HP-BOX × 200` | List `50000`, 10% discount `5000`, `goods_net=45000 >= 40000` $\rightarrow$ **`shipping=0`, `total=45000`** | **Verified (`saad`, `felix`):** `POST /api/quotation`, `/api/quotation/export`, CLI & `test_quotation_s8.py` all return `goods_net=45000, shipping=0, total=45000, rule_version="HP-V2"`. |
| **`Q10` (Exact threshold inclusive)** | `HP-FILM × 32` | `goods_net=40000 == 40000` $\rightarrow$ **`shipping=0`, `total=40000`** | **Verified (`saad`, `felix`):** Exact inclusive threshold produces `shipping=0, total=40000` across Web API, JSON export & CLI. |
| **`Q11` (Just below threshold)** | `HP-FILM × 31` | `goods_net=38750 < 40000` $\rightarrow$ **`shipping=1500`, `total=40250`** | **Verified (`saad`, `felix`):** Immediately below threshold produces `shipping=1500, total=40250` across Web API, JSON export & CLI. |
| **`Q12` (Multi-line UI + JSON download)** | `HP-BOX × 50`, `HP-TAPE × 10` | `goods_net=15875`, **`shipping=1500`, `total=17375`**, `rule_version="HP-V2"` | **Verified (`saad`, `mirko`):** Web UI displays `Rule Version: HP-V2`, net course notice, `15875 + 1500 = 17375` ct; downloaded `hansepack-quotation.json` matches 100% with zero `calculation_note` leakage. |
| **Post-edit sync + Invalid `E01`** | Edit `50 -> 51` then `0` | Stale display cleared on edit; download matches display (`17612` ct under `HP-V2`); `qty=0` returns Python HTTP `400` error | **Verified (`mirko`, `felix`):** `markInputsModified()` clears stale display on edit; `downloadQuotationJson()` updates display from `/api/quotation/export`; all `E01`–`E10` return HTTP `400` from Python `calculate_quotation`. |

---

## 4. Verified Customer Isolation (`B5`)

- **Frozen Customer 01 ([`mfadhilahm/client-01-website`](https://github.com/mfadhilahm/client-01-website) / Nordwerk):** Verified on `2026-11-30` (archived log: [`evidence/session-08/nordwerk-isolation-check.txt`](https://github.com/mfadhilahm/agentic_ai_haw_2627/blob/main/evidence/session-08/nordwerk-isolation-check.txt)):
  - Commit `HEAD`: [`84d5baf9fcfebd9b1c4772e63fcd6b92d70fc53f`](https://github.com/mfadhilahm/client-01-website/commit/84d5baf9fcfebd9b1c4772e63fcd6b92d70fc53f) (`R-S5-FINAL` / `v1.0.0-s5-rc`)
  - Working tree: clean (`git status --porcelain` empty)
  - Separate product test run (`python -m unittest discover -s tests -p "test_*.py" -v`): **`Ran 10 tests in 0.019s — OK`** (both German `site/index.html` and English `site/en.html` intact).
- **Isolated Experiment Separation (`R-02`):** `R-02` (`calculation_note`, export-only invariant) is strictly confined to isolated copies of `Q-BASE` ([`5c71731`](https://github.com/minhnyn/client-02-quotation/commit/5c71731773f218a9cb1ad7d38368117bd2cd49ed)) and verified absent (`CALCULATION_NOTE is None`, absent from both calculation API and export) in `tests/test_quotation_s8.py`.

---

## 5. Known Limitations & Remaining Scope (`B6`)

- No simultaneous runtime toggle between `HP-V1` and `HP-V2` (explicitly not required; historical `HP-V1` stays reproducible via Git tag `Q-BASE`).
- No login, database persistence, PDF generation, ERP integration, or VAT calculation (out of scope per Client Brief).
- External customer acceptance by the course instructor remains **`pending_customer_acceptance`** until live review/demo.

---

## 6. Pre-Drafted Input for `evidence/session-08.md` – Three T6–T8 Reuse & Economic Questions (`C4`, `L8.4`)

*(Ready to copy into `agentic_ai_haw_2627/evidence/session-08.md` once Person A's `F-NEW` / `R-02-FNEW` results and final S8 costs are merged.)*

1. **Welche Fähigkeit aus Nordwerk wurde tatsächlich wiederverwendet?**
   - Die gesamte zentrale LangGraph-Multi-Agenten-Pipeline in `src/agents/customer_delivery_workflow.py` (`software_architect` $\rightarrow$ `backend_api_engineer` $\rightarrow$ `qa_test_engineer`), inklusive projektspezifischer YAML-Konfiguration (`config/projects/*.yaml`), Pfad-Sandbox (`validate_product_workspace_path` / `allowed_write_prefixes`), begrenzter Korrekturschleife (`max_correction_loops`), verbindlichem Quality Gate (`escalate_to_human` vs. `pending_approval`), separater Human-Review-Signatur (`record_customer_human_review`), LLM-Provider-Abstraktion (`src/llm/factory.py`) sowie JSONL-Tracing, Manifest- und Patch-Erzeugung (`changes.patch`).
   - Konkrete Belege: `config/projects/website-01.yaml` und `config/projects/quotation-02.yaml` laufen durch exakt dieselbe Engine; alle S6–S8-Läufe (`WF-QUOTATION02-S6-001/002`, `S7-001`, `FAULT-001/002`, `RECOVERY-001`, `R-02-BASELINE-001/002`, `S8-CR02`) nutzten dieselben Agentenrollen, Tools und Gate-Mechanismen ohne Änderung an `client-01-website` (`84d5baf`).
2. **Welcher Aufwand blieb kundenspezifisch?**
   - **Fachspezifikation & Fixtures:** Kunden-Issues (`issue-01/02/03`), unveränderliche JSON-Referenzdaten (`HansePack_Katalog.json`, `HansePack_Referenzfaelle.json`), Auswirkungsanalyse (`Q06`, `Q10`, `Q11`).
   - **Kundenspezifische Produkthülle & Fachtests:** Standalone-CLI (`main.py`), FastAPI-Weboberfläche & synchronisierter JSON-Export (`app.py`, `requirements.txt`, `README.md`), unabhängige Produkt-Testsuiten (`tests/test_quotation_s6.py`, `s7.py`, `s8.py`) sowie projektspezifisches Template (`config/projects/templates/quotation_02_calculator.py.tpl`) und manuelles UI-/Export-Review (`docs/ui-export-review-s7.md`, `docs/release-s8-handover.md`).
   - **Konkreter Beleg (S6+S7 Ist):** Von `542.42` bekannten Kundenliefer-Credits (S6+S7 inkl. Nacharbeit) entfielen `495.0` Credits (`4.95 h`) auf menschliche Produkt-/Test-/Review-/Nacharbeit gegenüber `175.0` Credits (`1.75 h`) separatem Factory-Switch-/Wartungsaufwand.
3. **Welche Factory-Investition würden wir für einen dritten Kunden beibehalten?**
   - **Beibehalten:**
     1. **Deklarative Projektkonfiguration + Pfad-Sandbox (`config/projects/*.yaml` + `allowed_write_prefixes`):** Ermöglichte den sicheren Wechsel auf Kunde 2 ohne jede Beeinträchtigung von Nordwerk (`84d5baf`).
     2. **Deterministisches Quality Gate mit echten externen Produkttests & Pre-QA-Short-Circuit:** Blockierte zuverlässig fehlerhafte Stände (`WF-QUOTATION02-S7-FAULT-001/002`: `13700 != 13075` $\rightarrow$ `escalate_to_human`) und spart unnötige QA-LLM-Aufrufe bei fehlerhafter Implementierung.
     3. **Automatisierte `git apply --check`-taugliche Patch-/Manifest-Evidenz (LF, ohne Kürzung):** Verhindert stumm beschädigte Diffs und macht jede Änderung unabhängig prüfbar.
   - **Bewusst vorsichtig bewerten (keine kausale Überlegenheit aus verschiedenen Produkten ableiten):** Da Nordwerk (statische HTML/CSS-Website) und HansePack (Python-Rechenlogik + FastAPI-UI) unterschiedliche Auftragsarten sind, lassen sich die Gesamtaufwände nicht als direkter Vorher/Nachher-Benchmark vergleichen; eine Entscheidung über `F-NEW` stützt sich ausschließlich auf das kontrollierte `R-02`-Experiment auf identischem `Q-BASE`.
