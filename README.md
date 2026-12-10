# Blood Bank Management System

A Flask application for managing blood donors, donations, blood inventory, and blood requests.

## Requirements

- Python 3.10 or newer
- Windows PowerShell or Command Prompt

## Start the Project

1. Open PowerShell and move to the project folder:

   ```powershell
   cd C:\aa\softwear\blood-bank-project
   ```

2. Create a virtual environment:

   ```powershell
   python -m venv venv
   ```

3. Activate the virtual environment:

   ```powershell
   venv\Scripts\Activate.ps1
   ```

   If PowerShell blocks the activation script, run:

   ```powershell
   Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
   venv\Scripts\Activate.ps1
   ```

   Alternatively, use Command Prompt:

   ```bat
   venv\Scripts\activate.bat
   ```

4. Install the required packages:

   ```powershell
   python -m pip install Flask Flask-SQLAlchemy
   ```

5. Start the application:

   ```powershell
   python app.py
   ```

6. Open the application in your browser:

   ```text
   http://127.0.0.1:5000
   ```

To stop the server, press `Ctrl+C` in the terminal.

## Database

The application uses SQLite. On first startup, it automatically creates the database at:

```text
instance\bloodbank.db
```

To reset the database, stop the application, delete `instance\bloodbank.db`, and start the application again.

## Project Structure

```text
blood-bank-project/
├── app.py
├── instance/
│   └── bloodbank.db
├── static/
│   └── uploads/
└── README.md
```
