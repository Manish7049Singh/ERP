from sqlalchemy import Column, DateTime, ForeignKey, Integer, Numeric, String, func

from app.db.session import Base


class FeePayment(Base):
    __tablename__ = "fee_payments"

    id = Column(Integer, primary_key=True)
    fee_id = Column(Integer, ForeignKey("fees.id"), nullable=False, index=True)
    recorded_by = Column(Integer, ForeignKey("users.id"), nullable=False)
    request_id = Column(String(36), nullable=False, unique=True)
    amount = Column(Numeric(12, 2), nullable=False)
    method = Column(String(16), nullable=False)
    reference = Column(String(120), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
