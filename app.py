import os
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, flash, session, g
from werkzeug.security import generate_password_hash, check_password_hash
from db import get_connection

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY", "dev-secret")


def query_one(sql, params=None):
    conn = get_connection()
    cur = conn.cursor(dictionary=True)
    cur.execute(sql, params or {})
    row = cur.fetchone()
    cur.close()
    conn.close()
    return row


def query_all(sql, params=None):
    conn = get_connection()
    cur = conn.cursor(dictionary=True)
    cur.execute(sql, params or {})
    rows = cur.fetchall()
    cur.close()
    conn.close()
    return rows


def execute(sql, params=None):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(sql, params or {})
    conn.commit()
    last_id = cur.lastrowid
    cur.close()
    conn.close()
    return last_id


# Auth utilities
def get_user_by_id(user_id):
    return query_one("SELECT id, name, email FROM users WHERE id=%(id)s", {"id": user_id})


def get_user_by_email(email):
    return query_one("SELECT * FROM users WHERE email=%(email)s", {"email": email})


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get("user_id"):
            flash("Please log in to continue", "warning")
            return redirect(url_for("login", next=request.path))
        return view(*args, **kwargs)
    return wrapped


@app.before_request
def load_logged_in_user():
    user_id = session.get("user_id")
    g.user = get_user_by_id(user_id) if user_id else None


@app.route("/")
def home():
    if session.get("user_id"):
        return redirect(url_for("dashboard"))
    try:
        idea_count = query_one("SELECT COUNT(*) AS c FROM ideas")
        category_count = query_one("SELECT COUNT(*) AS c FROM categories")
        team_count = query_one("SELECT COUNT(*) AS c FROM teams")
    except Exception:
        idea_count = {"c": 0}
        category_count = {"c": 0}
        team_count = {"c": 0}
    return render_template("home.html", idea_count=idea_count["c"], category_count=category_count["c"], team_count=team_count["c"]) 


@app.route("/dashboard")
@login_required
def dashboard():
    try:
        idea_count = query_one("SELECT COUNT(*) AS c FROM ideas")
        category_count = query_one("SELECT COUNT(*) AS c FROM categories")
        team_count = query_one("SELECT COUNT(*) AS c FROM teams")
    except Exception:
        idea_count = {"c": 0}
        category_count = {"c": 0}
        team_count = {"c": 0}
    return render_template("dashboard.html", idea_count=idea_count["c"], category_count=category_count["c"], team_count=team_count["c"]) 


# Ideas CRUD
@app.route("/ideas")
@login_required
def ideas_list():
    rows = query_all(
        """
        SELECT i.id, i.title, i.status, c.name AS category, t.name AS team
        FROM ideas i
        LEFT JOIN categories c ON i.category_id = c.id
        LEFT JOIN teams t ON i.team_id = t.id
        ORDER BY i.id DESC
        """
    )
    return render_template("ideas_list.html", ideas=rows)


@app.route("/ideas/<int:idea_id>")
@login_required
def idea_detail(idea_id):
    idea = query_one(
        """
        SELECT i.*, c.name AS category, t.name AS team
        FROM ideas i
        LEFT JOIN categories c ON i.category_id = c.id
        LEFT JOIN teams t ON i.team_id = t.id
        WHERE i.id = %(id)s
        """,
        {"id": idea_id},
    )
    if not idea:
        flash("Idea not found", "warning")
        return redirect(url_for("ideas_list"))
    return render_template("idea_detail.html", idea=idea)


@app.route("/ideas/new", methods=["GET", "POST"])
@login_required
def idea_create():
    if request.method == "POST":
        title = request.form.get("title")
        description = request.form.get("description")
        category_id = request.form.get("category_id") or None
        team_id = request.form.get("team_id") or None
        status = request.form.get("status") or "draft"
        if not title:
            flash("Title is required", "danger")
            return redirect(url_for("idea_create"))
        execute(
            """
            INSERT INTO ideas(title, description, category_id, team_id, status)
            VALUES (%(title)s, %(description)s, %(category_id)s, %(team_id)s, %(status)s)
            """,
            {
                "title": title,
                "description": description,
                "category_id": category_id,
                "team_id": team_id,
                "status": status,
            },
        )
        flash("Idea created", "success")
        return redirect(url_for("ideas_list"))
    categories = query_all("SELECT id, name FROM categories ORDER BY name")
    teams = query_all("SELECT id, name FROM teams ORDER BY name")
    return render_template("idea_form.html", categories=categories, teams=teams, idea=None)


@app.route("/ideas/<int:idea_id>/edit", methods=["GET", "POST"])
@login_required
def idea_edit(idea_id):
    if request.method == "POST":
        title = request.form.get("title")
        description = request.form.get("description")
        category_id = request.form.get("category_id") or None
        team_id = request.form.get("serial no") or None
        status = request.form.get("status") or "draft"
        if not title:
            flash("Title is required", "danger")
            return redirect(url_for("idea_edit", idea_id=idea_id))
        execute(
            """
            UPDATE ideas SET title=%(title)s, description=%(description)s,
            category_id=%(category_id)s, team_id=%(team_id)s, status=%(status)s
            WHERE id=%(id)s
            """,
            {
                "title": title,
                "description": description,
                "category_id": category_id,
                "team_id": team_id,
                "status": status,
                "id": idea_id,
            },
        )
        flash("Idea updated", "success")
        return redirect(url_for("idea_detail", idea_id=idea_id))
    idea = query_one("SELECT * FROM ideas WHERE id=%(id)s", {"id": idea_id})
    if not idea:
        flash("Idea not found", "warning")
        return redirect(url_for("ideas_list"))
    categories = query_all("SELECT id, name FROM categories ORDER BY name")
    teams = query_all("SELECT id, name FROM teams ORDER BY name")
    return render_template("idea_form.html", categories=categories, teams=teams, idea=idea)


