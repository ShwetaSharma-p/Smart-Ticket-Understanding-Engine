# Smart Ticket Understanding Engine - Presentation Guide

Use this file to study the project from scratch and present it confidently.

## 1. One-Line Explanation

This project is an end-to-end AI help desk dispatcher. It reads support tickets, understands the issue, predicts the incident type, priority, responsible department, sentiment, summary, SLA, and recommended action, then stores and visualizes the results in a Streamlit app.

## 2. What The Assignment Asked For

| Requirement | Implemented? | Where |
| --- | --- | --- |
| Ticket classifier app | Yes | `pages/create_ticket.py` |
| Incident type prediction | Yes | `utils/prediction.py`, `utils/prompt_classifier.py` |
| Priority prediction | Yes | `utils/prediction.py`, `utils/prompt_classifier.py` |
| Department routing | Yes | `utils/prediction.py`, `utils/dataset_generator.py` |
| Sentiment analysis | Yes | `utils/prediction.py` |
| Recommended next action | Yes | `utils/prediction.py` |
| Dataset creation | Yes | `utils/dataset_generator.py`, `data/tickets.csv` |
| CSV upload + prediction system | Yes | `pages/create_ticket.py` |
| Accuracy report | Yes | `pages/model_training.py`, `models/model_metrics.json` |
| Streamlit app | Yes | `app.py`, `pages/` |
| Prompt engineering / JSON output | Yes, free local version | `utils/prompt_classifier.py` |
| Model evaluation | Yes | `utils/prediction.py`, `pages/model_training.py` |

Important note for viva: the project supports two classification engines:

1. `Free JSON prompt classifier`: demonstrates prompt-engineering logic without paid OpenAI/Llama API.
2. `Trained ML models`: uses TF-IDF plus scikit-learn classifiers trained on the dataset.

## 3. How The System Works

The project has five main stages:

1. Dataset generation

   `utils/dataset_generator.py` creates realistic IT tickets. Each ticket has known labels such as incident type, priority, department, sentiment, status, and recommended action. These labels are the ground truth. Some tickets intentionally contain vague titles, unrelated details, and unclear impact statements so the model evaluation is not unrealistically perfect.

2. Text preprocessing

   `utils/preprocessing.py` cleans the text by lowercasing, removing punctuation, tokenizing, removing stopwords, and lemmatizing. Clean text gives better ML features.

3. Training and evaluation

   `utils/prediction.py` trains three classifiers:

   - Incident type classifier
   - Priority classifier
   - Department classifier

   It compares Logistic Regression, Random Forest, and Naive Bayes, then saves the best model for each target. Accuracy, candidate-model scores, confusion matrix, and classification report are saved in `models/model_metrics.json`.

4. Prediction

   When a user enters a ticket, the app predicts:

   - incident type
   - priority
   - department
   - sentiment
   - summary
   - recommended action
   - SLA due time
   - confidence values

5. App and database

   Streamlit shows the user interface. SQLite stores users, tickets, departments, priorities, statuses, and predictions.

## 4. File-By-File Explanation

### `app.py`

This is the Streamlit router. It defines the available pages:

- Home Dashboard
- Create Ticket
- Ticket History
- Analytics
- Model Training
- Settings

It uses `st.Page(...)` and `st.navigation(...)` so the app behaves like a multi-page system.

### `api.py`

This is an optional FastAPI backend. It exposes REST endpoints:

- `GET /health`: checks if the API is running.
- `POST /predict`: predicts a ticket and optionally stores it.
- `GET /tickets`: returns recent tickets.
- `PATCH /tickets/{ticket_id}/status`: updates status.
- `GET /analytics/summary`: returns dashboard metrics.

You can mention this as an extra production-style feature.

### `requirements.txt`

Lists all Python libraries:

- `streamlit`: web app
- `pandas`, `numpy`: data handling
- `nltk`: NLP and sentiment
- `scikit-learn`: ML models
- `plotly`, `matplotlib`, `seaborn`: charts and exports
- `joblib`: saving models
- `fastapi`, `uvicorn`: optional API
- `pytest`: tests

### `utils/dataset_generator.py`

This creates the dataset. The important object is `INCIDENT_CATALOG`, which defines each incident category, department, services, symptoms, and actions.

Example:

- VPN goes to Network Operations
- Hardware goes to End User Computing
- Security goes to Security Operations

`generate_synthetic_dataset()` creates many labeled examples. `ensure_dataset()` writes them to `data/tickets.csv` if needed. `validate_ticket_dataset()` checks uploaded CSV files.

