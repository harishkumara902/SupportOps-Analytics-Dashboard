import os
import random
import sqlite3
from datetime import datetime, timedelta


DB_PATH = os.path.join(os.path.dirname(__file__), "data", "support.db")
random.seed(42)


DEPARTMENTS = ["Billing", "Technical Support", "Customer Success", "Security", "Integrations", "Account Management"]
REGIONS = ["North America", "EMEA", "APAC", "LATAM"]
PRODUCTS = ["Workforce Engagement", "Speech Analytics", "Quality Management", "Knowledge Assist", "Case Management"]
CHANNELS = ["Email", "Phone", "Chat", "Portal", "Social"]
PRIORITIES = ["Low", "Medium", "High", "Critical"]
STATUSES = ["Open", "Pending", "In Progress", "Resolved", "Closed"]
ISSUES = [
    "login failure", "invoice dispute", "API latency", "call recording gap", "report export issue",
    "permission request", "integration outage", "dashboard mismatch", "workflow automation error",
    "agent desktop timeout", "data sync delay", "knowledge article feedback"
]


def connect():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    return sqlite3.connect(DB_PATH)


def create_schema(conn):
    conn.executescript(
        """
        DROP TABLE IF EXISTS ticket_updates;
        DROP TABLE IF EXISTS feedback;
        DROP TABLE IF EXISTS escalations;
        DROP TABLE IF EXISTS tickets;
        DROP TABLE IF EXISTS customers;
        DROP TABLE IF EXISTS agents;

        CREATE TABLE agents (
            agent_id INTEGER PRIMARY KEY,
            agent_name TEXT NOT NULL,
            department TEXT NOT NULL,
            region TEXT NOT NULL,
            hire_date TEXT NOT NULL,
            tier TEXT NOT NULL
        );

        CREATE TABLE customers (
            customer_id INTEGER PRIMARY KEY,
            customer_name TEXT NOT NULL,
            segment TEXT NOT NULL,
            region TEXT NOT NULL,
            industry TEXT NOT NULL,
            account_value INTEGER NOT NULL
        );

        CREATE TABLE tickets (
            ticket_id INTEGER PRIMARY KEY,
            customer_id INTEGER NOT NULL,
            agent_id INTEGER NOT NULL,
            created_at TEXT NOT NULL,
            closed_at TEXT,
            status TEXT NOT NULL,
            priority TEXT NOT NULL,
            channel TEXT NOT NULL,
            department TEXT NOT NULL,
            product TEXT NOT NULL,
            issue_type TEXT NOT NULL,
            sla_hours INTEGER NOT NULL,
            resolution_hours REAL,
            sla_breached INTEGER NOT NULL,
            escalation_level INTEGER NOT NULL,
            FOREIGN KEY (customer_id) REFERENCES customers(customer_id),
            FOREIGN KEY (agent_id) REFERENCES agents(agent_id)
        );

        CREATE TABLE escalations (
            escalation_id INTEGER PRIMARY KEY,
            ticket_id INTEGER NOT NULL,
            escalated_at TEXT NOT NULL,
            escalation_level INTEGER NOT NULL,
            escalated_to TEXT NOT NULL,
            reason TEXT NOT NULL,
            time_to_escalate_hours REAL NOT NULL,
            resolved_after_escalation INTEGER NOT NULL,
            FOREIGN KEY (ticket_id) REFERENCES tickets(ticket_id)
        );

        CREATE TABLE feedback (
            feedback_id INTEGER PRIMARY KEY,
            ticket_id INTEGER NOT NULL,
            csat_score INTEGER NOT NULL,
            nps_score INTEGER NOT NULL,
            sentiment TEXT NOT NULL,
            feedback_date TEXT NOT NULL,
            comment TEXT,
            FOREIGN KEY (ticket_id) REFERENCES tickets(ticket_id)
        );

        CREATE TABLE ticket_updates (
            update_id INTEGER PRIMARY KEY,
            ticket_id INTEGER NOT NULL,
            update_time TEXT NOT NULL,
            updated_by TEXT NOT NULL,
            update_type TEXT NOT NULL,
            note TEXT NOT NULL,
            FOREIGN KEY (ticket_id) REFERENCES tickets(ticket_id)
        );

        CREATE INDEX idx_tickets_created_at ON tickets(created_at);
        CREATE INDEX idx_tickets_status ON tickets(status);
        CREATE INDEX idx_tickets_department ON tickets(department);
        CREATE INDEX idx_tickets_agent ON tickets(agent_id);
        CREATE INDEX idx_feedback_ticket ON feedback(ticket_id);
        """
    )


def seed_agents(conn):
    first = ["Ava", "Noah", "Maya", "Ethan", "Sophia", "Liam", "Priya", "Owen", "Nora", "Mateo", "Iris", "Leo"]
    last = ["Shah", "Morgan", "Chen", "Patel", "Rivera", "Kim", "Bennett", "Singh", "Carter", "Nguyen"]
    rows = []
    for agent_id in range(1, 61):
        rows.append(
            (
                agent_id,
                f"{random.choice(first)} {random.choice(last)}",
                random.choice(DEPARTMENTS),
                random.choice(REGIONS),
                (datetime(2018, 1, 1) + timedelta(days=random.randint(0, 2500))).date().isoformat(),
                random.choice(["Tier 1", "Tier 2", "Tier 3", "Specialist"]),
            )
        )
    conn.executemany("INSERT INTO agents VALUES (?, ?, ?, ?, ?, ?)", rows)


