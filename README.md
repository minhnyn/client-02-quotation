# HansePack Handelsgesellschaft – Quotation Calculator (`client-02-quotation`)

> **Course Notice:**  
> Net amounts – course project, not a binding quotation.

Customer product repository for **Customer Project 02 (HansePack Handelsgesellschaft)**, developed through our existing Software Factory (`agentic_ai_haw_2627`).

---

## 1. Runtime Requirements & Zero Factory Dependency (`HP-AC01`, `HP-AC07`)

- **Python:** Python `>= 3.11` (verified on Python `3.12.10`)
- **Factory / LLM Dependency:** None — all pricing, discount tiers (`0%` / `5%` from `50` / `10%` from `100`), commercial rounding (`Decimal` `ROUND_HALF_UP`), shipping (`HP-V1`), and input validation run deterministically in Python without the Software Factory or any LLM.
- **Dependencies by Component:**
  - **Core Calculation & CLI (`quotation/calculator.py`, `main.py`) + S6 Tests (`tests/test_quotation_s6.py`):** Python standard library only (`decimal`, `json`, `pathlib`, `argparse`, `unittest`) — zero third-party packages required.
  - **Local Web UI & JSON Export (`app.py`) + Full S7 Suite (`tests/test_quotation_s7.py`):** Requires the third-party Python packages declared in [`requirements.txt`](requirements.txt) (`fastapi==0.141.1`, `uvicorn[standard]==0.52.4`, plus `pytest==9.1.1` and `httpx==0.28.1` for API/UI tests).

---

## 2. Independent Fresh-Checkout Setup & Startup (`HP-AC01`, `HP-AC05`, `HP-AC06`, `HP-AC07`)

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
- Displays the visible notice `"Net amounts – course project, not a binding quotation"`.
- Validates all inputs (including invalid quantities, duplicate SKUs, floats, strings, booleans) in Python `quotation.calculator.calculate_quotation`.
- Clears any displayed calculation immediately when an input field is edited, and synchronizes the displayed result with the exact downloaded `hansepack-quotation.json` payload on export so display and downloaded JSON can never diverge.

### 2.3 Standalone CLI Invocation (`main.py`, Standard Library Only)

```powershell
# Case Q01: HP-BOX x 1 (goods_net=250, shipping=1200, total=1450 cents)
python main.py --sku HP-BOX --quantity 1

# Case Q03: HP-BOX x 50 (list=12500, discount=625, goods_net=11875, shipping=1200, total=13075 cents)
python main.py --sku HP-BOX --quantity 50

# Case Q12: multi-line JSON input (goods_net=15875, shipping=1200, total=17075 cents)
python main.py --items-json '[{"sku": "HP-BOX", "quantity": 50}, {"sku": "HP-TAPE", "quantity": 10}]'

# Case E01: quantity 0 (rejected with understandable error, exit code 1)
python main.py --sku HP-BOX --quantity 0
```

---

## 3. Separate Automated Product Tests (`HP-AC01`–`HP-AC07`)

Run the full Session 7 product suite (fixture SHA-256 provenance, zero Factory/LLM imports, all `Q01`–`Q14` under `HP-V1`, all `E01`–`E10`, Web UI, and JSON export consistency):

```powershell
python -m pytest tests/test_quotation_s6.py tests/test_quotation_s7.py -v
```

Or run the standard-library-only Session 6 core tests without installing third-party packages:

```powershell
python -m unittest tests/test_quotation_s6.py -v
```

> **Note on `tests/verify_r02_baseline.py`:** This file is the independent verification test for the isolated Factory experiment **`R-02`** (`calculation_note` in exported JSON). On unmodified `Q-BASE`, `python -m pytest tests/verify_r02_baseline.py -q` is **expected to fail (RED)** because `Q-BASE` does not contain `calculation_note`; it turns **GREEN** only on an isolated checkout where `R-02` has been applied.

---

## 4. Scope & Documentation

- **Session 6 Customer Issue:** [`docs/issue-01-session-06.md`](docs/issue-01-session-06.md) (`HP-S6-001`)
- **Session 7 Customer Issue:** [`docs/issue-02-session-07.md`](docs/issue-02-session-07.md) (`HP-S7-001`)
- **Session 7 Human UI, JSON Export & Fresh-Checkout Review:** [`docs/ui-export-review-s7.md`](docs/ui-export-review-s7.md)
- **Binding Fixtures (Unchanged):**
  - [`data/HansePack_Katalog.json`](data/HansePack_Katalog.json) (`SHA-256: 70f0e1a7389b136828a794c79df130762d7638d9f63b373a7fd43e16607f953a`)
  - [`data/HansePack_Referenzfaelle.json`](data/HansePack_Referenzfaelle.json) (`SHA-256: 7deb994e5debd82019062574ecfb1e445c4bd474e98b33fb532668ae00dc839a`)
