from flask import Flask, render_template, request, redirect, url_for, session, flash
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
import sqlite3
import os
import bcrypt
import re

app = Flask(__name__)

limiter = Limiter(
    get_remote_address,
    app=app
)

# Insecure secret key
app.secret_key = "insecure_secret_key"
#FIX: Use a secure secret key from environment variable
"""
app.secret_key = os.environ.get("SECRET_KEY", "random_secure_key")
"""

# Debug enabled in production
app.debug = True
#FIX: Disable debug mode in production
"""
app.debug = os.environ.get("FLASK_DEBUG", "False").lower() == "true"
"""


def init_db():
    conn = sqlite3.connect("app.db")
    c = conn.cursor()
    
    # Create users table with plaintext passwords
    c.execute("""CREATE TABLE IF NOT EXISTS users
                 (id INTEGER PRIMARY KEY, username TEXT, password TEXT, is_admin INTEGER DEFAULT 0)""")
    
    #FIX: Store password hashes instead of plaintext
    """
    c.execute('''CREATE TABLE IF NOT EXISTS users
                 (id INTEGER PRIMARY KEY, username TEXT, password_hash TEXT, is_admin INTEGER DEFAULT 0)''')
    """
    
    c.execute("""CREATE TABLE IF NOT EXISTS posts
                 (id INTEGER PRIMARY KEY, title TEXT, content TEXT, user_id INTEGER)""")
    
 
    c.execute("SELECT * FROM users WHERE username='admin'")
    if not c.fetchone():
        # Storing admin password in plaintext
        c.execute("INSERT INTO users (username, password, is_admin) VALUES ('admin', 'plaintext_admin_password', 1)")

        #FIX: Use hashed password for admin account
        """
        hashed_password = bcrypt.hashpw('secure_admin_password'.encode('utf-8'), bcrypt.gensalt())
        c.execute("INSERT INTO users (username, password_hash, is_admin) VALUES ('admin', ?, 1)", 
                 (hashed_password,))
        """
        
    conn.commit()
    conn.close()

init_db()


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":

        # No password hashing or validation
        username = request.form["username"]
        password = request.form["password"] 

        #FIX: Implement strong password policy and hash passwords
        """if len(password) < 8:
            flash("Password must be at least 8 characters long")
            return redirect(url_for("register"))
        if not re.search(r"[A-Z]", password):
            flash("Password must contain at least one uppercase letter")
            return redirect(url_for("register"))
        if not re.search(r"[a-z]", password):
            flash("Password must contain at least one lowercase letter")
            return redirect(url_for("register"))
        if not re.search(r"[0-9]", password):
            flash("Password must contain at least one number")
            return redirect(url_for("register"))
        
        hashed_password = bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt())"""
        
        
        conn = sqlite3.connect("app.db")
        c = conn.cursor()
        
        c.execute("SELECT * FROM users WHERE username=?", (username,))
        if c.fetchone():
            flash("Username already exists")
            return redirect(url_for("register"))
        
        # Insert user with plaintext password
        c.execute("INSERT INTO users (username, password) VALUES (?, ?)", (username, password))

        #FIX: Store hashed password
        """
        c.execute("INSERT INTO users (username, password_hash) VALUES (?, ?)", (username, hashed_password))
        """
        conn.commit()
        conn.close()
        
        flash("Registration successful. Please login.")
        return redirect(url_for("login"))
    
    return render_template("register.html")

@app.route("/login", methods=["GET", "POST"])
#Rate limiting to prevent brute-force attacks
#@limiter.limit("1/second")
def login():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]
        
        conn = sqlite3.connect("app.db")
        c = conn.cursor()
        
        # SQL Injection possible
        query = f"SELECT * FROM users WHERE username='{username}' AND password='{password}'"
        c.execute(query)
        user = c.fetchone()

        #FIX: Use parameterized query to prevent SQL injection
        """
        c.execute("SELECT * FROM users WHERE username=?", (username,))
        user = c.fetchone()
        
        if user and bcrypt.checkpw(password.encode("utf-8"), user[2]):
            session["user_id"] = user[0]
            session["username"] = user[1]
            session["is_admin"] = user[3]
            flash("Login successful!")
            return redirect(url_for("dashboard"))
        """
        
        conn.close()
        
        if user:
            session["user_id"] = user[0]
            session["username"] = user[1]
            session["is_admin"] = user[3]
            flash("Login successful!")
            return redirect(url_for("dashboard"))
        else:
            flash("Invalid credentials")
    
    return render_template("login.html")

@app.route("/dashboard")
def dashboard():
    if "user_id" not in session:
        return redirect(url_for("login"))
    
    conn = sqlite3.connect("app.db")
    c = conn.cursor()
    
    c.execute("SELECT * FROM posts WHERE user_id=?", (session["user_id"],))
    posts = c.fetchall()
    
    conn.close()
    
    return render_template("dashboard.html", posts=posts)

@app.route("/create_post", methods=["GET", "POST"])
def create_post():
    if "user_id" not in session:
        return redirect(url_for("login"))
    
    if request.method == "POST":
        title = request.form["title"]
        content = request.form["content"]
        
        conn = sqlite3.connect("app.db")
        c = conn.cursor()
        
        c.execute("INSERT INTO posts (title, content, user_id) VALUES (?, ?, ?)", 
                 (title, content, session["user_id"]))
        conn.commit()
        conn.close()
        
        flash("Post created successfully!")
        return redirect(url_for("dashboard"))
    
    return render_template("create_post.html")

@app.route("/search")
def search():
    query = request.args.get("q", "")
    
    conn = sqlite3.connect("app.db")
    c = conn.cursor()

    # SQL Injection possible
    c.execute(f"SELECT * FROM posts WHERE title LIKE '%{query}%' OR content LIKE '%{query}%'")
    
    #FIX: Use parameterized query to prevent SQL injection
    """c.execute("SELECT * FROM posts WHERE title LIKE ? OR content LIKE ?", 
             ('%' + query + '%', '%' + query + '%'))"""

    results = c.fetchall()
    
    conn.close()
    
    return render_template("search.html", results=results, query=query)

@app.route("/admin")
def admin_panel():
    # No proper authorization check for panel access
    if not session.get("is_admin"):
        flash("Access denied")
        return redirect(url_for("dashboard"))

    #FIX: Proper authorization check
    """
    if "user_id" not in session:
        return redirect(url_for("login"))
    
    conn = sqlite3.connect("app.db")
    c = conn.cursor()
    c.execute("SELECT is_admin FROM users WHERE id=?", (session["user_id"],))
    user = c.fetchone()
    conn.close()
    
    if not user or not user[0]:
        flash("Access denied: Admin privileges required")
        return redirect(url_for("dashboard"))
    """
    
    conn = sqlite3.connect("app.db")
    c = conn.cursor()
    
    c.execute("SELECT * FROM users")
    users = c.fetchall()
    
    c.execute("SELECT * FROM posts")
    posts = c.fetchall()
    
    conn.close()
    
    return render_template("admin.html", users=users, posts=posts)

@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out")
    return redirect(url_for("index"))

if __name__ == "__main__":
    app.run() 