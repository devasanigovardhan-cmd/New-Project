
from flask import Flask, render_template, request, jsonify, Response
from werkzeug.utils import secure_filename
from datetime import datetime
from io import StringIO
import pandas as pd
import math
import os
import csv

from database import (
    init_db, add_transaction, get_transactions,
    delete_transaction, update_transaction,
    set_budget, get_budgets
)
from analytics import analyze_finances

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024

CATEGORIES = [
    "Food", "Transport", "Shopping", "Education",
    "Bills", "Health", "Entertainment", "Salary",
    "Freelance", "Other"
]


def validate_transaction(data):
    if not isinstance(data, dict):
        raise ValueError("Invalid transaction data")

    date_value = str(data.get("date", "")).strip()
    datetime.strptime(date_value, "%Y-%m-%d")

    category = str(data.get("category", "")).strip()
    type_ = str(data.get("type", "")).strip()
    description = str(data.get("description", "")).strip()

    if category not in CATEGORIES:
        raise ValueError("Invalid category")

    if type_ not in ("Income", "Expense"):
        raise ValueError("Invalid transaction type")

    amount = float(data.get("amount", 0))

    if not math.isfinite(amount) or amount <= 0:
        raise ValueError("Amount must be greater than zero")

    if len(description) > 250:
        raise ValueError("Description is too long")

    return date_value, category, type_, amount, description


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/api/transactions", methods=["GET", "POST"])
def transactions():
    if request.method == "GET":
        return jsonify(get_transactions())

    try:
        values = validate_transaction(request.get_json(silent=True))
        transaction_id = add_transaction(*values)
        return jsonify({
            "message": "Transaction added",
            "id": transaction_id
        }), 201
    except (ValueError, TypeError) as e:
        return jsonify({"error": str(e)}), 400


@app.route("/api/transactions/<int:transaction_id>",
           methods=["PUT", "DELETE"])
def transaction_detail(transaction_id):
    if request.method == "DELETE":
        deleted = delete_transaction(transaction_id)
        if not deleted:
            return jsonify({"error": "Transaction not found"}), 404
        return jsonify({"message": "Transaction deleted"})

    try:
        values = validate_transaction(request.get_json(silent=True))
        updated = update_transaction(transaction_id, *values)
        if not updated:
            return jsonify({"error": "Transaction not found"}), 404
        return jsonify({"message": "Transaction updated"})
    except (ValueError, TypeError) as e:
        return jsonify({"error": str(e)}), 400


@app.route("/api/analytics")
def analytics():
    result = analyze_finances(
        get_transactions(),
        get_budgets()
    )
    return jsonify(result)


@app.route("/api/budgets", methods=["GET", "POST"])
def budgets():
    if request.method == "GET":
        return jsonify(get_budgets())

    data = request.get_json(silent=True) or {}

    try:
        category = str(data.get("category", "")).strip()
        amount = float(data.get("amount", 0))

        if category not in CATEGORIES:
            raise ValueError("Invalid category")
        if not math.isfinite(amount) or amount <= 0:
            raise ValueError("Budget must be positive")

        set_budget(category, amount)
        return jsonify({"message": "Budget saved"})
    except (ValueError, TypeError) as e:
        return jsonify({"error": str(e)}), 400


@app.route("/api/upload", methods=["POST"])
def upload():
    file = request.files.get("file")

    if not file or not file.filename:
        return jsonify({"error": "Select a CSV file"}), 400

    filename = secure_filename(file.filename)

    if not filename.lower().endswith(".csv"):
        return jsonify({"error": "Only CSV files are supported"}), 400

    try:
        df = pd.read_csv(file.stream)

        required = {"Date", "Category", "Type", "Amount"}
        if not required.issubset(df.columns):
            raise ValueError(
                "CSV must contain Date, Category, Type, Amount"
            )

        # Validate the entire file before importing.
        records = []
        for _, row in df.iterrows():
            data = {
                "date": str(row["Date"]),
                "category": row["Category"],
                "type": row["Type"],
                "amount": row["Amount"],
                "description": (
                    "" if "Description" not in df.columns
                    or pd.isna(row["Description"])
                    else str(row["Description"])
                )
            }
            records.append(validate_transaction(data))

        if len(records) > 5000:
            raise ValueError("Maximum 5000 rows per upload")

        from database import get_connection
        with get_connection() as conn:
            conn.executemany("""
                INSERT INTO transactions
                (date, category, type, amount, description)
                VALUES (?, ?, ?, ?, ?)
            """, records)

        return jsonify({
            "message": f"Successfully imported {len(records)} records"
        })

    except Exception as e:
        return jsonify({"error": str(e)}), 400


@app.route("/api/export")
def export_transactions():
    records = get_transactions()
    output = StringIO()
    writer = csv.writer(output)

    writer.writerow([
        "Date", "Category", "Type", "Amount", "Description"
    ])

    for item in records:
        writer.writerow([
            item["date"], item["category"], item["type"],
            item["amount"], item["description"]
        ])

    return Response(
        output.getvalue(),
        mimetype="text/csv",
        headers={
            "Content-Disposition":
            "attachment; filename=fintrack_transactions.csv"
        }
    )


if __name__ == "__main__":
    init_db()
    app.run(debug=True)
