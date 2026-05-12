from collections import defaultdict
from datetime import date
from decimal import Decimal


class SmartMoneyModel:
    """Small forecasting and allocation model for SmartMoney Tracker.

    The model keeps the same simple workflow as the notebooks in datascience:
    clean records, aggregate features, then predict from the prepared data.
    It avoids heavy dependencies so the Flask app can run it anywhere the
    current backend already runs.
    """

    def __init__(self, forecast_window=3):
        self.forecast_window = forecast_window

    def predict(self, salaries, expenses, savings):
        monthly_salary = self._monthly_totals(salaries, "salary_date")
        monthly_expenses, expenses_by_category = self._expense_features(expenses)
        savings_goals = self._saving_features(savings)

        salary_values = list(monthly_salary.values())
        average_salary = self._average(salary_values)
        latest_salary = salary_values[-1] if salary_values else 0
        predicted_expenses = self._predict_expenses(expenses_by_category, monthly_expenses)
        predicted_expense_total = sum(item["predicted_next_month_amount"] for item in predicted_expenses)
        suggested_pool = max(0, (average_salary or latest_salary) - predicted_expense_total)
        recommendations = self._recommend_savings(savings_goals, suggested_pool)
        next_month = self._next_month_label(monthly_salary, monthly_expenses)

        return {
            "summary": {
                "average_monthly_salary": round(average_salary, 2),
                "latest_monthly_salary": round(latest_salary, 2),
                "predicted_monthly_expenses": round(predicted_expense_total, 2),
                "suggested_savings_pool": round(suggested_pool, 2),
                "savings_rate_percent": round((suggested_pool / average_salary) * 100, 1) if average_salary else 0,
                "salary_months": len(monthly_salary),
                "expense_months": len(monthly_expenses),
                "savings_goals": len(savings_goals),
            },
            "next_month_forecast": {
                "month": next_month,
                "predicted_expense_total": round(predicted_expense_total, 2),
                "suggested_savings_total": round(sum(item["recommended_allocation"] for item in recommendations), 2),
                "remaining_after_plan": round(max(suggested_pool - sum(item["recommended_allocation"] for item in recommendations), 0), 2),
            },
            "expense_patterns": predicted_expenses,
            "savings_recommendations": recommendations,
            "insights": self._build_insights(average_salary, predicted_expense_total, recommendations, predicted_expenses),
        }

    def _expense_features(self, expenses):
        monthly_expenses = defaultdict(float)
        by_category = defaultdict(lambda: defaultdict(float))

        for expense in expenses:
            amount = self._number(expense.get("amount"))
            month_key = self._month_key(expense.get("expense_date"))
            category = self._clean_category(expense.get("category"))
            if not month_key:
                continue

            monthly_expenses[month_key] += amount
            by_category[category][month_key] += amount

        return dict(sorted(monthly_expenses.items())), {
            category: dict(sorted(months.items()))
            for category, months in by_category.items()
        }

    def _saving_features(self, savings):
        goals = {}

        for saving in savings:
            category = self._clean_category(saving.get("category"))
            if category not in goals:
                goals[category] = {
                    "category": category,
                    "current_amount": 0,
                    "target_amount": 0,
                    "description": saving.get("description") or "",
                }

            goals[category]["current_amount"] += self._number(saving.get("amount"))
            goals[category]["target_amount"] = max(
                goals[category]["target_amount"],
                self._number(saving.get("target_amount")),
            )
            if saving.get("description"):
                goals[category]["description"] = saving.get("description")

        return list(goals.values())

    def _monthly_totals(self, records, date_field):
        monthly = defaultdict(float)

        for record in records:
            month_key = self._month_key(record.get(date_field))
            if month_key:
                monthly[month_key] += self._number(record.get("amount"))

        return dict(sorted(monthly.items()))

    def _predict_expenses(self, expenses_by_category, monthly_expenses):
        total_months = max(len(monthly_expenses), 1)
        total_expenses = sum(monthly_expenses.values()) or 1
        predictions = []

        for category, monthly_values in expenses_by_category.items():
            amounts = list(monthly_values.values())
            prediction = self._weighted_average(amounts[-self.forecast_window:])
            average_amount = self._average(amounts)
            previous_average = self._average(amounts[:-1])
            latest_amount = amounts[-1] if amounts else 0
            month_count = len(monthly_values)
            frequency = month_count / total_months
            confidence = min(0.95, 0.35 + (frequency * 0.4) + min(month_count, 6) * 0.04)

            if previous_average and latest_amount > previous_average * 1.1:
                trend = "increasing"
            elif previous_average and latest_amount < previous_average * 0.9:
                trend = "decreasing"
            else:
                trend = "steady"

            predictions.append({
                "category": category,
                "average_monthly_amount": round(average_amount, 2),
                "predicted_next_month_amount": round(prediction, 2),
                "month_count": month_count,
                "is_recurring": month_count >= 2 and frequency >= 0.4,
                "share_of_expenses_percent": round((sum(amounts) / total_expenses) * 100, 1),
                "trend": trend,
                "confidence": round(confidence, 2),
            })

        return sorted(predictions, key=lambda item: item["predicted_next_month_amount"], reverse=True)

    def _recommend_savings(self, savings_goals, suggested_pool):
        active_goals = []

        for goal in savings_goals:
            target = goal["target_amount"]
            current = goal["current_amount"]
            remaining = max(target - current, 0)
            progress = min((current / target) * 100, 100) if target else 0

            if target and remaining > 0:
                active_goals.append({
                    **goal,
                    "remaining_amount": remaining,
                    "progress_percent": progress,
                })

        if not active_goals:
            return []

        total_remaining = sum(goal["remaining_amount"] for goal in active_goals) or 1
        for goal in active_goals:
            underfunded_weight = (100 - goal["progress_percent"]) / 100
            shortfall_weight = goal["remaining_amount"] / total_remaining
            goal["priority_score"] = (underfunded_weight * 0.7) + (shortfall_weight * 0.3)

        total_score = sum(goal["priority_score"] for goal in active_goals) or 1
        recommendations = []

        for goal in sorted(active_goals, key=lambda item: item["priority_score"], reverse=True):
            allocation = min(goal["remaining_amount"], suggested_pool * (goal["priority_score"] / total_score))
            recommendations.append({
                "category": goal["category"],
                "description": goal["description"],
                "current_amount": round(goal["current_amount"], 2),
                "target_amount": round(goal["target_amount"], 2),
                "remaining_amount": round(goal["remaining_amount"], 2),
                "progress_percent": round(goal["progress_percent"], 1),
                "recommended_allocation": round(allocation, 2),
                "priority_score": round(goal["priority_score"], 3),
                "reason": self._allocation_reason(goal),
            })

        return recommendations

    def _build_insights(self, average_salary, predicted_expense_total, recommendations, expense_patterns):
        insights = []

        if average_salary:
            expense_ratio = (predicted_expense_total / average_salary) * 100
            insights.append(f"Predicted expenses use about {expense_ratio:.1f}% of average monthly salary.")
        else:
            insights.append("Add salary entries to improve allocation accuracy.")

        if recommendations:
            top = recommendations[0]
            insights.append(
                f"Prioritize {top['category']} because it is only {top['progress_percent']}% funded."
            )
        else:
            insights.append("Add target amounts to savings categories to unlock goal allocation recommendations.")

        recurring = [item for item in expense_patterns if item["is_recurring"]]
        if recurring:
            top_expense = recurring[0]
            insights.append(
                f"{top_expense['category']} looks recurring and may cost about KES {top_expense['predicted_next_month_amount']:,.0f} next month."
            )

        return insights

    def _allocation_reason(self, goal):
        return (
            f"{goal['category']} is {goal['progress_percent']:.1f}% complete with "
            f"KES {goal['remaining_amount']:,.0f} left to target."
        )

    def _next_month_label(self, monthly_salary, monthly_expenses):
        all_months = sorted(set(monthly_salary) | set(monthly_expenses))
        if not all_months:
            today = date.today()
            year, month = today.year, today.month
        else:
            year, month = [int(part) for part in all_months[-1].split("-")]

        month += 1
        if month > 12:
            year += 1
            month = 1

        return f"{year}-{month:02d}"

    def _weighted_average(self, values):
        if not values:
            return 0

        weights = list(range(1, len(values) + 1))
        return sum(value * weight for value, weight in zip(values, weights)) / sum(weights)

    def _average(self, values):
        return sum(values) / len(values) if values else 0

    def _month_key(self, value):
        if not value:
            return ""
        if hasattr(value, "strftime"):
            return value.strftime("%Y-%m")
        return str(value)[:7]

    def _clean_category(self, value):
        return (value or "other").strip().lower() or "other"

    def _number(self, value):
        if value is None:
            return 0
        if isinstance(value, Decimal):
            return float(value)
        try:
            return float(value)
        except (TypeError, ValueError):
            return 0
