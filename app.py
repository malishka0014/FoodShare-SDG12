from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
from werkzeug.security import generate_password_hash, check_password_hash
import sqlite3, os
from functools import wraps

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "change-this-secret-key-for-production")
DB_PATH = os.path.join(os.path.dirname(__file__), "foodshare.db")

def db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with db() as con:
        con.executescript("""
        CREATE TABLE IF NOT EXISTS users(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL, email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL, role TEXT NOT NULL DEFAULT 'member'
        );
        CREATE TABLE IF NOT EXISTS listings(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            donor_id INTEGER NOT NULL, food_name TEXT NOT NULL,
            quantity TEXT NOT NULL, pickup_location TEXT NOT NULL,
            pickup_time TEXT NOT NULL, description TEXT,
            status TEXT NOT NULL DEFAULT 'Available',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(donor_id) REFERENCES users(id)
        );
        CREATE TABLE IF NOT EXISTS requests(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            listing_id INTEGER NOT NULL, requester_id INTEGER NOT NULL,
            message TEXT, status TEXT NOT NULL DEFAULT 'Pending',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(listing_id, requester_id),
            FOREIGN KEY(listing_id) REFERENCES listings(id),
            FOREIGN KEY(requester_id) REFERENCES users(id)
        );
        """)
        count = con.execute("SELECT COUNT(*) FROM users").fetchone()[0]
        if count == 0:
            con.execute("INSERT INTO users(name,email,password_hash,role) VALUES(?,?,?,?)",
                        ("Demo Donor","donor@foodshare.test",generate_password_hash("demo123"),"donor"))
            con.execute("INSERT INTO users(name,email,password_hash,role) VALUES(?,?,?,?)",
                        ("Demo Member","member@foodshare.test",generate_password_hash("demo123"),"member"))
            donor = con.execute("SELECT id FROM users WHERE email='donor@foodshare.test'").fetchone()[0]
            con.executemany("""INSERT INTO listings(donor_id,food_name,quantity,pickup_location,pickup_time,description)
                VALUES(?,?,?,?,?,?)""", [
                (donor,"Fresh vegetable boxes","5 boxes","Community Centre, Solapur","Today, 5:00–7:00 PM","Seasonal vegetables, freshly packed."),
                (donor,"Bakery bread & rolls","20 pieces","Market Road, Solapur","Today, 6:00–8:00 PM","Unsold bread from today's batch."),
                (donor,"Cooked meal packs","8 packs","Central Kitchen, Solapur","Tomorrow, 12:00–1:00 PM","Vegetarian meal packs. Please bring a container.")
            ])

def login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not session.get("user_id"):
            flash("Please log in to continue.", "warning")
            return redirect(url_for("login"))
        return fn(*args, **kwargs)
    return wrapper

@app.route("/")
def index():
    with db() as con:
        listings = con.execute("""SELECT l.*, u.name AS donor_name FROM listings l
            JOIN users u ON u.id=l.donor_id WHERE l.status='Available' ORDER BY l.created_at DESC""").fetchall()
        stats = {
            "available": con.execute("SELECT COUNT(*) FROM listings WHERE status='Available'").fetchone()[0],
            "shared": con.execute("SELECT COUNT(*) FROM requests WHERE status='Approved'").fetchone()[0],
            "members": con.execute("SELECT COUNT(*) FROM users").fetchone()[0]
        }
    return render_template("index.html", listings=listings, stats=stats)

@app.route("/register", methods=["GET","POST"])
def register():
    if request.method == "POST":
        name, email = request.form.get("name","").strip(), request.form.get("email","").strip().lower()
        password = request.form.get("password","")
        if not name or not email or len(password) < 6:
            flash("Enter your name, a valid email, and a password of at least 6 characters.", "danger")
        else:
            try:
                with db() as con:
                    con.execute("INSERT INTO users(name,email,password_hash) VALUES(?,?,?)",
                                (name,email,generate_password_hash(password)))
                flash("Account created. Please log in.", "success")
                return redirect(url_for("login"))
            except sqlite3.IntegrityError:
                flash("That email is already registered.", "danger")
    return render_template("auth.html", mode="Register")

