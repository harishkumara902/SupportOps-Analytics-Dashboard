SELECT
    strftime('%Y-%m', created_at) AS month,
    COUNT(*) AS created_tickets,
    SUM(CASE WHEN status IN ('Resolved', 'Closed') THEN 1 ELSE 0 END) AS resolved_tickets,
    SUM(CASE WHEN sla_breached = 1 THEN 1 ELSE 0 END) AS sla_breaches,
    SUM(CASE WHEN escalation_level > 0 THEN 1 ELSE 0 END) AS escalations
FROM tickets
GROUP BY strftime('%Y-%m', created_at)
ORDER BY month;
