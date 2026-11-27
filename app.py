"""Campus Lost & Found Management System - web interface (Flask).
Run with:  python app.py   then open http://127.0.0.1:5000"""
import os
from functools import wraps

from flask import Flask, render_template, request, redirect, url_for, session, flash, abort

from modules.auth import check_login
from modules.items import CATEGORIES, add_item, get_items, delete_item, update_status, search_items
from modules.matching import find_matches
from modules.report import build_report

app = Flask(__name__, template_folder=os.path.dirname(os.path.abspath(__file__)))
app.secret_key = os.environ.get("SECRET_KEY", "dev-only-change-me")
KINDS = ("lost", "found")


def login_required(view):
    @wraps(view)
    def wrapper(*args, **kwargs):
        if "user" not in session:
            return redirect(url_for("login"))
        return view(*args, **kwargs)
    return wrapper


def check_kind(kind):
    if kind not in KINDS:
        abort(404)


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "")
        if check_login(username, request.form.get("password", "")):
            session["user"] = username.strip().lower()
            return redirect(url_for("dashboard"))
        flash("Invalid username or password.", "error")
    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.route("/")
@login_required
def dashboard():
    return render_template("dashboard.html", rep=build_report())


@app.route("/items/<kind>")
@login_required
def list_items(kind):
    check_kind(kind)
    return render_template("items.html", kind=kind, items=get_items(kind))


@app.route("/items/<kind>/add", methods=["GET", "POST"])
@login_required
def add(kind):
    check_kind(kind)
    form = {}
    if request.method == "POST":
        form = request.form.to_dict()
        ok, result = add_item(kind, form)
        if ok:
            flash(f"{kind.title()} item saved successfully.", "success")
            return redirect(url_for("list_items", kind=kind))
        for e in result:
            flash(e, "error")
    return render_template("add.html", kind=kind, categories=CATEGORIES, form=form)


@app.route("/items/<kind>/<item_id>/delete", methods=["POST"])
@login_required
def delete(kind, item_id):
    check_kind(kind)
    flash("Record deleted." if delete_item(kind, item_id) else "Record not found.", "success")
    return redirect(url_for("list_items", kind=kind))


@app.route("/items/<kind>/<item_id>/claim", methods=["POST"])
@login_required
def claim(kind, item_id):
    check_kind(kind)
    update_status(kind, item_id, "Claimed")
    flash("Item marked as claimed.", "success")
    return redirect(url_for("list_items", kind=kind))


@app.route("/search")
@login_required
def search():
    kind = request.args.get("kind", "lost")
    check_kind(kind)
    searched = any(request.args.get(k) for k in ("keyword", "category", "location", "date_from", "date_to"))
    results = search_items(kind, request.args.get("keyword", ""), request.args.get("category", ""),
                           request.args.get("location", ""), request.args.get("date_from", ""),
                           request.args.get("date_to", "")) if searched else None
    return render_template("search.html", kind=kind, results=results,
                           categories=CATEGORIES, q=request.args)


@app.route("/matches")
@login_required
def matches():
    return render_template("matches.html", matches=find_matches())


@app.route("/report")
@login_required
def report():
    return render_template("report.html", rep=build_report())


if __name__ == "__main__":
    app.run(debug=os.environ.get("FLASK_DEBUG") == "1")
