from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, flash, session, abort
from board.config import SECRET_KEY, DB_URI
from board.database import db
from board.models import Ad, Category, User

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


def get_current_user():
    user_id = session.get("user_id")
    if not user_id:
        return None
    return db.session.get(User, user_id)


@app.context_processor
def inject_user():
    return {"current_user": get_current_user()}


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not get_current_user():
            flash("Сначала войдите в аккаунт")
            return redirect(url_for("login"))
        return view(*args, **kwargs)
    return wrapped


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
@login_required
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
                category_id=int(category_id_raw),
                user_id=get_current_user().id
            )
            db.session.add(ad)
            db.session.commit()
        except ValueError as e:
            db.session.rollback()
            return render_template("new_ad.html", categories=categories, form_data=request.form, error=str(e))

        flash("Объявление опубликовано")
        return redirect(url_for("ad_detail", ad_id=ad.id))

    return render_template("new_ad.html", categories=categories, form_data={})


@app.route("/ad/<int:ad_id>/edit", methods=["GET", "POST"])
@login_required
def edit_ad(ad_id):
    ad = db.get_or_404(Ad, ad_id)
    if ad.user_id != get_current_user().id:
        abort(403)

    categories = db.session.scalars(db.select(Category).order_by(Category.name)).all()
    if request.method == "POST":
        title = request.form.get("title", "")
        description = request.form.get("description", "").strip()
        price_raw = request.form.get("price", "")
        category_id_raw = request.form.get("category_id", "")

        try:
            price = float(price_raw)
        except ValueError:
            return render_template("edit_ad.html", ad=ad, categories=categories, form_data=request.form, error="Цена должна быть числом")

        if not category_id_raw.isdigit() or not db.session.get(Category, int(category_id_raw)):
            return render_template("edit_ad.html", ad=ad, categories=categories, form_data=request.form, error="Выберите корректную категорию")

        if not description:
            return render_template("edit_ad.html", ad=ad, categories=categories, form_data=request.form, error="Добавьте описание объявления")

        try:
            ad.title = title
            ad.description = description
            ad.price = price
            ad.category_id = int(category_id_raw)
            db.session.commit()
        except ValueError as e:
            db.session.rollback()
            return render_template("edit_ad.html", ad=ad, categories=categories, form_data=request.form, error=str(e))

        flash("Изменения сохранены")
        return redirect(url_for("ad_detail", ad_id=ad.id))

    return render_template("edit_ad.html", ad=ad, categories=categories, form_data={})


@app.route("/ad/<int:ad_id>/delete", methods=["POST"])
@login_required
def delete_ad(ad_id):
    ad = db.get_or_404(Ad, ad_id)
    if ad.user_id != get_current_user().id:
        abort(403)

    db.session.delete(ad)
    db.session.commit()
    flash("Объявление удалено")
    return redirect(url_for("index"))


@app.route("/register", methods=["GET", "POST"])
def register():
    if get_current_user():
        return redirect(url_for("index"))

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        existing = db.session.scalars(db.select(User).where(User.username == username)).first()
        if existing:
            return render_template("register.html", username=username, error="Такой логин уже занят")

        try:
            user = User(username=username)
            user.set_password(password)
            db.session.add(user)
            db.session.commit()
        except ValueError as e:
            db.session.rollback()
            return render_template("register.html", username=username, error=str(e))

        session["user_id"] = user.id
        flash("Регистрация прошла успешно")
        return redirect(url_for("index"))

    return render_template("register.html", username="")


@app.route("/login", methods=["GET", "POST"])
def login():
    if get_current_user():
        return redirect(url_for("index"))

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        user = db.session.scalars(db.select(User).where(User.username == username)).first()
        if not user or not user.check_password(password):
            return render_template("login.html", username=username, error="Неверный логин или пароль")

        session["user_id"] = user.id
        flash(f"Добро пожаловать, {user.username}!")
        return redirect(url_for("index"))

    return render_template("login.html", username="")


@app.route("/logout")
def logout():
    session.pop("user_id", None)
    flash("Вы вышли из аккаунта")
    return redirect(url_for("index"))


@app.errorhandler(403)
def forbidden(error):
    return render_template("403.html"), 403


@app.errorhandler(404)
def page_not_found(error):
    return render_template("404.html"), 404
