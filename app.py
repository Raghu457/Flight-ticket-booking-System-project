
from flask import Flask, render_template, request, redirect, url_for, session, jsonify, flash
import mysql.connector as connector
import random
import smtplib
import string
import hmac
import hashlib
import json
import razorpay
from email.message import EmailMessage
from functools import wraps
import os

app = Flask(__name__)
app.secret_key = 'airasia_secret_key_2024_raghu'

# ── CONFIG ──────────────────────────────────────────────────────────────
SENDER_EMAIL        = "ticketbooking243@gmail.com"
SENDER_APP_PASSWORD = "xlkdxyqthxesgyar"

DB_HOST = "localhost"
DB_USER = "root"
DB_PASS = "root"
DB_NAME = "airasia"

ADMIN_USERNAME = "raghu"
ADMIN_PASSWORD = "pass"

RAZORPAY_KEY_ID     = "rzp_test_T4ZbujS1q6PY9E"
RAZORPAY_KEY_SECRET = "Mqehkg4xvFQ1qT0qOsC1f8mJ"

rzp_client = razorpay.Client(auth=(RAZORPAY_KEY_ID, RAZORPAY_KEY_SECRET))

# ── FLIGHT DATA ──────────────────────────────────────────────────────────
FLIGHTS = {
    "international": [
        {"code": "SIN", "city": "Singapore", "airport": "Changi Airport",
         "fare_b": (60000, 65000), "fare_e": (30000, 35000), "duration": "4h 30m", "flag": "🇸🇬"},
        {"code": "DXB", "city": "Dubai",     "airport": "Dubai International",
         "fare_b": (55000, 62000), "fare_e": (28000, 34000), "duration": "5h 15m", "flag": "🇦🇪"},
    ],
    "domestic": [
        {"code": "BLR", "city": "Bangalore", "airport": "Kempegowda International",
         "fare_b": (4000, 5500), "fare_e": (3000, 4100), "duration": "1h 10m", "flag": "🇮🇳"},
        {"code": "MAA", "city": "Chennai",   "airport": "Chennai International",
         "fare_b": (3800, 5200), "fare_e": (2800, 3900), "duration": "1h 00m", "flag": "🇮🇳"},
        {"code": "BOM", "city": "Mumbai",    "airport": "Chhatrapati Shivaji Maharaj",
         "fare_b": (5000, 6500), "fare_e": (3500, 4500), "duration": "2h 20m", "flag": "🇮🇳"},
    ]
}

BUSINESS_SEATS = [f"B{i}" for i in range(1, 9)]
ECONOMY_SEATS  = [f"E{i}" for i in range(1, 17)]

# ── DATABASE ─────────────────────────────────────────────────────────────
def get_db():
    try:
        conn = connector.connect(host=DB_HOST, user=DB_USER, passwd=DB_PASS, database=DB_NAME)
        return conn
    except connector.Error:
        return None

def setup_database():
    try:
        conn = connector.connect(host=DB_HOST, user=DB_USER, passwd=DB_PASS)
        cur = conn.cursor()
        cur.execute(f"CREATE DATABASE IF NOT EXISTS {DB_NAME}")
        conn.commit()
        conn.close()

        conn = connector.connect(host=DB_HOST, user=DB_USER, passwd=DB_PASS, database=DB_NAME)
        cur = conn.cursor()
        
        # FIX: Primary Key shifted from phnum to ticketID to safely support multiple records per phone number
        cur.execute("""
            CREATE TABLE IF NOT EXISTS customers(
                ticketID    VARCHAR(15) PRIMARY KEY,
                name        VARCHAR(50),
                phnum       VARCHAR(10),
                gmail       VARCHAR(100),
                destination VARCHAR(30),
                seat        VARCHAR(6),
                fare        INT,
                status      VARCHAR(15),
                flight_type VARCHAR(20),
                class_type  VARCHAR(20),
                razorpay_id VARCHAR(50)
            )
        """)
        conn.commit()
        conn.close()
        return True
    except connector.Error as e:
        print(f"DB setup error: {e}")
        return False

# ── EMAIL ────────────────────────────────────────────────────────────────
def send_email(to, subject, body):
    try:
        msg = EmailMessage()
        msg.set_content(body)
        msg["Subject"] = subject
        msg["From"]    = SENDER_EMAIL
        msg["To"]      = to
        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as s:
            s.login(SENDER_EMAIL, SENDER_APP_PASSWORD)
            s.send_message(msg)
        return True
    except Exception as e:
        print(f"Email error: {e}")
        return False

