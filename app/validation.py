def validate_invoice(data: dict) -> list[str]:
    errors = []
    for field in ("vendor", "invoice_number", "invoice_date", "total"):
        if not data.get(field): errors.append(f"Missing or unreadable required field: {field}")
    if data.get("total") is not None and data["total"] < 0:
        errors.append("Total cannot be negative")
    for field in ("subtotal", "tax"):
        if data.get(field) is not None and data[field] < 0:
            errors.append(f"{field.capitalize()} cannot be negative")
    subtotal, tax, total = data.get("subtotal"), data.get("tax"), data.get("total")
    if subtotal is not None and tax is not None and total is not None:
        if abs((subtotal + tax) - total) > max(0.02, total * 0.01):
            errors.append("Subtotal + tax does not match total (1% tolerance)")
    if data.get("due_date") and data.get("invoice_date") and data["due_date"] < data["invoice_date"]:
        errors.append("Due date is earlier than invoice date")
    return errors
