import io
import os
import tempfile
from datetime import datetime


POSITIVE_WORDS = {
    "clear",
    "helpful",
    "timely",
    "understood",
    "resolved",
    "excellent",
    "fast",
    "great",
    "smooth",
    "professional",
}
NEGATIVE_WORDS = {
    "longer",
    "expected",
    "delay",
    "delayed",
    "issue",
    "failed",
    "failure",
    "timeout",
    "outage",
    "dispute",
    "gap",
}


def sentiment_score(text):
    tokens = {token.strip(".,:;!?()[]{}").lower() for token in (text or "").split()}
    score = sum(1 for token in tokens if token in POSITIVE_WORDS) - sum(1 for token in tokens if token in NEGATIVE_WORDS)
    if score > 0:
        return "Positive", score
    if score < 0:
        return "Negative", score
    return "Neutral", score


def build_sentiment_insights(db):
    rows = db.execute(
        """
        SELECT t.ticket_id, t.priority, t.department, t.product, t.issue_type,
               COALESCE(f.comment, '') AS comment, COALESCE(f.sentiment, 'Neutral') AS recorded_sentiment,
               f.csat_score, f.nps_score
        FROM tickets t
        LEFT JOIN feedback f ON f.ticket_id = t.ticket_id
        ORDER BY t.created_at DESC
        LIMIT 250
        """
    ).fetchall()
    counts = {"Positive": 0, "Neutral": 0, "Negative": 0}
    samples = []
    for row in rows:
        text = f"{row['issue_type']} {row['comment']}"
        label, score = sentiment_score(text)
        counts[label] += 1
        if len(samples) < 8:
            samples.append(
                {
                    "ticket_id": row["ticket_id"],
                    "department": row["department"],
                    "product": row["product"],
                    "priority": row["priority"],
                    "sentiment": label,
                    "score": score,
                    "csat_score": row["csat_score"],
                    "nps_score": row["nps_score"],
                }
            )
    total = sum(counts.values()) or 1
    return {
        "summary": [{"sentiment": key, "count": value, "pct": round(100 * value / total, 1)} for key, value in counts.items()],
        "samples": samples,
    }


def _rate_map(db, column):
    data = db.execute(
        f"""
        SELECT {column} AS feature_value,
               AVG(CASE WHEN sla_breached = 1 THEN 1.0 ELSE 0.0 END) AS breach_rate,
               COUNT(*) AS sample_size
        FROM tickets
        GROUP BY {column}
        """
    ).fetchall()
    return {row["feature_value"]: (row["breach_rate"] or 0, row["sample_size"]) for row in data}


def sla_prediction_model(db):
    baseline = db.execute("SELECT AVG(CASE WHEN sla_breached = 1 THEN 1.0 ELSE 0.0 END) AS rate FROM tickets").fetchone()[
        "rate"
    ] or 0.2
    maps = {feature: _rate_map(db, feature) for feature in ["priority", "department", "channel", "product"]}
    candidates = db.execute(
        """
        SELECT t.ticket_id, t.created_at, t.status, t.priority, t.department, t.channel, t.product,
               t.issue_type, t.sla_hours, t.escalation_level, c.customer_name, c.region, a.agent_name
        FROM tickets t
        JOIN customers c ON c.customer_id = t.customer_id
        JOIN agents a ON a.agent_id = t.agent_id
        WHERE t.status NOT IN ('Resolved', 'Closed')
        ORDER BY t.created_at DESC
        LIMIT 20
        """
    ).fetchall()
    predictions = []
    for row in candidates:
        feature_rates = []
        for feature in maps:
            rate, sample_size = maps[feature].get(row[feature], (baseline, 0))
            weight = min(sample_size / 250, 1)
            feature_rates.append((rate * weight) + (baseline * (1 - weight)))
        escalation_boost = 0.12 if row["escalation_level"] else 0
        priority_boost = {"Critical": 0.18, "High": 0.09, "Medium": 0.02, "Low": -0.04}.get(row["priority"], 0)
        probability = max(0.03, min(0.97, (sum(feature_rates) / len(feature_rates)) + escalation_boost + priority_boost))
        predictions.append(
            {
                "ticket_id": row["ticket_id"],
                "customer_name": row["customer_name"],
                "agent_name": row["agent_name"],
                "priority": row["priority"],
                "department": row["department"],
                "product": row["product"],
                "channel": row["channel"],
                "risk_score": round(probability * 100, 1),
                "risk_band": "High" if probability >= 0.65 else "Medium" if probability >= 0.4 else "Low",
                "reason": f"{row['priority']} priority, {row['department']} workload, {row['channel']} channel history",
            }
        )
    return {
        "baseline_breach_rate": round(baseline * 100, 1),
        "model_name": "Historical weighted risk model",
        "features": ["priority", "department", "channel", "product", "escalation_level"],
        "predictions": predictions,
    }


