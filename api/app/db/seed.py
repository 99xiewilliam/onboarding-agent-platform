from sqlalchemy.orm import Session

from app.core.security import get_password_hash
from app.db.models import Role, User


def seed_default_users(db: Session) -> None:
    admin = db.query(User).filter(User.username == "admin").first()
    if not admin:
        db.add(
            User(
                username="admin",
                full_name="Platform Admin",
                role=Role.ADMIN.value,
                language="zh",
                password_hash=get_password_hash("admin123"),
                organization_id=1,
            )
        )

    learner = db.query(User).filter(User.username == "learner").first()
    if not learner:
        db.add(
            User(
                username="learner",
                full_name="New Hire",
                role=Role.LEARNER.value,
                language="zh",
                password_hash=get_password_hash("learner123"),
                organization_id=1,
            )
        )

    db.commit()
