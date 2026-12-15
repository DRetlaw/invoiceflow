from datetime import date
from pydantic import BaseModel, ConfigDict
from typing import Optional

class InvoiceUpdate(BaseModel):
    vendor: Optional[str] = None
    invoice_number: Optional[str] = None
    invoice_date: Optional[date] = None
    due_date: Optional[date] = None
    subtotal: Optional[float] = None
    tax: Optional[float] = None
    total: Optional[float] = None
    currency: Optional[str] = None
    review_status: Optional[str] = None

class InvoiceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    filename: str
    vendor: Optional[str]
    invoice_number: Optional[str]
    invoice_date: Optional[date]
    due_date: Optional[date]
    subtotal: Optional[float]
    tax: Optional[float]
    total: Optional[float]
    currency: str
    validation_errors: str
    duplicate: bool
    review_status: str
