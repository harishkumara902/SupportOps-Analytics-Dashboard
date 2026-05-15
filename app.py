import csv
import io
import os
import sqlite3
from functools import wraps

from flask import Flask, Response, abort, g, jsonify, redirect, render_template, request, session, url_for

from services import build_sentiment_insights, chatbot_answer, generate_executive_report, sla_prediction_model


BASE_DIR = os.path.abspath(os.path.dirname(__file__))
DATABASE = os.path.join(BASE_DIR, "data", "support.db")
QUERY_DIR = os.path.join(BASE_DIR, "queries")
PER_PAGE = 25


app = Flask(__name__)
app.config["DATABASE"] = DATABASE
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "portfolio-demo-secret-key")


PUBLIC_ENDPOINTS = {"login", "static"}


@app.before_request
def require_login():
    if request.endpoint in PUBLIC_ENDPOINTS or request.endpoint is None:
        return None
    if not session.get("authenticated"):
        return redirect(url_for("login", next=request.path))
    return None


def get_db():
    if "db" not in g:
        if not os.path.exists(app.config["DATABASE"]):
            raise FileNotFoundError("data/support.db was not found. Run: python generate_data.py")
        g.db = sqlite3.connect(app.config["DATABASE"])
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def close_db(_error=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def load_query(name):
    path = os.path.join(QUERY_DIR, f"{name}.sql")
    if not os.path.exists(path):
        abort(404, description=f"Query not found: {name}")
    with open(path, "r", encoding="utf-8") as sql_file:
        return sql_file.read()


def rows(query, params=None):
    return [dict(row) for row in get_db().execute(query, params or {}).fetchall()]


def one(query, params=None):
    result = get_db().execute(query, params or {}).fetchone()
    return dict(result) if result else {}


def query_file(name, params=None):
    return rows(load_query(name), params)


def api_route(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        return jsonify(fn(*args, **kwargs))

    return wrapper


def ticket_filters():
    filters = {
        "q": request.args.get("q", "").strip(),
        "status": request.args.get("status", "").strip(),
        "priority": request.args.get("priority", "").strip(),
        "department": request.args.get("department", "").strip(),
        "channel": request.args.get("channel", "").strip(),
    }
    clauses, params = [], {}
    if filters["q"]:
        clauses.append(
            "(CAST(t.ticket_id AS TEXT) LIKE :q OR c.customer_name LIKE :q OR t.issue_type LIKE :q OR t.product LIKE :q)"
        )
        params["q"] = f"%{filters['q']}%"
    for key in ["status", "priority", "department", "channel"]:
        if filters[key]:
            clauses.append(f"t.{key} = :{key}")
            params[key] = filters[key]
    where = "WHERE " + " AND ".join(clauses) if clauses else ""
    return filters, where, params


def options(column):
    allowed = {"status", "priority", "department", "channel", "product"}
    if column not in allowed:
        abort(400)
    return [row[column] for row in rows(f"SELECT DISTINCT {column} FROM tickets ORDER BY {column}")]


@app.route("/login", methods=["GET", "POST"])
def login():
    error = None
    if request.method == "POST":
        username = request.form.get("username", "").strip().lower()
        password = request.form.get("password", "")
        if username == "admin" and password == "verint123":
            session["authenticated"] = True
            session["user"] = "Operations Admin"
            return redirect(request.args.get("next") or url_for("dashboard"))
        error = "Use admin / verint123 for this portfolio demo."
    return render_template("login.html", title="Sign In", error=error)


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.route("/")
def dashboard():
    kpis = one(load_query("dashboard_kpis"))
    return render_template(
        "dashboard.html",
        title="Command Center",
        kpis=kpis,
        departments=query_file("ticket_summary"),
        top_agents=query_file("top_agents")[:8],
        predictions=sla_prediction_model(get_db())["predictions"][:5],
    )


@app.route("/agents")
def agents():
    return render_template("agents.html", title="Agent Performance", agents=query_file("top_agents"))


@app.route("/tickets")
def tickets():
    page = max(request.args.get("page", 1, type=int), 1)
    filters, where, params = ticket_filters()
    count_sql = f"""
        SELECT COUNT(*) AS total
        FROM tickets t
        JOIN customers c ON c.customer_id = t.customer_id
        {where}
    """
    total = one(count_sql, params)["total"]
    params.update({"limit": PER_PAGE, "offset": (page - 1) * PER_PAGE})
    ticket_sql = f"""
        SELECT
            t.ticket_id, t.created_at, t.status, t.priority, t.channel, t.department,
            t.product, t.issue_type, t.sla_breached, t.escalation_level,
            t.resolution_hours, c.customer_name, c.region, a.agent_name
        FROM tickets t
        JOIN customers c ON c.customer_id = t.customer_id
        JOIN agents a ON a.agent_id = t.agent_id
        {where}
        ORDER BY t.created_at DESC
        LIMIT :limit OFFSET :offset
    """
    return render_template(
        "tickets.html",
        title="Ticket Analysis",
        tickets=rows(ticket_sql, params),
        filters=filters,
        page=page,
        pages=max((total + PER_PAGE - 1) // PER_PAGE, 1),
        total=total,
        options={name: options(name) for name in ["status", "priority", "department", "channel"]},
    )


@app.route("/escalations")
def escalations():
    recent = rows(
        """
        SELECT e.escalation_id, e.escalated_at, e.escalation_level, e.escalated_to,
               e.reason, e.time_to_escalate_hours, t.ticket_id, t.priority,
               t.department, t.product, c.customer_name
        FROM escalations e
        JOIN tickets t ON t.ticket_id = e.ticket_id
        JOIN customers c ON c.customer_id = t.customer_id
        ORDER BY e.escalated_at DESC
        LIMIT 40
        """
    )
    return render_template(
        "escalations.html",
        title="Escalation Insights",
        escalations=query_file("escalation_analysis"),
        recent=recent,
    )


@app.route("/analytics")
def analytics():
    analytics_kpis = one(load_query("analytics_kpis"))
    return render_template(
        "analytics.html",
        title="Advanced Analytics",
        analytics_kpis=analytics_kpis,
        sla=query_file("sla_analysis"),
        regions=query_file("region_analytics"),
        products=query_file("product_analytics"),
        channels=query_file("channel_analysis"),
        predictions=sla_prediction_model(get_db())["predictions"][:8],
        sentiment=build_sentiment_insights(get_db()),
    )


@app.route("/export/tickets.csv")
def export_tickets():
    filters, where, params = ticket_filters()
    export_sql = f"""
        SELECT
            t.ticket_id, t.created_at, t.closed_at, t.status, t.priority, t.channel,
            t.department, t.product, t.issue_type, t.sla_hours, t.resolution_hours,
            t.sla_breached, t.escalation_level, c.customer_name, c.region, a.agent_name
        FROM tickets t
        JOIN customers c ON c.customer_id = t.customer_id
        JOIN agents a ON a.agent_id = t.agent_id
        {where}
        ORDER BY t.created_at DESC
    """
    data = rows(export_sql, params)
    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=data[0].keys() if data else ["ticket_id"])
    writer.writeheader()
    writer.writerows(data)
    return Response(
        output.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=ticket_export.csv"},
    )


@app.route("/report/executive.pdf")
def executive_report():
    try:
        pdf = generate_executive_report(get_db())
    except RuntimeError as exc:
        return Response(str(exc), status=503, mimetype="text/plain")
    return Response(
        pdf.getvalue(),
        mimetype="application/pdf",
        headers={"Content-Disposition": "attachment; filename=weekly_executive_support_report.pdf"},
    )


@app.route("/api/realtime")
@api_route
def realtime_snapshot():
    kpis = one(load_query("dashboard_kpis"))
    urgent = one(
        """
        SELECT COUNT(*) AS urgent_open
        FROM tickets
        WHERE priority IN ('Critical', 'High') AND status NOT IN ('Resolved', 'Closed')
        """
    )
    return {
        "kpis": kpis,
        "urgent_open": urgent["urgent_open"],
        "predicted_breaches": sla_prediction_model(get_db())["predictions"][:5],
    }


@app.route("/api/sla-predictions")
@api_route
def sla_predictions():
    return sla_prediction_model(get_db())


@app.route("/api/sentiment")
@api_route
def sentiment_api():
    return build_sentiment_insights(get_db())


@app.route("/api/chat", methods=["POST"])
@api_route
def chat_api():
    payload = request.get_json(silent=True) or {}
    question = payload.get("message", "")
    return {"answer": chatbot_answer(get_db(), question)}


@app.route("/api/<query_name>")
@api_route
def api_query(query_name):
    allowed = {
        "dashboard_kpis",
        "ticket_summary",
        "sla_analysis",
        "top_agents",
        "escalation_analysis",
        "monthly_trends",
        "region_analytics",
        "product_analytics",
        "channel_analysis",
        "priority_analysis",
        "analytics_kpis",
        "feedback_sentiment",
        "resolution_buckets",
        "department_risk",
    }
    if query_name not in allowed:
        abort(404)
    return query_file(query_name)


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False, use_reloader=False)
