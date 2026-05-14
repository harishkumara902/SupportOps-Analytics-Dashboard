# SupportOps Analytics Dashboard

Enterprise-style SQL and Flask analytics dashboard for customer support operations. The project models a professional customer experience analytics platform with ticket workload, SLA exposure, escalations, agent performance, CSAT, NPS, regional demand, product trends, and operational efficiency reporting.

## Features

- Executive command center with KPI cards for tickets, open workload, SLA breach percentage, escalation rate, average resolution time, CSAT, and NPS
- Ticket analysis workbench with search, filters, pagination, SLA flags, escalation levels, and CSV export
- Agent performance leaderboard with resolved volume, average resolution hours, SLA breach percentage, CSAT, and NPS
- Escalation insights with department and priority breakdowns plus recent escalation workflows
- Advanced analytics for region, product, channel, priority, and SLA trends
- SLA breach prediction for open tickets using a transparent historical risk model
- Ticket sentiment analysis from support issue text and feedback comments
- Real-time operations pulse with auto-refreshing KPI metadata
- SupportOps Copilot chatbot for operational questions
- One-click PDF executive report with KPI summary, SLA performance, escalation stats, and charts
- Modular SQL files loaded dynamically by Flask
- Responsive dark enterprise SaaS UI built with HTML, CSS, JavaScript, and Chart.js
- SQLite database with realistic multi-department customer support data

## Tech Stack

- Python 3
- Flask
- SQLite
- HTML, CSS, JavaScript
- Chart.js
- Tailwind CSS
- ReportLab
- matplotlib

## Project Structure

```text
verint-sql-project/
├── app.py
├── generate_data.py
├── queries.sql
├── requirements.txt
├── README.md
├── data/
│   └── support.db
├── queries/
│   ├── dashboard_kpis.sql
│   ├── ticket_summary.sql
│   ├── sla_analysis.sql
│   ├── top_agents.sql
│   ├── escalation_analysis.sql
│   ├── monthly_trends.sql
│   ├── region_analytics.sql
│   ├── product_analytics.sql
│   ├── channel_analysis.sql
│   └── priority_analysis.sql
├── static/
│   ├── css/style.css
│   ├── js/charts.js
│   └── images/
├── templates/
│   ├── base.html
│   ├── dashboard.html
│   ├── agents.html
│   ├── tickets.html
│   ├── escalations.html
│   └── analytics.html
└── screenshots/
```

## Setup

```bash
cd verint-sql-project
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python generate_data.py
python app.py
```

Open [http://127.0.0.1:5000](http://127.0.0.1:5000).

Demo login:

- Username: `admin`
- Password: `verint123`

If you already have a provided `support.db`, place it at `data/support.db`. The app expects these tables: `agents`, `customers`, `tickets`, `escalations`, `feedback`, and `ticket_updates`.

## SQL Concepts Used

- Aggregations with `COUNT`, `SUM`, `AVG`, and `ROUND`
- Conditional metrics with `CASE WHEN`
- Multi-table joins across tickets, customers, agents, feedback, and escalations
- Time-series reporting with `strftime`
- SLA breach and escalation rate calculations
- Segmentation by department, priority, product, channel, and region
- Indexed lookup columns for dashboard query performance

## Architecture

The Flask application keeps presentation, query logic, and data access separate:

- `app.py` handles routing, SQLite connections, query loading, pagination, and CSV export
- `queries/*.sql` contains reusable analytics queries
- `templates/*.html` contains page-level UI templates extending `base.html`
- `static/js/charts.js` consumes Flask JSON endpoints and renders Chart.js visualizations
- `static/css/style.css` defines the responsive enterprise dashboard experience

## API Endpoints

- `/api/dashboard_kpis`
- `/api/monthly_trends`
- `/api/ticket_summary`
- `/api/sla_analysis`
- `/api/top_agents`
- `/api/escalation_analysis`
- `/api/region_analytics`
- `/api/product_analytics`
- `/api/channel_analysis`
- `/api/priority_analysis`

## Resume Description

Built a full-stack customer support analytics platform using Python, Flask, SQLite, SQL, Chart.js, and responsive frontend design. Implemented KPI dashboards, SLA breach analysis, escalation workflow reporting, agent performance analytics, CSAT/NPS insights, searchable ticket operations, pagination, CSV export, and modular SQL query organization for a professional customer experience analytics use case.

## Screenshots

Add screenshots of the command center, ticket workbench, agent leaderboard, escalation insights, and advanced analytics pages to the `screenshots/` directory for GitHub presentation.
