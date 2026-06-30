import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.database import SessionLocal
from app.models.user import User
from app.security.password import hash_password


DEV_USERS = [
    {
        "email": "admin@example.com",
        "password": "admin123",
        "full_name": "Admin User",
        "role": "admin",
    },
    {
        "email": "employee@example.com",
        "password": "employee123",
        "full_name": "Employee User",
        "role": "employee",
    },
]


def upsert_dev_users() -> None:
    db = SessionLocal()
    try:
        for user_data in DEV_USERS:
            user = db.query(User).filter(User.email == user_data["email"]).one_or_none()
            action = "updated"
            if user is None:
                user = User(email=user_data["email"])
                db.add(user)
                action = "created"

            user.hashed_password = hash_password(user_data["password"])
            user.full_name = user_data["full_name"]
            user.role = user_data["role"]
            user.is_active = True
            print(f"{action}: {user.email} ({user.role})")

        db.commit()
        print("Development users are ready.")
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    upsert_dev_users()
