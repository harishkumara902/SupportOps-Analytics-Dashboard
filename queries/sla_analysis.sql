SELECT
    priority,
    COUNT(*) AS ticket_count,
    SUM(CASE WHEN sla_breached = 1 THEN 1 ELSE 0 END) AS breached_count,
    ROUND(100.0 * SUM(CASE WHEN sla_breached = 1 THEN 1 ELSE 0 END) / COUNT(*), 1) AS breach_pct,
    ROUND(AVG(sla_hours), 1) AS avg_sla_hours,
    ROUND(AVG(CASE WHEN resolution_hours IS NOT NULL THEN resolution_hours END), 1) AS avg_resolution_hours
FROM tickets
GROUP BY priority
ORDER BY CASE priority
    WHEN 'Critical' THEN 1
    WHEN 'High' THEN 2
    WHEN 'Medium' THEN 3
    WHEN 'Low' THEN 4
    ELSE 5
END;
