from flask import Flask,  render_template,request, redirect
import sqlite3

app = Flask(__name__)
def get_db_connection():
    connection = sqlite3.connect("items.db")
    connection.row_factory = sqlite3.Row
    return connection

water_bottle = {"name": "water bottle", "description": "pink 32oz owala with flower sticker",
                "date_found": "2026-10-18", "location": "classroom 42B", "claimed": False}
found_items = []
found_items.append(water_bottle)
found_items.append({"name": "calculator", "description": "texas instrument ti-84 plus ce",
                "date_found": "2026-11-09", "location": "classroom 307", "claimed": False})
found_items.append({"name": "id card", "description": "school id card with name stephanie lee",
                "date_found": "2026-09-24", "location": "3rd floor women's bathroom", "claimed": False})

@app.route("/")
def home():
    return render_template("home.html")

@app.route("/items")
def items():
    connection = get_db_connection()
    found_items = connection.execute("SELECT * FROM items").fetchall()
    connection.close()
    return render_template("items.html", found_items=found_items)

@app.route("/report", methods=["GET", "POST"])
def report():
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
        for item in found_items:
            if keyword in item["name"].lower() or keyword in item["description"].lower():
                results.append(item)
    return render_template("search.html", results=results, keyword=keyword)

if __name__ == "__main__":
    app.run(debug=True)