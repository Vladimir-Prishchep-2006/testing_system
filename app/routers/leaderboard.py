from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import Attempt, Test, User
from ..schemas import OverallLeaderRow, TestLeaderRow
from ..utils import get_or_404

router = APIRouter(prefix="/api", tags=["leaderboard"])


def _finished(db: Session):
    """Завершённые попытки студентов (администраторы в рейтинге не участвуют)."""
    return (db.query(Attempt, User)
            .join(User, Attempt.user_id == User.id)
            .filter(Attempt.percent.is_not(None), User.role == "student"))


@router.get("/tests/{test_id}/leaderboard", response_model=list[TestLeaderRow])
def test_leaderboard(test_id: int, limit: int = Query(10, ge=1, le=50), db: Session = Depends(get_db)):
    get_or_404(db, Test, test_id)
    best = {}  # id пользователя -> (ключ сортировки, строка рейтинга)
    for attempt, user in _finished(db).filter(Attempt.test_id == test_id):
        seconds = int((attempt.finished_at - attempt.started_at).total_seconds())
        key = (-attempt.percent, seconds)  # лучше: больше процентов, при равенстве быстрее
        if user.id not in best or key < best[user.id][0]:
            best[user.id] = (key, {"username": user.username, "percent": attempt.percent,
                                   "grade": attempt.grade, "seconds": seconds})
    rows = [row for _, row in sorted(best.values(), key=lambda item: item[0])][:limit]
    return [{"rank": i, **row} for i, row in enumerate(rows, start=1)]


@router.get("/leaderboard", response_model=list[OverallLeaderRow])
def overall_leaderboard(limit: int = Query(10, ge=1, le=50), db: Session = Depends(get_db)):
    best = {}   # (id пользователя, id теста) -> лучшая попытка
    names = {}  # id пользователя -> имя
    for attempt, user in _finished(db):
        names[user.id] = user.username
        key = (user.id, attempt.test_id)
        if key not in best or attempt.percent > best[key].percent:
            best[key] = attempt

    totals = {}  # id пользователя -> очки, число тестов, число сданных
    for (user_id, _), attempt in best.items():
        row = totals.setdefault(user_id, {"points": 0.0, "tests": 0, "passed": 0})
        row["points"] += attempt.percent
        row["tests"] += 1
        row["passed"] += bool(attempt.passed)

    rows = sorted(
        ({"username": names[uid], "points": round(t["points"], 1), "tests": t["tests"], "passed": t["passed"]}
         for uid, t in totals.items()),
        key=lambda r: (-r["points"], -r["passed"], r["username"]),
    )[:limit]
    return [{"rank": i, **row} for i, row in enumerate(rows, start=1)]