### `utils/preprocessing.py`

This prepares text for ML. It:

- normalizes text
- tokenizes words
- removes common stopwords
- lemmatizes words
- combines title and description

This is necessary because ML models work better on clean text.

### `utils/prediction.py`

This is the main ML brain.

Important parts:

- `PredictionResult`: structured object returned after prediction.
- `train_models()`: trains models and saves them.
- `_candidate_models()`: returns Logistic Regression, Random Forest, and Naive Bayes.
- `predict_ticket()`: predicts incident, priority, department, sentiment, summary, SLA, confidence, and action.
- `analyze_sentiment()`: uses NLTK VADER, with fallback keyword logic.
- `recommend_next_action()`: creates the action plan based on category and priority.
- `calculate_sla_due()`: assigns due time based on priority.

### `utils/prompt_classifier.py`

This is the free prompt-engineering version.

It builds a strict JSON instruction prompt:

> You are a help desk dispatcher AI. Return only valid JSON...

Then it uses local rule scoring against the approved taxonomy. This avoids paid APIs while still proving the prompt-to-JSON idea required by the assignment.

It returns:

```json
{
  "incident_type": "VPN",
  "priority": "High",
  "department": "Network Operations",
  "sentiment": "Negative",
  "summary": "...",
  "recommended_action": "..."
}
```

### `utils/database.py`

This manages SQLite.

Tables:

- `users`
- `departments`
- `incident_types`
- `priorities`
- `statuses`
- `sentiments`
- `tickets`

Important functions:

- `init_db()`: creates schema and seed data.
- `insert_ticket()`: saves a predicted ticket.
- `fetch_tickets()`: filtering, sorting, pagination.
- `get_dashboard_metrics()`: total tickets, open tickets, SLA risk, etc.
- `update_ticket_status()`: changes ticket status.
- `reset_database()`: admin reset.

### `utils/auth.py`

Handles login. Passwords are not stored directly. They are salted and hashed using PBKDF2.

Default users:

- admin / admin123
- agent / agent123

Admins can access model training and settings.

### `utils/charts.py`

Builds Plotly charts:

- status pie chart
- sentiment pie chart
- department workload bar
- incident category bar
- priority bar
- ticket growth trend
- high priority trend
- sentiment trend
- severity heatmap
- model accuracy chart

### `utils/ui.py`

Central Streamlit styling. It controls the dark/light visual theme, cards, metrics, login layout, sidebar branding, and reusable UI helpers.

Important functions:

- `apply_global_styles()`
- `page_header()`
- `metric_card()`
- `badge()`

### `utils/page_bootstrap.py`

This is the shared startup logic for every page.

It:

- applies styling
- ensures folders exist
- creates or loads dataset
- initializes database
- trains models if missing
- shows login page if user is not authenticated
- shows sidebar after login

### `pages/dashboard.py`

Home page. Shows:

- total tickets
- high priority tickets
- SLA risk
- open/resolved count
- model accuracy
- charts
- recent tickets

### `pages/create_ticket.py`

Main demo page. It supports:

- single ticket input
- classification engine selection
- real-time prediction
- strict JSON output
- saving ticket to database
- batch CSV upload
- downloadable prediction report

This is the best page to demo first.

### `pages/ticket_history.py`

Shows stored tickets. Supports:

- search
- filters
- sorting
- pagination
- CSV export
- PDF export
- status update

### `pages/analytics.py`

Shows deeper analytics:

- resolution rate
- high priority count
- sentiment risk
- department workload
- trend charts
- severity heatmap
- resolution detail

### `pages/model_training.py`

Admin-only model training and accuracy report page.

It shows:

- average accuracy
- training record count
- model accuracy by target
- confusion matrices
- classification reports
- retraining button
- upload CSV for training

### `pages/modeltraining.py` and `pages/modeltraing.py`

These are URL aliases. They both import `pages/model_training.py`. `modeltraing.py` exists because the filename was misspelled, but it still works and redirects to the real Model Training page logic.

### `pages/createtickets.py`

Alias for `pages/create_ticket.py`.

### `pages/settings.py`

Admin-only settings page. Supports:

- theme switch
- export SQLite DB
- export tickets CSV
- import dataset
- reset database

### `scripts/bootstrap.py`

Command-line setup script. It:

- generates dataset
- trains models
- initializes database
- prints accuracy

Run it with:

```powershell
python scripts\bootstrap.py
```

