from flask import Flask, render_template, request, redirect, session

try:
    from task.db import get_db_connection
except Exception:
    from db import get_db_connection

from werkzeug.security import generate_password_hash, check_password_hash
from datetime import date

app = Flask(__name__)
app.secret_key = "task_secret_key"


@app.route("/")
def home():
    if "user_id" in session:
        return redirect("/dashboard")
    return render_template("home.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form["username"]
        email = request.form["email"]
        raw_password = request.form["password"]

        password = generate_password_hash(raw_password)

        conn = get_db_connection()
        cursor = conn.cursor()

        cursor.execute(
            "INSERT INTO users (username, email, password) VALUES (?, ?, ?)",
            (username, email, password)
        )

        conn.commit()
        cursor.close()
        conn.close()

        return redirect("/login")

    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        cursor.execute(
            "SELECT * FROM users WHERE username=?",
            (username,)
        )

        user = cursor.fetchone()

        cursor.close()
        conn.close()

        if user and check_password_hash(user["password"], password):
            session["user_id"] = user["user_id"]
            session["username"] = user["username"]

            return redirect("/dashboard")

        else:
            return "Invalid credentials"

    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")


@app.route("/dashboard")
def dashboard():
    if "user_id" not in session:
        return redirect("/login")

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute(
        "SELECT * FROM tasks WHERE user_id=?",
        (session["user_id"],)
    )

    tasks = cursor.fetchall()

    total_tasks = len(tasks)
    completed_tasks = sum(1 for t in tasks if t["status"] == "Completed")
    pending_tasks = sum(1 for t in tasks if t["status"] == "Pending")
    in_progress_tasks = sum(1 for t in tasks if t["status"] == "In Progress")

    progress = int((completed_tasks / total_tasks) * 100) if total_tasks > 0 else 0
    today = date.today()

    cursor.close()
    conn.close()

    return render_template(
        "dashboard.html",
        tasks=tasks,
        total_tasks=total_tasks,
        completed_tasks=completed_tasks,
        pending_tasks=pending_tasks,
        in_progress_tasks=in_progress_tasks,
        progress=progress,
        today=today
    )


@app.route("/edit_task/<int:task_id>", methods=["GET", "POST"])
def edit_task(task_id):

    if "user_id" not in session:
        return redirect("/login")

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    if request.method == "POST":

        title = request.form["title"]
        description = request.form["description"]
        priority = request.form["priority"]
        status = request.form["status"]
        due_date = request.form["due_date"]

        cursor.execute(
            """
            UPDATE tasks
            SET title=?, description=?, priority=?, status=?, due_date=?
            WHERE task_id=? AND user_id=?
            """,
            (
                title,
                description,
                priority,
                status,
                due_date,
                task_id,
                session["user_id"]
            )
        )

        conn.commit()

        cursor.close()
        conn.close()

        return redirect("/dashboard")

    cursor.execute(
        "SELECT * FROM tasks WHERE task_id=? AND user_id=?",
        (task_id, session["user_id"])
    )

    task = cursor.fetchone()

    cursor.close()
    conn.close()

    return render_template("edit_task.html", task=task)


@app.route("/delete_task/<int:task_id>")
def delete_task(task_id):

    if "user_id" not in session:
        return redirect("/login")

    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute(
        "DELETE FROM tasks WHERE task_id=? AND user_id=?",
        (task_id, session["user_id"])
    )

    conn.commit()

    cursor.close()
    conn.close()

    return redirect("/dashboard")


@app.route("/toggle_status/<int:task_id>")
def toggle_status(task_id):

    if "user_id" not in session:
        return redirect("/login")

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute(
        "SELECT status FROM tasks WHERE task_id=? AND user_id=?",
        (task_id, session["user_id"])
    )

    task = cursor.fetchone()

    if task:

        current_status = task["status"]

        if current_status == "Pending":
            new_status = "In Progress"

        elif current_status == "In Progress":
            new_status = "Completed"

        else:
            new_status = "Completed"

        cursor.execute(
            "UPDATE tasks SET status=? WHERE task_id=? AND user_id=?",
            (new_status, task_id, session["user_id"])
        )

        conn.commit()

    cursor.close()
    conn.close()

    return redirect("/dashboard")


@app.route("/add_task", methods=["GET", "POST"])
def add_task():

    if "user_id" not in session:
        return redirect("/login")

    if request.method == "POST":

        title = request.form["title"]
        description = request.form["description"]
        priority = request.form["priority"]
        due_date = request.form["due_date"]

        conn = get_db_connection()
        cursor = conn.cursor()

        cursor.execute(
            """
            INSERT INTO tasks
            (user_id, title, description, priority, status, due_date)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                session["user_id"],
                title,
                description,
                priority,
                "Pending",
                due_date
            )
        )

        conn.commit()

        cursor.close()
        conn.close()

        return redirect("/dashboard")

    return render_template("add_task.html")


if __name__ == "__main__":
    app.run(debug=True)