def chatbot_answer(db, question):
    q = (question or "").lower()
    if "sla" in q or "breach" in q:
        row = db.execute(
            "SELECT ROUND(100.0 * SUM(CASE WHEN sla_breached = 1 THEN 1 ELSE 0 END) / COUNT(*), 1) AS pct FROM tickets"
        ).fetchone()
        return f"Current SLA breach rate is {row['pct']}%. The best next action is to inspect high-priority open tickets and departments with repeated breaches."
    if "escalation" in q:
        row = db.execute("SELECT COUNT(*) AS count FROM escalations").fetchone()
        top = db.execute(
            """
            SELECT t.department, COUNT(*) AS count
            FROM escalations e JOIN tickets t ON t.ticket_id = e.ticket_id
            GROUP BY t.department
            ORDER BY count DESC
            LIMIT 1
            """
        ).fetchone()
        return f"There are {row['count']} escalations. {top['department']} currently has the highest escalation volume."
    if "agent" in q:
        row = db.execute(
            """
            SELECT a.agent_name, COUNT(t.ticket_id) AS resolved
            FROM agents a JOIN tickets t ON t.agent_id = a.agent_id
            WHERE t.status IN ('Resolved', 'Closed')
            GROUP BY a.agent_id
            ORDER BY resolved DESC
            LIMIT 1
            """
        ).fetchone()
        return f"Top resolved-ticket performer is {row['agent_name']} with {row['resolved']} resolved or closed tickets."
    if "csat" in q or "nps" in q or "sentiment" in q:
        row = db.execute("SELECT ROUND(AVG(csat_score), 2) AS csat, ROUND(AVG(nps_score), 1) AS nps FROM feedback").fetchone()
        return f"Average CSAT is {row['csat']} and average NPS is {row['nps']}. Sentiment analysis is available on the Analytics page."
    if "report" in q or "pdf" in q:
        return "Use the Executive Report Generator button on the dashboard to download a PDF with KPI summary, SLA performance, escalation stats, and charts."
    return (
        "I can answer support operations questions about SLA breaches, escalations, agent performance, CSAT, NPS, sentiment, reports, and ticket workload."
    )


def _chart_image(labels, values, title, color):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(6.8, 3.0))
    ax.bar(labels, values, color=color)
    ax.set_title(title, fontsize=12, weight="bold")
    ax.tick_params(axis="x", rotation=20, labelsize=8)
    ax.tick_params(axis="y", labelsize=8)
    ax.grid(axis="y", alpha=0.25)
    fig.tight_layout()
    tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".png")
    fig.savefig(tmp.name, dpi=160, transparent=False)
    plt.close(fig)
    return tmp.name


