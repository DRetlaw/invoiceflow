from datetime import date
from app.validation import validate_invoice

def test_valid_invoice():
    assert validate_invoice({"vendor":"Acme","invoice_number":"A-1","invoice_date":date(2025,1,1),
                             "subtotal":100,"tax":10,"total":110}) == []

def test_missing_required_and_mismatch():
    errors = validate_invoice({"subtotal":100,"tax":10,"total":120})
    assert any("vendor" in e for e in errors)
    assert any("does not match" in e for e in errors)
