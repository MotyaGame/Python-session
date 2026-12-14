from app import app
from board.database import db
from board.models import Category

DEFAULT_CATEGORIES = ["Электроника", "Транспорт", "Недвижимость", "Услуги", "Личные вещи"]

with app.app_context():
    db.create_all()
    for name in DEFAULT_CATEGORIES:
        exists = db.session.scalars(db.select(Category).where(Category.name == name)).first()
        if not exists:
            db.session.add(Category(name=name))
    db.session.commit()
    print("Категории успешно добавлены.")
