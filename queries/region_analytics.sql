SELECT
    c.region,
    COUNT(t.ticket_id) AS ticket_count,
    ROUND(AVG(f.csat_score), 2) AS avg_csat,
    ROUND(AVG(f.nps_score), 1) AS avg_nps,
    ROUND(100.0 * SUM(CASE WHEN t.sla_breached = 1 THEN 1 ELSE 0 END) / COUNT(t.ticket_id), 1) AS sla_breach_pct
FROM tickets t
JOIN customers c ON c.customer_id = t.customer_id
LEFT JOIN feedback f ON f.ticket_id = t.ticket_id
GROUP BY c.region
ORDER BY ticket_count DESC;
