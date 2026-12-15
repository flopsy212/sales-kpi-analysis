-- 月別の率を平均せず、各担当者の期間合計から算出する。分母ゼロならNULL。
SELECT rep,
       SUM(num_appointments) AS appointments,
       SUM(num_negotiations) AS negotiations,
       SUM(num_successes) AS successes,
       ROUND(100.0 * SUM(num_negotiations) / NULLIF(SUM(num_appointments), 0), 1)
           AS appointment_to_negotiation_pct,
       ROUND(100.0 * SUM(num_successes) / NULLIF(SUM(num_negotiations), 0), 1)
           AS negotiation_to_win_pct
FROM kpi_mart
GROUP BY rep
ORDER BY rep;
