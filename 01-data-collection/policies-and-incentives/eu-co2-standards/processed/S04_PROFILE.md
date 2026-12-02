# S04 profile and logical design — eu-co2-standards

**Inputs profiled (2026-12-02):** 23 Official Journal XHTML texts (UTF-8, Cellar content negotiation), 5 SPARQL CSV results (`amenders`, `dates`, `oj`, `repeals`, `consolidations`), 3 consolidated texts, 1 legal-notice request (a bot-check page, EUC-008). All files hashed in `raw/SNAPSHOT_MANIFEST_EU_*.csv`.

| Profile item | Finding |
| --- | --- |
| Act set | 3 base regulations + 20 amenders returned by Cellar (`resource_legal_amends_resource_legal`); 7 Parliament-and-Council regulations, 15 Commission delegated regulations, 1 Commission regulation (397/2013) |
| Dates | Title date = Cellar `work_date_document` for all 23; OJ date from the printed header, equal to Cellar `publication_general_date_publication` where present (20/23; 2023/2502, 2025/371 and 2025/1214 have no Cellar OJ date, the printed header is used); entry into force computed from the act's own rule ("twentieth" 16 acts, "third" 5, "seventh" 2 "day following its publication") and found among Cellar entry-into-force dates for 23/23 |
| Repeal | 443/2009 and 510/2011 repealed by 2019/631, Cellar end of validity 2019-12-31 |
| Text | Article 1 of each base regulation holds the fleet-wide figures; 443/2009 Art. 1 has three paragraphs (objective + average; 2020 target; complementary measures), verified on the XHTML `<p>` structure |
| Units | g CO2/km printed as `g CO 2 /km` (subscript split); percentages with decimal comma (`37,5 %`); premium `EUR 95` |
| Consolidations | Latest 510/2011 consolidation (2020-01-01) is only a repeal notice; the last full version (2019-07-08) was acquired separately |

**Logical design.** Events reuse the shared `wds.policy_events` (049). Targets need a new table `wds.fleet_co2_targets` (061): `wds.charging_obligations` (055) is charging-infrastructure specific and has no vehicle-category or target-year fields.

| Source | Column |
| --- | --- |
| OJ title | `event_title`, `enacted_date`, `event_type` (from the title prefix) |
| OJ header / Cellar `oj` | `gazette_publication_date`, `public_known_date` |
| Entry-into-force article + Cellar `dates` | `effective_date` |
| Quoted provision | `quote_original`, `target_text`, `target_value`, `applies_from_year`, `applies_to_year` |
| Setting act | `event_code`, `event_snapshot_sha256`, `wording_valid_from` |
| Replacing/deleting act or Cellar end of validity | `wording_valid_to` |

Natural key: `(source_id, act_code, provision, vehicle_category, metric_code, period_code, event_code)`.
