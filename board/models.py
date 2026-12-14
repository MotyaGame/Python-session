from sqlalchemy.orm import validates
from werkzeug.security import generate_password_hash, check_password_hash
from board.database import db


class User(db.Model):
    __tablename__ = "user"

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(64), nullable=False, unique=True)
    password_hash = db.Column(db.String(256), nullable=False)

    ads = db.relationship("Ad", back_populates="author")

    def set_password(self, raw_password):
        if not raw_password or len(raw_password) < 4:
            raise ValueError("Пароль должен быть не короче 4 символов")
        self.password_hash = generate_password_hash(raw_password)

    def check_password(self, raw_password):
        return check_password_hash(self.password_hash, raw_password)

    @validates("username")
    def validate_username(self, key, value):
        if not value or len(value.strip()) < 3:
            raise ValueError("Логин должен содержать минимум 3 символа")
        return value.strip()


class Category(db.Model):
    __tablename__ = "category"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(80), nullable=False, unique=True)

    ads = db.relationship("Ad", back_populates="category")

    def __repr__(self):
        return f"<Category {self.name}>"


class Ad(db.Model):
    __tablename__ = "ad"

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(120), nullable=False)
    description = db.Column(db.Text, nullable=False)
    price = db.Column(db.Float, nullable=False, default=0.0)

    category_id = db.Column(db.Integer, db.ForeignKey("category.id"), nullable=False)
    category = db.relationship("Category", back_populates="ads")

    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    author = db.relationship("User", back_populates="ads")

    @validates("title")
    def validate_title(self, key, value):
        if not value or len(value.strip()) < 3:
            raise ValueError("Заголовок должен содержать минимум 3 символа")
        return value.strip()

    @validates("price")
    def validate_price(self, key, value):
        if value is None or value < 0:
            raise ValueError("Цена не может быть отрицательной")
        return value
