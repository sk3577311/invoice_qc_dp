# Invoice / Purchase Order QC Service - Sample Submission

This repo contains a hybrid Invoice / Purchase Order extraction and validation service
tuned specifically for the provided sample PDFs (German purchase orders).
It includes:

- `invoice_qc/extractor.py` - PDF -> hybrid JSON extractor (pdfplumber)
- `invoice_qc/validator.py` - validation core (business/completeness/duplication rules)
- `invoice_qc/cli.py` - CLI (extract / validate / full_run) using Typer
- `invoice_qc/api.py` - FastAPI endpoints for validation and extract+validate
- `sample_pdfs/` - provided sample PDFs used for development and tests
- `tests/` - simple pytest tests
- `ai-notes/` - AI usage notes (sanitized)

## Quick start

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
# Extract sample PDFs
python -m invoice_qc.cli extract --pdf-dir sample_pdfs --output extracted.json
# Validate
python -m invoice_qc.cli validate --input extracted.json --report validation_report.json
# Full run
python -m invoice_qc.cli full_run --pdf-dir sample_pdfs --report validation_report.json
# Run API
uvicorn invoice_qc.api:app --reload --port 8000
```

## Schema (hybrid)
Top-level fields include:
- document_id, document_type (purchase_order | invoice | unknown)
- po_number, invoice_number, cost_center
- buyer_name, buyer_tax_id, buyer_address
- seller_name, seller_tax_id, seller_address
- invoice_date, due_date
- currency, net_total, tax_amount, gross_total
- payment_terms
- line_items: [{description, quantity, unit, unit_price, line_total}]
- confidence: {document_type, po_number, gross_total, aggregate}
- provenance: {po_snippet, total_snippet}

## Validation Rules (summary)
- Completeness: require `po_number` or `invoice_number`, `buyer_name`.
- Format: currency should be 3-letter code.
- Business: if net/tax/gross present then net+tax ~= gross.
- Line-item sum ~= gross_total (if line totals exist).
- Duplicate detection by (po_number|invoice_number, buyer_name).

## Assumptions & Limitations
- These PDFs are text-born German POs. For scanned PDFs you must add OCR (Tesseract or cloud).
- Line-item parsing is heuristic and may need vendor-specific tuning.
- Currency detection is basic (searches for EUR/€).

## AI Usage Notes
I used ChatGPT to assist with regex ideation and scaffolding. I validated and hardened patterns manually
after testing on the sample PDFs. An example correction: replaced a greedy invoice-regex with label-aware match.

## Testing
Run:
```
pytest -q
```

## Video walkthrough (suggested)
Record 10–12 minutes showing:
- repo structure
- run `full_run` on sample PDFs
- open `extracted.json` and `validation_report.json`
- show API call to /extract-and-validate-pdfs
- discuss limitations and next steps
