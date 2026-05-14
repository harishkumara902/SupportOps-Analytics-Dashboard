SELECT
    ROUND(AVG(CASE WHEN status IN ('Resolved', 'Closed') THEN resolution_hours END), 1) AS avg_resolution_hours,
    ROUND(100.0 * SUM(CASE WHEN sla_breached = 1 THEN 1 ELSE 0 END) / COUNT(*), 1) AS sla_breach_pct,
    ROUND(100.0 * SUM(CASE WHEN escalation_level > 0 THEN 1 ELSE 0 END) / COUNT(*), 1) AS escalation_rate,
    ROUND(AVG(f.csat_score), 2) AS avg_csat,
    ROUND(AVG(f.nps_score), 1) AS avg_nps,
    SUM(CASE WHEN priority IN ('Critical', 'High') AND status NOT IN ('Resolved', 'Closed') THEN 1 ELSE 0 END) AS urgent_backlog,
    COUNT(DISTINCT customer_id) AS impacted_customers
FROM tickets t
LEFT JOIN feedback f ON f.ticket_id = t.ticket_id;
