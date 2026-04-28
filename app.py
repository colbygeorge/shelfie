from __future__ import annotations

import os, sqlite3
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from flask import Flask, g, redirect, render_template, request, url_for

BASE_DIR = Path(__file__).resolve().parent

app = Flask(__name__)
app.config["SECRET_KEY"] =  os.environ.get("SECRET_KEY", "dev-secret-change-me")
DATABASE = os.environ.get("DATABASE_URL", "inventory.db")


def get_db() -> sqlite3.Connection:
    if "db" not in g:
        g.db = sqlite3.connect(DATABASE)
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def close_db(exception: BaseException | None) -> None:
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db() -> None:
    db = get_db()
    db.execute(
        """
        CREATE TABLE IF NOT EXISTS items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            room TEXT NOT NULL,
            category TEXT NOT NULL,
            quantity INTEGER NOT NULL DEFAULT 1,
            notes TEXT DEFAULT '',
            next_review_date TEXT DEFAULT '',
            estimate INTEGER NOT NULL DEFAULT 0,
            restock INTEGER NOT NULL DEFAULT 0

        )
        """
    )
    db.commit()


@app.route("/")
def index() -> str:
    init_db()
    search = request.args.get("q", "").strip()
    db = get_db()

    if search:
        pattern = f"%{search}%"
        items = db.execute(
            """
            SELECT *
            FROM items
            WHERE name LIKE ?
               OR room LIKE ?
               OR category LIKE ?
               OR notes LIKE ?
            ORDER BY room ASC
            """,
            (pattern, pattern, pattern, pattern),
        ).fetchall()
    else:
        items = db.execute("SELECT * FROM items ORDER BY room ASC").fetchall()

    return render_template("index.html", items=items, search=search)


@app.route("/add", methods=["GET", "POST"])
def add_item() -> str:
    init_db()
    error = ""

    if request.method == "POST":
        form = normalize_form(request.form)

        if not form["name"]:
            error = "Name is required."
        elif form["quantity"] < 1:
            error = "Quantity must be at least 1."
        else:
            db = get_db()
            db.execute(
                """
                INSERT INTO items (name, room, category, quantity, notes, next_review_date, estimate, restock)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    form["name"],
                    form["room"],
                    form["category"],
                    form["quantity"],
                    form["notes"],
                    form["next_review_date"],
                    form["estimate"],
                    form["restock"],
                ),
            )
            db.commit()
            return redirect(url_for("index"))

        return render_template("item_form.html", title="Add item", item=form, error=error)

    blank_item = {
        "name": "",
        "room": "",
        "category": "",
        "quantity": 1,
        "notes": "",
        "next_review_date": "",
        "estimate": 0,
        "restock": 0,
    }
    return render_template("item_form.html", title="Add item", item=blank_item, error=error)


@app.route("/item/<int:item_id>/edit", methods=["GET", "POST"])
def edit_item(item_id: int) -> str:
    init_db()
    db = get_db()
    item = db.execute("SELECT * FROM items WHERE id = ?", (item_id,)).fetchone()

    if item is None:
        return "Item not found", 404

    error = ""

    if request.method == "POST":
        form = normalize_form(request.form)

        if not form["name"]:
            error = "Name is required."
        elif form["quantity"] < 1:
            error = "Quantity must be at least 1."
        else:
            db.execute(
                """
                UPDATE items
                SET name = ?, room = ?, category = ?, quantity = ?, notes = ?, next_review_date = ?, estimate = ?, restock = ?
                WHERE id = ?
                """,
                (
                    form["name"],
                    form["room"],
                    form["category"],
                    form["quantity"],
                    form["notes"],
                    form["next_review_date"],
                    form["estimate"],
                    form["restock"],
                    item_id,
                ),
            )
            db.commit()
            return redirect(url_for("index"))

        return render_template("item_form.html", title="Edit item", item=form, error=error)

    return render_template("item_form.html", title="Edit item", item=dict(item), error=error)


@app.route("/item/<int:item_id>/delete", methods=["POST"])
def delete_item(item_id: int) -> Any:
    init_db()
    db = get_db()
    db.execute("DELETE FROM items WHERE id = ?", (item_id,))
    db.commit()
    return redirect(url_for("index"))


def normalize_form(form: Any) -> dict[str, Any]:
    quantity_raw = str(form.get("quantity", "1")).strip()
    estimate_raw = str(form.get("estimate", "1")).strip()
    try:
        quantity = int(quantity_raw)
    except ValueError:
        quantity = 0
    try:
        estimate = int(estimate_raw)
    except ValueError:
        estimate = 0

    return {
        "name": str(form.get("name", "")).strip(),
        "room": str(form.get("room", "")).strip(),
        "restock": 1 if "restock" in form else 0,
        "category": str(form.get("category", "")).strip(),
        "quantity": quantity,
        "estimate": estimate,
        "notes": str(form.get("notes", "")).strip(),
        "next_review_date": str(form.get("next_review_date", "")).strip(),
    }


if __name__ == "__main__":
    with app.app_context():
        init_db()
    app.run(debug=True)