@app.route("/login", methods=["GET","POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email","").strip().lower()
        password = request.form.get("password","")
        with db() as con:
            user = con.execute("SELECT * FROM users WHERE email=?", (email,)).fetchone()
        if user and check_password_hash(user["password_hash"], password):
            session["user_id"], session["name"], session["role"] = user["id"], user["name"], user["role"]
            flash("Welcome back, " + user["name"] + "!", "success")
            return redirect(url_for("index"))
        flash("Incorrect email or password.", "danger")
    return render_template("auth.html", mode="Login")

@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for("index"))

@app.route("/add", methods=["GET","POST"])
@login_required
def add_listing():
    if request.method == "POST":
        fields = [request.form.get(k,"").strip() for k in
                  ("food_name","quantity","pickup_location","pickup_time","description")]
        if not all(fields[:4]):
            flash("Please complete all required fields.", "danger")
        else:
            with db() as con:
                con.execute("""INSERT INTO listings(donor_id,food_name,quantity,pickup_location,pickup_time,description)
                    VALUES(?,?,?,?,?,?)""", (session["user_id"], *fields))
            flash("Your food listing is now live.", "success")
            return redirect(url_for("index"))
    return render_template("add.html")

@app.route("/request/<int:listing_id>", methods=["POST"])
@login_required
def request_food(listing_id):
    if session["role"] == "donor":
        flash("Donor demo account cannot request its own food. Use the member account.", "warning")
        return redirect(url_for("index"))
    with db() as con:
        listing = con.execute("SELECT * FROM listings WHERE id=? AND status='Available'", (listing_id,)).fetchone()
        if not listing:
            flash("This listing is no longer available.", "warning")
        else:
            try:
                con.execute("INSERT INTO requests(listing_id,requester_id,message) VALUES(?,?,?)",
                            (listing_id, session["user_id"], request.form.get("message","").strip()))
                flash("Request sent to the donor.", "success")
            except sqlite3.IntegrityError:
                flash("You have already requested this listing.", "info")
    return redirect(url_for("index"))

@app.route("/dashboard")
@login_required
def dashboard():
    with db() as con:
        my_listings = con.execute("SELECT * FROM listings WHERE donor_id=? ORDER BY created_at DESC",
                                  (session["user_id"],)).fetchall()
        my_requests = con.execute("""SELECT r.*, l.food_name, l.pickup_location FROM requests r
            JOIN listings l ON l.id=r.listing_id WHERE r.requester_id=? ORDER BY r.created_at DESC""",
                                  (session["user_id"],)).fetchall()
        incoming = con.execute("""SELECT r.*, l.food_name, u.name AS requester_name FROM requests r
            JOIN listings l ON l.id=r.listing_id JOIN users u ON u.id=r.requester_id
            WHERE l.donor_id=? ORDER BY r.created_at DESC""", (session["user_id"],)).fetchall()
    return render_template("dashboard.html", my_listings=my_listings, my_requests=my_requests, incoming=incoming)

@app.route("/request/<int:request_id>/approve", methods=["POST"])
@login_required
def approve_request(request_id):
    with db() as con:
        row = con.execute("""SELECT r.id,l.id AS listing_id,l.donor_id FROM requests r
            JOIN listings l ON l.id=r.listing_id WHERE r.id=?""", (request_id,)).fetchone()
        if not row or row["donor_id"] != session["user_id"]:
            flash("You are not allowed to approve this request.", "danger")
        else:
            con.execute("UPDATE requests SET status='Approved' WHERE id=?", (request_id,))
            con.execute("UPDATE listings SET status='Reserved' WHERE id=?", (row["listing_id"],))
            flash("Request approved and listing reserved.", "success")
    return redirect(url_for("dashboard"))

@app.route("/health")
def health():
    return jsonify({"status":"ok","application":"FoodShare"})

if __name__ == "__main__":
    init_db()
    app.run(debug=True, host="127.0.0.1", port=5000)
