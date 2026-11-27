
import pandas as pd
from datetime import date


def analyze_finances(transactions, budgets):
    today = date.today()
    current_month = today.strftime("%Y-%m")

    if not transactions:
        return {
            "income": 0,
            "expenses": 0,
            "balance": 0,
            "savings_rate": 0,
            "monthly_income": 0,
            "monthly_expenses": 0,
            "categories": {},
            "monthly": {},
            "budgets": [],
            "prediction": 0,
            "insights": ["Add transactions to see your financial insights."]
        }

    df = pd.DataFrame(transactions)
    df["amount"] = pd.to_numeric(df["amount"])
    df["date"] = pd.to_datetime(df["date"])
    df["month"] = df["date"].dt.strftime("%Y-%m")

    income_df = df[df["type"] == "Income"]
    expense_df = df[df["type"] == "Expense"]

    income = float(income_df["amount"].sum())
    expenses = float(expense_df["amount"].sum())
    balance = income - expenses

    savings_rate = (
        round((balance / income) * 100, 1)
        if income > 0 else 0
    )

    monthly_income = float(
        income_df[income_df["month"] == current_month]["amount"].sum()
    )

    monthly_expenses = float(
        expense_df[expense_df["month"] == current_month]["amount"].sum()
    )

    current_expenses = expense_df[
        expense_df["month"] == current_month
    ]

    categories = (
        current_expenses.groupby("category")["amount"]
        .sum()
        .round(2)
        .to_dict()
    )

    monthly_income_data = income_df.groupby("month")["amount"].sum()
    monthly_expense_data = expense_df.groupby("month")["amount"].sum()

    months = sorted(
        set(monthly_income_data.index)
        | set(monthly_expense_data.index)
    )

    monthly = {
        month: {
            "income": round(float(monthly_income_data.get(month, 0)), 2),
            "expenses": round(float(monthly_expense_data.get(month, 0)), 2)
        }
        for month in months
    }

    budget_results = []
    for budget in budgets:
        spent = float(categories.get(budget["category"], 0))
        limit = float(budget["amount"])
        percentage = round(spent / limit * 100, 1) if limit else 0

        budget_results.append({
            "category": budget["category"],
            "limit": limit,
            "spent": round(spent, 2),
            "percentage": percentage,
            "remaining": round(limit - spent, 2)
        })

    # Forecast: average of the last three completed months.
    # Missing months are treated as zero spending.
    completed_months = pd.period_range(
        end=pd.Period(current_month, freq="M") - 1,
        periods=3,
        freq="M"
    )

    historical = [
        float(monthly_expense_data.get(str(month), 0))
        for month in completed_months
    ]

    prediction = (
        round(sum(historical) / 3, 2)
        if any(historical) else 0
    )

    insights = []

    if categories:
        top_category = max(categories, key=categories.get)
        insights.append(
            f"Your highest spending category this month is "
            f"{top_category} (₹{categories[top_category]:,.2f})."
        )

    if monthly_expenses > monthly_income:
        insights.append(
            "Your expenses exceed your income this month."
        )
    else:
        insights.append(
            "Your income covers your recorded expenses this month."
        )

    for budget in budget_results:
        if budget["percentage"] > 100:
            insights.append(
                f"You exceeded your {budget['category']} budget."
            )
        elif budget["percentage"] >= 80:
            insights.append(
                f"You have used at least 80% of your "
                f"{budget['category']} budget."
            )

    if prediction > 0:
        insights.append(
            f"Estimated monthly spending based on the previous "
            f"three completed months: ₹{prediction:,.2f}."
        )

    return {
        "income": round(income, 2),
        "expenses": round(expenses, 2),
        "balance": round(balance, 2),
        "savings_rate": savings_rate,
        "monthly_income": round(monthly_income, 2),
        "monthly_expenses": round(monthly_expenses, 2),
        "categories": categories,
        "monthly": monthly,
        "budgets": budget_results,
        "prediction": prediction,
        "insights": insights
    }
