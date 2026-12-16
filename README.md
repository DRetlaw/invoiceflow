Frontend - http://localhost:8501/
Backend - http://127.0.0.1:8000/health


# InvoiceFlow

A practical invoice-processing prototype for small businesses. InvoiceFlow accepts PDF, PNG, and JPEG invoices; extracts invoice fields; validates them; flags duplicates; supports human review; and exports records to CSV or Excel.

## Architecture

- **FastAPI** REST API (`app/api.py`)
- **SQLite** persistence by default (`invoiceflow.db`, configurable with `DATABASE_URL`)
- **PyMuPDF + Tesseract** extraction: native PDF text first, OCR fallback for scanned PDFs and images
- **Streamlit** review dashboard (`app/dashboard.py`)
- **Pandas / OpenPyXL** CSV and Excel export
- **Pytest** tests

This is an MVP, not an accounting system. Extraction is heuristic and should always be reviewed before posting payments or accounting entries.

## Quick start

### 1. Requirements

- Python 3.10+
- Tesseract OCR installed and available on PATH (optional for text-based PDFs; required for scanned documents/images)
  - macOS: `brew install tesseract`
  - Ubuntu/Debian: `sudo apt-get install tesseract-ocr`
  - Windows: install the Tesseract OCR package and add its install directory to PATH.

### 2. Install

```bash
python -m venv .venv
# Windows: .venv\\Scripts\\activate
source .venv/bin/activate
pip install -r requirements.txt
```

### 3. Run the API

```bash
uvicorn app.api:app --reload
```

Open http://127.0.0.1:8000/docs for interactive API documentation.

### 4. Run the dashboard

In another terminal:

```bash
streamlit run app/dashboard.py
```

The dashboard defaults to `http://127.0.0.1:8000`. Set `INVOICEFLOW_API_URL` to change it.

### 5. Try the sample invoices

Upload the PDFs in `sample_dataset/` through the dashboard or:

```bash
curl -F "file=@sample_dataset/sample_invoice_acme.pdf" http://127.0.0.1:8000/invoices
```

## REST API

| Method | Endpoint | Purpose |
|---|---|---|
| `POST` | `/invoices` | Upload and process a PDF/image |
| `GET` | `/invoices` | List invoices; optional `status` filter |
| `GET` | `/invoices/{id}` | Retrieve one invoice |
| `PATCH` | `/invoices/{id}` | Correct extracted fields / review status |
| `DELETE` | `/invoices/{id}` | Delete a record |
| `GET` | `/exports/invoices.csv` | Download CSV |
| `GET` | `/exports/invoices.xlsx` | Download Excel |
| `GET` | `/health` | Health check |

Supported upload types: PDF, PNG, JPG, JPEG. Upload size limit: 15 MB.

### Example correction

```bash
curl -X PATCH http://127.0.0.1:8000/invoices/1 \
  -H "Content-Type: application/json" \
  -d '{"vendor":"Acme Supplies","invoice_number":"AC-1001","review_status":"approved"}'
```

## Extraction and validation

The extractor looks for common labels and formats for:
- vendor, invoice number, invoice date, due date
- subtotal, tax, total, currency

It first reads embedded PDF text. If the PDF has no usable text, it renders pages and runs Tesseract OCR. Images are OCR'd directly. Field confidence is intentionally simple: it reflects whether a pattern was found, not a calibrated probability.

Validation checks required fields, date parsing, non-negative totals, and arithmetic consistency when subtotal/tax are available. Duplicate detection checks both file SHA-256 and vendor + invoice number.

## Evaluation

Run:

```bash
pytest -q
python scripts/evaluate.py
```

The evaluation script compares extraction output with the labelled examples in `sample_dataset/ground_truth.json` and reports exact-match accuracy for vendor, invoice number, date, and total. It is a tiny smoke-test dataset, not a statistically meaningful benchmark.

## Configuration

- `DATABASE_URL`: defaults to `sqlite:///./invoiceflow.db`
- `INVOICEFLOW_API_URL`: dashboard API base URL
- `MAX_UPLOAD_MB`: defaults to 15

For PostgreSQL, install `psycopg[binary]` and set e.g. `DATABASE_URL=postgresql+psycopg://user:password@localhost/invoiceflow`.

## Repository layout

```text
app/
  api.py             FastAPI routes
  database.py        SQLAlchemy setup and model
  extraction.py      PDF/text/OCR extraction
  validation.py      Field and arithmetic validation
  dashboard.py       Streamlit human-review UI
  schemas.py         API schemas
scripts/evaluate.py  Labelled-sample evaluation
tests/               Unit and API tests
sample_dataset/      Synthetic sample invoices + labels
```

## Production hardening backlog

Add authentication/tenant isolation, malware scanning, encrypted object storage, audit history, retention controls, currency-aware tax rules, supplier-specific templates, robust line-item extraction, calibrated confidence, async processing/queues, observability, and human approval controls. Do not use this prototype as the sole control for payment authorization.

http://127.0.0.1:8000/health

Go through the file and make changes if required.