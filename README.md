# ✈ AirAsia Flight Ticket Booking – Web Application
**Built with Flask · Razorpay · MySQL · HTML/CSS**

---

## 📁 Project Structure
```
airasia_web/
├── app.py                  ← Main Flask application
├── requirements.txt        ← Python dependencies
├── static/
│   └── css/
│       └── style.css       ← Full custom CSS
└── templates/
    ├── base.html           ← Navbar, footer, flash messages
    ├── index.html          ← Home / landing page
    ├── book.html           ← Step 1: Passenger details
    ├── select_flight.html  ← Step 2: Choose destination
    ├── select_seat.html    ← Step 3: Interactive seat map
    ├── otp.html            ← Step 4: OTP verification
    ├── payment.html        ← Step 5: Razorpay payment
    ├── success.html        ← Step 6: Boarding pass
    ├── cancel.html         ← Cancel existing booking
    ├── admin_login.html    ← Admin login
    └── admin_dashboard.html← Admin panel with stats
```

---

## ⚙️ Setup Instructions

### 1. Install Python dependencies
```bash
pip install flask mysql-connector-python razorpay
```

### 2. Setup MySQL
Make sure MySQL is running. The app auto-creates the database and table on first run.

Update these lines in `app.py` if needed:
```python
DB_HOST = "localhost"
DB_USER = "root"
DB_PASS = "root"       # ← your MySQL password
DB_NAME = "airasia"
```

### 3. Email (OTP) Configuration
The app uses Gmail SMTP. Already configured in `app.py`:
```python
SENDER_EMAIL        = "ticketbooking243@gmail.com"
SENDER_APP_PASSWORD = "xlkdxyqthxesgyar"
```

### 4. Razorpay Keys (Test Mode)
Already configured:
```python
RAZORPAY_KEY_ID     = "rzp_test_T4ZbujS1q6PY9E"
RAZORPAY_KEY_SECRET = "Mqehkg4xvFQ1qT0qOsC1f8mJ"
```

### 5. Run the app
```bash
cd airasia_web
python app.py
```

Open: **http://localhost:5000**

---

## 🌐 Available Routes

| Route | Description |
|-------|-------------|
| `/` | Home page with flight list |
| `/book` | Step 1: Passenger details |
| `/select-flight` | Step 2: Choose destination |
| `/select-seat` | Step 3: Seat map |
| `/otp` | Step 4: OTP verification |
| `/payment` | Step 5: Razorpay payment |
| `/success` | Boarding pass |
| `/cancel` | Cancel booking |
| `/admin` | Admin login (raghu / pass) |
| `/admin/dashboard` | All bookings + stats |

---

## ✈ Flight Routes
**International** (from Visakhapatnam VTZ):
- VTZ → Singapore (SIN) – ₹30,000–₹65,000
- VTZ → Dubai (DXB) – ₹28,000–₹62,000

**Domestic**:
- VTZ → Bangalore (BLR) – ₹3,000–₹5,500
- VTZ → Chennai (MAA) – ₹2,800–₹5,200
- VTZ → Mumbai (BOM) – ₹3,500–₹6,500

---

## 💳 Razorpay Test Cards
Use these in test mode:
- **Card**: 4111 1111 1111 1111 | Expiry: any future | CVV: any
- **UPI**: success@razorpay

---

## 👤 Admin Access
- URL: `/admin`
- Username: `raghu`
- Password: `pass`
"# Flight-ticket-booking-System-project" 
