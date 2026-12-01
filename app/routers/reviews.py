from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import Attempt, Review, Test, User, utcnow
from ..schemas import ReviewCreate, ReviewRead
from ..security import get_current_user, require_admin
from ..utils import get_or_404

router = APIRouter(prefix="/api", tags=["reviews"])


def _my_review(db: Session, user: User, test_id: int):
    return db.query(Review).filter(Review.user_id == user.id, Review.test_id == test_id).first()


@router.get("/tests/{test_id}/reviews", response_model=list[ReviewRead])
def list_reviews(test_id: int, db: Session = Depends(get_db)):
    get_or_404(db, Test, test_id)
    return db.query(Review).filter(Review.test_id == test_id).order_by(Review.updated_at.desc()).limit(50).all()


@router.put("/tests/{test_id}/review", response_model=ReviewRead)
def put_review(test_id: int, data: ReviewCreate, user: User = Depends(get_current_user),
               db: Session = Depends(get_db)):
    """Создаёт отзыв или заменяет прежний. Оценить тест можно после завершённой попытки."""
    get_or_404(db, Test, test_id)
    finished = (db.query(Attempt)
                .filter(Attempt.user_id == user.id, Attempt.test_id == test_id, Attempt.finished_at.is_not(None))
                .first())
    if finished is None:
        raise HTTPException(403, "Оценить тест можно после прохождения хотя бы одной попытки")

    review = _my_review(db, user, test_id)
    if review is None:
        review = Review(user_id=user.id, test_id=test_id)
        db.add(review)
    review.rating = data.rating
    review.comment = data.comment.strip()
    review.updated_at = utcnow()
    db.commit()
    db.refresh(review)
    return review


@router.delete("/tests/{test_id}/review", status_code=204)
def delete_my_review(test_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    review = _my_review(db, user, test_id)
    if review is None:
        raise HTTPException(404, "У вас нет отзыва на этот тест")
    db.delete(review)
    db.commit()


@router.delete("/reviews/{review_id}", status_code=204, dependencies=[Depends(require_admin)])
def delete_review(review_id: int, db: Session = Depends(get_db)):
    db.delete(get_or_404(db, Review, review_id))
    db.commit()