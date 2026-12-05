-- Category 5 policy-timeline, post-S09 P06 finding PT-018 (2026-12-05). The 069 view computes the act key with
-- LEFT(event_code, CHARINDEX(':', event_code, 4) - 1). SQL Server may evaluate that expression before the source filter;
-- for an event code with no ':' after position 3 (e.g. eu-sanctions 'RU:32014R0833') the length is -1 and the query fails
-- with Msg 537. Observed in the P06 cumulative database (Category 2 + policy-timeline + eu-sanctions loaded); plan-dependent,
-- the certified S07/S08 runs did not hit it. Same definition, but the key appends ':' before searching, so it is never
-- negative; for every policy-timeline code ('IT:<codice>:<art>.<sub>[...]', ':' after position 3) the key is unchanged,
-- so the results are identical. 069's table, functions and rows are unchanged.
CREATE OR ALTER VIEW wds.v_policy_timeline_monthly_excise AS
SELECT p.source_id AS price_source_id, p.period_start, p.fuel_type, p.excise_eur_l, p.retail_price_eur_l,
       b.acts_published_before_month, b.last_published_before_month, m.acts_published_in_month
FROM wds.fuel_prices p
OUTER APPLY (SELECT COUNT(DISTINCT LEFT(e.event_code, CHARINDEX(':', e.event_code + ':', 4) - 1)) AS acts_published_before_month,
                    MAX(e.public_known_date) AS last_published_before_month
             FROM wds.policy_events e
             WHERE e.source_id = 'EVENTS_AND_NEWS__POLICY_TIMELINE' AND e.public_known_date < p.period_start
               AND e.event_type IN ('excise_rate_change', 'excise_rate_reduction')) b
OUTER APPLY (SELECT COUNT(DISTINCT LEFT(e.event_code, CHARINDEX(':', e.event_code + ':', 4) - 1)) AS acts_published_in_month
             FROM wds.policy_events e
             WHERE e.source_id = 'EVENTS_AND_NEWS__POLICY_TIMELINE' AND e.public_known_date >= p.period_start
               AND e.public_known_date <= EOMONTH(p.period_start)
               AND e.event_type IN ('excise_rate_change', 'excise_rate_reduction')) m
WHERE p.source_id = 'MASE_MONTHLY_FUEL_PRICES' AND p.frequency = 'month';
GO