def seed_customers(conn):
    industries = ["Financial Services", "Retail", "Healthcare", "Telecom", "Technology", "Manufacturing"]
    segments = ["Enterprise", "Mid-Market", "Strategic", "SMB"]
    rows = []
    for customer_id in range(1, 251):
        rows.append(
            (
                customer_id,
                f"{random.choice(['Atlas', 'Northstar', 'Pioneer', 'Summit', 'Vertex', 'Nexus'])} {random.choice(['Systems', 'Group', 'Holdings', 'Services', 'Networks'])}",
                random.choice(segments),
                random.choice(REGIONS),
                random.choice(industries),
                random.randint(45_000, 2_500_000),
            )
        )
    conn.executemany("INSERT INTO customers VALUES (?, ?, ?, ?, ?, ?)", rows)


def sla_for(priority):
    return {"Critical": 4, "High": 12, "Medium": 24, "Low": 48}[priority]


def seed_tickets(conn, total=1450):
    agents = conn.execute("SELECT agent_id, department FROM agents").fetchall()
    base = datetime(2025, 1, 1, 8, 0, 0)
    ticket_rows, escalation_rows, feedback_rows, update_rows = [], [], [], []
    escalation_id = feedback_id = update_id = 1

    for ticket_id in range(1, total + 1):
        agent_id, department = random.choice(agents)
        created = base + timedelta(days=random.randint(0, 480), hours=random.randint(0, 12), minutes=random.randint(0, 59))
        priority = random.choices(PRIORITIES, weights=[24, 45, 23, 8])[0]
        status = random.choices(STATUSES, weights=[10, 9, 13, 34, 34])[0]
        sla_hours = sla_for(priority)
        resolution_hours = None if status in ["Open", "Pending", "In Progress"] else round(random.uniform(1.0, sla_hours * 2.1), 1)
        closed_at = None if resolution_hours is None else (created + timedelta(hours=resolution_hours)).isoformat(sep=" ")
        breach_bias = 0.14 + (0.20 if priority in ["Critical", "High"] else 0) + (0.10 if department in ["Integrations", "Security"] else 0)
        sla_breached = int((resolution_hours or random.uniform(1, sla_hours * 2)) > sla_hours or random.random() < breach_bias)
        escalation_level = 0
        if priority == "Critical" or sla_breached or random.random() < 0.12:
            escalation_level = random.choices([1, 2, 3], weights=[70, 24, 6])[0]

        ticket_rows.append(
            (
                ticket_id,
                random.randint(1, 250),
                agent_id,
                created.isoformat(sep=" "),
                closed_at,
                status,
                priority,
                random.choice(CHANNELS),
                department,
                random.choice(PRODUCTS),
                random.choice(ISSUES),
                sla_hours,
                resolution_hours,
                sla_breached,
                escalation_level,
            )
        )

        update_count = random.randint(2, 6)
        for step in range(update_count):
            update_rows.append(
                (
                    update_id,
                    ticket_id,
                    (created + timedelta(hours=step * random.uniform(0.7, 8.0))).isoformat(sep=" "),
                    random.choice(["Agent", "System", "Customer", "Supervisor"]),
                    random.choice(["Status Change", "Customer Reply", "Internal Note", "SLA Timer", "Assignment"]),
                    random.choice([
                        "Reviewed case details and updated next action.",
                        "Customer communication logged.",
                        "SLA clock evaluated for current priority.",
                        "Root cause investigation continued.",
                    ]),
                )
            )
            update_id += 1

        if escalation_level:
            escalation_rows.append(
                (
                    escalation_id,
                    ticket_id,
                    (created + timedelta(hours=random.uniform(1, max(2, sla_hours)))).isoformat(sep=" "),
                    escalation_level,
                    random.choice(["Team Lead", "Operations Manager", "Engineering Liaison", "SRE On-Call"]),
                    random.choice(["SLA risk", "Customer impact", "Technical dependency", "Executive visibility"]),
                    round(random.uniform(1, max(2, sla_hours * 1.4)), 1),
                    int(status in ["Resolved", "Closed"] and random.random() < 0.82),
                )
            )
            escalation_id += 1

        if status in ["Resolved", "Closed"] and random.random() < 0.82:
            csat = max(1, min(5, int(round(random.gauss(4.0 - (0.7 if sla_breached else 0), 0.8)))))
            nps = max(0, min(10, int(round(random.gauss(8.0 - (2.0 if sla_breached else 0), 1.8)))))
            sentiment = "Positive" if csat >= 4 else "Neutral" if csat == 3 else "Negative"
            feedback_rows.append(
                (
                    feedback_id,
                    ticket_id,
                    csat,
                    nps,
                    sentiment,
                    (created + timedelta(hours=(resolution_hours or sla_hours) + 12)).isoformat(sep=" "),
                    random.choice([
                        "Clear communication and timely ownership.",
                        "Resolution was helpful but follow-up could improve.",
                        "Issue took longer than expected.",
                        "Agent understood the business impact.",
                    ]),
                )
            )
            feedback_id += 1

    conn.executemany("INSERT INTO tickets VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", ticket_rows)
    conn.executemany("INSERT INTO escalations VALUES (?, ?, ?, ?, ?, ?, ?, ?)", escalation_rows)
    conn.executemany("INSERT INTO feedback VALUES (?, ?, ?, ?, ?, ?, ?)", feedback_rows)
    conn.executemany("INSERT INTO ticket_updates VALUES (?, ?, ?, ?, ?, ?)", update_rows)


def main():
    conn = connect()
    with conn:
        create_schema(conn)
        seed_agents(conn)
        seed_customers(conn)
        seed_tickets(conn)
    conn.close()
    print(f"Generated {DB_PATH}")


if __name__ == "__main__":
    main()
