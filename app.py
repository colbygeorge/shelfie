from __future__ import annotations

import os
import sqlite3
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import psycopg
from psycopg.rows import dict_row

from flask import Flask, g, redirect, render_template, request, url_for

BASE_DIR = Path(__file__).resolve().parent

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "shelfie-dev-super-secret-2026")
DATABASE = os.environ.get("DATABASE_URL", "inventory.db")


def sql_param() -> str:
    return "%s" if using_postgres() else "?"


def using_postgres() -> bool:
    return DATABASE.startswith("postgres://") or DATABASE.startswith("postgresql://")


def get_db():
    if "db" not in g:
        if using_postgres():
            g.db = psycopg.connect(DATABASE, row_factory=dict_row)
        else:
            g.db = sqlite3.connect(DATABASE)
            g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def close_db(exception):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db() -> None:
    db = get_db()

    if using_postgres():
        db.execute(
            """
            CREATE TABLE IF NOT EXISTS items (
                id SERIAL PRIMARY KEY,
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
    else:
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
    db = get_db()

    search = request.args.get("q", "").strip()
    selected_room = request.args.get("room", "").strip()
    selected_category = request.args.get("category", "").strip()
    restock_only = request.args.get("restock", "") == "1"

    query = "SELECT * FROM items"
    conditions = []
    params = []
    p = sql_param()

    if selected_room:
        conditions.append(f"room = {p}")
        params.append(selected_room)

    if selected_category:
        conditions.append(f"category = {p}")
        params.append(selected_category)

    if restock_only:
        conditions.append("restock = 1")

    if search:
        conditions.append(
            f"(name LIKE {p} OR room LIKE {p} OR category LIKE {p} OR notes LIKE {p})"
        )
        pattern = f"%{search}%"
        params.extend([pattern, pattern, pattern, pattern])

    if conditions:
        query += " WHERE " + " AND ".join(conditions)

    query += " ORDER BY room, name"

    items = db.execute(query, tuple(params)).fetchall()

    return render_template(
        "index.html",
        items=items,
        search=search,
        selected_room=selected_room,
        selected_category=selected_category,
        restock_only=restock_only,
    )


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
            placeholders = ", ".join([sql_param()] * 8)

            db = get_db()
            db.execute(
                f"""
                INSERT INTO items (name, room, category, quantity, notes, next_review_date, estimate, restock)
                VALUES ({placeholders})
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
    p = sql_param()
    item = db.execute(f"SELECT * FROM items WHERE id = {p}", (item_id,)).fetchone()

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
            p = sql_parm()

            db.execute(
                f"""
                UPDATE items
                SET name = {p}, room = {p}, category = {p}, quantity = {p}, notes = {p}, next_review_date = {p}, estimate = {p}, restock = {p},
                WHERE id = {p}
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
    p = sql_param()
    db.execute(f"DELETE FROM items WHERE id = {p}", (item_id,))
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
