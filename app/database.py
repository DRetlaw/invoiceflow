import os
from sqlalchemy import create_engine, String, Float, Date, DateTime, Text, Boolean, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker
#from datetime import datetime
from datetime import datetime, date

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./invoiceflow.db")
connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(DATABASE_URL, connect_args=connect_args, future=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)

class Base(DeclarativeBase):
    pass

class Invoice(Base):
    __tablename__ = "invoices"
    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    filename: Mapped[str] = mapped_column(String(255))
    file_sha256: Mapped[str] = mapped_column(String(64), index=True)
    vendor: Mapped[str | None] = mapped_column(String(255), nullable=True)
    invoice_number: Mapped[str | None] = mapped_column(String(100), nullable=True)
    #invoice_date: Mapped[datetime.date | None] = mapped_column(Date, nullable=True)
    #due_date: Mapped[datetime.date | None] = mapped_column(Date, nullable=True)
    invoice_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    due_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    subtotal: Mapped[float | None] = mapped_column(Float, nullable=True)
    tax: Mapped[float | None] = mapped_column(Float, nullable=True)
    total: Mapped[float | None] = mapped_column(Float, nullable=True)
    currency: Mapped[str] = mapped_column(String(3), default="USD")
    raw_text: Mapped[str] = mapped_column(Text, default="")
    validation_errors: Mapped[str] = mapped_column(Text, default="")
    duplicate: Mapped[bool] = mapped_column(Boolean, default=False)
    review_status: Mapped[str] = mapped_column(String(20), default="needs_review")
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
