# GitHub Repositories Dashboard

A Streamlit web app for exploring and managing data about the repositories of the Python organisation on GitHub. Built for CST1510 Coursework 2.

- **Repository:** `ADD_GITHUB_LINK`
- **Live app:** `ADD_APP_URL` (delete this line if not deployed)

## Features

- User login with passwords hashed using bcrypt
- Data collected from the GitHub repositories API
- SQLite database for storage
- Data page to view the records
- Dashboard page with Streamlit’s built-in charts
- Manage page to maintain the records

## Technologies

Python, Streamlit, SQLite, bcrypt

## Project structure

```
├── main.py              # Home and login page (start here)
├── fetch_data.py        # Collects data from the GitHub API
├── requirements.txt     # Dependencies
├── DATA/
│   └── raw.csv          # Collected data
├── app_model/
│   ├── loaders.py       # Data loading
│   └── session.py       # Login session handling
└── pages/
    ├── 1_Data.py
    ├── 2_Dashboard.py
    └── 3_Manage.py
```

## How to run

1. Clone the repository and open its folder:
   ```bash
   git clone ADD_GITHUB_LINK
   cd ADD_REPOSITORY_NAME
   ```
2. Create and activate a virtual environment (Windows):
   ```bash
   python -m venv .venv
   .venv\Scripts\activate
   ```
   On macOS or Linux, activate with `source .venv/bin/activate`.
3. Install the dependencies:
   ```bash
   pip install -r requirements.txt
   ```
4. Start the app:
   ```bash
   streamlit run main.py
   ```
5. Open `http://localhost:8501` if the browser does not open by itself.

## Author

`Jhulloo Priyamvada, M01141522
