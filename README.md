# FoodShare — SDG 12 Full-Stack Project

FoodShare is a student full-stack web application that helps communities share surplus food instead of wasting it.

## Technology
- Frontend: HTML5, CSS3, JavaScript
- Backend: Python 3 and Flask
- Database: SQLite
- Authentication: Werkzeug password hashing and Flask sessions

## Features
- Account registration and login
- Add surplus food listings
- Browse and search listings by food or location
- Request food
- Donor dashboard to approve requests
- Listing and community statistics
- Seeded demo accounts and sample listings

## Run locally
1. Install Python 3.10 or newer.
2. Open a terminal in this folder.
3. Create and activate a virtual environment (recommended).
4. Install dependencies: `pip install -r requirements.txt`
5. Start the app: `python app.py`
6. Open `http://127.0.0.1:5000`

The SQLite database is created automatically on first run.

## Demo accounts
- Donor: `donor@foodshare.test` / `demo123`
- Member: `member@foodshare.test` / `demo123`

Use the donor account to add listings and approve incoming requests. Use the member account to request food. Register your own account to test registration.

## GitHub submission
Create a new public GitHub repository named `FoodShare-SDG12`, upload the contents of this folder, and paste its URL into the assignment report. A repository link has intentionally not been fabricated; the project must be uploaded to an account you control.

## Important limitations / production hardening
This is an educational prototype. Before real-world deployment, add CSRF protection, email verification, stronger authorization tests, input validation, secure production secrets, HTTPS, rate limiting, privacy policy, food safety guidance, and deployment configuration. Pickup details and food suitability should be confirmed directly by users.
