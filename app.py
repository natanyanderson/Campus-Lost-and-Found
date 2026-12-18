from flask import Flask, render_template, request, redirect, abort, session
from werkzeug.security import generate_password_hash, check_password_hash
import sqlite3, os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "items.db")

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY") or os.urandom(24)

def get_db_connection():
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    return connection
@app.route("/")
def home():
    return render_template("home.html")

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        email = request.form["email"].strip().lower()
        password = request.form["password"]

        if not email.endswith("@mercy.edu"):
            return render_template("register.html", error="Please use your @mercy.edu email.")
        if len(password) < 8:
            return render_template("register.html", error="Password must be at least 8 characters.")

        connection = get_db_connection()
        existing = connection.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
        if existing is not None:
            connection.close()
            return render_template("register.html", error="That email is already registered. Try logging in.")

        connection.execute(
            "INSERT INTO users (email, password_hash) VALUES (?, ?)",
            (email, generate_password_hash(password))
        )
        connection.commit()
        connection.close()
        return redirect("/login")
    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form["email"].strip().lower()
        password = request.form["password"]

        connection = get_db_connection()
        user = connection.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
        connection.close()

        if user is None or not check_password_hash(user["password_hash"], password):
            return render_template("login.html", error="Incorrect email or password.")

        session["email"] = user["email"]
        session["role"] = user["role"]
        return redirect("/")
    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")

@app.route("/items")
def items():
    connection = get_db_connection()
    found_items = connection.execute("SELECT * FROM items").fetchall()
    connection.close()
    return render_template("items.html", found_items=found_items)

@app.route("/report", methods=["GET", "POST"])
def report():
    if "email" not in session:
        return redirect("/login")
    if request.method == "POST":
        connection = get_db_connection()
        connection.execute(
            "INSERT INTO items (name, description, date_found, location) VALUES (?, ?, ?, ?)",
            (request.form["name"], request.form["description"], request.form["date_found"], request.form["location"])
        )
        connection.commit()
        connection.close()
        return redirect("/items")
    return render_template("report.html")
@app.route("/search")
def search():
    keyword = request.args.get("query", "").lower().strip()
    results = []
    if keyword:
        connection = get_db_connection()
        found_items = connection.execute("SELECT * FROM items").fetchall()
        connection.close()
        for item in found_items:
            if keyword in item["name"].lower() or keyword in item["description"].lower():
                results.append(item)
    return render_template("search.html", results=results, keyword=keyword)

@app.route("/claim/<int:item_id>", methods=["GET", "POST"])
def claim(item_id):
    if "email" not in session:
        return redirect("/login")
    connection = get_db_connection()
    item = connection.execute("SELECT * FROM items WHERE id = ?", (item_id,)).fetchone()
    if item is None:
        connection.close()
        abort(404)
    if item["claimed"]:
        connection.close()
        abort(404)
    if request.method == "POST":
        connection.execute(
            "INSERT INTO claims (item_id, claimant_name, claimant_email, proof) VALUES (?, ?, ?, ?)",
            (item_id, request.form["claimant_name"], request.form["claimant_email"], request.form["proof"])
        )
        connection.commit()
        connection.close()
        return redirect("/items")
    connection.close()
    return render_template("claim.html", item=item)

@app.route("/staff")
def staff():
    if session.get("role") != "staff":
        abort(403)
    connection = get_db_connection()
    claims = connection.execute("""
        SELECT claims.*, items.name AS item_name
        FROM claims
        JOIN items ON items.id = claims.item_id
        WHERE claims.status = 'pending'
    """).fetchall()
    connection.close()
    return render_template("staff.html", claims=claims)

@app.route("/staff/approve/<int:claim_id>", methods=["POST"])
def approve_claim(claim_id):
    if session.get("role") != "staff":
        abort(403)
    connection = get_db_connection()
    claim = connection.execute(
        "SELECT * FROM claims WHERE id = ?", (claim_id,)
    ).fetchone()
    if claim is None:
        connection.close()
        abort(404)
    connection.execute(
        "UPDATE claims SET status = 'approved' WHERE id = ?", (claim_id,)
    )
    connection.execute(
        "UPDATE items SET claimed = 1 WHERE id = ?", (claim["item_id"],)
    )
    connection.execute(
        "UPDATE claims SET status = 'rejected' WHERE item_id = ? AND status = 'pending'",
        (claim["item_id"],)
    )
    connection.commit()
    connection.close()
    return redirect("/staff")

@app.route("/staff/reject/<int:claim_id>", methods=["POST"])
def reject_claim(claim_id):
    if session.get("role") != "staff":
        abort(403)
    connection = get_db_connection()
    claim = connection.execute(
        "SELECT * FROM claims WHERE id = ?", (claim_id,)
    ).fetchone()
    if claim is None:
        connection.close()
        abort(404)
    connection.execute(
        "UPDATE claims SET status = 'rejected' WHERE id = ?", (claim_id,)
    )
    connection.commit()
    connection.close()
    return redirect("/staff")

if __name__ == "__main__":
    app.run(debug=True)