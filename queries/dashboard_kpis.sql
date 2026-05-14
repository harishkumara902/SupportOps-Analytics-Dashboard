SELECT
    COUNT(*) AS total_tickets,
    SUM(CASE WHEN status IN ('Open', 'Pending', 'In Progress') THEN 1 ELSE 0 END) AS open_tickets,
    SUM(CASE WHEN status IN ('Resolved', 'Closed') THEN 1 ELSE 0 END) AS closed_tickets,
    ROUND(100.0 * SUM(CASE WHEN sla_breached = 1 THEN 1 ELSE 0 END) / COUNT(*), 1) AS sla_breach_pct,
    ROUND(100.0 * SUM(CASE WHEN escalation_level > 0 THEN 1 ELSE 0 END) / COUNT(*), 1) AS escalation_rate,
    ROUND(AVG(CASE WHEN resolution_hours IS NOT NULL THEN resolution_hours END), 1) AS avg_resolution_hours,
    ROUND(AVG(f.csat_score), 2) AS avg_csat,
    ROUND(AVG(f.nps_score), 1) AS avg_nps
FROM tickets t
LEFT JOIN feedback f ON f.ticket_id = t.ticket_id;
