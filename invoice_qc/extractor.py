# invoice_qc/extractor.py
import re, os
from decimal import Decimal, InvalidOperation
import pdfplumber
from dateutil import parser as dateparser

CURRENCY_CODES = {"EUR","USD","INR","GBP","AED","SGD","AUD","CAD","JPY"}

def extract_text_from_pdf(path: str) -> str:
    pages = []
    with pdfplumber.open(path) as pdf:
        for p in pdf.pages:
            pages.append(p.extract_text() or "")
    return "\n".join(pages)

def parse_amount(s):
    if not s:
        return None
    s = s.strip()
    if s.count(",") and not s.count("."):
        s = s.replace(".", "").replace(",", ".")
    else:
        s = s.replace(",", "")
    s = re.sub(r'[^\d\.\-]', '', s)
    try:
        return float(Decimal(s))
    except Exception:
        return None

def detect_document_type(text: str) -> str:
    if re.search(r'\bBestell', text, re.IGNORECASE):
        return "purchase_order"
    if re.search(r'\b(Rechnung|Rechnungsnummer|Rechnungsnr)\b', text, re.IGNORECASE):
        return "invoice"
    return "unknown"

def find_po_number(text: str):
    m = re.search(r'Bestell(?:ung|nr|nummer)?[^\d\n\r]{0,10}([A-Za-z0-9\-/]+)', text, re.IGNORECASE)
    if m:
        return m.group(1).strip()
    return None

def find_cost_center(text: str):
    m = re.search(r'Kostenstelle[:\s]*([A-Za-z0-9\-]+)', text, re.IGNORECASE)
    return m.group(1).strip() if m else None

def find_gross_total(text: str):
    m = re.search(r'Gesamt(?:wert|betrag|summe)?\s*(?:EUR|€)?\s*([0-9\.,]+)', text, re.IGNORECASE)
    if m:
        return parse_amount(m.group(1))
    nums = re.findall(r'([0-9]{1,3}(?:[.,][0-9]{3})*(?:[.,][0-9]{1,2})?)', text)
    parsed = [parse_amount(n) for n in nums]
    parsed = [p for p in parsed if p is not None]
    return max(parsed) if parsed else None

def find_buyer_name(text: str):
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    for ln in lines[:8]:
        if re.search(r'Seite\s*\d', ln, re.IGNORECASE):
            continue
        if re.search(r'\b(Corporation|GmbH|AG|KG|Ltd|LLC|Inc)\b', ln, re.IGNORECASE):
            return ln
    for ln in lines[:8]:
        if not re.search(r'Seite\s*\d', ln, re.IGNORECASE):
            return ln
    return None

def extract_line_items(text: str):
    items = []
    for ln in text.splitlines():
        if not ln.strip():
            continue
        if len(re.findall(r'\d+', ln)) >= 2:
            qty = None
            unit = None
            unit_price = None
            line_total = None
            m_price = re.search(r'([0-9\.,]+)\s*$', ln)
            if m_price:
                line_total = parse_amount(m_price.group(1))
            m_qty = re.search(r'(\d+)\s*(VE|Stück|Stk|Stk\.|pcs|PC|Pcs)?', ln, re.IGNORECASE)
            if m_qty:
                try:
                    qty = float(m_qty.group(1))
                except:
                    qty = None
                unit = m_qty.group(2) if m_qty.group(2) else None
            desc = re.sub(r'\d+[^\d]*$','', ln).strip()
            desc = re.sub(r'Bestell.*','', desc, flags=re.IGNORECASE)
            if len(desc) < 2:
                desc = ln.strip()
            items.append({
                "description": desc,
                "quantity": qty,
                "unit": unit,
                "unit_price": unit_price,
                "line_total": line_total
            })
    return items

def extract_invoice_from_pdf(path: str):
    text = extract_text_from_pdf(path)
    doc = {}
    doc["document_id"] = os.path.basename(path)
    doc["document_type"] = detect_document_type(text)
    doc["po_number"] = find_po_number(text)
    doc["invoice_number"] = None
    doc["external_reference"] = None
    doc["cost_center"] = find_cost_center(text)
    doc["buyer_name"] = find_buyer_name(text)
    doc["buyer_tax_id"] = None
    doc["buyer_address"] = None
    doc["seller_name"] = None
    doc["seller_tax_id"] = None
    doc["seller_address"] = None
    doc["invoice_date"] = None
    doc["due_date"] = None
    doc["currency"] = "EUR" if re.search(r'\bEUR\b|€', text) else None
    doc["net_total"] = None
    doc["tax_amount"] = None
    doc["gross_total"] = find_gross_total(text)
    doc["payment_terms"] = None
    doc["line_items"] = extract_line_items(text)
    prov = {}
    po_snip = re.search(r'.{0,60}Bestell.{0,60}', text, re.IGNORECASE)
    prov["po_snippet"] = po_snip.group(0) if po_snip else None
    total_snip = re.search(r'.{0,60}Gesamt.{0,60}', text, re.IGNORECASE)
    prov["total_snippet"] = total_snip.group(0) if total_snip else None
    doc["provenance"] = prov
    score_count = 0
    score_total = 4
    if doc["document_type"] != "unknown":
        score_count += 1
    if doc["po_number"]:
        score_count += 1
    if doc["buyer_name"]:
        score_count += 1
    if doc["gross_total"] is not None:
        score_count += 1
    doc["confidence"] = {
        "document_type": 1.0 if doc["document_type"]!="unknown" else 0.0,
        "po_number": 1.0 if doc["po_number"] else 0.0,
        "gross_total": 1.0 if doc["gross_total"] is not None else 0.0,
        "aggregate": round(score_count/score_total, 2)
    }
    return doc

def extract_from_dir(pdf_dir: str):
    out = []
    for fname in sorted(os.listdir(pdf_dir)):
        if fname.lower().endswith(".pdf"):
            path = os.path.join(pdf_dir, fname)
            try:
                out.append(extract_invoice_from_pdf(path))
            except Exception as e:
                out.append({"document_id": fname, "error": str(e)})
    return out
