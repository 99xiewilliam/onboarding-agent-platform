from datetime import timedelta

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import create_access_token, verify_password
from app.db.models import User


class AuthService:
    @staticmethod
    def login(db: Session, username: str, password: str) -> str | None:
        user = db.query(User).filter(User.username == username, User.is_active.is_(True)).first()
        if not user:
            return None
        if not verify_password(password, user.password_hash):
            return None

        settings = get_settings()
        token = create_access_token(
            subject=user.username,
            expires_delta=timedelta(minutes=settings.access_token_expire_minutes),
        )
        return token
