import sys
from pathlib import Path

from flask import Flask, jsonify, request
from pymysql.err import IntegrityError, MySQLError
from werkzeug.security import check_password_hash, generate_password_hash

CURRENT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = CURRENT_DIR.parent
for import_path in (CURRENT_DIR, PROJECT_ROOT):
    if str(import_path) not in sys.path:
        sys.path.insert(0, str(import_path))

from db import get_db_connection
from chatbot.chatbot import generate_response
try:
    from routes.mpesa import mpesa_bp
except Exception:
    mpesa_bp = None

from smt_ml import SmartMoneyModel


def create_app():
    app = Flask(__name__)
    app.config["UPLOAD_FOLDER"] = "static/images/"
    smart_money_model = SmartMoneyModel()

    def request_data():
        return request.get_json(silent=True) or request.form

    def missing_fields(data, fields):
        return [field for field in fields if not data.get(field)]

    def db_error_response(error):
        app.logger.exception("Database error")
        return jsonify({
            "error": "Database error",
            "details": str(error),
        }), 503

    # signup endpoint 
    @app.route("/api/signup", methods=["POST"])
    def signup():
        data = request_data()
        missing = missing_fields(data, ["username", "email", "password", "phone"])
        if missing:
            return jsonify({"error": f"Missing required fields: {', '.join(missing)}"}), 400

        username = data["username"]
        email = data["email"]
        password = data["password"]
        phone = data["phone"]

        hashed_password = generate_password_hash(password)

        try:
            with get_db_connection() as connection:
                cursor = connection.cursor()
                sql = "INSERT INTO users (username, password, email, phone) VALUES (%s, %s, %s, %s)"
                data = (username, hashed_password, email, phone)
                cursor.execute(sql, data)
            return jsonify({"message": "Thank you for joining"})
        except IntegrityError:
            return jsonify({"error": "A user with that email already exists"}), 409
        except MySQLError as exc:
            return db_error_response(exc)

    # sign in endpoint 
    @app.route("/api/signin", methods=["POST"])
    def signin():
        data = request_data()
        missing = missing_fields(data, ["email", "password"])
        if missing:
            return jsonify({"error": f"Missing required fields: {', '.join(missing)}"}), 400

        email = data["email"]
        password = data["password"]

        try:
            with get_db_connection() as connection:
                cursor = connection.cursor()
                sql = "SELECT * FROM users WHERE email = %s"
                cursor.execute(sql, (email,))

                if cursor.rowcount == 0:
                    return jsonify({"message": "log in failed"})

                user = cursor.fetchone()
                if user is None or not check_password_hash(user["password"], password):
                    return jsonify({"message": "log in failed"})

            user = dict(user)
            user.pop("password", None)
            return jsonify({"message": "Log in successful", "user": user})
        except MySQLError as exc:
            return db_error_response(exc)

    @app.route("/api/logout", methods=["POST"])
    def logout():
        return jsonify({"message": "User logged out successfully"})












    @app.route("/api/expenses", methods=["POST"])
    def add_expense():
        data = request_data()
        user_id = data.get("user_id")
        amount = data.get("amount")
        category = data.get("category")
        description = data.get("description", "")
        expense_date = data.get("expense_date")

        if not user_id or not amount or not category or not expense_date:
            return jsonify({
                "error": "user_id, amount, category, and expense_date are required"
            }), 400

        try:
            with get_db_connection() as connection:
                cursor = connection.cursor()
                sql = """
                    INSERT INTO expenses (user_id, amount, category, description, expense_date)
                    VALUES (%s, %s, %s, %s, %s)
                """
                data = (user_id, amount, category, description, expense_date)
                cursor.execute(sql, data)
            return jsonify({"message": "Expense added successfully"})
        except MySQLError as exc:
            return db_error_response(exc)

    @app.route("/api/expenses", methods=["GET"])
    def view_expenses():
        user_id = request.args.get("user_id")
        if not user_id:
            return jsonify({"error": "user_id is required", "data": []}), 400

        try:
            with get_db_connection() as connection:
                cursor = connection.cursor()
                sql = """
                    SELECT id, user_id, amount, category, description, expense_date, created_at, updated_at
                    FROM expenses
                    WHERE user_id = %s
                    ORDER BY expense_date DESC, id DESC
                """
                cursor.execute(sql, (user_id,))
                expenses = cursor.fetchall()

            for expense in expenses:
                expense["amount"] = str(expense["amount"])
                expense["expense_date"] = expense["expense_date"].isoformat()
                expense["created_at"] = expense["created_at"].isoformat()
                expense["updated_at"] = expense["updated_at"].isoformat()

            return jsonify({"data": expenses})
        except MySQLError as exc:
            return db_error_response(exc)

    @app.route("/api/salary", methods=["POST"])
    def add_salary():
        data = request_data()
        user_id = data.get("user_id")
        amount = data.get("amount")
        description = data.get("description", "")
        salary_date = data.get("salary_date")

        if not user_id or not amount or not salary_date:
            return jsonify({
                "error": "user_id, amount, and salary_date are required"
            }), 400

        try:
            with get_db_connection() as connection:
                cursor = connection.cursor()
                sql = """
                    INSERT INTO salary (user_id, amount, description, salary_date)
                    VALUES (%s, %s, %s, %s)
                """
                insert_data = (user_id, amount, description, salary_date)
                cursor.execute(sql, insert_data)
            return jsonify({"message": "Salary added successfully"})
        except MySQLError as exc:
            return db_error_response(exc)

    @app.route("/api/salary", methods=["GET"])
    def view_salary():
        user_id = request.args.get("user_id")
        if not user_id:
            return jsonify({"error": "user_id is required", "data": []}), 400

        try:
            with get_db_connection() as connection:
                cursor = connection.cursor()
                sql = """
                    SELECT id, user_id, amount, description, salary_date, created_at, updated_at
                    FROM salary
                    WHERE user_id = %s
                    ORDER BY salary_date DESC, id DESC
                """
                cursor.execute(sql, (user_id,))
                salaries = cursor.fetchall()

            for salary_entry in salaries:
                salary_entry["amount"] = str(salary_entry["amount"])
                salary_entry["salary_date"] = salary_entry["salary_date"].isoformat()
                salary_entry["created_at"] = salary_entry["created_at"].isoformat()
                salary_entry["updated_at"] = salary_entry["updated_at"].isoformat()

            return jsonify({"data": salaries})
        except MySQLError as exc:
            return db_error_response(exc)


    @app.route("/api/savings", methods=["POST"])
    def add_saving():
        data = request_data()
        user_id = data.get("user_id")
        amount = data.get("amount")
        category = (data.get("category") or "").strip().lower()
        description = data.get("description", "")
        saving_date = data.get("saving_date")
        target_amount = data.get("target_amount") or None

        if not user_id or not amount or not category or not saving_date:
            return jsonify({
                "error": "user_id, amount, category, and saving_date are required"
            }), 400

        try:
            with get_db_connection() as connection:
                cursor = connection.cursor()
                select_sql = """
                    SELECT id, amount, description, target_amount
                    FROM savings
                    WHERE user_id = %s AND category = %s
                    ORDER BY id DESC
                    LIMIT 1
                """
                cursor.execute(select_sql, (user_id, category))
                existing = cursor.fetchone()

                if existing:
                    update_sql = """
                        UPDATE savings
                        SET amount = amount + %s,
                            saving_date = %s
                        WHERE id = %s
                    """
                    cursor.execute(update_sql, (amount, saving_date, existing["id"]))
                    return jsonify({"message": "Saving updated successfully"})

                insert_sql = """
                    INSERT INTO savings (user_id, amount, category, description, saving_date, target_amount)
                    VALUES (%s, %s, %s, %s, %s, %s)
                """
                insert_data = (user_id, amount, category, description, saving_date, target_amount)
                cursor.execute(insert_sql, insert_data)
            return jsonify({"message": "Saving added successfully"})
        except MySQLError as exc:
            return db_error_response(exc)

    @app.route("/api/savings", methods=["GET"])
    def view_savings():
        user_id = request.args.get("user_id")
        if not user_id:
            return jsonify({"error": "user_id is required", "data": []}), 400

        try:
            with get_db_connection() as connection:
                cursor = connection.cursor()
                sql = """
                    SELECT id, user_id, amount, category, description, saving_date, target_amount, created_at, updated_at
                    FROM savings
                    WHERE user_id = %s
                    ORDER BY saving_date DESC, id DESC
                """
                cursor.execute(sql, (user_id,))
                savings = cursor.fetchall()

            for saving in savings:
                saving["amount"] = str(saving["amount"])
                saving["saving_date"] = saving["saving_date"].isoformat()
                saving["target_amount"] = str(saving["target_amount"]) if saving["target_amount"] is not None else None
                saving["created_at"] = saving["created_at"].isoformat()
                saving["updated_at"] = saving["updated_at"].isoformat()

            return jsonify({"data": savings})
        except MySQLError as exc:
            return db_error_response(exc)

    @app.route("/api/future-analysis", methods=["GET"])
    def future_analysis():
        user_id = request.args.get("user_id")
        if not user_id:
            return jsonify({"error": "user_id is required"}), 400

        try:
            with get_db_connection() as connection:
                cursor = connection.cursor()

                cursor.execute(
                    """
                    SELECT amount, description, salary_date
                    FROM salary
                    WHERE user_id = %s
                    ORDER BY salary_date ASC, id ASC
                    """,
                    (user_id,),
                )
                salaries = cursor.fetchall()

                cursor.execute(
                    """
                    SELECT amount, category, description, expense_date
                    FROM expenses
                    WHERE user_id = %s
                    ORDER BY expense_date ASC, id ASC
                    """,
                    (user_id,),
                )
                expenses = cursor.fetchall()

                cursor.execute(
                    """
                    SELECT amount, category, description, saving_date, target_amount
                    FROM savings
                    WHERE user_id = %s
                    ORDER BY saving_date ASC, id ASC
                    """,
                    (user_id,),
                )
                savings = cursor.fetchall()

            analysis = smart_money_model.predict(salaries, expenses, savings)
            return jsonify({"data": analysis})
        except MySQLError as exc:
            return db_error_response(exc)
        except Exception as exc:
            app.logger.exception("Future analysis failed")
            return jsonify({"error": "Future analysis unavailable", "details": str(exc)}), 503


    @app.route("/api/chat", methods=["POST"])
    def chat():
        data = request_data()
        message = (data.get("message") if data else "") or ""
        if not str(message).strip():
            return jsonify({"error": "message is required"}), 400

        try:
            response = generate_response(message)
            return jsonify({"reply": response})
        except Exception as exc:
            app.logger.exception("Chat generation failed")
            return jsonify({"error": "Chat service unavailable", "details": str(exc)}), 503

    if mpesa_bp is not None:
        app.register_blueprint(mpesa_bp)

    @app.errorhandler(404)
    def not_found(error):
        return jsonify({"error": "Not found"}), 404

    @app.errorhandler(500)
    def server_error(error):
        app.logger.exception("Unhandled server error")
        return jsonify({"error": "Internal server error"}), 500

    @app.after_request
    def add_cors_headers(response):
        response.headers["Access-Control-Allow-Origin"] = "*"
        response.headers["Access-Control-Allow-Headers"] = "Content-Type, X-User-Id"
        response.headers["Access-Control-Allow-Methods"] = "GET, POST, PUT, DELETE, OPTIONS"
        return response

    return app

app = create_app()


if __name__ == "__main__":
    app.run(debug=True)