def send_otp_email(to, otp, seat, class_type, fare):
    subject = "✈️ AirAsia – Your OTP for Ticket Booking"
    body = f"""Hello!

Your One-Time Password (OTP) for confirming your AirAsia booking is:

    ┌─────────────────┐
    │   OTP: {otp}   │
    └─────────────────┘

Booking Summary:
  • Seat      : {seat}
  • Class     : {class_type}
  • Total Fare: ₹{fare:,}

This OTP is valid for 10 minutes. Do NOT share it with anyone.

Safe travels! ✈️
Team AirAsia
"""
    return send_email(to, subject, body)

def send_booking_confirmation(to, name, ticket_id, destination, seat, class_type, fare):
    subject = "🎉 AirAsia Booking Confirmed!"
    body = f"""Dear {name},

Your ticket has been booked successfully!

╔══════════════════════════════════╗
║      AIRASIA BOARDING PASS       ║
╠══════════════════════════════════╣
║ Ticket ID  : {ticket_id:<20}     ║
║ Name       : {name:<20}          ║
║ Destination: {destination:<20}   ║
║ Class      : {class_type:<20}    ║
║ Seat       : {seat:<20}          ║
║ Fare       : ₹{fare:<19,}        ║
║ Status     : CONFIRMED ✓         ║
╚══════════════════════════════════╝

Thank you for choosing AirAsia. Have a pleasant journey!

– Team AirAsia
"""
    return send_email(to, subject, body)

# ── HELPERS ──────────────────────────────────────────────────────────────
def get_flight_info(city):
    for cat in FLIGHTS.values():
        for f in cat:
            if f["city"] == city:
                return f
    return None

def generate_ticket_id(name, seat):
    chars = string.ascii_uppercase + string.digits
    suffix = "".join(random.choices(chars, k=4))
    return f"{name[:3].upper()}{seat}{suffix}"

