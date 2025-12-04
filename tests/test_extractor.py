from invoice_qc.extractor import extract_from_dir
import os
def test_extract_samples():
    cur = os.path.join(os.path.dirname(__file__), "../sample_pdfs")
    cur = os.path.abspath(cur)
    out = extract_from_dir(cur)
    assert isinstance(out, list)
    assert len(out) >= 1
    for d in out:
        assert "document_type" in d