### `tests/test_core.py`

Automated tests for:

- password hashing
- preprocessing
- dataset schema
- database insert/fetch
- free JSON prompt classifier

### `tests/conftest.py`

Adds the project root to Python path so `pytest` works directly.

## 5. How To Run The Project

From PowerShell:

```powershell
cd "D:\saki\projects\smart ticketing system\smart-ticket-system"
streamlit run app.py
```

Open:

```text
http://localhost:8501
```

Login:

```text
admin / admin123
```

Run tests:

```powershell
pytest
```

## 6. Demo Script For Presentation

### Opening

"Good morning. My project is called Smart Ticket Understanding Engine. The goal is to replace the manual dispatcher in a help desk. Normally, a person reads each ticket and decides the category, urgency, department, and next action. My system automates that using NLP, machine learning, and a free JSON prompt-classifier workflow."

### Explain The Problem

"If a company receives hundreds of tickets, manual routing is slow and inconsistent. A ticket like 'VPN is down before a client call' should immediately become Network/VPN, High priority, Network Operations. My app does that automatically."

### Explain Dataset

"I created a labeled dataset called `tickets.csv`. It contains realistic IT tickets and known correct answers. These known labels are the ground truth. I also added vague and noisy examples, because real help-desk tickets are not always clean. Without ground truth, we cannot measure accuracy."

### Explain AI Logic

"The system has two engines. First, a free JSON prompt classifier, which demonstrates prompt engineering and returns strict JSON. Second, trained machine learning models using TF-IDF and scikit-learn."

### Demo Create Ticket

Use this sample:

Title:

```text
Unable to connect to VPN
```

Description:

```text
VPN has been down since morning and I have an urgent client call in 20 minutes.
```

Expected result:

- Incident: VPN
- Priority: High
- Department: Network Operations
- Sentiment: Negative
- JSON output appears
- Recommended action appears

Say:

"Notice that the output is structured. This is important because software can easily store JSON in a database, trigger alerts, route to teams, or generate reports."

### Demo Batch CSV

"A manager can upload many tickets at once. The app predicts all rows and gives a downloadable CSV report. This satisfies the CSV upload plus prediction system requirement."

### Demo Dashboard

"The dashboard gives business-level monitoring: total tickets, high priority tickets, SLA risk, open/resolved workload, model accuracy, and charts."

### Demo Ticket History

"Here we can search, filter, sort, export, and update ticket status. This makes it usable as an operational tool, not just a model demo."

### Demo Model Training

"This page proves the AI accuracy. The system compares actual labels from the CSV with predicted labels from the model. It shows every candidate model, the selected best model, accuracy, confusion matrix, and classification report."

### Demo Analytics

"Analytics shows workload trends, department load, sentiment risk, and priority heatmaps. This helps management understand support operations."

### Closing

"In conclusion, this is an end-to-end AI engineering pipeline: dataset creation, prompt engineering, model training, evaluation, application interface, database storage, and reporting."

## 7. Questions You May Be Asked

### Why JSON?

Because software can reliably parse JSON. A paragraph is hard for another program to use, but JSON can update a database, route tickets, or trigger alerts.

### What is ground truth?

Ground truth is the known correct answer in the dataset. We compare model predictions against it to calculate accuracy.

### What is accuracy?

Accuracy is correct predictions divided by total predictions. If 90 out of 100 tickets are classified correctly, accuracy is 90%.

### Why use TF-IDF?

TF-IDF converts text into numbers. ML models cannot directly understand sentences, so TF-IDF represents important words as numerical features.

### Why use multiple models?

Different algorithms perform differently. The project trains Logistic Regression, Random Forest, and Naive Bayes, then selects the best one by accuracy.

### What is a confusion matrix?

It shows where the model was correct and where it confused one class with another.

### What is sentiment analysis?

It detects whether the requester sounds Positive, Neutral, or Negative. Negative sentiment can indicate frustration and escalation risk.

### What is SLA?

SLA means Service Level Agreement. It is the deadline for responding or resolving based on priority.

### Is this using paid OpenAI?

No. The project includes a free local JSON prompt classifier to demonstrate prompt engineering without API cost. It also includes trained ML models for accuracy evaluation.

## 8. Current Testing Status

Automated tests pass:

```text
5 passed
```

Manual UI smoke test passed for:

- login
- dashboard
- create ticket
- batch CSV section
- ticket history
- analytics
- model training
- settings

No Streamlit exception pages were found during the UI smoke test.
