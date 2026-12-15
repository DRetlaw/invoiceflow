import os, hashlib, io
from fastapi import FastAPI, UploadFile, File, HTTPException, Depends
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
import pandas as pd
from .database import Base, engine, SessionLocal, Invoice
from .extraction import extract_text, extract_invoice_fields
from .validation import validate_invoice
from .schemas import InvoiceUpdate, InvoiceOut

Base.metadata.create_all(bind=engine)
app = FastAPI(title="InvoiceFlow API", version="0.1.0", description="Invoice extraction, validation, duplicate detection and exports.")
MAX_BYTES = int(os.getenv("MAX_UPLOAD_MB", "15")) * 1024 * 1024
ALLOWED = {".pdf", ".png", ".jpg", ".jpeg"}

def get_db():
    db = SessionLocal()
    try: yield db
    finally: db.close()

def serialize(row):
    return {c.name: getattr(row, c.name) for c in Invoice.__table__.columns}

@app.get("/health")
def health():
    return {"status": "ok"}

@app.post("/invoices", response_model=InvoiceOut)
async def upload_invoice(file: UploadFile = File(...), db: Session = Depends(get_db)):
    suffix = os.path.splitext(file.filename or "")[1].lower()
    if suffix not in ALLOWED: raise HTTPException(400, "Only PDF, PNG, JPG and JPEG files are supported")
    content = await file.read()
    if not content: raise HTTPException(400, "Uploaded file is empty")
    if len(content) > MAX_BYTES: raise HTTPException(413, f"File exceeds {MAX_BYTES // (1024*1024)} MB limit")
    digest = hashlib.sha256(content).hexdigest()
    text = extract_text(file.filename, content)
    fields = extract_invoice_fields(text)
    errors = validate_invoice(fields)
    duplicate = db.query(Invoice).filter(Invoice.file_sha256 == digest).first() is not None
    if fields.get("vendor") and fields.get("invoice_number"):
        duplicate = duplicate or db.query(Invoice).filter(
            Invoice.vendor.ilike(fields["vendor"]), Invoice.invoice_number.ilike(fields["invoice_number"])
        ).first() is not None
    row = Invoice(filename=file.filename, file_sha256=digest, **{k:v for k,v in fields.items() if k != "raw_text"},
                   raw_text=text, validation_errors="; ".join(errors), duplicate=duplicate,
                   review_status="duplicate" if duplicate else "needs_review")
    db.add(row); db.commit(); db.refresh(row)
    return row

@app.get("/invoices", response_model=list[InvoiceOut])
def list_invoices(status: str | None = None, db: Session = Depends(get_db)):
    query = db.query(Invoice)
    if status: query = query.filter(Invoice.review_status == status)
    return query.order_by(Invoice.created_at.desc()).all()

@app.get("/invoices/{invoice_id}", response_model=InvoiceOut)
def get_invoice(invoice_id: int, db: Session = Depends(get_db)):
    row = db.get(Invoice, invoice_id)
    if not row: raise HTTPException(404, "Invoice not found")
    return row

@app.patch("/invoices/{invoice_id}", response_model=InvoiceOut)
def update_invoice(invoice_id: int, update: InvoiceUpdate, db: Session = Depends(get_db)):
    row = db.get(Invoice, invoice_id)
    if not row: raise HTTPException(404, "Invoice not found")
    changes = update.model_dump(exclude_unset=True)
    for key, value in changes.items():
        if key == "review_status" and value not in {"needs_review", "approved", "rejected", "duplicate"}:
            raise HTTPException(400, "Invalid review_status")
        setattr(row, key, value)
    current = {k: getattr(row, k) for k in ("vendor","invoice_number","invoice_date","due_date","subtotal","tax","total")}
    row.validation_errors = "; ".join(validate_invoice(current))
    if row.validation_errors and row.review_status == "approved":
        row.review_status = "needs_review"
    db.commit(); db.refresh(row)
    return row

@app.delete("/invoices/{invoice_id}")
def delete_invoice(invoice_id: int, db: Session = Depends(get_db)):
    row = db.get(Invoice, invoice_id)
    if not row: raise HTTPException(404, "Invoice not found")
    db.delete(row); db.commit()
    return {"deleted": invoice_id}

def export_frame(db):
    rows = db.query(Invoice).order_by(Invoice.id).all()
    cols = ["id","filename","vendor","invoice_number","invoice_date","due_date","subtotal","tax","total","currency","duplicate","review_status","validation_errors"]
    return pd.DataFrame([{c: getattr(r,c) for c in cols} for r in rows], columns=cols)

@app.get("/exports/invoices.csv")
def export_csv(db: Session = Depends(get_db)):
    frame = export_frame(db); stream = io.StringIO(); frame.to_csv(stream, index=False)
    return StreamingResponse(iter([stream.getvalue()]), media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=invoices.csv"})

@app.get("/exports/invoices.xlsx")
def export_xlsx(db: Session = Depends(get_db)):
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        export_frame(db).to_excel(writer, index=False, sheet_name="Invoices")
    output.seek(0)
    return StreamingResponse(output, media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": "attachment; filename=invoices.xlsx"})
