# HansePack Handelsgesellschaft – Quotation Calculator (`client-02-quotation`, `HP-V2`)

> **Course Notice:**  
> Net amounts – course project, not a binding quotation.

Customer product repository for **Customer Project 02 (HansePack Handelsgesellschaft)**, developed and updated (`CR-02` $\rightarrow$ **`HP-V2`**) through our existing Software Factory (`agentic_ai_haw_2627`).

---

## 1. Active Business Rules (`HP-V2`) & Runtime Requirements (`HP-AC01`, `HP-AC08`, `HP-AC09`)

- **Rule Version:** **`HP-V2`** *(delivered in Session 8 via `CR-02`; historical `HP-V1` release candidate remains accessible at Git tag `Q-BASE` / `5c71731`)*
  - **Catalogue (`data/HansePack_Katalog.json`, unchanged):** `HP-BOX` (`250` ct), `HP-TAPE` (`400` ct), `HP-FILM` (`1250` ct)
  - **Discounts & Rounding (unchanged):** `1–49` (`0%`), `50–99` (`5%`), `>= 100` (`10%`) on the full line list amount; commercial `Decimal` `ROUND_HALF_UP`
  - **Shipping (`HP-V2`):** **`1500` ct (`15.00 EUR`)** when `goods_net_cents < 40000` (`400.00 EUR`, evaluated after discount), **`0` ct (free)** from `40000` ct inclusive
  - **Validation (unchanged):** 1–3 unique SKUs, integer quantities `1..10000`, validated deterministically in Python (`E01`–`E10`)
- **Python:** Python `>= 3.11` (verified on Python `3.12.10`)
- **Factory / LLM Dependency:** None — runs deterministically in Python without the Software Factory or any LLM.
- **Dependencies by Component:**
  - **Core Calculation & CLI (`quotation/calculator.py`, `main.py`):** Python standard library only (`decimal`, `json`, `pathlib`, `argparse`).
  - **Local Web UI & JSON Export (`app.py`) + Full `HP-V2` Test Suite (`tests/test_quotation_s8.py`):** Packages declared in [`requirements.txt`](requirements.txt) (`fastapi==0.141.1`, `uvicorn[standard]==0.52.4`, `pytest==9.1.1`, `httpx==0.28.1`).

---

## 2. Independent Fresh-Checkout Setup & Startup (`HP-AC01`, `HP-AC05`, `HP-AC06`, `HP-AC09`)

### 2.1 Install Dependencies for Web UI & Full Test Suite

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### 2.2 Start the Local Web UI & JSON Export Service (`app.py`)

```powershell
python app.py
```

Open `http://127.0.0.1:8000/` in a browser:
- Dynamically displays **`Rule Version: HP-V2`** and the visible notice `"Net amounts – course project, not a binding quotation"`.
- Validates all inputs (including invalid quantities, duplicate SKUs, floats, strings, booleans) in Python `quotation.calculator.calculate_quotation`.
- Clears stale displayed totals immediately on input edit (`markInputsModified()`) and synchronizes display & downloaded `hansepack-quotation.json` on export (`renderQuotationResult(exportedData)`).

### 2.3 Standalone CLI Invocation (`main.py`, Standard Library Only)

```powershell
# Case Q06: HP-BOX x 200 (list=50000, 10% discount -> goods_net=45000 >= 40000 -> shipping=0, total=45000 ct)
python main.py --sku HP-BOX --quantity 200

# Case Q10: HP-FILM x 32 (goods_net=40000 == 40000 inclusive -> shipping=0, total=40000 ct)
python main.py --sku HP-FILM --quantity 32

# Case Q11: HP-FILM x 31 (goods_net=38750 < 40000 -> shipping=1500, total=40250 ct)
python main.py --sku HP-FILM --quantity 31

# Case Q12: multi-line JSON input (goods_net=15875, shipping=1500, total=17375 ct under HP-V2)
python main.py --items-json '[{"sku": "HP-BOX", "quantity": 50}, {"sku": "HP-TAPE", "quantity": 10}]'

# Case E01: quantity 0 (rejected with understandable error, exit code 1)
python main.py --sku HP-BOX --quantity 0
```

---

## 3. Separate Automated Product Tests (`HP-AC01`–`HP-AC09`)

Run the binding Session 8 **`HP-V2`** business, regression, validation, Web UI, JSON export, and CLI test suite:

```powershell
# Full product test suite (all tests pass against active HP-V2 rules)
python -m pytest -v

# Or specifically the Session 8 HP-V2 acceptance & regression suite
python -m pytest tests/test_quotation_s8.py -v
```

> **Note on Historical `HP-V1` & `R-02` Tests:**
> - Historical `HP-V1` behavior and tests remain permanently verifiable at Git tag `Q-BASE` (`git checkout Q-BASE`). On `main` (`HP-V2`), `tests/test_quotation_s6.py` and `tests/test_quotation_s7.py` read expectations dynamically via `expected[RULE_VERSION]` from `data/HansePack_Referenzfaelle.json`, so running bare `python -m pytest` or `python -m unittest discover` passes 100% cleanly.
> - `tests/verify_r02_baseline.py` is the isolated Factory experiment check for `R-02` (`calculation_note`, run only on isolated copies of `Q-BASE`, never merged into the customer release).

---

## 4. Scope, Release Handover & Acceptance Status

- **Release Tag (`HP-V2`):** `v1.1.0-hp-v2` (Technical Team Gate: **`approved`**; External Customer Acceptance: **`pending_customer_acceptance`**)
- **Customer Issues & Handover Documentation:**
  - Session 6: [`docs/issue-01-session-06.md`](docs/issue-01-session-06.md) (`HP-S6-001`)
  - Session 7: [`docs/issue-02-session-07.md`](docs/issue-02-session-07.md) (`HP-S7-001`, `Q-BASE`) · [`docs/ui-export-review-s7.md`](docs/ui-export-review-s7.md)
  - Session 8: [`docs/issue-03-session-08-cr02.md`](docs/issue-03-session-08-cr02.md) (`HP-S8-CR02`, `HP-V2`) · [`docs/release-s8-handover.md`](docs/release-s8-handover.md)
- **Binding Fixtures (Unchanged):**
  - [`data/HansePack_Katalog.json`](data/HansePack_Katalog.json) (`SHA-256: 70f0e1a7389b136828a794c79df130762d7638d9f63b373a7fd43e16607f953a`)
  - [`data/HansePack_Referenzfaelle.json`](data/HansePack_Referenzfaelle.json) (`SHA-256: 7deb994e5debd82019062574ecfb1e445c4bd474e98b33fb532668ae00dc839a`)
