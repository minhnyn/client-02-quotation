# Issue #3: [HP-S8-CR02] Customer Change CR-02 – New Shipping Rule `HP-V2` (`15.00 EUR` below `400.00 EUR`, Free from `400.00 EUR`) & Regression Release

- **Project ID:** `quotation-02`
- **Customer:** `HansePack Handelsgesellschaft` (fictional B2B packaging supplier)
- **Task ID:** `HP-S8-CR02` (`CR-02`, Target Rule Version: **`HP-V2`**)
- **Baseline Product Input State:** `Q-BASE` (`5c71731773f218a9cb1ad7d38368117bd2cd49ed`, verified `HP-V1` Release Candidate; remains permanently accessible via Git tag `Q-BASE`)
- **Session:** Termin 8 (`2026-11-30`)
- **Acceptance Criteria in Scope:** `HP-AC08`, `HP-AC09`, plus continued compliance with `HP-AC01`–`HP-AC07` under `HP-V2`
- **Target Product File Modified by Central Factory:** `quotation/calculator.py` (via `WF-QUOTATION02-S8-CR02`)
- **Supporting Product Files Updated for `HP-V2`:** `app.py` (dynamic `RULE_VERSION` UI display), `tests/test_quotation_s8.py`, `docs/issue-03-session-08-cr02.md`, `docs/release-s8-handover.md`, `README.md`

---

## 1. Customer Change Request (`CR-02` – `HP-V2`)

> *„Wir passen unsere Versandbedingungen an: Unter 400,00 Euro Warenwert nach Rabatt berechnen wir 15,00 Euro Versand; ab einschließlich 400,00 Euro ist der Versand frei. Alles andere bleibt unverändert.“*

### Exact Parameter Change (`HP-V1` $\rightarrow$ `HP-V2`)

| Rule Parameter | Previous (`HP-V1` / `Q-BASE`) | New (`HP-V2` / `CR-02`) | Impact |
| :--- | :---: | :---: | :--- |
| **`RULE_VERSION`** | `"HP-V1"` | **`"HP-V2"`** | Exposed in CLI output, Web UI badges/labels, and JSON export |
| **`FREE_SHIPPING_THRESHOLD_CENTS`** | `50000` *(500.00 EUR)* | **`40000`** *(400.00 EUR)* | Evaluated **after** line discounts, inclusive (`goods_net_cents >= 40000` $\rightarrow$ `0` ct) |
| **`SHIPPING_FEE_CENTS`** | `1200` *(12.00 EUR)* | **`1500`** *(15.00 EUR)* | Charged when `goods_net_cents < 40000` |
| **Catalogue Prices (`HansePack_Katalog.json`)** | `250 / 400 / 1250` ct | **Unchanged** | Fixtures remain strictly read-only (`SHA-256: 70f0e1a7...`) |
| **Discount Tiers & Rounding** | `0%` (`1–49`), `5%` (`50–99`), `10%` (`>=100`), `ROUND_HALF_UP` | **Unchanged** | All line amounts, discounts, and `goods_net_cents` stay 100% identical |
| **Input Validation (`E01`–`E10`)** | `QuotationValidationError` in Python | **Unchanged** | Zero silent coercion or SKU aggregation |
| **Net Course Notice & Currency** | `"EUR"`, `"Net amounts – course project, not a binding quotation"` | **Unchanged** | Visible in Web UI and exported JSON |

---

## 2. Impact Analysis Across All 14 Reference Cases (`Q01`–`Q14`)

Source fixture (unchanged): `data/HansePack_Referenzfaelle.json` (`SHA-256: 7deb994e5debd82019062574ecfb1e445c4bd474e98b33fb532668ae00dc839a`).

| Case | Items | Goods Net (ct, Unchanged) | `HP-V1` Shipping / Total | **`HP-V2` Shipping / Total** | Change Classification |
| :---: | :--- | ---: | ---: | ---: | :--- |
| `Q01` | `HP-BOX × 1` | `250` | `1200` / `1450` | **`1500` / `1750`** | Fee `+300` ct (`< 40000`) |
| `Q02` | `HP-BOX × 49` | `12250` | `1200` / `13450` | **`1500` / `13750`** | Fee `+300` ct (`< 40000`) |
| `Q03` | `HP-BOX × 50` | `11875` | `1200` / `13075` | **`1500` / `13375`** | Fee `+300` ct (`< 40000`) |
| `Q04` | `HP-BOX × 99` | `23512` | `1200` / `24712` | **`1500` / `25012`** | Fee `+300` ct (`< 40000`, `ROUND_HALF_UP` unchanged) |
| `Q05` | `HP-BOX × 100` | `22500` | `1200` / `23700` | **`1500` / `24000`** | Fee `+300` ct (`< 40000`) |
| **`Q06`** | **`HP-BOX × 200`** | **`45000`** | `1200` / `46200` | **`0` / `45000`** | **KEY CASE:** List `50000`, after 10% discount `45000 >= 40000` $\rightarrow$ now free shipping! |
| `Q07` | `HP-FILM × 40` | `50000` | `0` / `50000` | **`0` / `50000`** | Remains free (`>= 40000`) |
| **`Q08`** | **`HP-FILM × 39`** | **`48750`** | `1200` / `49950` | **`0` / `48750`** | Crosses new threshold (`48750 >= 40000`) $\rightarrow$ now free shipping |
| `Q09` | `HP-TAPE × 100` | `36000` | `1200` / `37200` | **`1500` / `37500`** | Fee `+300` ct (`< 40000`) |
| **`Q10`** | **`HP-FILM × 32`** | **`40000`** | `1200` / `41200` | **`0` / `40000`** | **KEY CASE:** Exactly at new threshold `40000` (inclusive) $\rightarrow$ free shipping (`0` ct)! |
| **`Q11`** | **`HP-FILM × 31`** | **`38750`** | `1200` / `39950` | **`1500` / `40250`** | **KEY CASE:** Just below new threshold (`38750 < 40000`) $\rightarrow$ `1500` ct shipping! |
| **`Q12`** | **`HP-BOX × 50; HP-TAPE × 10`** | **`15875`** | `1200` / `17075` | **`1500` / `17375`** | **UI Multi-Line Review Case:** `15875 + 1500 = 17375` ct |
| `Q13` | `HP-FILM × 51` | `60562` | `0` / `60562` | **`0` / `60562`** | Remains free (`>= 40000`, `ROUND_HALF_UP` unchanged) |
| `Q14` | `HP-BOX × 53` | `12587` | `1200` / `13787` | **`1500` / `14087`** | Fee `+300` ct (`< 40000`, `ROUND_HALF_UP` `662.5 -> 663` unchanged) |

