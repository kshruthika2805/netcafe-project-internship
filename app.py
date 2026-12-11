import hmac
import os
import re
import secrets
from datetime import date, datetime, timedelta
from decimal import Decimal, InvalidOperation
from functools import wraps
from uuid import uuid4

import mysql.connector
from dotenv import load_dotenv
from flask import (
    Flask,
    abort,
    flash,
    g,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from werkzeug.security import check_password_hash, generate_password_hash

load_dotenv()

app = Flask(__name__)
app.config.update(
    SECRET_KEY=os.getenv("SECRET_KEY", ""),
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=os.getenv("COOKIE_SECURE", "false").lower() == "true",
)

REQUEST_STATUSES = ("Submitted", "Pending", "Processing", "Completed", "Rejected")
PAYMENT_METHODS = ("Cash", "UPI", "Card", "Bank Transfer")
MOBILE_RE = re.compile(r"^[0-9]{10}$")
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def get_db():
    if "db" not in g:
        config = {
            "host": os.getenv("DB_HOST", "localhost"),
            "port": int(os.getenv("DB_PORT", "3306")),
            "user": os.getenv("DB_USER", "root"),
            "password": os.getenv("DB_PASSWORD", ""),
            "database": os.getenv("DB_NAME", "shruthika_netcafe"),
            "charset": "utf8mb4",
        }
        g.db = mysql.connector.connect(**config)
    return g.db


@app.teardown_appcontext
def close_db(_error=None):
    connection = g.pop("db", None)
    if connection is not None and connection.is_connected():
        connection.close()


def query_one(sql, params=()):
    cursor = get_db().cursor(dictionary=True)
    try:
        cursor.execute(sql, params)
        return cursor.fetchone()
    finally:
        cursor.close()


def query_all(sql, params=()):
    cursor = get_db().cursor(dictionary=True)
    try:
        cursor.execute(sql, params)
        return cursor.fetchall()
    finally:
        cursor.close()


def execute(sql, params=()):
    cursor = get_db().cursor()
    try:
        cursor.execute(sql, params)
        get_db().commit()
        return cursor.lastrowid
    except Exception:
        get_db().rollback()
        raise
    finally:
        cursor.close()


def customer_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get("customer_id"):
            flash("Please sign in to continue.", "warning")
            return redirect(url_for("login", next=request.path))
        return view(*args, **kwargs)

    return wrapped


def admin_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get("admin_id"):
            flash("Administrator sign-in is required.", "warning")
            return redirect(url_for("admin_login"))
        return view(*args, **kwargs)

    return wrapped


@app.before_request
def protect_post_requests():
    if request.method == "POST":
        supplied = request.form.get("csrf_token", "")
        expected = session.get("_csrf_token", "")
        if not expected or not hmac.compare_digest(supplied, expected):
            abort(400, description="The form expired or could not be verified. Please try again.")


@app.context_processor
def template_context():
    if "_csrf_token" not in session:
        session["_csrf_token"] = secrets.token_urlsafe(32)
    return {"csrf_token": session["_csrf_token"], "now_year": date.today().year}


@app.get("/")
def home():
    categories = query_all(
        "SELECT id, name, icon, description FROM service_categories ORDER BY sort_order, name"
    )
    services = query_all(
        """SELECT s.id, s.name, s.description, s.price, c.name AS category_name, c.icon
           FROM services s JOIN service_categories c ON c.id=s.category_id
           WHERE s.is_active=1 ORDER BY c.sort_order, s.name LIMIT 6"""
    )
    return render_template("home.html", categories=categories, services=services)


@app.get("/about")
def about():
    return render_template("about.html")


@app.get("/services")
def services():
    categories = query_all(
        """SELECT c.id, c.name, c.icon, c.description,
                  s.id AS service_id, s.name AS service_name,
                  s.description AS service_description, s.price
           FROM service_categories c
           LEFT JOIN services s ON s.category_id=c.id AND s.is_active=1
           ORDER BY c.sort_order, c.name, s.name"""
    )
    grouped = []
    for row in categories:
        if not grouped or grouped[-1]["id"] != row["id"]:
            grouped.append(
                {
                    "id": row["id"],
                    "name": row["name"],
                    "icon": row["icon"],
                    "description": row["description"],
                    "services": [],
                }
            )
        if row["service_id"] is not None:
            grouped[-1]["services"].append(row)
    return render_template("services.html", categories=grouped)


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        mobile = request.form.get("mobile", "").strip()
        email = request.form.get("email", "").strip().lower() or None
        password = request.form.get("password", "")
        if not name or len(name) > 120 or not MOBILE_RE.fullmatch(mobile):
            flash("Enter your name and a valid 10-digit mobile number.", "danger")
        elif email and (len(email) > 254 or not EMAIL_RE.fullmatch(email)):
            flash("Enter a valid email address or leave that field blank.", "danger")
        elif len(password) < 8:
            flash("Choose a password with at least 8 characters.", "danger")
        else:
            try:
                execute(
                    """INSERT INTO customers (name, mobile, email, password_hash)
                       VALUES (%s, %s, %s, %s)""",
                    (name, mobile, email, generate_password_hash(password)),
                )
                flash("Registration complete. Please sign in.", "success")
                return redirect(url_for("login"))
            except mysql.connector.IntegrityError:
                flash("That mobile number or email is already registered.", "danger")
    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        mobile = request.form.get("mobile", "").strip()
        password = request.form.get("password", "")
        customer = query_one("SELECT * FROM customers WHERE mobile=%s", (mobile,))
        if customer and check_password_hash(customer["password_hash"], password):
            session.clear()
            session["customer_id"] = customer["id"]
            session["customer_name"] = customer["name"]
            return redirect(url_for("dashboard"))
        flash("The mobile number or password is incorrect.", "danger")
    return render_template("login.html")


@app.post("/logout")
def logout():
    session.clear()
    flash("You have been signed out.", "info")
    return redirect(url_for("home"))


@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        admin = query_one("SELECT * FROM admin WHERE username=%s AND is_active=1", (username,))
        if admin and check_password_hash(admin["password_hash"], password):
            session.clear()
            session["admin_id"] = admin["id"]
            session["admin_name"] = admin["name"]
            return redirect(url_for("admin_dashboard"))
        flash("The username or password is incorrect.", "danger")
    return render_template("admin_login.html")


@app.post("/admin/logout")
@admin_required
def admin_logout():
    session.clear()
    flash("Administrator signed out.", "info")
    return redirect(url_for("home"))


@app.get("/dashboard")
@customer_required
def dashboard():
    customer_id = session["customer_id"]
    requests_list = query_all(
        """SELECT r.id, r.request_code, r.status, r.created_at, r.customer_notes,
                  s.name AS service_name, s.price,
                  p.status AS payment_status
           FROM service_requests r JOIN services s ON s.id=r.service_id
           LEFT JOIN payments p ON p.request_id=r.id
           WHERE r.customer_id=%s ORDER BY r.created_at DESC""",
        (customer_id,),
    )
    return render_template("dashboard.html", requests=requests_list)


@app.route("/request-service", methods=["GET", "POST"])
@customer_required
def request_service():
    active_services = query_all(
        """SELECT s.id, s.name, s.price, c.name AS category_name
           FROM services s JOIN service_categories c ON c.id=s.category_id
           WHERE s.is_active=1 ORDER BY c.sort_order, s.name"""
    )
    if request.method == "POST":
        try:
            service_id = int(request.form.get("service_id", ""))
        except ValueError:
            service_id = 0
        notes = request.form.get("customer_notes", "").strip()
        service = query_one("SELECT id FROM services WHERE id=%s AND is_active=1", (service_id,))
        if not service:
            flash("Select an available service.", "danger")
        elif len(notes) > 1000:
            flash("Please keep your request notes under 1,000 characters.", "danger")
        else:
            code = "NC-" + uuid4().hex[:10].upper()
            execute(
                """INSERT INTO service_requests
                   (request_code, customer_id, service_id, customer_notes)
                   VALUES (%s, %s, %s, %s)""",
                (code, session["customer_id"], service_id, notes or None),
            )
            flash("Your request has been submitted. Save your request ID: " + code, "success")
            return redirect(url_for("dashboard"))
    return render_template("request_service.html", services=active_services)


@app.route("/track", methods=["GET", "POST"])
def track():
    result = None
    if request.method == "POST":
        code = request.form.get("request_code", "").strip().upper()
        mobile = request.form.get("mobile", "").strip()
        result = query_one(
            """SELECT r.request_code, r.status, r.created_at, r.updated_at,
                      s.name AS service_name
               FROM service_requests r JOIN customers c ON c.id=r.customer_id
               JOIN services s ON s.id=r.service_id
               WHERE r.request_code=%s AND c.mobile=%s""",
            (code, mobile),
        )
        if not result:
            flash("No matching request was found. Check the request ID and registered mobile number.", "warning")
    return render_template("track.html", result=result)


@app.get("/payment/<request_code>")
@customer_required
def payment(request_code):
    item = query_one(
        """SELECT r.id, r.request_code, r.status AS request_status,
                  s.name AS service_name, s.price, p.status AS payment_status,
                  p.amount, p.payment_method, p.paid_at, rc.receipt_no
           FROM service_requests r JOIN services s ON s.id=r.service_id
           LEFT JOIN payments p ON p.request_id=r.id
           LEFT JOIN receipts rc ON rc.payment_id=p.id
           WHERE r.request_code=%s AND r.customer_id=%s""",
        (request_code, session["customer_id"]),
    )
    if not item:
        abort(404)
    return render_template("payment.html", item=item)


@app.get("/receipt/<receipt_no>")
def receipt(receipt_no):
    customer_id = session.get("customer_id")
    if not customer_id and not session.get("admin_id"):
        flash("Please sign in to view this receipt.", "warning")
        return redirect(url_for("login"))
    item = query_one(
        """SELECT rc.receipt_no, rc.issued_at, p.amount, p.payment_method, p.paid_at,
                  r.request_code, s.name AS service_name, c.name AS customer_name,
                  c.mobile, c.email
           FROM receipts rc JOIN payments p ON p.id=rc.payment_id
           JOIN service_requests r ON r.id=p.request_id
           JOIN services s ON s.id=r.service_id
           JOIN customers c ON c.id=r.customer_id
           WHERE rc.receipt_no=%s AND (%s IS NULL OR c.id=%s)""",
        (receipt_no, customer_id, customer_id),
    )
    if not item:
        abort(404)
    return render_template("receipt.html", item=item)


@app.get("/contact")
def contact():
    return render_template("contact.html")


@app.get("/admin")
@admin_required
def admin_dashboard():
    customers_count = query_one("SELECT COUNT(*) AS total FROM customers")["total"]
    requests_count = query_one("SELECT COUNT(*) AS total FROM service_requests")["total"]
    income = query_one(
        "SELECT COALESCE(SUM(amount), 0) AS total FROM payments WHERE status='Paid'"
    )["total"]
    recent_requests = query_all(
        """SELECT r.id, r.request_code, r.status, r.created_at, c.name AS customer_name,
                  c.mobile, s.name AS service_name, s.price,
                  p.status AS payment_status
           FROM service_requests r JOIN customers c ON c.id=r.customer_id
           JOIN services s ON s.id=r.service_id
           LEFT JOIN payments p ON p.request_id=r.id
           ORDER BY r.created_at DESC LIMIT 10"""
    )
    search = request.args.get("q", "").strip()
    customers = []
    if search:
        term = "%" + search + "%"
        customers = query_all(
            """SELECT id, name, mobile, email, created_at FROM customers
               WHERE name LIKE %s OR mobile LIKE %s ORDER BY name LIMIT 50""",
            (term, term),
        )
    today = date.today()
    period = request.args.get("period", "daily")
    if period == "daily":
        start = end = today
    elif period == "weekly":
        start, end = today - timedelta(days=6), today
    elif period == "monthly":
        start, end = today.replace(day=1), today
    elif period == "custom":
        try:
            start = date.fromisoformat(request.args.get("report_start", today.isoformat()))
            end = date.fromisoformat(request.args.get("report_end", today.isoformat()))
            if start > end or (end - start).days > 366:
                raise ValueError
        except ValueError:
            start = end = today
            flash("Choose a valid report period of no more than one year.", "warning")
    else:
        abort(400, description="Choose daily, weekly, monthly, or custom reporting.")
    report_start, report_end = start.isoformat(), end.isoformat()
    report = query_one(
        """SELECT COUNT(*) AS payments_count, COALESCE(SUM(amount), 0) AS income
           FROM payments WHERE status='Paid' AND paid_at >= %s
           AND paid_at < %s""",
        (datetime.combine(start, datetime.min.time()), datetime.combine(end + timedelta(days=1), datetime.min.time())),
    )
    return render_template(
        "admin_dashboard.html",
        customers_count=customers_count,
        requests_count=requests_count,
        income=income,
        recent_requests=recent_requests,
        customers=customers,
        search=search,
        report=report,
        report_start=report_start,
        report_end=report_end,
        period=period,
    )


@app.route("/admin/services", methods=["GET", "POST"])
@admin_required
def admin_services():
    if request.method == "POST":
        action = request.form.get("action")
        name = request.form.get("name", "").strip()
        description = request.form.get("description", "").strip() or None
        try:
            category_id = int(request.form.get("category_id", ""))
            price = Decimal(request.form.get("price", ""))
            if price < 0 or price > 1000000:
                raise ValueError
        except (InvalidOperation, ValueError):
            flash("Choose a category and enter a valid non-negative charge.", "danger")
            return redirect(url_for("admin_services"))
        if not name or len(name) > 150:
            flash("A service name of 1–150 characters is required.", "danger")
            return redirect(url_for("admin_services"))
        category = query_one("SELECT id FROM service_categories WHERE id=%s", (category_id,))
        if not category:
            flash("Select a valid service category.", "danger")
            return redirect(url_for("admin_services"))
        try:
            if action == "create":
                execute(
                    """INSERT INTO services (category_id, name, description, price)
                       VALUES (%s, %s, %s, %s)""",
                    (category_id, name, description, price),
                )
                flash("Service added.", "success")
            elif action == "update":
                try:
                    service_id = int(request.form.get("service_id", ""))
                except ValueError:
                    abort(400)
                existing = query_one("SELECT id FROM services WHERE id=%s", (service_id,))
                if not existing:
                    abort(404)
                execute(
                    """UPDATE services SET category_id=%s, name=%s, description=%s, price=%s
                       WHERE id=%s""",
                    (category_id, name, description, price, service_id),
                )
                flash("Service updated.", "success")
            else:
                abort(400)
        except ValueError:
            abort(400)
        return redirect(url_for("admin_services"))

    categories = query_all("SELECT id, name FROM service_categories ORDER BY sort_order, name")
    all_services = query_all(
        """SELECT s.id, s.category_id, s.name, s.description, s.price, s.is_active,
                  c.name AS category_name FROM services s
           JOIN service_categories c ON c.id=s.category_id
           ORDER BY c.sort_order, s.name"""
    )
    return render_template("admin_services.html", categories=categories, services=all_services)


@app.post("/admin/services/<int:service_id>/toggle")
@admin_required
def toggle_service(service_id):
    service = query_one("SELECT id, is_active FROM services WHERE id=%s", (service_id,))
    if not service:
        abort(404)
    execute("UPDATE services SET is_active=%s WHERE id=%s", (not service["is_active"], service_id))
    flash("Service availability updated.", "success")
    return redirect(url_for("admin_services"))


@app.post("/admin/services/<int:service_id>/delete")
@admin_required
def delete_service(service_id):
    service = query_one("SELECT id FROM services WHERE id=%s", (service_id,))
    if not service:
        abort(404)
    used = query_one(
        "SELECT COUNT(*) AS total FROM service_requests WHERE service_id=%s",
        (service_id,),
    )["total"]
    if used:
        execute("UPDATE services SET is_active=0 WHERE id=%s", (service_id,))
        flash("This service has request history, so it was archived instead of permanently deleted.", "info")
    else:
        execute("DELETE FROM services WHERE id=%s", (service_id,))
        flash("Service deleted.", "success")
    return redirect(url_for("admin_services"))


@app.route("/admin/requests", methods=["GET", "POST"])
@admin_required
def admin_requests():
    if request.method == "POST":
        request_id = request.form.get("request_id", "")
        action = request.form.get("action")
        if action == "status":
            status = request.form.get("status", "")
            if status not in REQUEST_STATUSES:
                abort(400)
            execute("UPDATE service_requests SET status=%s WHERE id=%s", (status, request_id))
            flash("Request status updated.", "success")
        elif action == "payment":
            payment_method = request.form.get("payment_method", "")
            if payment_method not in PAYMENT_METHODS:
                abort(400)
            try:
                request_id = int(request_id)
            except ValueError:
                abort(400)
            request_row = query_one(
                """SELECT r.id, s.price FROM service_requests r
                   JOIN services s ON s.id=r.service_id WHERE r.id=%s""",
                (request_id,),
            )
            if not request_row:
                abort(404)
            existing = query_one("SELECT id FROM payments WHERE request_id=%s", (request_id,))
            if existing:
                flash("A payment is already recorded for this request.", "warning")
            else:
                connection = get_db()
                cursor = connection.cursor()
                try:
                    cursor.execute(
                        """INSERT INTO payments (request_id, amount, payment_method, status, paid_at)
                           VALUES (%s, %s, %s, 'Paid', NOW())""",
                        (request_id, request_row["price"], payment_method),
                    )
                    payment_id = cursor.lastrowid
                    cursor.execute(
                        "INSERT INTO receipts (receipt_no, payment_id) VALUES (%s, %s)",
                        ("RCT-" + uuid4().hex[:12].upper(), payment_id),
                    )
                    connection.commit()
                    flash("Payment recorded and receipt generated.", "success")
                except Exception:
                    connection.rollback()
                    raise
                finally:
                    cursor.close()
        else:
            abort(400)
        return redirect(url_for("admin_requests"))

    requests_list = query_all(
        """SELECT r.id, r.request_code, r.status, r.created_at, r.customer_notes,
                  c.name AS customer_name, c.mobile, c.email,
                  s.name AS service_name, s.price, p.status AS payment_status,
                  p.payment_method, p.amount, rc.receipt_no
           FROM service_requests r JOIN customers c ON c.id=r.customer_id
           JOIN services s ON s.id=r.service_id
           LEFT JOIN payments p ON p.request_id=r.id
           LEFT JOIN receipts rc ON rc.payment_id=p.id
           ORDER BY r.created_at DESC"""
    )
    return render_template(
        "admin_requests.html",
        requests=requests_list,
        statuses=REQUEST_STATUSES,
        payment_methods=PAYMENT_METHODS,
    )


@app.errorhandler(400)
def bad_request(error):
    return render_template("error.html", code=400, message=error.description), 400


@app.errorhandler(404)
def not_found(_error):
    return render_template("error.html", code=404, message="The page or record was not found."), 404


if not app.config["SECRET_KEY"]:
    raise RuntimeError("Set SECRET_KEY in your .env file before starting the application.")

if __name__ == "__main__":
    app.run(debug=os.getenv("FLASK_DEBUG", "false").lower() == "true")
