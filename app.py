import os
import json
from flask import Flask, render_template, request, redirect, session, url_for
from werkzeug.security import generate_password_hash, check_password_hash

from utils.database import get_db_connection
from utils.pdf_reader import extract_pdf_text
from utils.docx_reader import extract_docx_text
from utils.ai_analyzer import ai_resume_analysis

app = Flask(__name__)
app.secret_key = "your_secret_key_here"

UPLOAD_FOLDER = "static/uploads"
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER

@app.route("/")
def home():
    return render_template("login.html")
@app.route("/logout")

def logout():

    session.clear()

    return redirect("/login")

@app.route("/index")
def index():
    return render_template("index.html")

@app.route("/signup")
def signup():
    return render_template("signup.html")

@app.route("/register", methods=["POST"])
def register():

    name = request.form["name"]
    email = request.form["email"]
    password = request.form["password"]
    confirm_password = request.form["confirm_password"]

    if password != confirm_password:
        return "Passwords do not match"

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    # Check if email already exists
    cursor.execute(
        "SELECT * FROM users WHERE email=%s",
        (email,)
    )

    user = cursor.fetchone()

    if user:
        cursor.close()
        conn.close()
        return "Email already registered"

    hashed_password = generate_password_hash(password)

    cursor.execute(
        """
        INSERT INTO users(name,email,password)
        VALUES(%s,%s,%s)
        """,
        (name, email, hashed_password)
    )

    conn.commit()

    cursor.close()
    conn.close()

    return redirect("/login")

@app.route("/login")
def login():
    return render_template("login.html")

@app.route("/login_user", methods=["POST"])
def login_user():

    email = request.form["email"]
    password = request.form["password"]

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute(
        "SELECT * FROM users WHERE email=%s",
        (email,)
    )

    user = cursor.fetchone()

    cursor.close()
    conn.close()

    if user and check_password_hash(user["password"], password):

        session["user_id"] = user["id"]
        session["user_name"] = user["name"]

        return redirect("/dashboard")

    return "Invalid Email or Password"

@app.route("/dashboard")
def dashboard():
    

    if "user_id" not in session:
        return redirect("/login")

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    # Total analyses
    cursor.execute("""
        SELECT COUNT(*) AS total
        FROM analyses
        WHERE user_id=%s
    """, (session["user_id"],))

    total = cursor.fetchone()["total"]

    # Highest Resume Score
    cursor.execute("""
        SELECT MAX(score) AS best_score
        FROM analyses
        WHERE user_id=%s
    """, (session["user_id"],))

    best_score = cursor.fetchone()["best_score"] or 0

    # Highest ATS Score
    cursor.execute("""
        SELECT MAX(ats_score) AS best_ats
        FROM analyses
        WHERE user_id=%s
    """, (session["user_id"],))

    best_ats = cursor.fetchone()["best_ats"] or 0

    # Average Resume Score
    cursor.execute("""
        SELECT AVG(score) AS avg_score
        FROM analyses
        WHERE user_id=%s
    """, (session["user_id"],))

    avg_score = cursor.fetchone()["avg_score"] or 0

    # Recent Analyses
    cursor.execute("""
    SELECT
        resume_name,
        job_description,
        score,
        ats_score,
        created_at
    FROM analyses
    WHERE user_id=%s
    ORDER BY created_at DESC
    LIMIT 5
    """, (session["user_id"],))

    recent = cursor.fetchall()

    cursor.close()
    conn.close()

    return render_template(
        "dashboard.html",
        total=total,
        best_score=best_score,
        best_ats=best_ats,
        avg_score=round(avg_score),
        recent=recent,
        user=session["user_name"]
    )




@app.route("/profile")
def profile():

    if "user_id" not in session:
        return redirect("/login")

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute(
        "SELECT * FROM users WHERE id=%s",
        (session["user_id"],)
    )
    user = cursor.fetchone()

    cursor.execute("""
        SELECT
            COUNT(*) total,
            MAX(score) best_score,
            MAX(ats_score) best_ats,
            ROUND(AVG(score),1) avg_score
        FROM analyses
        WHERE user_id=%s
    """,(session["user_id"],))

    stats = cursor.fetchone()

    cursor.close()
    conn.close()

    return render_template(
        "profile.html",
        user=user,
        stats=stats
    )



@app.route("/history")
def history():

    if "user_id" not in session:
        return redirect("/login")

    search = request.args.get("search", "")

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    if search:

        cursor.execute("""
            SELECT *
            FROM analyses
            WHERE user_id=%s
            AND (
                resume_name LIKE %s
                OR job_description LIKE %s
            )
            ORDER BY created_at DESC
        """,
        (
            session["user_id"],
            "%" + search + "%",
            "%" + search + "%"
        ))

    else:

        cursor.execute("""
            SELECT *
            FROM analyses
            WHERE user_id=%s
            ORDER BY created_at DESC
        """,(session["user_id"],))

    history = cursor.fetchall()

    cursor.close()
    conn.close()

    return render_template(
        "history.html",
        analyses=history,
        search=search
    )
@app.route("/analysis/<int:id>")
def view_analysis(id):

    if "user_id" not in session:
        return redirect("/login")

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("""
        SELECT *
        FROM analyses
        WHERE id=%s AND user_id=%s
    """, (id, session["user_id"]))

    record = cursor.fetchone()

    cursor.close()
    conn.close()

    if not record:
        return "Analysis not found"

    analysis = json.loads(record["analysis_json"])

    return render_template(
        "result.html",
        analysis=analysis,
        resume_text=record["resume_text"]
    )

@app.route("/delete_analysis/<int:id>")
def delete_analysis(id):

    if "user_id" not in session:
        return redirect("/login")

    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("""
        DELETE FROM analyses
        WHERE id=%s
        AND user_id=%s
    """, (id, session["user_id"]))

    conn.commit()

    cursor.close()
    conn.close()

    return redirect("/history")

@app.route("/upload", methods=["POST"])
def upload():
    if "user_id" not in session:
        return redirect("/login")

    resume = request.files["resume"]
    job_description = request.form["job_description"]
    

    if resume.filename == "":
        return "No file selected"

    filepath = os.path.join(app.config["UPLOAD_FOLDER"], resume.filename)

    resume.save(filepath)

    filename = resume.filename.lower()

    if filename.endswith(".pdf"):
        text = extract_pdf_text(filepath)

    elif filename.endswith(".docx"):
        text = extract_docx_text(filepath)

    else:
        return "Unsupported File Format"


    analysis = ai_resume_analysis(
        text,
        job_description
    )

    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("""
    INSERT INTO analyses
    (user_id, resume_name, resume_text, job_description,
    analysis_json, score, ats_score)
    VALUES (%s,%s,%s,%s,%s,%s,%s)
    """, (
        session["user_id"],
        resume.filename,
        text,
        job_description,
        json.dumps(analysis),
        analysis["score"],
        analysis["ats_score"]
    ))

    conn.commit()

    cursor.close()
    conn.close()
    return render_template(
        "result.html",
        analysis=analysis,
        resume_text=text
    )

if __name__ == "__main__":
    app.run(debug=True)