@app.route("/ideas/<int:idea_id>/delete", methods=["POST"]) 
@login_required
def idea_delete(idea_id):
    execute("DELETE FROM ideas WHERE id=%(id)s", {"id": idea_id})
    flash("Idea deleted", "info")
    return redirect(url_for("ideas_list"))


# Categories CRUD (list + add simple)
@app.route("/categories")
@login_required
def categories_list():
    categories = query_all("SELECT * FROM categories ORDER BY name")
    return render_template("categories_list.html", categories=categories)


@app.route("/categories/new", methods=["GET", "POST"]) 
@login_required
def category_create():
    if request.method == "POST":
        name = request.form.get("name")
        description = request.form.get("description")
        if not name:
            flash("Name is required", "danger")
            return redirect(url_for("category_create"))
        execute(
            "INSERT INTO categories(name, description) VALUES (%(name)s, %(description)s)",
            {"name": name, "description": description},
        )
        flash("Category created", "success")
        return redirect(url_for("categories_list"))
    return render_template("category_form.html")


# Teams CRUD (list + add simple)
@app.route("/teams")
def teams_list():
    return render_template("teams_list.html")


@app.route("/teams/new", methods=["GET", "POST"]) 
@login_required
def team_create():
    if request.method == "POST":
        name = request.form.get("name")
        if not name:
            flash("Name is required", "danger")
            return redirect(url_for("team_create"))
        execute("INSERT INTO teams(name) VALUES (%(name)s)", {"name": name})
        flash("Team created", "success")
        return redirect(url_for("teams_list"))
    return render_template("team_form.html")


# Extra modules
@app.route("/profile")
@login_required
def profile():
    return render_template("profile.html", user=g.user)


@app.route("/settings", methods=["GET", "POST"])
@login_required
def settings():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        current_pw = request.form.get("current_password", "")
        new_pw = request.form.get("new_password", "")
        # Update name
        if name:
            execute("UPDATE users SET name=%(n)s WHERE id=%(id)s", {"n": name, "id": g.user["id"]})
            flash("Name updated", "success")
        # Change password only if both provided and current matches
        if current_pw and new_pw:
            full_user = get_user_by_id(g.user["id"]) or {}
            # get_user_by_id does not return password_hash; fetch directly
            user_row = query_one("SELECT id, password_hash FROM users WHERE id=%(id)s", {"id": g.user["id"]})
            if user_row and check_password_hash(user_row.get("password_hash", ""), current_pw):
                execute("UPDATE users SET password_hash=%(h)s WHERE id=%(id)s", {"h": generate_password_hash(new_pw), "id": g.user["id"]})
                flash("Password updated", "success")
            else:
                flash("Current password is incorrect", "danger")
        return redirect(url_for("settings"))
    return render_template("settings.html", user=g.user)


@app.route("/reports")
@login_required
def reports():
    counts = {
        "ideas": query_one("SELECT COUNT(*) c FROM ideas")["c"],
        "categories": query_one("SELECT COUNT(*) c FROM categories")["c"],
        "teams": query_one("SELECT COUNT(*) c FROM teams")["c"],
    }
    by_status = query_all("SELECT status, COUNT(*) c FROM ideas GROUP BY status")
    return render_template("reports.html", counts=counts, by_status=by_status)


@app.route("/about")
def about():
    return render_template("about.html")

# Auth routes (outside dashboard layout)
@app.route("/signup", methods=["GET", "POST"])
def signup():
    if session.get("user_id"):
        return redirect(url_for("dashboard"))
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        if not name or not email or not password:
            flash("All fields are required", "danger")
            return redirect(url_for("signup"))
        existing = get_user_by_email(email)
        if existing:
            flash("Email already registered", "warning")
            return redirect(url_for("signup"))
        pw_hash = generate_password_hash(password)
        user_id = execute(
            "INSERT INTO users(name, email, password_hash) VALUES (%(name)s, %(email)s, %(pw)s)",
            {"name": name, "email": email, "pw": pw_hash},
        )
        session["user_id"] = user_id
        flash("Welcome to Idea Forge!", "success")
        return redirect(url_for("dashboard"))
    return render_template("auth/signup.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if session.get("user_id"):
        return redirect(url_for("dashboard"))
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        user = get_user_by_email(email)
        if not user or not check_password_hash(user.get("password_hash", ""), password):
            flash("Invalid email or password", "danger")
            return redirect(url_for("login"))
        session["user_id"] = user["id"]
        flash("Logged in successfully", "success")
        next_url = request.args.get("next")
        return redirect(next_url or url_for("dashboard"))
    return render_template("auth/login.html")


@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out", "info")
    return redirect(url_for("login"))


if __name__ == "__main__":
    app.run(debug=True)
