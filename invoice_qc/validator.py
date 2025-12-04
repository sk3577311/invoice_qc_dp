# invoice_qc/validator.py
from typing import List, Dict, Any
from collections import Counter, defaultdict

TOLERANCE_RATIO = 0.01

def approx_equal(a, b, abs_tol=0.01):
    if a is None or b is None:
        return False
    tol = max(abs_tol, abs(a) * TOLERANCE_RATIO)
    return abs(a - b) <= tol

def validate_invoice(inv: Dict[str, Any]) -> Dict[str, Any]:
    errors = []
    warnings = []
    if not inv.get("po_number") and not inv.get("invoice_number"):
        errors.append("missing_identifier: po_or_invoice_number")
    if not inv.get("buyer_name"):
        errors.append("missing_field: buyer_name")
    if not inv.get("gross_total"):
        warnings.append("missing_field: gross_total")
    cur = inv.get("currency")
    if cur and (not isinstance(cur, str) or len(cur.strip())!=3):
        warnings.append("invalid_format: currency")
    net = inv.get("net_total")
    tax = inv.get("tax_amount")
    gross = inv.get("gross_total")
    if net is not None and tax is not None and gross is not None:
        if not approx_equal(net + tax, gross):
            errors.append("business_rule_failed: totals_mismatch")
    items = inv.get("line_items") or []
    line_sum = 0.0
    counted = 0
    for it in items:
        lt = it.get("line_total")
        if isinstance(lt, (int, float)):
            line_sum += lt
            counted += 1
    if counted>0 and gross is not None:
        if not approx_equal(line_sum, gross):
            warnings.append("business_rule_warning: lineitems_net_mismatch")
    if isinstance(gross, (int,float)) and gross < 0:
        errors.append("anomaly_negative_total")
    is_valid = len(errors)==0
    return {
        "document_id": inv.get("document_id"),
        "is_valid": is_valid,
        "errors": errors,
        "warnings": warnings,
        "confidence": inv.get("confidence", {})
    }

def aggregate(results: List[Dict[str, Any]]) -> Dict[str, Any]:
    total = len(results)
    valid = sum(1 for r in results if r.get("is_valid"))
    invalid = total - valid
    ec = Counter()
    wc = Counter()
    for r in results:
        for e in r.get("errors", []):
            ec[e]+=1
        for w in r.get("warnings", []):
            wc[w]+=1
    return {
        "total_documents": total,
        "valid_documents": valid,
        "invalid_documents": invalid,
        "error_counts": dict(ec),
        "warning_counts": dict(wc)
    }

def validate_batch(invoices: List[Dict[str, Any]]) -> Dict[str, Any]:
    per = []
    seen = {}
    for inv in invoices:
        key = (inv.get("po_number") or inv.get("invoice_number"), inv.get("buyer_name"))
        seen.setdefault(key, []).append(inv.get("document_id"))
    for inv in invoices:
        res = validate_invoice(inv)
        key = (inv.get("po_number") or inv.get("invoice_number"), inv.get("buyer_name"))
        if key[0] and len(seen.get(key, []))>1:
            res["warnings"].append("anomaly_duplicate_document")
            res["is_valid"] = False
        per.append(res)
    summary = aggregate(per)
    return {"per_document": per, "summary": summary}
