# Shruthika's NetCafe – Digital Service Centre

A server-rendered Flask and MySQL application for customer registration, service requests, status tracking, service administration, payments recorded by staff, and printable receipts.

## Requirements

- Python 3.10 or later
- MySQL Server 8.x and MySQL Workbench
- VS Code (recommended)

## Project layout

```text
NETCAFE/
├── app.py
├── schema.sql
├── requirements.txt
├── .env.example
├── templates/
│   ├── base.html, home.html, about.html, services.html
│   ├── register.html, login.html, admin_login.html
│   ├── dashboard.html, request_service.html, track.html
│   ├── payment.html, receipt.html, contact.html
│   ├── admin_dashboard.html, admin_services.html, admin_requests.html
│   └── error.html
└── static/
    ├── css/style.css
    └── js/app.js
```

## Setup using MySQL Workbench

1. Start MySQL Server and open MySQL Workbench. Connect to your local server.
2. Open `schema.sql` in Workbench and execute the full script. It creates the `shruthika_netcafe` database, tables, categories and requested service list.
3. In the Workbench SQL editor create an initial admin password hash. Use the same Python environment as the app:

   ```powershell
   python -c "from werkzeug.security import generate_password_hash; print(generate_password_hash('Choose-A-Strong-Password'))"
   ```

   Replace the example password with your own. Never reuse the example or publish the generated hash.
4. Insert an administrator in Workbench, replacing the hash with the generated value:

   ```sql
   USE shruthika_netcafe;
   INSERT INTO admin (username, name, password_hash)
   VALUES ('admin', 'Centre Administrator', 'PASTE_GENERATED_HASH_HERE');
   ```

5. In VS Code, open the project folder and create a virtual environment:

   ```powershell
   py -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

   If PowerShell blocks activation, use `.\.venv\Scripts\python.exe` for the following commands instead.
6. Install dependencies:

   ```powershell
   python -m pip install -r requirements.txt
   ```

7. Copy `.env.example` to `.env`. Set a long random `SECRET_KEY`, your MySQL host/user/password and database name. Keep `.env` private and do not commit it. For local development, `COOKIE_SECURE=false`; use HTTPS and set it to `true` in production.
8. Run the application:

   ```powershell
   python app.py
   ```

9. Browse to `http://127.0.0.1:5000`. Customers can register there. The administrator signs in at `/admin/login`.

## Features

- Customer registration and login with Werkzeug password hashing.
- Customer dashboard, service request creation, and tracking with request ID plus registered mobile number.
- Service listings and administrator create/edit/disable operations, including charges.
- Request status management: Submitted, Pending, Processing, Completed and Rejected.
- Staff records payments collected at the centre; successful payment recording atomically creates a receipt.
- Customer payment status and printable receipt.
- Admin customer search by name/mobile, summary metrics, and daily, weekly, monthly or custom date-range income reports.
- Parameterized SQL, separate admin/customer session keys, POST CSRF tokens, HTTP-only/SameSite session cookies and validation.
- Does not collect Aadhaar/PAN numbers or upload identity documents. The service centre does not claim to make official government updates.

## Configuration and operational notes

- Add the centre's actual address, phone, email and business hours to `templates/contact.html` before publishing.
- Configure a strong `SECRET_KEY` and a restricted MySQL application account for deployment; do not use the MySQL root account in production.
- Deploy behind HTTPS with `COOKIE_SECURE=true`; do not use Flask's development server or debug mode in production.
- Service amounts are sample configurable charges. Staff should confirm them and separate official department fees before taking payment.
- There is no online payment gateway. The payment page displays the configured charge; staff record payment only after receiving it at the centre.
- The app expects the schema and seed rows from `schema.sql` to be installed before it starts.


<img width="1882" height="862" alt="image" src="https://github.com/user-attachments/assets/eea9b2a9-815f-4111-872f-e2d12376fdef" />
