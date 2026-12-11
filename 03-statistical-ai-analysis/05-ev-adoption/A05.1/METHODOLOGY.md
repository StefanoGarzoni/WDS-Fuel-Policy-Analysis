# A05.1 methodology
- Ember `ev_registrations` monthly flows, one vintage (sha256 901e40e7..., identical on 2019-2025 to the older 3b118fc2f7 vintage for these countries). Labels: Battery electric, Plug-in hybrid, All drivetrains; EV = BEV + PHEV (equals the published BEV+PHEV series, max gap 0). Shares = 100 x count / All, in 0-100. Changes are in percentage points (pp), counts growth in relative %.
- Annual shares = ratio of sums over 12 complete months (never a mean of monthly shares).
- Italy gap = ITA share minus comparator share, pp.
- UNRAE: `v_unrae_monthly_ev_counts`, Italy, deduplicated by (month, drivetrain) after verifying that duplicate rows from different PDF pages carry identical counts. UNRAE BEV/EV exist from 2020-07, PHEV and All from 2019-01.
- New registrations (flow) are not the circulating fleet (stock): a rising share can reflect a falling denominator.
- Tag: [D] descriptive throughout.
