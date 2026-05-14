SELECT
    channel,
    COUNT(*) AS ticket_count,
    ROUND(AVG(CASE WHEN resolution_hours IS NOT NULL THEN resolution_hours END), 1) AS avg_resolution_hours,
    ROUND(100.0 * SUM(CASE WHEN sla_breached = 1 THEN 1 ELSE 0 END) / COUNT(*), 1) AS sla_breach_pct
FROM tickets
GROUP BY channel
ORDER BY ticket_count DESC;
