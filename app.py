from flask import Flask
from board.config import SECRET_KEY, DB_URI
from board.database import db
from board import models  # noqa: F401

app = Flask(__name__)
app.config["SECRET_KEY"] = SECRET_KEY
app.config["SQLALCHEMY_DATABASE_URI"] = DB_URI

db.init_app(app)

with app.app_context():
    db.create_all()


@app.route("/")
def index():
    return "Доска объявлений: база инициализирована"
