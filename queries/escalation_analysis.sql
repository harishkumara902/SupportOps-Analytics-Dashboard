SELECT
    t.department,
    t.priority,
    COUNT(e.escalation_id) AS escalation_count,
    ROUND(AVG(e.time_to_escalate_hours), 1) AS avg_time_to_escalate,
    ROUND(AVG(CASE WHEN e.resolved_after_escalation = 1 THEN 1 ELSE 0 END) * 100, 1) AS resolved_after_escalation_pct
FROM escalations e
JOIN tickets t ON t.ticket_id = e.ticket_id
GROUP BY t.department, t.priority
ORDER BY escalation_count DESC;
