from app import db
from datetime import datetime
import bcrypt


class User(db.Model):
    __tablename__ = "users"

    id            = db.Column(db.Integer, primary_key=True)
    student_id    = db.Column(db.String(20),  unique=True, nullable=False)
    first_name    = db.Column(db.String(100), nullable=False)
    last_name     = db.Column(db.String(100), nullable=False)
    display_name  = db.Column(db.String(100), nullable=False)
    email         = db.Column(db.String(255), unique=True, nullable=False)
    contact_number = db.Column(db.String(20), nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)   # bcrypt only — never plaintext
    role          = db.Column(db.String(20),  nullable=False, default="student")
    status        = db.Column(
        db.Enum("active", "suspended", name="user_status"),
        nullable=False,
        default="active",
    )
    average_rating = db.Column(db.Float, nullable=True)
    created_at    = db.Column(db.DateTime, default=datetime.utcnow)

    # ------------------------------------------------------------------
    # Password helpers
    # ------------------------------------------------------------------

    def set_password(self, plaintext: str) -> None:
        """Hash and store password — plaintext is never persisted (AC7 US-01)."""
        self.password_hash = bcrypt.hashpw(
            plaintext.encode("utf-8"), bcrypt.gensalt()
        ).decode("utf-8")

    def check_password(self, plaintext: str) -> bool:
        return bcrypt.checkpw(
            plaintext.encode("utf-8"), self.password_hash.encode("utf-8")
        )

    # ------------------------------------------------------------------
    # Serialisation — password_hash is intentionally excluded (AC3 US-04)
    # ------------------------------------------------------------------

    def to_public_dict(self) -> dict:
        """Safe serialisation: no password or password_hash field."""
        return {
            "id":             self.id,
            "student_id":     self.student_id,
            "first_name":     self.first_name,
            "last_name":      self.last_name,
            "display_name":   self.display_name,
            "email":          self.email,
            "contact_number": self.contact_number,
            "role":           self.role,
            "status":         self.status,
            "average_rating": self.average_rating,
        }