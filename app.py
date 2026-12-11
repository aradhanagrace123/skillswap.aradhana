from dotenv import load_dotenv
load_dotenv()
import os
from flask import Flask, render_template, request, redirect, url_for, session, flash
import psycopg2
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
# Set SECRET_KEY in the hosting dashboard. The fallback is only for local testing.
app.secret_key = os.getenv("SECRET_KEY", "local-development-key-change-this")

DATABASE_URL = os.getenv("DATABASE_URL")

DB_CONFIG = {
    "host": os.getenv("DB_HOST", "localhost"),
    "database": os.getenv("DB_NAME", "skillswap"),
    "user": os.getenv("DB_USER", "postgres"),
    "password": os.getenv("DB_PASSWORD", ""),
    "port": int(os.getenv("DB_PORT", "5432"))
}


def get_db():
    # Hosted PostgreSQL providers supply DATABASE_URL.
    if DATABASE_URL:
        return psycopg2.connect(DATABASE_URL, sslmode="require")
    # Local development uses the individual DB_* variables.
    return psycopg2.connect(**DB_CONFIG)


app.config.update(
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=bool(os.getenv("RENDER_EXTERNAL_URL"))
)


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form["name"].strip()
        email = request.form["email"].strip().lower()
        password = request.form["password"]

        try:
            with get_db() as conn:
                with conn.cursor() as cur:
                    cur.execute(
                        "SELECT student_id FROM students WHERE email = %s",
                        (email,)
                    )

                    if cur.fetchone():
                        flash("This email is already registered.")
                        return redirect(url_for("register"))

                    hashed_password = generate_password_hash(password)

                    cur.execute(
                        """
                        INSERT INTO students (name, email, password)
                        VALUES (%s, %s, %s)
                        """,
                        (name, email, hashed_password)
                    )

            flash("Account created successfully! Please login.")
            return redirect(url_for("login"))

        except Exception as e:
            print("REGISTRATION ERROR:", repr(e))
            flash("Registration failed. Check the Terminal error.")

    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form["email"].strip().lower()
        password = request.form["password"]

        try:
            with get_db() as conn:
                with conn.cursor() as cur:
                    cur.execute(
                        """
                        SELECT student_id, name, password
                        FROM students
                        WHERE email = %s
                        """,
                        (email,)
                    )
                    student = cur.fetchone()

            if student and check_password_hash(student[2], password):
                session["student_id"] = student[0]
                session["student_name"] = student[1]
                return redirect(url_for("dashboard"))

            flash("Invalid email or password.")

        except Exception as e:
            print("LOGIN ERROR:", repr(e))
            flash("Login failed. Check the Terminal error.")

    return render_template("login.html")

@app.route("/dashboard")
def dashboard():
    if "student_id" not in session:
        return redirect(url_for("login"))

    conn = get_db()
    cur = conn.cursor()

    cur.execute(
        "SELECT skill_name, skill_type, description FROM skills WHERE student_id = %s",
        (session["student_id"],)
    )
    my_skills = cur.fetchall()

    cur.close()
    conn.close()

    return render_template("dashboard.html", skills=my_skills)



def show_skills(skill_type=None, page_title="Explore Skills"):
    if "student_id" not in session:
        return redirect(url_for("login"))

    search_query = request.args.get("q", "").strip()

    conn = get_db()
    cur = conn.cursor()

    sql = """
        SELECT students.name, skills.skill_name,
               skills.skill_type, skills.description
        FROM skills
        JOIN students ON students.student_id = skills.student_id
    """

    conditions = []
    params = []

    if skill_type:
        conditions.append("LOWER(skills.skill_type) = LOWER(%s)")
        params.append(skill_type)

    if search_query:
        conditions.append("skills.skill_name ILIKE %s")
        params.append("%" + search_query + "%")

    if conditions:
        sql += " WHERE " + " AND ".join(conditions)

    sql += " ORDER BY skills.created_at DESC"

    cur.execute(sql, tuple(params))
    skills = cur.fetchall()

    cur.close()
    conn.close()

    return render_template(
        "explore.html",
        skills=skills,
        search_query=search_query,
        page_title=page_title
    )


@app.route("/explore")
def explore():
    return show_skills()


@app.route("/learn")
def learn():
    return show_skills("Learning", "Learn Skills")


@app.route("/teach")
def teach():
    return show_skills("Teaching", "Teach Skills")



@app.route("/add-skill", methods=["GET", "POST"])
def add_skill():
    if "student_id" not in session:
        return redirect(url_for("login"))

    if request.method == "POST":
        skill_name = request.form["skill_name"]
        skill_type = request.form["skill_type"]
        description = request.form["description"]

        conn = get_db()
        cur = conn.cursor()

        cur.execute("""
            INSERT INTO skills
            (student_id, skill_name, skill_type, description)
            VALUES (%s, %s, %s, %s)
        """, (
            session["student_id"],
            skill_name,
            skill_type,
            description
        ))

        conn.commit()
        cur.close()
        conn.close()

        flash("Your skill was added successfully!")
        return redirect(url_for("dashboard"))

    return render_template("add_skill.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("home"))


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", "5000")), debug=os.getenv("FLASK_DEBUG") == "1")
