# CivicPulse

## Pakistan Community Complaint Intelligence Desk

CivicPulse is a local-first dashboard for turning community complaints into explainable operational information. The current version is designed for Pakistan: every new report can be assigned to a city and a place context such as a housing society, college, university, school, hospital, market, office, road, transport hub, or public area.

CivicPulse is intentionally built using only Python's Standard Library. No third-party Python packages are required.

## What changed in V1.1

The application now uses separate pages instead of putting every function on one screen. The navigation contains Overview, Complaints, Incidents, Warnings, and Submit report pages. City filters let the desk focus on Islamabad, Rawalpindi, Lahore, Karachi, Faisalabad, Peshawar, Multan, Quetta, Gujranwala, Sialkot, Hyderabad, Bahawalpur, Abbottabad, Sukkur, or Mardan.

The redesigned interface follows a light analytics-dashboard layout: a slim charcoal sidebar, white workspace, soft pastel summary cards, compact tables, clear form controls, an orange daily-report bar chart, and a custom `logo.svg` mark. Overview shows the warning count and a link to the queue; the full warning list and calculation details live on the dedicated Warnings page so the same information is not repeated.

## Pages

| Page | Purpose |
|---|---|
| Overview | City-filtered counts, trends, distributions, recent reports, and a link to the warning queue. |
| Complaints | Separate searchable inbox with city, place-type, and priority filters. |
| Incidents | Related report groups with city and place context. |
| Warnings | City-filtered unusual-activity queue. |
| Submit report | Complaint form that stores city, place type, place name, location, and description. |

## Run it

From the project folder, use: 

```powershell
python run.py --demo
```

Then open `http://127.0.0.1:8000`. The demo loads 120 fictional records across Pakistan cities. To stop the server, press `Ctrl+C` in the same terminal.

The database reset is Windows-safe: it clears rows without deleting the SQLite file, so the common `PermissionError: [WinError 32]` lock problem is avoided.

## Technology

The backend uses `http.server`, `sqlite3`, `csv`, `json`, `re`, `collections`, `datetime`, and `unittest`. The frontend uses only HTML, CSS, and vanilla JavaScript. No pip installation is required.

## Analysis pipeline

A complaint is normalized, categorized with weighted signals, scored for severity, urgency, and priority, assigned a responsible department, and enriched with extracted duration, affected people, and location. Similarity uses Jaccard/token overlap plus category and location signals. Incidents use category, city, place type, location, similarity, and a 45-day window. Trends and early warnings are calculated from SQLite records.

## Testing

```powershell
python -m unittest discover
```

The suite covers text processing, extraction, category detection, severity, urgency, priority, similarity, incidents, trends, warnings, database persistence, city filters, place types, validation, and submission.

## Project structure

```text
CivicPulse/
├── app/
│   ├── analyzer.py
│   ├── config.py
│   ├── database.py
│   ├── incidents.py
│   ├── priority.py
│   ├── server.py
│   ├── services.py
│   ├── severity.py
│   ├── similarity.py
│   ├── text_processor.py
│   ├── trends.py
│   ├── utils.py
│   └── warnings.py
├── data/sample_complaints.csv
├── web/
│   ├── index.html
│   ├── complaints.html
│   ├── incidents.html
│   ├── warnings.html
│   ├── submit.html
│   ├── style.css
│   ├── app.js
│   └── logo.svg
├── tests/
├── run.py
├── README.md
└── .gitignore
```

## Limitations

The system is deliberately rule-based and does not use AI or machine learning. English complaints work best, with basic configurable Roman Urdu signals. It is a local triage tool, not an emergency service, a government complaint portal, or a replacement for local judgement.
