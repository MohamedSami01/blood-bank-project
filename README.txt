
Blood Bank Management - Local Flask App
---------------------------------------
Files:
- app.py             : The Flask app (single-file)
- static/img/        : header images and logo (logo.png included if available)
- static/uploads/    : uploaded donor photos (empty; will be populated when uploading)

Quick start (Windows):
1. Unzip the project and open Command Prompt in the project folder.
2. (Optional) Create virtual env:
   python -m venv venv
   venv\Scripts\activate
3. Install deps:
   python -m pip install flask flask_sqlalchemy
4. Run:
   python app.py
5. Open browser: http://127.0.0.1:5000

If you need a clean DB (fresh start): delete bloodbank.db then run the app to recreate.
