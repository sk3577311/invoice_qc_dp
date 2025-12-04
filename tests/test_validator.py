from invoice_qc.validator import validate_batch
def test_validator_on_empty():
    res = validate_batch([])
    assert res["summary"]["total_documents"] == 0