### Key Review Explanations Required by Session 8 (`Q06`, `Q10`, `Q11`)
1. **`Q06` (`HP-BOX × 200` – Discount Before Shipping Threshold):** List amount is `50000` cents, 10% quantity discount deducts `5000` cents leaving `goods_net_cents = 45000` cents. Under `HP-V1` (`< 50000`), shipping was `1200` cents (`total = 46200`). Under `HP-V2` (`>= 40000`), `45000 >= 40000` qualifies for **free shipping (`0` cents)**, giving `total_cents = 45000`.
2. **`Q10` (`HP-FILM × 32` – Exact Threshold Inclusion):** `32 × 1250 = 40000` cents (`0%` discount). Because the threshold is **inclusive** (*"ab einschließlich 400,00 Euro"*), `40000 >= 40000` yields **`shipping_cents = 0`** and **`total_cents = 40000`** (down from `41200` under `HP-V1`).
3. **`Q11` (`HP-FILM × 31` – Immediately Below Threshold):** `31 × 1250 = 38750` cents (`0%` discount). Since `38750 < 40000`, the new `HP-V2` shipping fee of **`1500` cents** applies, yielding **`total_cents = 40250`** (up from `39950` under `HP-V1`).

---

## 3. Affected Tests, Versioning Strategy & Isolation Guardrails

- **New Version-Correct Test Suite (`tests/test_quotation_s8.py`):**
  - Verifies all 14 cases `Q01`–`Q14` against `expected["HP-V2"]`, verifies all line-level discount/rounding values remain identical to `HP-V1`, verifies all 10 invalid cases `E01`–`E10`, and verifies Web UI + JSON export parity under `HP-V2`.
  - Before `WF-QUOTATION02-S8-CR02` updates `quotation/calculator.py`, `tests/test_quotation_s8.py` fails (**RED**) against `HP-V1`; after the Factory delivers `HP-V2`, it passes (**GREEN**).
- **Historical `HP-V1` Preservation (No Dual-Mode Requirement):**
  - Per Client Brief and Session 8 task sheet, simultaneous V1/V2 runtime switching is **not** required. Historical `HP-V1` code and tests remain permanently verifiable at Git tag **`Q-BASE`** (`5c71731773f218a9cb1ad7d38368117bd2cd49ed`).
  - Legacy `HP-V1` test files (`tests/test_quotation_s6.py`, `tests/test_quotation_s7.py`) must not be misinterpreted as `HP-V2` regressions once `HP-V2` is active; `tests/test_quotation_s8.py` is the binding automated product test suite for `HP-V2`.
- **Strict Separation from `R-02` Experiment & Nordwerk (`B5`):**
  - `R-02` (`calculation_note`, strictly export-only in `build_quotation_export_payload` / `POST /api/quotation/export`, never in `calculate_quotation` / `POST /api/quotation`) runs strictly on an isolated copy of `HP-V1` `Q-BASE` ([`5c71731`](https://github.com/minhnyn/client-02-quotation/commit/5c71731773f218a9cb1ad7d38368117bd2cd49ed)) and is **never** merged into `client-02-quotation` `main`.
  - Independent tests (`tests/test_quotation_s8.py`, `tests/verify_r02_baseline.py`) are human-authored (`felix`) outside the Factory write sandbox (`allowed_write_prefixes: ["quotation/"]`), not agent-generated.
  - [`mfadhilahm/client-01-website`](https://github.com/mfadhilahm/client-01-website) (Nordwerk) remains untouched on frozen Session 5 commit [`84d5baf9fcfebd9b1c4772e63fcd6b92d70fc53f`](https://github.com/mfadhilahm/client-01-website/commit/84d5baf9fcfebd9b1c4772e63fcd6b92d70fc53f) (`10/10` tests passing).

---

## 4. Accountable Humans (`D1`)

| Responsibility | Accountable Human(s) | Factory Role(s) |
| :--- | :--- | :--- |
| **CR-02 Issue, Impact Analysis & Technical Release Gate Approval** | `saad` | `product_owner_requirements` |
| **HP-V2 Regression Suite (`test_quotation_s8.py`) & QA Sign-Off** | `felix` | `qa_test_engineer`, `project_manager` |
| **Dynamic Web UI (`app.py`), Fresh-Checkout & Release Packaging** | `mirko` | `backend_api_engineer` |
| **Central Factory `F-NEW` Intervention & `R-02` Experiment (`L8.3`)** | `muhammad`, `minh` | `agent_engineer`, `software_architect` |
| **T6–T8 Economic & Reuse Balance, Cost Accounting & `evidence/session-08.md`** | `yaw` | `managing_director_customer_lead`, `cost_observability_engineer` |
