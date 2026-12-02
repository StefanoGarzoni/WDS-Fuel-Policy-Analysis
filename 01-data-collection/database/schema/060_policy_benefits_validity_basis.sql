-- ev-tax-benefits S09-v2: two further evidenced ways a text version's validity is established.
-- ARIANNA_VERSION_INTERVAL: the "dal ... al ..." interval printed by the Piemonte Arianna point-in-time timeline.
-- STATED_ENTRY_INTO_FORCE_RULE: the act states its own rule ("il giorno successivo a quello della sua
--   pubblicazione") applied to the gazette date printed with it.
-- Depends on 058. Idempotent: replaces only the CHECK constraint, no data change.
IF OBJECT_ID(N'wds.CK_policy_benefits_basis', N'C') IS NOT NULL
 ALTER TABLE wds.policy_benefits DROP CONSTRAINT CK_policy_benefits_basis;
ALTER TABLE wds.policy_benefits WITH CHECK ADD CONSTRAINT CK_policy_benefits_basis CHECK(
 (validity_basis='CONSOLIDATED_CURRENT_AT_RETRIEVAL' AND valid_from IS NULL AND valid_to IS NULL) OR
 (validity_basis IN('NORMATTIVA_VERSION_INTERVAL','STATED_EFFECTIVE_DATE','BOE_FECHA_VIGENCIA',
  'ARIANNA_VERSION_INTERVAL','STATED_ENTRY_INTO_FORCE_RULE') AND valid_from IS NOT NULL));
