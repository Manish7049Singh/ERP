from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.deps import check_student_access, student_profile
from app.core.permissions import require_roles
from app.db.session import get_db
from app.models.fees import Fee
from app.models.fee_payment import FeePayment
from app.models.student import Student
from app.schemas.common import paginated_response
from app.schemas.fees import FeePaymentCreate, FeesCreate

router = APIRouter()


@router.post("/create")
def create_fees(
    fees: FeesCreate,
    db: Session = Depends(get_db),
    _user=Depends(require_roles(["admin", "accountant"]))
):

    if not db.get(Student, fees.student_id):
        raise HTTPException(status_code=404, detail="Student not found")
    new_fees = Fee(
        student_id=fees.student_id,
        total_amount=fees.total_amount,
        paid_amount=fees.paid_amount,
        balance_amount=fees.balance_amount,
        status=fees.status
    )

    db.add(new_fees)

    db.commit()
    db.refresh(new_fees)

    return new_fees


@router.post("/")
def create_fees_rest(
    fees: FeesCreate,
    db: Session = Depends(get_db),
    _user=Depends(require_roles(["admin", "accountant"]))
):
    return create_fees(fees=fees, db=db)


@router.post("/collect")
def collect_fees(
    fees: FeesCreate,
    db: Session = Depends(get_db),
    _user=Depends(require_roles(["admin", "accountant"]))
):
    return create_fees(fees=fees, db=db)


@router.get("/")
def get_fees(
    skip: int = Query(0, ge=0),
    limit: int = Query(10, ge=1, le=250),
    student_id: int | None = None,
    status: str | None = None,
    db: Session = Depends(get_db),
    _user=Depends(require_roles(["admin", "accountant", "student"]))
):
    query = db.query(Fee)
    if _user.role == "student":
        query = query.filter(Fee.student_id == student_profile(db, _user).id)
    if student_id is not None:
        query = query.filter(Fee.student_id == student_id)
    if status:
        query = query.filter(Fee.status == status)

    total = query.count()
    fees = query.order_by(Fee.id.desc()).offset(skip).limit(limit).all()
    return paginated_response(fees, total, skip, limit)


@router.get("/student/{student_id}")
def get_fees_by_student(
    student_id: int,
    db: Session = Depends(get_db),
    _user=Depends(require_roles(["admin", "accountant", "student"]))
):
    check_student_access(db, _user, student_id)
    return db.query(Fee).filter(Fee.student_id == student_id).all()


@router.get("/payments")
def payment_history(
    skip: int = Query(0, ge=0), limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db), _user=Depends(require_roles(["admin", "accountant"])),
):
    query = db.query(FeePayment, Student.name).join(Fee, FeePayment.fee_id == Fee.id).join(Student)
    rows = query.order_by(FeePayment.id.desc()).offset(skip).limit(limit).all()
    return paginated_response([
        {"id": item.id, "fee_id": item.fee_id, "student_name": name, "amount": item.amount,
         "method": item.method, "reference": item.reference, "created_at": item.created_at}
        for item, name in rows
    ], query.count(), skip, limit)


@router.get("/payments/{payment_id}")
def payment_receipt(
    payment_id: int, db: Session = Depends(get_db),
    _user=Depends(require_roles(["admin", "accountant"])),
):
    row = db.query(FeePayment, Student.name).join(
        Fee, FeePayment.fee_id == Fee.id,
    ).join(Student).filter(FeePayment.id == payment_id).first()
    if not row:
        raise HTTPException(status_code=404, detail="Payment receipt not found")
    payment, name = row
    return {"id": payment.id, "fee_id": payment.fee_id, "student_name": name, "amount": payment.amount,
            "method": payment.method, "reference": payment.reference, "created_at": payment.created_at}


@router.post("/{fee_id}/payments", status_code=201)
def record_payment(
    fee_id: int, payload: FeePaymentCreate, db: Session = Depends(get_db),
    user=Depends(require_roles(["admin", "accountant"])),
):
    request_id = str(payload.request_id)

    def previous_payment():
        entry = db.query(FeePayment).filter(FeePayment.request_id == request_id).first()
        if entry and (
            entry.fee_id != fee_id or entry.recorded_by != user.id or entry.amount != payload.amount
            or entry.method != payload.method or entry.reference != payload.reference
        ):
            raise HTTPException(status_code=409, detail="Payment request ID was already used for a different payment")
        return entry

    existing = previous_payment()
    if existing:
        return existing

    fee = db.get(Fee, fee_id)
    if not fee:
        raise HTTPException(status_code=404, detail="Fee record not found")
    total = Decimal(str(fee.total_amount))
    paid = Decimal(str(fee.paid_amount))
    if payload.amount > total - paid:
        existing = previous_payment()
        if existing:
            return existing
        raise HTTPException(status_code=422, detail="Payment is greater than the outstanding balance")
    updated = paid + payload.amount
    changed = db.query(Fee).filter(
        Fee.id == fee_id, Fee.paid_amount == fee.paid_amount, Fee.total_amount == fee.total_amount,
    ).update({
        Fee.paid_amount: float(updated),
        Fee.balance_amount: float(total - updated),
        Fee.status: "paid" if updated == total else "partial",
    }, synchronize_session=False)
    if not changed:
        existing = previous_payment()
        if existing:
            return existing
        raise HTTPException(status_code=409, detail="Fee changed while recording payment. Refresh and try again.")
    entry = FeePayment(
        fee_id=fee_id, recorded_by=user.id, request_id=request_id,
        **payload.model_dump(exclude={"request_id"}),
    )
    db.add(entry)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        existing = previous_payment()
        if existing:
            return existing
        raise
    db.refresh(entry)
    return entry


@router.get("/{fee_id}")
def get_fee_by_id(
    fee_id: int,
    db: Session = Depends(get_db),
    _user=Depends(require_roles(["admin", "accountant", "student"]))
):
    fee = db.query(Fee).filter(Fee.id == fee_id).first()
    if not fee:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Fee record not found")
    check_student_access(db, _user, fee.student_id)
    return fee


@router.put("/{fee_id}")
def update_fee(
    fee_id: int,
    fees: FeesCreate,
    db: Session = Depends(get_db),
    _user=Depends(require_roles(["admin", "accountant"]))
):
    fee = db.query(Fee).filter(Fee.id == fee_id).with_for_update().first()
    if not fee:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Fee record not found")

    if not db.get(Student, fees.student_id):
        raise HTTPException(status_code=404, detail="Student not found")
    if db.query(FeePayment.id).filter(FeePayment.fee_id == fee.id).first() and (
        fee.student_id != fees.student_id or Decimal(str(fee.paid_amount)) != fees.paid_amount
    ):
        raise HTTPException(status_code=409, detail="Student and paid amount cannot change once payments are recorded")
    fee.student_id = fees.student_id
    fee.total_amount = fees.total_amount
    fee.paid_amount = fees.paid_amount
    fee.balance_amount = fees.balance_amount
    fee.status = fees.status
    db.commit()
    db.refresh(fee)
    return fee


@router.delete("/{fee_id}")
def delete_fee(
    fee_id: int,
    db: Session = Depends(get_db),
    _user=Depends(require_roles(["admin", "accountant"]))
):
    fee = db.query(Fee).filter(Fee.id == fee_id).with_for_update().first()
    if not fee:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Fee record not found")

    if db.query(FeePayment.id).filter(FeePayment.fee_id == fee.id).first():
        raise HTTPException(status_code=409, detail="Fee records with payments cannot be deleted")
    db.delete(fee)
    db.commit()
    return {"success": True}