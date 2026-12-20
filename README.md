# GitHub Repositories Dashboard (RepoInsight)

A Streamlit web app for exploring and managing data about the repositories of the Python organisation on GitHub. It has secure login with two-factor authentication, charts, a repository health score and an AI analyst that can draw charts.

- **Repository:** https://github.com/pjpriyam7/CST1510_CW2.git
- **Live app:** https://cst1510-repoinsight.streamlit.app
- **Login details for testing:** given in the Appendix of the technical report (they are not stored in this repository).

## Features

- **Accounts and security:** registration with password rules and a strength meter, login with passwords hashed and salted using bcrypt, optional two-factor authentication with Google Authenticator, change password, and protected pages
- **Roles:** normal users and administrators. Administrators can change roles and delete users on the Admin page
- **Data:** repository data collected from the GitHub API and stored in SQLite
- **Data page:** search, filter, sort and download the records
- **Dashboard:** filters and Streamlit charts, with a warning for repositories that have many open issues
- **Manage page:** add, edit and delete records (create, read, update, delete)
- **Ask AI:** chat with an AI analyst about the data. It can answer with bar, pie and line charts, remembers each user's chat history and suggests questions
- **Repo Health:** a colour-coded health score from 0 to 100 for every repository, based on stars, forks and open issues per star. The weights can be changed with sliders
- **Profile:** account details, change password and two-factor authentication

## Technologies

Python, Streamlit, SQLite, pandas, bcrypt, pyotp, qrcode, the OpenAI client library (used with Groq), pytest

## Project structure

```
├── main.py                 # Home page: register and log in (start here)
├── fetch_data.py           # Collects data from the GitHub API
├── load_data.py            # Loads the collected data into the database
├── requirements.txt        # Dependencies
├── DATA/
│   └── raw.csv             # Collected data
├── .streamlit/
│   └── secrets.toml.example   # Template for the secrets file
├── app_model/
│   ├── ai.py               # AI assistant and the data summary it receives
│   ├── charts.py           # Checks and draws chart requests from the AI
│   ├── chat_history.py     # Saves each user's chat (ChatHistory class)
│   ├── db.py               # Database connection (Database class)
│   ├── loaders.py          # Start-up setup and cached data
│   ├── records.py          # Create, read, update, delete for repository data
│   ├── repo_health.py      # Health score (RepoHealth class)
│   ├── schema.py           # Table definitions (Schema class)
│   ├── session.py          # Login session and page protection
│   ├── two_factor.py       # Two-factor authentication (TwoFactor class)
│   ├── users.py            # Users, passwords, login and admin actions
│   └── validators.py       # Username and password rules (PasswordPolicy class)
├── pages/
│   ├── 1_Data.py
│   ├── 2_Dashboard.py
│   ├── 3_Manage.py
│   ├── 4_Ask_AI.py
│   ├── 5_Profile.py
│   ├── 6_Repo_Health.py
│   └── 7_Admin.py
└── tests/                  # Automated tests (pytest)
```

## How to run

1. Clone the repository and open its folder:
   ```bash
   git clone https://github.com/pjpriyam7/CST1510_CW2.git
   cd CST1510_CW2
   ```
2. Create and activate a virtual environment (Windows):
   ```bash
   python -m venv .venv
   .venv\Scripts\activate
   ```
   On macOS or Linux, activate with `source .venv/bin/activate`. Python 3.12 or newer is recommended.
3. Install the dependencies:
   ```bash
   pip install -r requirements.txt
   ```
4. Create your secrets file by copying the template, then open it and fill in the values:
   ```bash
   copy .streamlit\secrets.toml.example .streamlit\secrets.toml
   ```
   On macOS or Linux, use `cp` instead of `copy`. The file is ignored by Git, so your key is never uploaded.
5. Start the app:
   ```bash
   streamlit run main.py
   ```
6. Open `http://localhost:8501` if the browser does not open by itself.

The first time the app starts, it creates the database and loads `DATA/raw.csv` into it. Nothing else needs to be set up.

## Secrets

Secrets are kept in `.streamlit/secrets.toml` when running locally, and in the Secrets box of the dashboard when deployed.

```toml
AI_API_KEY = "your-groq-key"

[ADMINS]
choose-admin-name = "Choose-A-Password1!"

[DEMO_USERS]
sample_user = "Choose-A-Password1!"
```

- `AI_API_KEY` is a free key from console.groq.com. Only the Ask AI page needs it.
- `[ADMINS]` lists administrator accounts. They are created when the app starts, if they do not exist yet.
- `[DEMO_USERS]` is optional and lists normal accounts so the Admin page has users to manage.
- Passwords need at least 8 characters, with an uppercase letter, a lowercase letter, a number and a special character.
- Keep the two `[...]` blocks after `AI_API_KEY`, because TOML puts every line after a heading inside that block.

Without an `[ADMINS]` block, register an account on the home page. It will be a normal user.

## Running the tests

```bash
python -m pytest -v
```

The tests use a temporary database, so the real data is never changed. They cover the database, chat history, security (hashing, SQL injection, password rules), two-factor authentication, the chart checks and the health score. The AI is replaced by a fake client, so no key or internet is needed.

## Deployment

The app is deployed on Streamlit Community Cloud from this repository, with `main.py` as the main file. The secrets are pasted into the dashboard and are not stored in the repository.

Notes:

- The database on the cloud server is temporary. Registered accounts and edits can be lost when the app restarts. The administrators and sample users from the secrets are created again each time, and the repository data is reloaded from `DATA/raw.csv`.
## Author

Jhulloo Priyamvada, M01141522
