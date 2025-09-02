from flask import Flask, render_template, request, redirect, url_for, session
from functools import wraps
import sqlite3

app = Flask(__name__)
app.secret_key = "your_secret_key_here"

# ----------------- Admin credentials -----------------
ADMIN_USERNAME = "admin"
ADMIN_PASSWORD = "admin123"

# ----------------- Login Required Decorator -----------------
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not session.get("admin_logged_in"):
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return decorated_function

# ----------------- Home Page -----------------
@app.route("/")
def home():
    return render_template("home.html", title="Home")

# ----------------- About Page -----------------
@app.route("/about")
def about():
    return render_template("about.html", title="About")

# ----------------- Contact Page -----------------
@app.route("/contact", methods=["GET", "POST"])
def contact():
    success = None
    if request.method == "POST":
        name = request.form.get("name")
        email = request.form.get("email")
        message = request.form.get("message")

        conn = sqlite3.connect("database.db")
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT, email TEXT, message TEXT
            )
        """)
        cursor.execute("INSERT INTO messages (name,email,message) VALUES (?,?,?)", (name,email,message))
        conn.commit()
        conn.close()

        success = "Your message has been submitted successfully!"

    return render_template("contact.html", title="Contact", success=success)

# ----------------- Login Page -----------------
@app.route("/login", methods=["GET", "POST"])
def login():
    error = ""
    if request.method == "POST":
        username = request.form.get("username")
        password = request.form.get("password")
        if username == ADMIN_USERNAME and password == ADMIN_PASSWORD:
            session["admin_logged_in"] = True
            return redirect(url_for("admin"))
        else:
            error = "Invalid credentials"
    return render_template("login.html", title="Login", error=error)

# ----------------- Logout -----------------
@app.route("/logout")
@login_required
def logout():
    session.pop("admin_logged_in", None)
    return redirect(url_for("login"))

# ----------------- Admin Panel -----------------
@app.route("/admin")
@login_required
def admin():
    search_query = request.args.get("search", "", type=str)
    page = request.args.get("page", 1, type=int)
    per_page = 5
    offset = (page - 1) * per_page
    sort_by = request.args.get("sort_by", "id")
    order = request.args.get("order", "asc")

    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()

    if search_query:
        like_query = f"%{search_query}%"
        cursor.execute("SELECT COUNT(*) FROM messages WHERE name LIKE ? OR email LIKE ? OR message LIKE ?",
                    (like_query, like_query, like_query))
        total_messages = cursor.fetchone()[0]

        cursor.execute(f"""
            SELECT * FROM messages
            WHERE name LIKE ? OR email LIKE ? OR message LIKE ?
            ORDER BY {sort_by} {order} LIMIT ? OFFSET ?
        """, (like_query, like_query, like_query, per_page, offset))
    else:
        cursor.execute("SELECT COUNT(*) FROM messages")
        total_messages = cursor.fetchone()[0]
        cursor.execute(f"SELECT * FROM messages ORDER BY {sort_by} {order} LIMIT ? OFFSET ?", (per_page, offset))

    messages = cursor.fetchall()
    conn.close()

    total_pages = (total_messages + per_page - 1) // per_page
    next_order = "desc" if order == "asc" else "asc"

    return render_template("admin.html", messages=messages, page=page, total_pages=total_pages,
                        search_query=search_query, sort_by=sort_by, order=order, next_order=next_order, title="Admin Panel")

# ----------------- Delete Message -----------------
@app.route("/delete/<int:id>")
@login_required
def delete_message(id):
    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()
    cursor.execute("DELETE FROM messages WHERE id = ?", (id,))
    conn.commit()
    conn.close()
    return redirect(url_for("admin"))

# ----------------- Edit Message -----------------
@app.route("/edit/<int:id>", methods=["GET", "POST"])
@login_required
def edit_message(id):
    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()

    if request.method == "POST":
        name = request.form.get("name")
        email = request.form.get("email")
        message = request.form.get("message")
        cursor.execute("UPDATE messages SET name=?, email=?, message=? WHERE id=?", (name,email,message,id))
        conn.commit()
        conn.close()
        return redirect(url_for("admin"))

    cursor.execute("SELECT * FROM messages WHERE id=?", (id,))
    msg = cursor.fetchone()
    conn.close()

    return render_template("edit_message.html", msg=msg, title="Edit Message")

# ----------------- Run App -----------------
if __name__ == "__main__":
    app.run(debug=True)
