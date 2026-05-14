SELECT
    department,
    COUNT(*) AS ticket_count,
    SUM(CASE WHEN priority IN ('Critical', 'High') THEN 1 ELSE 0 END) AS urgent_tickets,
    SUM(CASE WHEN sla_breached = 1 THEN 1 ELSE 0 END) AS sla_breaches,
    SUM(CASE WHEN escalation_level > 0 THEN 1 ELSE 0 END) AS escalations,
    ROUND(AVG(CASE WHEN resolution_hours IS NOT NULL THEN resolution_hours END), 1) AS avg_resolution_hours
FROM tickets
GROUP BY department
ORDER BY urgent_tickets DESC, sla_breaches DESC;
