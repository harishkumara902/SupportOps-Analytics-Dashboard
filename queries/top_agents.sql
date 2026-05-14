SELECT
    a.agent_id,
    a.agent_name,
    a.department,
    a.region,
    COUNT(t.ticket_id) AS assigned_tickets,
    SUM(CASE WHEN t.status IN ('Resolved', 'Closed') THEN 1 ELSE 0 END) AS resolved_tickets,
    ROUND(AVG(CASE WHEN t.resolution_hours IS NOT NULL THEN t.resolution_hours END), 1) AS avg_resolution_hours,
    ROUND(100.0 * SUM(CASE WHEN t.sla_breached = 1 THEN 1 ELSE 0 END) / NULLIF(COUNT(t.ticket_id), 0), 1) AS sla_breach_pct,
    ROUND(AVG(f.csat_score), 2) AS avg_csat,
    ROUND(AVG(f.nps_score), 1) AS avg_nps
FROM agents a
LEFT JOIN tickets t ON t.agent_id = a.agent_id
LEFT JOIN feedback f ON f.ticket_id = t.ticket_id
GROUP BY a.agent_id, a.agent_name, a.department, a.region
HAVING COUNT(t.ticket_id) > 0
ORDER BY resolved_tickets DESC, avg_csat DESC
LIMIT 15;
