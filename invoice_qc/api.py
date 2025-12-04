# invoice_qc/api.py
from fastapi import FastAPI, UploadFile, File
from typing import List
from invoice_qc.validator import validate_batch
from invoice_qc.extractor import extract_invoice_from_pdf
import tempfile, os

app = FastAPI(title="Invoice QC API")

@app.get("/health")
def health():
    return {"status": "ok"}

@app.post("/validate-json")
def validate_json(payload: List[dict]):
    return validate_batch(payload)

@app.post("/extract-and-validate-pdfs")
async def extract_and_validate_pdfs(files: List[UploadFile] = File(...)):
    invoices = []
    for f in files:
        suffix = ".pdf"
        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
            content = await f.read()
            tmp.write(content)
            tmp.flush()
            inv = extract_invoice_from_pdf(tmp.name)
            invoices.append(inv)
        try:
            os.unlink(tmp.name)
        except:
            pass
    return validate_batch(invoices)