def login_required(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        if "booking" not in session:
            flash("Session expired. Please start over.", "warning")
            return redirect(url_for("index"))
        return f(*args, **kwargs)
    return wrapper

# ── ROUTES ───────────────────────────────────────────────────────────────

@app.route("/")
def index():
    return render_template("index.html", flights=FLIGHTS)

# ── STEP 1 : Passenger Details ───────────────────────────────────────────
@app.route("/book", methods=["GET", "POST"])
def book():
    if request.method == "POST":
        name  = request.form.get("name", "").strip()
        phone = request.form.get("phone", "").strip()
        email = request.form.get("email", "").strip()

        errors = []
        if not name.replace(" ", "").isalpha():
            errors.append("Name should contain letters only.")
        if not (phone.isdigit() and len(phone) == 10):
            errors.append("Phone must be exactly 10 digits.")
        if "@" not in email or "." not in email:
            errors.append("Enter a valid email address.")

        if not errors:
            db = get_db()
            if db:
                cur = db.cursor()
                # Modifying validation logic to avoid collision if they are just attempting a new distinct seat booking
                cur.execute("SELECT ticketID FROM customers WHERE phnum=%s AND status='Paid'", (phone,))
                if cur.fetchone():
                    # Check if they already have confirmed active seats (Optional feature: adjust if strict rule needed)
                    pass 
                db.close()

        if errors:
            return render_template("book.html", errors=errors,
                                   name=name, phone=phone, email=email)

        # Initialize tracking variable inside session to uniquely pinpoint this current step iteration
        session["booking"] = {
            "name": name, 
            "phone": phone, 
            "email": email,
            "current_tx_id": f"TMP{ ''.join(random.choices(string.digits, k=8)) }"
        }
        return redirect(url_for("select_flight"))

    return render_template("book.html", errors=[], name="", phone="", email="")

# ── STEP 2 : Flight / Destination ───────────────────────────────────────
@app.route("/select-flight", methods=["GET", "POST"])
@login_required
def select_flight():
    if request.method == "POST":
        destination = request.form.get("destination")
        flight = get_flight_info(destination)
        if not flight:
            flash("Invalid destination selected.", "danger")
            return redirect(url_for("select_flight"))
        session["booking"]["destination"] = destination
        session["booking"]["flight"]      = flight
        session.modified = True
        return redirect(url_for("select_seat"))
    return render_template("select_flight.html", flights=FLIGHTS)

# ── STEP 3 : Seat Selection ──────────────────────────────────────────────
@app.route("/select-seat", methods=["GET", "POST"])
@login_required
def select_seat():
    booking = session["booking"]
    flight  = booking.get("flight", {})

    if request.method == "POST":
        seat       = request.form.get("seat", "").upper()
        class_type = request.form.get("class_type")

        if class_type == "Business" and seat in BUSINESS_SEATS:
            fare = random.randint(*flight["fare_b"])
        elif class_type == "Economy" and seat in ECONOMY_SEATS:
            fare = random.randint(*flight["fare_e"])
        else:
            flash("Invalid seat or class selection.", "danger")
            return redirect(url_for("select_seat"))

        session["booking"]["seat"]       = seat
        session["booking"]["class_type"] = class_type
        session["booking"]["fare"]       = fare
        
        # Generate the staging primary key so duplicate steps don't throw SQL primary errors
        tx_ticket_id = booking.get("current_tx_id")
        session["booking"]["ticket_id"] = tx_ticket_id
        session.modified = True

        # Save record using the staging transaction ticket key identifier
        db = get_db()
        if db:
            cur = db.cursor()
            try:
                cur.execute("""
                    INSERT INTO customers (ticketID, name, phnum, gmail, destination, seat, fare, status, flight_type, class_type)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, 'Pending', %s, %s)
                    ON DUPLICATE KEY UPDATE
                        destination=%s, seat=%s, fare=%s, status='Pending',
                        flight_type=%s, class_type=%s
                """, (
                    tx_ticket_id, booking["name"], booking["phone"], booking["email"],
                    booking["destination"], seat, fare,
                    "International" if flight.get("code") in ["SIN","DXB"] else "Domestic",
                    class_type,
                    booking["destination"], seat, fare,
                    "International" if flight.get("code") in ["SIN","DXB"] else "Domestic",
                    class_type
                ))
                db.commit()
            except Exception as e:
                print(f"DB staging insertion error: {e}")
            finally:
                db.close()

        return redirect(url_for("otp_verification"))

    return render_template("select_seat.html",
                           booking=booking,
                           business_seats=BUSINESS_SEATS,
                           economy_seats=ECONOMY_SEATS)

# ── STEP 4 : OTP Verification ────────────────────────────────────────────
@app.route("/otp", methods=["GET", "POST"])
@login_required
def otp_verification():
    booking = session["booking"]

    if request.method == "GET":
        otp = "".join([str(random.randint(0, 9)) for _ in range(6)])
        session["otp"]          = otp
        session["otp_attempts"] = 0
        session.modified = True
        send_otp_email(booking["email"], otp,
                       booking["seat"], booking["class_type"], booking["fare"])
        return render_template("otp.html", booking=booking, sent=True)

    entered = request.form.get("otp", "").strip()
    session["otp_attempts"] = session.get("otp_attempts", 0) + 1

    if session.get("otp_attempts", 0) > 5:
        flash("Too many failed attempts. Please restart booking.", "danger")
        session.pop("otp", None)
        return redirect(url_for("index"))

    if entered == session.get("otp"):
        session.pop("otp", None)
        session["otp_verified"] = True
        session.modified = True
        return redirect(url_for("payment"))
    else:
        remaining = 5 - session.get("otp_attempts", 0)
        flash(f"Incorrect OTP. {remaining} attempt(s) remaining.", "danger")
        return render_template("otp.html", booking=booking, sent=True)

@app.route("/resend-otp")
@login_required
def resend_otp():
    booking = session["booking"]
    otp = "".join([str(random.randint(0, 9)) for _ in range(6)])
    session["otp"]          = otp
    session["otp_attempts"] = 0
    session.modified = True
    send_otp_email(booking["email"], otp,
                   booking["seat"], booking["class_type"], booking["fare"])
    flash("A new OTP has been sent to your email.", "info")
    return redirect(url_for("otp_verification"))

# ── STEP 5 : Payment (Razorpay) ──────────────────────────────────────────
@app.route("/payment")
@login_required
def payment():
    if not session.get("otp_verified"):
        flash("Please complete OTP verification first.", "warning")
        return redirect(url_for("otp_verification"))

    booking = session["booking"]
    amount_paise = booking["fare"] * 100

    order = rzp_client.order.create({
        "amount":   amount_paise,
        "currency": "INR",
        "receipt":  f"rcpt_{booking['phone']}_{booking['seat']}",
        "notes": {
            "name":        booking["name"],
            "destination": booking["destination"],
            "seat":        booking["seat"]
        }
    })

    session["razorpay_order_id"] = order["id"]
    session.modified = True

    return render_template("payment.html",
                           booking=booking,
                           order=order,
                           key_id=RAZORPAY_KEY_ID)

# ── STEP 5b : Payment Callback ───────────────────────────────────────────
@app.route("/payment/callback", methods=["POST"])
@login_required
def payment_callback():
    booking = session.get("booking", {})
    data = request.form

    razorpay_order_id   = data.get("razorpay_order_id")
    razorpay_payment_id = data.get("razorpay_payment_id")
    razorpay_signature  = data.get("razorpay_signature")

    msg = f"{razorpay_order_id}|{razorpay_payment_id}"
    expected = hmac.new(
        RAZORPAY_KEY_SECRET.encode(),
        msg.encode(),
        hashlib.sha256
    ).hexdigest()

    if not hmac.compare_digest(expected, str(razorpay_signature or "")):
        flash("Payment verification failed. Contact support.", "danger")
        return redirect(url_for("payment"))

    # Generate the actual structural alphanumeric final Ticket ID
    final_ticket_id = generate_ticket_id(booking["name"], booking["seat"])
    staging_id = booking.get("ticket_id")

    db = get_db()
    if db:
        cur = db.cursor()
        # FIX: Swaps staging transaction ID placeholder out safely for the absolute immutable confirmation ticket key ID
        cur.execute("""
            UPDATE customers
            SET status='Paid', ticketID=%s, razorpay_id=%s
            WHERE ticketID=%s
        """, (final_ticket_id, razorpay_payment_id, staging_id))
        db.commit()
        db.close()

    send_booking_confirmation(
        booking["email"], booking["name"], final_ticket_id,
        booking["destination"], booking["seat"],
        booking["class_type"], booking["fare"]
    )

    session["ticket_id"] = final_ticket_id
    session["payment_id"] = razorpay_payment_id
    session.modified = True

    return redirect(url_for("success"))

# ── STEP 6 : Success ─────────────────────────────────────────────────────
@app.route("/success")
def success():
    booking    = session.get("booking", {})
    ticket_id  = session.get("ticket_id")
    payment_id = session.get("payment_id")
    if not ticket_id:
        return redirect(url_for("index"))
    return render_template("success.html",
                           booking=booking,
                           ticket_id=ticket_id,
                           payment_id=payment_id)

# ── CANCEL BOOKING ───────────────────────────────────────────────────────
@app.route("/cancel", methods=["GET", "POST"])
def cancel():
    if request.method == "POST":
        phone     = request.form.get("phone", "").strip()
        ticket_id = request.form.get("ticket_id", "").strip().upper()

        if not (phone.isdigit() and len(phone) == 10):
            flash("Enter a valid 10-digit phone number.", "danger")
            return render_template("cancel.html")

        db = get_db()
        if not db:
            flash("Database connection error.", "danger")
            return render_template("cancel.html")

        cur = db.cursor(dictionary=True)
        # Check matching criteria specifically against absolute key columns
        cur.execute("SELECT * FROM customers WHERE ticketID=%s AND phnum=%s", (ticket_id, phone))
        record = cur.fetchone()

        if not record:
            db.close()
            flash("No booking found matching the provided details.", "warning")
            return render_template("cancel.html")

        cur.execute("DELETE FROM customers WHERE ticketID=%s", (ticket_id,))
        db.commit()
        db.close()

        flash("Your booking has been cancelled. Refund will be processed within 5-7 business days (30% cancellation charge applies).", "success")
        return render_template("cancel.html", cancelled=True)

    return render_template("cancel.html")

# ── ADMIN ────────────────────────────────────────────────────────────────
@app.route("/admin", methods=["GET", "POST"])
def admin_login():
    if request.method == "POST":
        u = request.form.get("username")
        p = request.form.get("password")
        if u == ADMIN_USERNAME and p == ADMIN_PASSWORD:
            session["admin"] = True
            return redirect(url_for("admin_dashboard"))
        flash("Invalid credentials.", "danger")
    return render_template("admin_login.html")

@app.route("/admin/dashboard")
def admin_dashboard():
    if not session.get("admin"):
        return redirect(url_for("admin_login"))
    db = get_db()
    records = []
    if db:
        cur = db.cursor(dictionary=True)
        cur.execute("SELECT * FROM customers ORDER BY status DESC")
        records = cur.fetchall()
        db.close()
    return render_template("admin_dashboard.html", records=records)

@app.route("/admin/logout")
def admin_logout():
    session.pop("admin", None)
    return redirect(url_for("index"))

# ── API: check seat availability ─────────────────────────────────────────
@app.route("/api/seats/<destination>")
def api_seats(destination):
    db = get_db()
    booked = []
    if db:
        cur = db.cursor()
        cur.execute("SELECT seat FROM customers WHERE destination=%s AND status='Paid'", (destination,))
        booked = [r[0] for r in cur.fetchall()]
        db.close()
    return jsonify({"booked_seats": booked})

if __name__ == "__main__":
    setup_database()
    app.run(debug=True, port=5000)