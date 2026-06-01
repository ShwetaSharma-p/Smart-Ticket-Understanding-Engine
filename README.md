# AI-Powered Smart Ticket Understanding and Routing System

Production-style Streamlit application for understanding IT helpdesk tickets with NLP, machine learning, SQLite persistence, analytics, authentication, model retraining, and real-time ticket routing.

## Features

- Secure login with salted PBKDF2 password hashing
- Default admin account: `admin` / `admin123`
- Role-aware navigation for admin and agent users
- Real-time ticket prediction for incident type, priority, department, sentiment, SLA, summary, and next action
- Synthetic enterprise dataset with 660 balanced records in `data/tickets.csv`
- SQLite database with normalized lookup tables and automatic schema creation
- Searchable ticket history with filtering, sorting, pagination, CSV export, PDF export, and status updates
- Plotly dashboard with KPI cards, workload views, sentiment charts, trend charts, and severity heatmap
- Admin model training page with upload support, model comparison, accuracy, confusion matrix, and classification report
- Settings page for theme switching, database export, dataset import, and reset
- Optional FastAPI REST endpoints for prediction, tickets, status updates, and analytics
- Docker support and unit tests

## Architecture

```text
smart-ticket-system/
|-- app.py
|-- api.py
|-- requirements.txt
|-- README.md
|-- Dockerfile
|-- database/
|   `-- tickets.db
|-- data/
|   `-- tickets.csv
|-- models/
|   |-- incident_model.pkl
|   |-- priority_model.pkl
|   |-- department_model.pkl
|   `-- vectorizer.pkl
|-- pages/
|   |-- dashboard.py
|   |-- create_ticket.py
|   |-- analytics.py
|   |-- ticket_history.py
|   |-- model_training.py
|   `-- settings.py
|-- utils/
|   |-- preprocessing.py
|   |-- database.py
|   |-- prediction.py
|   |-- dataset_generator.py
|   |-- auth.py
|   |-- charts.py
|   `-- ui.py
|-- scripts/
|   `-- bootstrap.py
|-- tests/
|   `-- test_core.py
`-- notebooks/
    `-- experimentation.ipynb
```

## ML Pipeline

1. Synthetic tickets are generated with realistic enterprise incident language.
2. Text is normalized with NLTK-powered preprocessing:
   - lowercase conversion
   - punctuation removal
   - tokenization
   - stopword removal
   - lemmatization
3. TF-IDF vectorization converts text into machine learning features.
4. Three candidate algorithms are trained for each prediction target:
   - Logistic Regression
   - Random Forest
   - Naive Bayes
5. The best model is selected automatically by validation accuracy.
6. Separate models are saved for:
   - incident type classification
   - priority prediction
   - department prediction
7. NLTK VADER performs sentiment analysis.
8. Artifacts are persisted in `models/` using `joblib`.

## Installation

From PowerShell:

```powershell
cd "D:\saki\projects\smart ticketing system\smart-ticket-system"
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
python scripts\bootstrap.py
```

If `py` is not available, install Python 3.11 or newer from https://www.python.org/downloads/ and reopen the terminal.

## Run The Streamlit App

```powershell
cd "D:\saki\projects\smart ticketing system\smart-ticket-system"
.\.venv\Scripts\Activate.ps1
streamlit run app.py
```

Then open the URL printed by Streamlit, usually:

```text
http://localhost:8501
```

Login:

```text
username: admin
password: admin123
```

Useful routes after login:

- `/dashboard` - home dashboard with KPI cards and model accuracy
- `/createtickets` or `/create_ticket` - ticket creation and live prediction
- `/ticket_history` - searchable ticket history
- `/analytics` - operational analytics dashboard
- `/model_training`, `/modeltraining`, or `/modeltraing` - model accuracy, confusion matrices, reports, and retraining
- `/settings` - database export/import, reset, and theme settings

Model accuracy is visible on the Dashboard as the `Model Accuracy` KPI and under `Model Health`. It is also shown on the Model Training page under `Current Model Accuracy` and `Evaluation Summary`.

## Run The Optional REST API

```powershell
cd "D:\saki\projects\smart ticketing system\smart-ticket-system"
.\.venv\Scripts\Activate.ps1
uvicorn api:app --reload --port 8000
```

Useful endpoints:

- `GET /health`
- `POST /predict`
- `GET /tickets`
- `PATCH /tickets/{ticket_id}/status`
- `GET /analytics/summary`

## Run Tests

```powershell
cd "D:\saki\projects\smart ticketing system\smart-ticket-system"
.\.venv\Scripts\Activate.ps1
pytest
```

## Docker

```powershell
cd "D:\saki\projects\smart ticketing system\smart-ticket-system"
docker build -t smart-ticket-ai .
docker run -p 8501:8501 smart-ticket-ai
```

## Screenshots

Add screenshots after first launch:

- `screenshots/login.png` - Login page
- `screenshots/dashboard.png` - KPI dashboard and charts
- `screenshots/create-ticket.png` - Real-time prediction result
- `screenshots/history.png` - Searchable ticket history
- `screenshots/model-training.png` - Training metrics and confusion matrices

## Database Design

SQLite is initialized automatically. The schema uses normalized lookup tables:

- `users`
- `departments`
- `incident_types`
- `priorities`
- `statuses`
- `sentiments`
- `tickets`

Ticket records store foreign keys to lookup tables, confidence values, recommended action, auto summary, SLA due date, status, and audit timestamps.

## Troubleshooting

### `python` or `py` is not recognized

Install Python 3.11 or newer and enable "Add Python to PATH" during installation. Reopen PowerShell after installation.

### NLTK download errors

The app attempts to download `punkt`, `stopwords`, `wordnet`, and `vader_lexicon`. If your network blocks downloads, run:

```powershell
python -m nltk.downloader punkt punkt_tab stopwords wordnet omw-1.4 vader_lexicon
```

The preprocessing code has fallbacks, but VADER sentiment works best when the lexicon is installed.

### Streamlit port is already in use

```powershell
streamlit run app.py --server.port 8502
```

### Models are missing

Run:

```powershell
python scripts\bootstrap.py
```

or open the Model Training page as admin and click `Retrain Models`.

### Database reset needed

Login as admin, open Settings, expand Reset Database, type `RESET`, and confirm.

## Future Improvements

- Add SSO integration with OAuth or SAML
- Add human approval workflow for access and security tickets
- Add background job queue for notifications
- Add model drift monitoring and scheduled retraining
- Add richer LLM-powered summaries when an approved API provider is available
- Add audit logs for every ticket change
