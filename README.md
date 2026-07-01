# Faculty Feedback Portal

## Folder Structure (IMPORTANT)
```
feedback/
├── app.py          ← Run this
├── database.py     ← NOT needed separately (built into app.py)
├── index.html      ← HTML file MUST be beside app.py
├── requirements.txt
└── feedback.db ← Auto-created on first run
```

## Setup (3 steps only)

### Step 1 — Install Flask (only one package needed)
```bash
pip install flask
```

### Step 2 — Start the server
```bash
python app.py
```

### Step 3 — Open browser
```
http://localhost:5000
```

The database is auto-created on first run. No need to run database.py separately.

---

## Login Credentials

| Role    | ID        | Password  |
|---------|-----------|-----------|
| Student | H23001    | pass123   |
| Student | H20012    | pass123   |
| Student | H23010    | pass123   |
| Faculty | FAC001    | fac123    |
| Admin   | admin     | admin123  |

## Student ID Format: H[YY][NNN]
- H = University
- YY = Year of admission (23 = 2023, 20 = 2020)
- NNN = Roll number (001, 002...)