def generate_executive_report(db):
    try:
        from reportlab.lib import colors
        from reportlab.lib.pagesizes import letter
        from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
        from reportlab.lib.units import inch
        from reportlab.platypus import Image, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
    except ModuleNotFoundError as exc:
        missing = exc.name or "reportlab"
        raise RuntimeError(
            f"Missing report dependency: {missing}. Run `python -m pip install -r requirements.txt` from the project folder."
        ) from exc

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter, rightMargin=36, leftMargin=36, topMargin=36, bottomMargin=36)
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle("Title", parent=styles["Title"], fontSize=20, textColor=colors.HexColor("#0f172a"))
    section_style = ParagraphStyle("Section", parent=styles["Heading2"], fontSize=13, textColor=colors.HexColor("#0f172a"))
    body = []

    kpis = db.execute(
        """
        SELECT COUNT(*) AS total_tickets,
               SUM(CASE WHEN status IN ('Open', 'Pending', 'In Progress') THEN 1 ELSE 0 END) AS open_tickets,
               ROUND(100.0 * SUM(CASE WHEN sla_breached = 1 THEN 1 ELSE 0 END) / COUNT(*), 1) AS sla_breach_pct,
               ROUND(100.0 * SUM(CASE WHEN escalation_level > 0 THEN 1 ELSE 0 END) / COUNT(*), 1) AS escalation_rate,
               ROUND(AVG(CASE WHEN resolution_hours IS NOT NULL THEN resolution_hours END), 1) AS avg_resolution_hours
        FROM tickets
        """
    ).fetchone()
    feedback = db.execute("SELECT ROUND(AVG(csat_score), 2) AS csat, ROUND(AVG(nps_score), 1) AS nps FROM feedback").fetchone()
    body.append(Paragraph("Weekly Executive Support Operations Report", title_style))
    body.append(Paragraph(f"Generated {datetime.now().strftime('%Y-%m-%d %H:%M')}", styles["Normal"]))
    body.append(Spacer(1, 0.2 * inch))
    body.append(Paragraph("KPI Summary", section_style))
    kpi_table = Table(
        [
            ["Metric", "Value"],
            ["Total tickets", kpis["total_tickets"]],
            ["Open workload", kpis["open_tickets"]],
            ["SLA breach rate", f"{kpis['sla_breach_pct']}%"],
            ["Escalation rate", f"{kpis['escalation_rate']}%"],
            ["Average resolution", f"{kpis['avg_resolution_hours']} hours"],
            ["Average CSAT", feedback["csat"]],
            ["Average NPS", feedback["nps"]],
        ],
        colWidths=[3.4 * inch, 2.2 * inch],
    )
    kpi_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0f172a")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#cbd5e1")),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f8fafc")]),
            ]
        )
    )
    body.append(kpi_table)
    body.append(Spacer(1, 0.25 * inch))

    dept = db.execute(
        """
        SELECT department, COUNT(*) AS ticket_count
        FROM tickets
        GROUP BY department
        ORDER BY ticket_count DESC
        """
    ).fetchall()
    img1 = _chart_image([row["department"] for row in dept], [row["ticket_count"] for row in dept], "Ticket Volume by Department", "#2563eb")
    body.append(Paragraph("Workload Distribution", section_style))
    body.append(Image(img1, width=6.4 * inch, height=2.8 * inch))

    sla = db.execute(
        """
        SELECT priority, ROUND(100.0 * SUM(CASE WHEN sla_breached = 1 THEN 1 ELSE 0 END) / COUNT(*), 1) AS breach_pct
        FROM tickets
        GROUP BY priority
        ORDER BY breach_pct DESC
        """
    ).fetchall()
    img2 = _chart_image([row["priority"] for row in sla], [row["breach_pct"] for row in sla], "SLA Breach Rate by Priority", "#e11d48")
    body.append(Paragraph("SLA Performance", section_style))
    body.append(Image(img2, width=6.4 * inch, height=2.8 * inch))

    esc = db.execute(
        """
        SELECT t.department, COUNT(*) AS escalation_count
        FROM escalations e JOIN tickets t ON t.ticket_id = e.ticket_id
        GROUP BY t.department
        ORDER BY escalation_count DESC
        LIMIT 6
        """
    ).fetchall()
    body.append(Paragraph("Escalation Stats", section_style))
    esc_table = Table([["Department", "Escalations"]] + [[row["department"], row["escalation_count"]] for row in esc])
    esc_table.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#cbd5e1")), ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0f172a")), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white)]))
    body.append(esc_table)

    doc.build(body)
    for image_path in [img1, img2]:
        if os.path.exists(image_path):
            os.remove(image_path)
    buffer.seek(0)
    return buffer
