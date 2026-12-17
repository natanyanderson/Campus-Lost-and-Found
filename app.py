import os
import re
import secrets
import sqlite3
from datetime import date

from flask import Flask, abort, flash, g, redirect, render_template, request, session
from init_db import DB_PATH, init_db

app = Flask(__name__)
app.config.update(SECRET_KEY=secrets.token_hex(32), DATABASE=os.getenv("CAMPUS_DB", DB_PATH),
                  STAFF_CODE=os.getenv("STAFF_CODE") or secrets.token_urlsafe(12),
                  SESSION_COOKIE_SAMESITE="Lax", MAX_CONTENT_LENGTH=65536)
init_db(app.config["DATABASE"])


def get_db_connection():
    if "db" not in g:
        g.db = sqlite3.connect(app.config["DATABASE"])
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


@app.teardown_appcontext
def close_db(error):
    db = g.pop("db", None)
    if db is not None:
        db.close()


@app.before_request
def check_form():
    if request.method == "POST" and (not session.get("token") or
                                    request.form.get("token") != session["token"]):
        abort(400, "This form expired. Reload the page and try again.")
    session.setdefault("token", secrets.token_hex(24))


@app.after_request
def privacy(response):
    if response.mimetype == "text/html":
        response.headers["Cache-Control"] = "no-store"
    response.headers["X-Frame-Options"] = "DENY"
    return response


@app.template_filter("pretty")
def pretty(value):
    try:
        return date.fromisoformat(value).strftime("%b %d, %Y").replace(" 0", " ")
    except ValueError:
        return value


@app.template_filter("art")
def art(name):
    for key in ["calculator", "bottle", "card", "key", "phone", "bag"]:
        if key in name.lower():
            return key
    return "box"


@app.route("/")
def home():
    rows = get_db_connection().execute(
        "SELECT * FROM items WHERE claimed=0 ORDER BY date_found DESC, id DESC LIMIT 3")
    return render_template("home.html", found_items=rows.fetchall())


@app.route("/items")
@app.route("/search")
def items():
    keyword = request.args.get("query", "").strip()[:120]
    order = "ASC" if request.args.get("sort") == "oldest" else "DESC"
    rows = get_db_connection().execute(
        """SELECT * FROM items WHERE claimed=0
        AND instr(lower(name || ' ' || description || ' ' || location), lower(?)) > 0
        ORDER BY date_found """ + order + ", id DESC", (keyword,))
    return render_template("search.html" if keyword else "items.html",
                           found_items=rows.fetchall(), keyword=keyword, oldest=order == "ASC")


def fields(**limits):
    values = [request.form.get(k, "").strip() for k in limits]
    if any(not v or len(v) > limit for v, limit in zip(values, limits.values())):
        abort(400, "Complete every field within the length limits.")
    return values


@app.route("/report", methods=["GET", "POST"])
def report():
    today = date.today().isoformat()
    if request.method == "POST":
        values = fields(name=70, description=400, date_found=10, location=100)
        try:
            if date.fromisoformat(values[2]).isoformat() != values[2] or values[2] > today:
                raise ValueError
        except ValueError:
            return render_template("report.html", today=today,
                                   error="Choose a valid date up to today."), 400
        with get_db_connection() as db:
            db.execute("INSERT INTO items (name, description, date_found, location) VALUES (?, ?, ?, ?)",
                       values)
        flash("Item reported. It’s now listed in Found items.")
        return redirect("/items")
    return render_template("report.html", today=today)


@app.route("/claim/<int:item_id>", methods=["GET", "POST"])
def claim(item_id):
    db = get_db_connection()
    if request.method == "POST":
        db.execute("BEGIN IMMEDIATE")
    item = db.execute("SELECT * FROM items WHERE id = ?", (item_id,)).fetchone()
    if item is None or item["claimed"]:
        abort(404, "This item is no longer available.")
    if request.method == "POST":
        name, email, proof = fields(claimant_name=100, claimant_email=254, proof=600)
        if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
            return render_template("claim.html", item=item, error="Enter a valid email address."), 400
        if db.execute("""SELECT 1 FROM claims WHERE item_id=? AND lower(claimant_email)=lower(?)
                      AND status='pending'""", (item_id, email)).fetchone():
            flash("A claim for this email is already pending.")
        else:
            db.execute("INSERT INTO claims (item_id, claimant_name, claimant_email, proof) VALUES (?, ?, ?, ?)",
                       (item_id, name, email, proof))
            db.commit()
            flash("Claim submitted for staff review. Your contact details are private.")
        return redirect("/items")
    return render_template("claim.html", item=item)


@app.route("/staff", methods=["GET", "POST"])
def staff():
    if request.method == "POST":
        if not session.get("staff"):
            if not secrets.compare_digest(request.form.get("code", "").encode(),
                                          app.config["STAFF_CODE"].encode()):
                return render_template("staff.html", error="Incorrect staff code."), 403
            session["staff"] = True
        elif "logout" in request.form:
            session.clear()
            return redirect("/")
        else:
            decision = request.form.get("decision")
            if decision not in ("approved", "rejected"):
                abort(400)
            with get_db_connection() as db:
                db.execute("BEGIN IMMEDIATE")
                row = db.execute("SELECT * FROM claims WHERE id=? AND status='pending'",
                                 (request.form.get("id"),)).fetchone()
                if not row:
                    abort(409, "This claim has already been reviewed.")
                db.execute("UPDATE claims SET status=? WHERE id=?", (decision, row["id"]))
                if decision == "approved":
                    db.execute("UPDATE items SET claimed=1 WHERE id=?", (row["item_id"],))
                    db.execute("""UPDATE claims SET status='rejected'
                               WHERE item_id=? AND status='pending'""", (row["item_id"],))
            flash("Claim " + decision + ".")
        return redirect("/staff")
    claims = []
    if session.get("staff"):
        claims = get_db_connection().execute(
            """SELECT c.*, i.name, i.location, i.date_found, i.description FROM claims c
            JOIN items i ON i.id=c.item_id ORDER BY (status='pending') DESC,c.id DESC""").fetchall()
    return render_template("staff.html", claims=claims)


@app.errorhandler(400)
@app.errorhandler(404)
@app.errorhandler(409)
def error_page(error):
    return render_template("error.html", error=error.description), error.code


if __name__ == "__main__":
    print("Staff review code:", app.config["STAFF_CODE"], flush=True)
    import sys
    import webbrowser
    from werkzeug.serving import make_server

    launch = "--open" in sys.argv
    with make_server("127.0.0.1", 0 if launch else 5071, app, threaded=True) as server:
        url = f"http://127.0.0.1:{server.server_port}/"
        print("Open", url, "on this computer. Press Ctrl+C to stop.", flush=True)
        if launch:
            webbrowser.open(url)
        server.serve_forever()
