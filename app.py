from flask import Flask, render_template, request, redirect, url_for, flash
from board.config import SECRET_KEY, DB_URI
from board.database import db
from board.models import Ad, Category

DEFAULT_CATEGORIES = ["Электроника", "Транспорт", "Недвижимость", "Услуги", "Личные вещи"]

app = Flask(__name__)
app.config["SECRET_KEY"] = SECRET_KEY
app.config["SQLALCHEMY_DATABASE_URI"] = DB_URI

db.init_app(app)

with app.app_context():
    db.create_all()
    if not db.session.scalars(db.select(Category)).first():
        for name in DEFAULT_CATEGORIES:
            db.session.add(Category(name=name))
        db.session.commit()


@app.route("/")
def index():
    ads = db.session.scalars(db.select(Ad).order_by(Ad.id.desc())).all()
    return render_template("index.html", ads=ads)


@app.route("/category/<int:category_id>")
def category_ads(category_id):
    category = db.get_or_404(Category, category_id)
    ads = db.session.scalars(
        db.select(Ad).where(Ad.category_id == category.id).order_by(Ad.id.desc())
    ).all()
    return render_template("category.html", category=category, ads=ads)


@app.route("/ad/<int:ad_id>")
def ad_detail(ad_id):
    ad = db.get_or_404(Ad, ad_id)
    return render_template("ad_detail.html", ad=ad)


@app.route("/new", methods=["GET", "POST"])
def new_ad():
    categories = db.session.scalars(db.select(Category).order_by(Category.name)).all()
    if request.method == "POST":
        title = request.form.get("title", "")
        description = request.form.get("description", "").strip()
        price_raw = request.form.get("price", "")
        category_id_raw = request.form.get("category_id", "")

        try:
            price = float(price_raw)
        except ValueError:
            return render_template("new_ad.html", categories=categories, form_data=request.form, error="Цена должна быть числом")

        if not category_id_raw.isdigit() or not db.session.get(Category, int(category_id_raw)):
            return render_template("new_ad.html", categories=categories, form_data=request.form, error="Выберите корректную категорию")

        if not description:
            return render_template("new_ad.html", categories=categories, form_data=request.form, error="Добавьте описание объявления")

        try:
            ad = Ad(
                title=title,
                description=description,
                price=price,
                category_id=int(category_id_raw)
            )
            db.session.add(ad)
            db.session.commit()
        except ValueError as e:
            db.session.rollback()
            return render_template("new_ad.html", categories=categories, form_data=request.form, error=str(e))

        flash("Объявление опубликовано")
        return redirect(url_for("ad_detail", ad_id=ad.id))

    return render_template("new_ad.html", categories=categories, form_data={})


@app.errorhandler(404)
def page_not_found(error):
    return render_template("404.html"), 404
