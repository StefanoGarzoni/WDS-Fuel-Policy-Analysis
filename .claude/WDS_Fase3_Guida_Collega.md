# WDS — Fase 3: guida operativa per il collega

**Fuel Prices, Energy Policies and Electric Vehicle Adoption — The Italian Case**  
**Responsabilità:** domanda di carburanti, mobilità elettrica, ML interpretativo (A04–A06, limitatamente a questi domini).  
**Periodo operativo:** 11 dicembre 2026, ore 16:52 → 15 dicembre 2026, ore 16:52 (Europe/Rome). Consegna al merge entro le 15:00 del 15 dicembre.  
**Input congelato:** database Analytical, certificazione `PASS_ANALYTICAL_DELIVERY`, 11/12/2026.  
**Commit di partenza verificato:** `5ce2bd944d48591949607bb766cabeb0714247a3`.

## 0. Obiettivo e perimetro

L'obiettivo non è costruire nuovamente il database, ma produrre **risultati scientifici originali e riproducibili** sulla domanda di carburanti e sulla transizione elettrica: quanto cambiano i consumi al variare dei prezzi, come si evolve la quota BEV/PHEV, quali relazioni emergono con incentivi, infrastrutture, costi e condizioni socioeconomiche. I modelli ML devono aggiungere un confronto interpretabile, non sostituire le analisi statistiche.

- Periodo principale: gennaio 2019 – dicembre 2025. Italia al centro; Germania, Francia e Spagna come confronto selettivo (orientativamente 80% Italia, 20% confronto europeo, non una quota di righe). Usare storia precedente per stime più solide se coerente; 2026 solo come estensione separata, non anno completo.
- P0 = obbligatorio nei quattro giorni; P1 = approfondimento se i dati e il tempo lo consentono. Se un'analisi non è identificabile, consegnare un risultato descrittivo e un limite documentato, non inventare valori o effetti.
- Le ipotesi sono da verificare: non c'è alcun segno, p-value, R² o miglioramento di accuratezza da ottenere obbligatoriamente. Risultati nulli o incerti sono validi se i controlli sono corretti.
- Tutti i risultati restano nella repository privata. Non alterare i dati certificati, non scaricare nuovamente le sorgenti massive, non usare il DB Full. Il forecasting operativo è Fase 4.

### Ripartizione delle responsabilità

| Collega (questa guida) | Stefano (solo riferimento; non duplicare) |
|---|---|
| A04 — Domanda e consumi | A01 — EDA mercato, territorio, marchi e volatilità |
| A05 — Adozione EV, incentivi, ricarica e costi | A02 — Determinanti dei prezzi, pass-through Brent/FX e asimmetrie |
| A06 — ML interpretativo su domanda ed EV | A03 — Accise, shock, eventi geopolitici e policy sui carburanti |
| Output e interpretazione dei propri task | A06 — Eventuale ML prezzi; A07 — Sintesi e merge complessivo |

Non attendere gli output di Stefano per iniziare: entrambi dispongono dello stesso snapshot. Usare le serie ufficiali direttamente dal DB; concordare i contratti di scambio se servono feature trasversali. Nessun accesso remoto tra PC, nessun DB distribuito.

---

## 1. Installazione del database analitico completo

### 1.1 Prerequisiti (Windows, configurazione proposta)

- Accesso GitHub autorizzato alla repo privata `StefanoGarzoni/WDS-Fuel-Policy-Analysis` e alle Release; accettare l'invito prima del clone.
- Git, GitHub CLI (`gh`), Python 3.11 x64, Docker Desktop avviato in modalità Linux containers, Microsoft ODBC Driver 18 for SQL Server. Installare manualmente se mancanti; non eseguire script di provisioning del DB storico.
- Risorse ipotizzate: i9-10850K (10 core/20 thread), 32 GB RAM, SSD. Il setup richiede almeno **40 GiB** liberi sull'host, oltre al controllo dello spazio nel container. Consigliati almeno 70–80 GB liberi effettivi per download, staging, backup ricomposto, file SQL, cache e output. Verificare anche la posizione del disco virtuale Docker.
- Il backup è 5.335.990.272 byte (5,34 GB), in 10 parti. DB allocato circa 20,22 GB. SQL Server 2022 Developer, uso di ricerca/sviluppo. Sul PC di Stefano download+restore+regressione hanno impiegato 16 min 16 s; è un dato misurato, non una garanzia per questa macchina. Questa sarà la prima prova del percorso su un nuovo container/host.

Documentazione ufficiale del progetto: [setup](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/blob/main/02.5-database-engineering/SETUP_DATABASE.md), [Release definitiva](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/releases/tag/wds-analytical-opt08-20261211), [certificazione](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/blob/main/02.5-database-engineering/analytical/DELIVERY_FINAL.md).

### 1.2 Clone leggero, ambiente e download/restore

Aprire PowerShell. Le directory di lavoro e il virtual environment saranno esterni alla repository. Il clone sparse evita di materializzare gli archivi storici. Il tag della Release è anteriore alla CLI aggiornata: usare il commit indicato, non fare checkout del tag del backup.

```powershell
& {
    $ErrorActionPreference = 'Stop'
    $repo = "$HOME\WDS-Fuel-Policy-Analysis"
    $base = "$env:LOCALAPPDATA\WDS-phase3"
    $work = "$base\analytical-restore"
    $commit = '5ce2bd944d48591949607bb766cabeb0714247a3'
    $url = 'https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis.git'
    $image = 'mcr.microsoft.com/mssql/server@sha256:4525e3efac9f3e241cb003bb2ff2a82818b502f37e12049d788b1a9fa7e13b7f'
    $imageId = 'sha256:548ecf4a83632020d95dfc744bac431f91e31458c2a785b61275941abae7c2bf'

    gh auth status
    if ($LASTEXITCODE -ne 0) { throw 'Eseguire gh auth login e riprovare' }
    gh auth setup-git
    if ($LASTEXITCODE -ne 0) { throw 'Git authentication failed' }
    gh repo view StefanoGarzoni/WDS-Fuel-Policy-Analysis --json nameWithOwner,isPrivate
    if ($LASTEXITCODE -ne 0) { throw 'Accesso repo privata mancante' }
    docker info --format '{{.OSType}}'
    if ($LASTEXITCODE -ne 0) { throw 'Avviare Docker Desktop' }
    if ((docker info --format '{{.OSType}}').Trim() -ne 'linux') { throw 'Usare Linux containers' }
    py -3.11 --version
    if ($LASTEXITCODE -ne 0) { throw 'Python 3.11 mancante' }
    Get-OdbcDriver -Name 'ODBC Driver 18 for SQL Server' -Platform '64-bit' -ErrorAction Stop

    New-Item -ItemType Directory -Force -Path $base | Out-Null
    if (Test-Path $repo) { throw 'Usare una nuova directory clone oppure verificare manualmente quella esistente' }
    git clone -c core.autocrlf=false --filter=blob:none --sparse --single-branch --branch main $url $repo
    if ($LASTEXITCODE -ne 0) { throw 'Clone failed' }
    git -C $repo sparse-checkout set --no-cone `
        '/README.md' '/setup_database.py' '/.gitignore' `
        '/02.5-database-engineering/*.md' `
        '/02.5-database-engineering/requirements-delivery.txt' `
        '/02.5-database-engineering/analytical/*.py' `
        '/02.5-database-engineering/analytical/*.md' `
        '/02-literature-review/*.md' '/02-literature-review/studies/**/*.md' `
        '/01-data-collection/database/schema/' `
        '/01-data-collection/**/README.md' '/01-data-collection/**/CERTIFICATION*.md' `
        '/03-statistical-ai-analysis/'
    if ($LASTEXITCODE -ne 0) { throw 'Sparse checkout failed' }
    git -C $repo merge-base --is-ancestor $commit origin/main
    if ($LASTEXITCODE -ne 0) { throw 'Commit non presente su main' }
    git -C $repo checkout -b phase3/colleague-demand-ev $commit
    if ($LASTEXITCODE -ne 0) { throw 'Branch checkout failed' }
    if ((git -C $repo rev-parse HEAD).Trim() -ne $commit) { throw 'Commit mismatch' }

    py -3.11 -m venv "$base\venv"
    if ($LASTEXITCODE -ne 0) { throw 'Venv failed' }
    $python = "$base\venv\Scripts\python.exe"
    & $python -m pip install -r "$repo\02.5-database-engineering\requirements-delivery.txt"
    if ($LASTEXITCODE -ne 0) { throw 'Dependencies failed' }
    docker pull $image
    if ($LASTEXITCODE -ne 0) { throw 'SQL image pull failed' }
    $actualImage = docker image inspect $image --format '{{.Id}}'
    if ($LASTEXITCODE -ne 0 -or $actualImage.Trim() -ne $imageId) { throw 'Image digest mismatch' }

    Set-Location $repo
    & $python -B setup_database.py --self-test
    if ($LASTEXITCODE -ne 0) { throw 'Delivery self-test failed' }
    & $python -B setup_database.py --mode analytical --work-dir $work
    if ($LASTEXITCODE -ne 0) { throw 'Restore failed: conservare log e ZIP di evidenza' }
    Get-Content "$work\summary.json"
    Get-ChildItem $work -Filter 'WDS_OPT09_EVIDENCE_*.zip'
}
```

Il runner scarica i file della Release privata, verifica ogni SHA-256, ricompone il backup, crea una nuova istanza/container locale e ripristina in un database con nome univoco. La porta è assegnata dinamicamente e bindata a loopback. Non inserire manualmente i valori del PC di Stefano.

**Risultato atteso:** `OPT09_RESTORE_REGRESSION_PASS`, `PASS_INDEPENDENT_RESTORE_REGRESSION` nel JSON e exit code 0; 107 tabelle, 43.069.215 righe fisiche, 70 viste, 23 funzioni tabellari, 182 partizioni MIMIT riconciliate, tre CSV di regressione identici. La Release contiene 16 asset; il setup scarica i 15 necessari al restore e verifica anche i metadati dell'evidenza OPT09 finale. SHA-256 del backup ricomposto: `c99e4b9c40880527672db86fe2a6bcccbca91ccbc955f7f2717287a3505993d1`.

Se fallisce: inviare subito output completo, `summary.json`/`error.json` se presenti e `WDS_OPT09_EVIDENCE_*.zip`. Non eliminare volume, container, backup o file `.partial` senza diagnosi. Non rieseguire tutto automaticamente. In caso di blocco del nuovo container, Stefano può fornire estratti aggregati versionati per iniziare le analisi senza attendere la risoluzione. Non è necessario ripetere `--verify` dopo un restore già PASS: serve per una verifica successiva senza ripristino.

### 1.3 Accesso read-only (Python e GUI)

Installare facoltativamente SSMS. Leggere la porta e il nome database stampati dal setup. Il setup genera un segreto amministrativo locale; non condividerlo, non inserirlo nei log e non usarlo per le analisi. Creare un login dedicato una sola volta. È fornito anche uno script ausiliario **nuovo e non ancora collaudato sul PC del collega** (`WDS_create_reader.py`, allegato a questa guida), che legge lo stato del proprio restore, usa il segreto amministrativo solo in memoria e chiede una password separata con `getpass`. Alternativa manuale: [guida SQL GUI](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/blob/main/02.5-database-engineering/SQL_GUI_GUIDE.md).

Salvare lo script, ad esempio in Downloads. Eseguire:

```powershell
$base = "$env:LOCALAPPDATA\WDS-phase3"
$python = "$base\venv\Scripts\python.exe"
& $python "$HOME\Downloads\WDS_create_reader.py" --work-dir "$base\analytical-restore"
```

La password è scelta dal collega (almeno 16 caratteri, forte e univoca) e conservata in un password manager, non nella repository. Lo script stampa solo server, database e nome login, dopo verifica di lettura. Non sostituisce la certificazione OPT09. In SSMS: SQL Authentication, server `127.0.0.1,<porta>`, database specifico, utente `wds_research_reader`, encryption attiva e trust server certificate solo per questa istanza locale. Non esporre la porta in rete.

Impostare le variabili **senza password** nella sessione PowerShell corrente (sostituire con i valori reali):

```powershell
$env:WDS_SQL_SERVER = '127.0.0.1,<PORTA_REALE>'
$env:WDS_SQL_DATABASE = '<DATABASE_REALE>'
$env:WDS_SQL_USER = 'wds_research_reader'
```

Installare i pacchetti di analisi nel venv (nessun pin scientifico preesistente imposto; registrare le versioni realmente installate):

```powershell
& $python -m pip install pandas numpy scipy statsmodels scikit-learn pyarrow matplotlib seaborn jupyterlab
if ($LASTEXITCODE -ne 0) { throw 'Installazione pacchetti fallita' }
# Opzionali, se compatibili e necessari: linearmodels xgboost shap
```

Accesso Python di base (riusarlo in `connect.py`, non salvare segreti; prompt una volta per processo/orchestratore):

```python
import os, getpass, pyodbc

def connect():
    def q(s):
        return '{' + str(s).replace('}', '}}') + '}'
    return pyodbc.connect(
        'DRIVER={ODBC Driver 18 for SQL Server};'
        f'SERVER={q(os.environ["WDS_SQL_SERVER"])};'
        f'DATABASE={q(os.environ["WDS_SQL_DATABASE"])};'
        f'UID={q(os.environ["WDS_SQL_USER"])};'
        f'PWD={q(getpass.getpass("SQL password: "))};'
        'Encrypt=yes;TrustServerCertificate=yes;', autocommit=True, timeout=15)
```

Smoke query da eseguire con l'utente reader (in SSMS o Python):

```sql
SELECT DB_NAME() AS db, USER_NAME() AS db_user;
SELECT COUNT_BIG(*) AS monthly_rows FROM wds.fuel_prices_province_monthly;
-- Atteso: 423402
SELECT HAS_PERMS_BY_NAME('wds.fuel_prices_province_monthly','OBJECT','SELECT') AS can_read,
       HAS_PERMS_BY_NAME('wds.fuel_prices_province_monthly','OBJECT','UPDATE') AS can_update;
-- Atteso: 1, 0
```

Conservare il log/ZIP di restore sul disco locale; nel branch salvare un piccolo `setup_receipt.json` con commit, backup hash, esito restore, data, risorse e versione pacchetti, senza segreti né dump Docker. Inviare lo ZIP a Stefano per registrare il collaudo cross-host; non committare i 5,34 GB di backup.

---

## 2. Dataset e metodo comune (prima delle analisi)

### 2.1 Inventario minimo e fonti da usare

La fonte autorevole per nomi e colonne è lo schema effettivo, contenuto in `validation/schema_snapshot.json` nel proprio ZIP OPT09 e nell'asset `OPT09_EVIDENCE.zip` della Release. I README delle sorgenti e le migrazioni spiegano significato e limiti. Se un campo non esiste, interrogare il catalogo, non inventarlo. Per l'analisi evitare viste generiche che mescolano più granularità o vintage.

| Oggetto SQL verificato / famiglia | Utilizzo |
|---|---|
| `wds.v_fuel_demand_core_monthly` | MASE: consumi mensili definitivi benzina auto e diesel motori; tonnellate |
| `wds.fuel_prices` | MASE prezzi nazionali mensili self-service e componenti fiscali |
| `wds.fuel_prices_province_monthly` | Prezzi aggregati nativi MIMIT: momenti e numerosità |
| `wds.v_brent_monthly`, `wds.v_exchange_rates_monthly` | Controlli di mercato, se utili; EUR/USD = USD per EUR |
| `wds.ev_registrations` | Ember: flussi per paese, mese, alimentazione e vintage; BEV/PHEV separabili secondo etichette |
| `wds.v_ember_monthly_ev_share` | EV = BEV+PHEV, NON solo BEV |
| `wds.v_unrae_monthly_ev_counts` | Controllo indipendente nazionale, BEV/PHEV/ECV e totale; possibile duplicazione da tabelle PDF |
| `wds.vehicle_fleet`, tabelle ACI native | Stock annuale, geografia e alimentazione: distinguere stock da flussi |
| `wds.v_eafo_quarterly_public_points` | Punti AC/DC pubblici a fine trimestre; paese/documento/vintage |
| `wds.charging_infrastructure`, `wds.v_motus_charging_observations_exact` | Classi potenza e osservazioni territoriali, copertura variabile |
| `wds.v_household_electricity_eur_kwh`, `wds.mimit_charging_observations` | Costo elettricità domestica (semestre) e ricarica pubblica (survey; alcune stime digitalizzate) |
| `wds.v_incentive_terms`, `wds.policy_events`, `wds.incentive_funding` | Condizioni, date, importi e stanziamenti Ecobonus; non spesa effettiva |
| `wds.incentive_terms_known_at(data)` | Condizioni pubbliche a una data; non equivale a prova di apertura prenotazioni |
| Tabelle Cat4 Eurostat/ISTAT; HICP packed | Controlli macro, reddito regionale, traffico, turismo, inflazione. Selezionare serie e unità con README/schema; HICP tramite espansione filtrata, mai tutte le posizioni |

Per scoprire le colonne: 

```sql
SELECT TABLE_NAME, COLUMN_NAME, DATA_TYPE
FROM INFORMATION_SCHEMA.COLUMNS
WHERE TABLE_SCHEMA = 'wds'
  AND (TABLE_NAME LIKE '%demand%' OR TABLE_NAME LIKE '%ev_%'
       OR TABLE_NAME LIKE '%charging%' OR TABLE_NAME LIKE '%incentive%'
       OR TABLE_NAME LIKE '%cat4%' OR TABLE_NAME LIKE '%hicp%')
ORDER BY TABLE_NAME, ORDINAL_POSITION;
```

### 2.2 Contratti dei pannelli (P0)

Prima di modellare costruire **pannelli scientifici distinti** (non riutilizzare direttamente `integration_smoke_panel.csv`: le sue 336 righe duplicano mese per carburante e per due vintage Ember). Chiavi minime e output:

| File | Chiave unica | Contenuto |
|---|---|---|
| `demand_it_monthly.parquet` | month, fuel | Italia: 84 mesi × 2 carburanti, consumo, prezzi, accise, controlli disponibili |
| `mobility_country_monthly.parquet` | month, iso3 | ITA/DEU/FRA/ESP, BEV/PHEV/totale/quote, prezzi compatibili, fonte/vintage |
| `mobility_country_quarterly.parquet` | quarter, iso3 | Registrazioni sommate nel trimestre, quote ricalcolate, stock ricarica e costi compatibili |
| `ecobonus_event_calendar.csv` | event_id (esplicito) | Data annuncio, decorrenza, apertura, eventuale esaurimento, condizioni e prova |
| `mobility_region_annual.parquet` (P1) | year, region_code | Stock/quote per regione, reddito e punti ricarica nei soli anni comuni |

Regole: date ISO `YYYY-MM-DD` a inizio periodo; paese ISO3; regione ISTAT/NUTS solo con crosswalk esplicito; fuel `petrol`/`diesel`; unità nei nomi (`_eur_l`, `_tonnes`, `_pct`, `_pp`, `_eur_kwh`). Quote sempre 0–100; una variazione da 4% a 5% è +1 punto percentuale (+25% relativo). `NULL` significa mancante, non zero. Conservare `source_id`, `source_snapshot_sha256` e/o manifest di lineage per ciascuna serie; un solo vintage principale coerente, secondo vintage come sensibilità, mai sommare revisioni. Separare serie definitive/provvisorie, pubblicazione/osservazione, prezzi tassati/non tassati, stock/flusso.

Estrarre solo colonne e serie necessarie. Usare SQL per filtro/aggregazione, Python per join e modelli. Verificare unicità (es. `assert not df.duplicated(keys).any()`), cardinalità dei merge (`validate='one_to_one'` o `many_to_one` dichiarato), range, mancanti, unità e mesi non coperti prima e dopo ogni join. Gli stock trimestrali/annuali non diventano nuove osservazioni mensili; se si usa una covariata di frequenza inferiore, mantenerne il periodo originale e documentare il lag/as-of. Non attribuire a una provincia consumi nazionali.

**Esempi di query di partenza già coerenti con OPT07B** (non importare il DB una seconda volta):

```sql
-- Domanda nazionale definitiva: atteso 168 righe prima dei join.
SELECT [month], product, value_tonnes
FROM wds.v_fuel_demand_core_monthly
WHERE [month] >= '20190101' AND [month] < '20260101'
  AND source_id = 'SOCIOECONOMIC_DEMAND__FUEL_CONSUMPTION'
  AND family = 'annual_consumption'
  AND product IN ('petrol_auto_total','diesel_motors');

-- Prezzi MASE: atteso 168 righe; join month/fuel dopo mapping product.
SELECT period_start, fuel_type, retail_price_eur_l, excise_eur_l
FROM wds.fuel_prices
WHERE period_start >= '20190101' AND period_start < '20260101'
  AND country_code='IT' AND frequency='month'
  AND source_id='MASE_MONTHLY_FUEL_PRICES'
  AND service_mode='self_service' AND fuel_grade='source_defined'
  AND fuel_type IN ('petrol','diesel');

-- Inventario delle etichette Ember e delle revisioni: non fissare un hash a caso.
SELECT iso3, source_snapshot_sha256, drivetrain,
       MIN(period_start) AS min_month, MAX(period_start) AS max_month,
       COUNT_BIG(*) AS n, COUNT(registrations) AS n_valid
FROM wds.ev_registrations
WHERE frequency='Monthly' AND iso3 IN ('ITA','DEU','FRA','ESP')
  AND period_start >= '20190101' AND period_start < '20260101'
GROUP BY iso3, source_snapshot_sha256, drivetrain;

-- Prezzo MIMIT nazionale ponderato per osservazioni eleggibili (non litri venduti).
-- Usare una sola granularità, qui monthly; non fare AVG delle medie locali.
SELECT period_start, fuel_family, is_self,
       SUM(CONVERT(bigint,eligible_count)) AS n_eligible,
       CAST(SUM(CONVERT(decimal(38,0),eligible_sum_milli)) AS float)
          / NULLIF(SUM(CONVERT(bigint,eligible_count)),0) / 1000.0 AS mean_eur_l
FROM wds.fuel_prices_province_monthly
WHERE period_start >= '20190101' AND period_start < '20260101'
  AND price_unit='L' AND is_self=1
  AND ((fuel_family='petrol' AND fuel_label='Benzina')
    OR (fuel_family='diesel' AND fuel_label='Gasolio'))
GROUP BY period_start, fuel_family, is_self;
```

Le query per i controlli Cat4 devono selezionare una sola serie semanticamente valida per variabile. Preferire controlli parsimoniosi (attività, traffico o inflazione generale); non sommare indici HICP e non usare l'inflazione carburanti come controllo automatico del prezzo stesso. Nella specifica principale conservare serie nominali e, se possibile, una sensibilità a prezzi reali deflazionati con HICP generale coerente (base documentata). Leggere la metodologia degli aggregati: per medie e varianze usare i momenti eleggibili, non media delle medie; nessuna aggregazione di quantili o distinct count per somma.

Salvare inventario e QA in `colleague-common/outputs/`: `coverage.csv`, `join_audit.csv`, `data_dictionary.csv`, `source_manifest.json`. Produrre heatmap di copertura periodo×variabile e grafico dei mancanti. Non spendere una giornata rifacendo la certificazione: profiling mirato alle variabili di ricerca.

---

## 3. A04 — Domanda di carburanti

### A04.1 (P0) — Evoluzione dei consumi e stagionalità

**Domanda:** come sono cambiati i consumi italiani di benzina e gasolio e quali variazioni sono stagionali o associate agli shock?

**Dati:** pannello MASE definitivo 2019–2025; prezzi MASE e MIMIT come confronto; controlli traffico/turismo se compatibili. Unità principale tonnellate/mese, non litri e non vendite per singolo distributore. Evitare di sommare dati cumulati YTD con flussi mensili.

**Procedura:** calcolare serie mensili, variazioni tendenziali YoY rispetto allo stesso mese dell'anno prima (denominatore >0), totali annuali con 12 mesi completi, indice base media 2019=100 e stagionalità per mese dell'anno. Confrontare 2019, pandemia, 2022 e periodo successivo, senza attribuire causalità agli eventi. Calcolare correlazioni e cross-correlazioni prezzo/consumo anche su differenze log o serie destagionalizzate, non soltanto livelli con trend. Per lag esplicitare la convenzione: prezzo al tempo t−k confrontato con consumo a t; provare 0–3 mesi.

**Risultati:** livelli annuali, crescita YoY, differenze tra carburanti, mesi di massimo/minimo e ritardi associativi. Interpretare stagionalità e attività economica: prezzo e consumo possono muoversi insieme per cause comuni.

**Grafici obbligatori:** (1) linee mensili per carburante con rolling 12 mesi, (2) indice 2019=100, (3) heatmap anno×mese delle variazioni YoY, (4) scatter prezzo vs variazione consumo o lag correlation con numerosità.

**Salvare:** `04-fuel-demand/A04.1/outputs/{monthly_trends,annual_totals,seasonality,lag_correlations}.csv`, figure omonime, `RESULTS.md`.

### A04.2 (P0) — Elasticità della domanda rispetto al prezzo

**Domanda:** di quanto varia il consumo quando il prezzo del carburante varia dell'1%? Benzina e gasolio reagiscono diversamente?

**Perché:** aggiorniamo al 2019–2025 i benchmark della literature review, soprattutto ST016 (VAR aggregato italiano), ST007 e ST050 (metodi e dati differenti; benchmark non replicazioni esatte).

**Procedura:** stimare separatamente petrol e diesel. Baseline log-log con log consumo, log prezzo, effetti mese dell'anno e trend/controlli giustificati. Seconda specifica su differenze log mensili con lag del prezzo 0–2 e uno del consumo, controlli parsimoniosi. Esempio: `Δlog(Q_t) = a + φ Δlog(Q_{t−1}) + β0 Δlog(P_t) + β1 Δlog(P_{t−1}) + β2 Δlog(P_{t−2}) + γ'X_t + ε_t`. Confrontare stessa finestra utile per modelli annidati; usare HAC/Newey-West per serie temporali (lag 3 come scelta iniziale; 6 e 12 per sensibilità, se campione sufficiente). Controllare ACF residui/Ljung-Box, outlier influenti, collinearità e stazionarietà con ADF/KPSS; con 84 mesi e trend non pretendere risultati definitivi da test a bassa potenza. Se regressione in livelli spuria, privilegiare differenze; ECM/ARDL soltanto se relazione di lungo periodo supportata dai test appropriati.

**Robustezza:** prezzo MASE vs MIMIT; con/senza 2020; controlli traffico/attività se disponibili; confronto finestra più lunga se omogenea. Limitare numero parametri, evitare ricerca del modello che rende significativo il coefficiente. β contemporaneo e somma dei β di prezzo indicano risposta condizionale immediata/cumulata dei termini di prezzo; con lag della dipendente la risposta dinamica totale va calcolata via moltiplicatori dinamici (o somma β/(1−φ) solo se modello stabile e interpretazione appropriata), non confondere le due.

**Risultati:** coefficienti, SE, IC 95%, p-value, N effettivo, R²/diagnostica e tabella delle specifiche. Esempio solo interpretativo: β=−0,25 implica una variazione stimata di circa −0,25% del consumo per +1% del prezzo nella specifica log-log; non è un risultato già ottenuto. Prezzo endogeno, domanda aggregata e shock comuni: chiamare le stime elasticità associative, non effetti causali identificati.

**Grafici:** coefficient plot con IC per carburante/specifica, risposta per lag, residui/ACF, confronto sensibilità. **Salvare:** `04-fuel-demand/A04.2/outputs/{elasticities,model_specs,diagnostics,robustness,dynamic_response}.csv` e figure; tabella riassuntiva con metodo e confronto ST016/ST007/ST050.

### A04.3 (P1) — Componente fiscale vs componente di mercato

**Domanda:** le variazioni di prezzo legate alle accise sono associate a una risposta di consumo diversa dalle variazioni di prezzo netto?

**Come:** individuare le componenti ufficiali ex-tax, accisa e IVA nello schema di `wds.fuel_prices` e nella documentazione MASE; usare una scomposizione coerente, senza assumere che prezzo al dettaglio meno accisa equivalga al netto imposte. Controllare identità contabile, scegliere unità confrontabili (es. variazioni EUR/l), stimare variazioni di log consumo su componenti separate, lag 0–2 e stagionalità. Non mettere insieme prezzo totale e tutte le sue componenti nella stessa regressione. Usare eventi accisa condivisi da Stefano per test con/senza finestre di anticipazione, senza replicare la sua analisi dei prezzi. Se variazione fiscale insufficiente/collineare, riportare confronto descrittivo. Confronto ST007/ST050 solo a livello di ipotesi; non attribuire causalità a una semplice regressione.

**Output/grafici:** decomposizione componenti, confronto coefficienti con IC su scale omogenee, finestre 2022/2023; `04-fuel-demand/A04.3/outputs/{price_components,tax_vs_market,robustness}.csv`.

---

## 4. A05 — Mobilità elettrica

### A05.1 (P0) — Evoluzione BEV e PHEV, Italia vs Europa

**Domanda:** quanto cresce l'adozione elettrica in Italia e in cosa differisce da DE/FR/ES?

**Dati e metodo:** Ember tabella `ev_registrations`, flusso mensile, scegliere vintage principale che copre tutta la finestra e documentarne hash (non `MAX(hash)`); identificare etichette esatte per Battery electric, Plug-in hybrid e All drivetrains con inventario. Calcolare `100*BEV/All`, `100*PHEV/All` e combinata, verificando coerenza con il totale pubblicato; `v_ember_monthly_ev_share` contiene la combinata, non BEV. Per quote annuali/trimestrali usare rapporto tra somme dei conteggi, non media semplice delle quote mensili. Confrontare con `v_unrae_monthly_ev_counts` scegliendo righe univoche per mese/tipo dopo controllo di report/vintage, e considerando eventuali differenze di perimetro PHEV+REx. Mantenere separati flussi di immatricolazione e stock ACI. Per 2026 solo mesi completi comuni o confronto YoY sullo stesso periodo.

**Risultati:** crescita, punti percentuali di quota, gap Italia–comparatori, volume annuo, eventuali discrepanze Ember/UNRAE in unità e pp. Quota di nuove registrazioni non equivale a quota del parco circolante; crescita quota può dipendere anche da calo del denominatore.

**Grafici:** quota BEV e PHEV nel tempo (linee separate), stacked area delle quote solo per categorie disgiunte ed esaustive, confronto quote annue IT/DE/FR/ES, Ember vs UNRAE (linee e differenze), variazioni YoY o gap in pp.

**Salvare:** `05-ev-adoption/A05.1/outputs/{registrations_monthly,registrations_annual,country_gap,source_reconciliation}.csv`, figure, `RESULTS.md`.

### A05.2 (P0) — Prezzi dei carburanti e adozione EV

**Domanda:** l'aumento del costo dei carburanti è associato a una quota BEV/PHEV maggiore, subito o con ritardo?

**Dati:** pannello paese×mese, Italia prezzi MASE e MIMIT come sensibilità; confronto europeo con Oil Bulletin armonizzato sullo stesso concetto di prezzo (preferire fonte comune per tutti i paesi nel modello comparativo; riportare copertura e regola di conversione €/1000 l → €/l se necessaria). Se le serie internazionali non risultano comparabili entro il tempo, baseline solo Italia. Un esito BEV per paese/mese; prezzi petrol/diesel in colonne separate, non duplicare outcome per carburante. Controlli disponibili: attività economica, stagionalità, costo ricarica, incentivi, trend. Frequenze diverse trattate con cautela; per la baseline mensile usare pochi controlli realmente mensili.

**Metodo:** scatter e correlazione laggata (0–3 mesi) su differenze e/o serie destagionalizzate; regressione italiana su `Δquota_BEV_pp` oppure quota in livelli con trend/stagionalità se giustificato, usando prezzo in variazioni o unità esplicite; stimare petrol e diesel separatamente prima di includerli insieme per collinearità. Comparativa opzionale country FE + month-year FE se variazione identificante residua sufficiente; con soli quattro paesi, gli errori cluster per paese sono poco affidabili, quindi risultati di panel esplorativi con sensibilità leave-one-country-out e cautela inferenziale. Non trattare 4×84 come osservazioni indipendenti senza correggere dipendenze. Confrontare anche PHEV. Tenere un benchmark su finestre 2022 e una estensione 2026 separata se dati disponibili; nessuna attribuzione causale automatica. Confronto ST026 (disegno EU-27 e shock 2026 diverso; nostra estensione, non replica esatta).

**Risultati:** effetto associativo in pp di quota per +0,10 €/l (coefficiente scalato), IC 95% quando appropriati, N, lag, specifiche e robustezza. Distinguere variazione relativa da punti percentuali, shock da trend, associazione da causa.

**Grafici:** prezzi e quote in pannelli temporali allineati (non doppio asse ambiguo), cross-correlation per lag, coefficient plot e scatter residuo/partial relationship, confronto dei paesi.

**Salvare:** `05-ev-adoption/A05.2/outputs/{price_ev_panel,lag_correlations,coefficients,model_diagnostics,robustness}.csv` e figure.

### A05.3 (P0) — Ecobonus: timing e risposta delle immatricolazioni

**Domanda:** dopo un'apertura o modifica degli incentivi osserviamo salti temporanei o persistenti nelle immatricolazioni BEV/PHEV?

**Dati:** `wds.v_incentive_terms`, `wds.policy_events`, `wds.incentive_funding`, registrazioni Ember/UNRAE. Leggere condizioni e fonti: importo dipende da fascia CO₂, veicolo, beneficiario, rottamazione, tetto prezzo. Non sommare contributi alternativi o stanziamenti annuali/revisioni come se fossero erogazioni. Il dataset prenotazioni è **snapshot limitato + due comunicati 2024**, non una serie storica continua e non prova della spesa effettiva. Se una data apertura/esaurimento è non verificata, lasciarla mancante; non utilizzare data legge come apertura senza prova.

**Metodo:** costruire calendario di 1–3 eventi/riforme ben documentati (in base alla copertura, non selezionati guardando il risultato); distinguere annuncio, efficacia, apertura e fine. Per termini applicabili leggere `applies_from`, `applies_to` e `public_known_date`; per analisi prospettiche `incentive_terms_known_at` e data di disponibilità. Event study descrittivo a frequenza mensile: finestra predefinita −6/+6 mesi, sensibilità −3/+3, baseline −1 o media pre definita prima dell'analisi. Se evento a metà mese, riportare esposizione parziale o mese successivo come sensibilità. Mostrare livelli, quote, variazioni YoY e trend pre/post; eventuale interrupted time series con controlli stagionali/mercato e lags. Sovrapposizioni di eventi e aspettative d'acquisto sono confondenti; usare controllo plausibile solo se comparabile e pretrend supportato (P1). BEV/PHEV non sono automaticamente trattato e controllo. Confrontare ST036 (definizione eco più ampia) e ST030/ST044 come benchmark, non dichiarare replicazione causale. Se non ci sono dati sufficienti, timeline + profili pre/post con interpretazione limitata sono la consegna P0.

**Risultati:** cambiamenti osservati di registrazioni e quote per finestra, stima condizionale con IC se possibile, durata, anticipazione e limiti. Non confondere incentivo massimo, incentivo tipico, fondi stanziati e reale utilizzo.

**Grafici:** timeline con importi/condizioni e date, event plot con asse mesi dall'evento e IC dove stimabili, linee BEV/PHEV separate e confronto pre/post.

**Salvare:** `05-ev-adoption/A05.3/outputs/{ecobonus_event_calendar,grant_scenarios,event_panel,event_estimates,event_windows}.csv`, con fonti puntuali; figure e `RESULTS.md`.

### A05.4 (P0) — Infrastrutture di ricarica e adozione

**Domanda:** crescita dei punti AC/DC e adozione EV si accompagnano? Conta la qualità dell'infrastruttura oltre alla quantità?

**Dati:** `v_eafo_quarterly_public_points`, Ember, eventuale ACI/Eurostat denominatore coerente. EAFO: legacy annuale 2012–2019, AFIR trimestrale dal 2020; non raccordare definizioni come se fossero identiche. Usare periodo trimestrale comune indicativamente 2020–2025, escludere periodi parziali, conservare document_id e hash, deduplicare revisioni con criterio dichiarato. Classi di potenza annuali disponibili in `charging_infrastructure`: verificare unità/metriche e completezza. Target kW AFIR con scala non verificata è escluso; DC share è proxy tecnologico, non potenza media effettiva.

**Metodo:** sommare flussi BEV e All nei tre mesi del trimestre e ricalcolare la quota; associare stock punti a fine trimestre (contemporaneo descrittivo, lag 1 come sensibilità). Calcolare crescita punti, quota DC, eventualmente punti per 1000 veicoli circolanti se stock coerente temporalmente; non usare nuove registrazioni come denominatore di stock senza esplicitare un indicatore diverso. Baseline descrittiva IT/DE/FR/ES; regressione parsimoniosa della variazione quota BEV su crescita/lag punti con trend, FE se supportato, controllo prezzi quando compatibile. Bidirezionalità (più EV possono stimolare colonnine) impedisce interpretazione causale diretta. Confronto ST048/ST026. Per potenza vera, eventuale P1 usare serie annuali kW verificate, non imputare potenze medie da classi aperte.

**Risultati:** punti, crescita, composizione AC/DC, gap e associazioni con EV; IC/stima solo se campione adeguato. 

**Grafici:** linee punti pubblici e quota BEV su pannelli allineati, stacked AC/DC, scatter con lag, confronto DC share per paese. **Salvare:** `05-ev-adoption/A05.4/outputs/{charging_quarterly,charging_ev_panel,charging_country_comparison,coefficients}.csv`, figure e `RESULTS.md`.

### A05.5 (P0 leggero) — Convenienza economica per 100 km

**Domanda:** come varia il costo energetico per percorrere 100 km con un'auto termica o elettrica, in scenari domestici e pubblici?

**Dati:** prezzi italiani MASE benzina/diesel, `v_household_electricity_eur_kwh` (Eurostat, EUR/kWh, imposte e fascia consumo coerenti, frequenza semestrale), `mimit_charging_observations` (tariffe pubbliche per classe/operatore e base tariffaria; tenere separate stime digitalizzate e valori stampati). Scegliere una serie tariffaria €/kWh con copertura effettiva e condizioni comparabili; nessuna tariffa al minuto convertita senza potenza/tempo. Non usare dati pubblici come se fossero costi domestici.

**Metodo:** scenari dichiarati, non consumi reali della flotta: benzina 6,5 L/100 km, diesel 5,5 L/100 km, BEV 18 kWh/100 km misurati al punto di ricarica (o indicare perdite se si usa consumo alla batteria). Calcolare `costo = prezzo × consumo`. Sensibilità a 5–8 L/100 km e 15–23 kWh/100 km (parametri illustrativi, non dati certificati), soglia di pareggio `p_electricity = costo_termico/consumo_BEV`. Per confronto comune, aggregare i prezzi carburante al semestre o al periodo della tariffa pubblicata; non interpolare l'elettricità per inventare volatilità mensile. Non chiamarlo TCO: mancano prezzo d'acquisto, manutenzione, assicurazione, ammortamento e stili reali. Confronto ST026 sulla rilevanza dei costi di ricarica.

**Risultati/grafici:** costo €/100 km per scenario e semestre, differenziale EV–termico, soglia €/kWh e heatmap di sensibilità. **Salvare:** `05-ev-adoption/A05.5/outputs/{cost_scenarios,break_even,scenario_assumptions,sensitivity_grid}.csv` e figure.

### A05.6 (P1) — Differenze regionali di adozione e infrastruttura

**Domanda:** in quali regioni italiane la diffusione del parco elettrico è associata a reddito e disponibilità di ricarica?

**Dati:** ACI stock annuale owner-based (non mescolare user-based 2025), Motus-E regionali con copertura non continua, Eurostat reddito disponibile NUTS2, denominatori coerenti. Verificare geografia: NUTS2 e regioni amministrative non sono sempre uno-a-uno (es. province autonome); mappatura esplicita, somma conteggi e ponderazione reddito solo se denominatori corretti. Se mancano dati regionali di nuove immatricolazioni, usare stock BEV/stock auto (e chiamarlo quota parco). Se manca pannello coerente, scegliere uno o pochi anni comuni, non completare artificialmente 20×7.

**Metodo:** calcolare quota stock BEV, punti per 1000 auto, reddito comparabile; scatter, correlazione Spearman, regressione esplorativa con covariate limitate; eventualmente clustering standardizzato e stabile solo con campione sufficiente. Se cross-section di 20 regioni, non applicare boosting o modelli ricchi. Confronto ST011 e ST048, non replica ST044 (mancano incentivi subnazionali completi e NO₂).

**Output/grafici:** ranking regionale con copertura, scatter reddito/quota e ricarica/quota, eventuale mappa se disponibile geografia ufficiale compatibile o heatmap altrimenti; `05-ev-adoption/A05.6/outputs/{regional_panel,regional_summary,regional_associations}.csv`.

---

## 5. A06 — ML interpretativo su domanda e mobilità (non forecasting Fase 4)

### A06.1 (P0) — Benchmark lineare vs non lineare

**Domanda:** modelli non lineari migliorano la capacità di rappresentare la relazione tra variabili economiche, consumo e adozione EV rispetto a baseline semplici? 

**Dataset:** usare soltanto pannelli A04/A05 con QA superata. Due target indipendenti: consumo o Δlog consumo per ciascun carburante; quota BEV (o variazione in pp) su pannello mensile con una riga per paese/mese. Evitare molteplici target se tempo limitato: prima BEV e un carburante, poi estendere. Definire nel manifest quali variabili sono contemporanee e quali ritardate. È un confronto esplicativo fuori campione con feature osservate, non una previsione futura real-time. Non usare outcome contemporaneo, componenti matematiche del target (BEV count, EV share combinata se target BEV share, ecc.) o aggregati forward-looking tra le feature. Per esperimenti assimilabili a previsione usare lag e disponibilità reale; eventuali feature sconosciute al tempo di decisione vanno escluse. 

**Metodi:** baseline naive appropriata al target (ultimo valore noto/zero per variazione, stagionale lag 12 se disponibile) + regressione lineare/Ridge; un modello ad alberi (RandomForestRegressor o HistGradientBoosting/XGBoost, non tutti obbligatori). Con soli 84 mesi nazionali privilegiare regressioni parsimoniose; alberi solo se il campione, il numero di feature e il benchmark rendono il confronto informativo. Non usare deep learning. Standardizzazione, imputazione eventuale dei soli predittori e selezione feature fittate solo sul training. Non imputare target. Split per **date**: training/validazione rolling expanding 2019–2023 (minimo storico adeguato, validazioni temporali interne), test finale congelato 2024–2025 se copertura lo consente. Per panel tutte le righe dello stesso mese nello stesso fold; non fare random split né usare `TimeSeriesSplit` direttamente su righe paese replicate. Le feature lag devono rispettare l'origine temporale; documentare protocollo one-step osservato vs blocco fisso. Tuning piccolo (max circa 12 configurazioni, profondità/leaf limitate, seed 42). Test una volta dopo scelta modello. Non ottimizzare sulla performance del test.

**Metriche:** MAE e RMSE nelle unità del target (tonnellate oppure pp, o log unit dichiarate), R² come metrica complementare, skill rispetto a baseline `1 − MAE_model/MAE_baseline` se denominatore >0. Per log-consumi eventuale ritorno a tonnellate con metodo dichiarato; non comparare metriche su scale/test diversi. Salvare predizioni per periodo con identificativo fold/model. Confronto train/test gap; non dichiarare superiorità se differenze piccole/instabili. Non fare tuning enorme per occupare CPU.

**Grafici:** metriche comparate su stesso test, observed vs fitted/test con segmenti separati e baseline, residui, errori per periodo o paese. **Salvare:** `06-machine-learning/colleague/A06.1/outputs/{model_configs,split_manifest,metrics,predictions,fold_metrics}.csv`, `requirements-lock.txt`, seed e modello/parametri, `RESULTS.md`.

### A06.2 (P0 minimo, P1 approfondimenti) — Interpretazione e ablation

**Domanda:** quali famiglie di feature migliorano le prestazioni fuori campione e quali relazioni appaiono non lineari?

**Metodo:** confrontare baseline con gruppi di feature: soli lag/stagionalità, +prezzi, +politiche, +ricarica/costi/macro se copertura consente. Valutare sulla stessa finestra e stesso campione; predefinire ablation. Applicare permutation importance su validation/test con cautela: correlazioni e dipendenza temporale possono alterare l'importanza; preferire permutazioni per blocchi temporali o ablation sul validation per interpretazioni robuste. Se disponibile un albero utile e SHAP compatibile, produrre summary plot e 1–2 dependence plot su subset (massimo 1.000 righe, background training), senza interpretare contributi come effetti causali. SHAP opzionale; su campioni piccoli coefficienti standardizzati e ablation bastano. Se si esplora il test, non riottimizzare modelli dopo averlo osservato.

**Risultati/grafici:** ΔMAE per gruppo, importanza con incertezza/variazione tra fold se disponibile, coefficienti o dipendenze non lineari. **Salvare:** `06-machine-learning/colleague/A06.2/outputs/{ablation,feature_importance,interpretation}.csv`, figure e `RESULTS.md`. Se nessun vantaggio robusto rispetto alla baseline, esplicitarlo: è un risultato utile.

---

## 6. Grafici e output aggregati: standard obbligatorio

Puntare a circa **20–25 grafici scientificamente utili** complessivi, non duplicati decorativi; il numero è un obiettivo organizzativo, subordinato alla qualità e ai dati. Ogni grafico deve essere generato da uno script, non costruito manualmente in Excel, e avere il CSV dei valori effettivamente disegnati. Le tabelle devono poter essere usate anche nella presentazione e nel futuro dashboard senza rifare le query.

- PNG 200–300 dpi + SVG vettoriale se possibile; layout leggibile, titoli descrittivi, unità, legenda, periodo, fonte e nota sui limiti. Usare colori carburanti coerenti (proposta: benzina verde, diesel blu, BEV viola, PHEV arancione), Italia evidenziata nei confronti; evitare grafici con assi manipolativi. Per linee di eventi mostrare chiaramente finestre e IC, non soltanto p-value. Preferire pochi pannelli allineati a doppi assi arbitrari.
- Salvare il dataset della figura in `outputs/chart_data/<figure_id>.csv`: chiavi temporali/geografiche, serie, valore, unità, numerosità, eventuali CI, fonte. Per heatmap: dati in forma long. File omonimo in `figures/<figure_id>.png` (e `.svg`). Non inserire segreti o dati di dettaglio non necessari.
- Ogni task ha `RESULTS.md`: 1) domanda, 2) dati e copertura reale, 3) metodo/spec/assunzioni, 4) 2–5 risultati numerici effettivi con unità e incertezza, 5) significato economico, 6) robustezza e limiti, 7) confronto con gli studi STxxx, 8) collegamenti a CSV, figure, codice e manifest. Segnalare [D] descrittivo, [A] associativo/model-based, [C] causale solo con assunzioni esplicitate e diagnostica; nessuna causalità automatica. Nessun risultato inventato o tabella vuota spacciata per successo.
- Ogni task produce `run_manifest.json`: id analisi, commit codice (e commit base), backup SHA, source/vintage, periodo, definizioni, filtri, chiavi, N input/output, NA/exclusions, versione pacchetti, configurazioni, seed, tempi e hash SHA-256 dei file prodotti. `qa.json` con verifiche di cardinalità, duplicati, copertura e range. Per le stime un CSV tidy con `analysis_id, model_id, target, term, estimate, std_error, ci_low, ci_high, p_value, n_obs, unit, window, method, status` (NA per metriche non applicabili).
- Dataset aggregati finali piccoli: CSV UTF-8, separatore virgola, decimale punto, date ISO, NA vuoto esplicitato, nessun separatore migliaia. Parquet per feature/pannelli con tipi. Evitare output enormi e backup in Git; se un file supera ~50 MB concordare asset privato e manifest hash invece di committarlo. Le fonti originali restano immutate.

### Struttura esatta da creare nel proprio branch

```text
03-statistical-ai-analysis/
├── colleague-common/             # esclusivo del collega
│   ├── queries/                   # estrazioni SQL riusabili
│   ├── scripts/                   # connect, extract, build_panels, QA
│   ├── outputs/                   # pannelli, dizionario, manifest, QA
│   ├── figures/                   # copertura/missingness
│   ├── setup_receipt.json
│   └── requirements-lock.txt
├── 04-fuel-demand/
│   ├── A04.1/
│   ├── A04.2/
│   └── A04.3/                    # P1
├── 05-ev-adoption/
│   ├── A05.1/
│   ├── A05.2/
│   ├── A05.3/
│   ├── A05.4/
│   ├── A05.5/
│   └── A05.6/                    # P1
├── 06-machine-learning/
│   └── colleague/
│       ├── A06.1/
│       └── A06.2/
└── COLLEAGUE_HANDOFF.md           # riepilogo unico per Stefano
```

Dentro ogni `Axx.y/`: `README.md` (riproduzione), `METHODOLOGY.md`, `queries/`, `scripts/`, `notebooks/` (opzionali, non unico punto di esecuzione), `outputs/` (CSV/Parquet, `qa.json`, `run_manifest.json`, `chart_data/`), `figures/`, `RESULTS.md`. Non creare file vuoti per task P1 non eseguiti: nel handoff indicare `NOT_RUN_TIME` o `BLOCKED_COVERAGE` con motivo.

Le query vanno eseguite localmente e gli script devono rigenerare gli output da pannelli già estratti (anche senza connessione DB per la fase modellistica). Non imporre a Stefano di rieseguire ogni estrazione per leggere i risultati. In `COLLEAGUE_HANDOFF.md`: link ai risultati P0/P1, stato per ID, 5–10 finding principali supportati da numeri, figure migliori, confronto letteratura, limitazioni, comandi di riproduzione, eventuali task bloccati.

---

## 7. Organizzazione dei quattro giorni e parallelizzazione

| Termine (ora italiana) | Consegna minima | Priorità |
|---|---|---|
| **11/12 sera** | Clone/restore, accesso read-only, branch, inventario e piano dei pannelli | Non perdere la serata su un problema Docker: segnalare subito e usare estratti di fallback |
| **12/12 sera** | Pannelli e QA; A04.1, A04.2 baseline; A05.1 completata | P0; primi CSV e grafici; commit |
| **13/12 sera** | A05.2, A05.3, A05.4, A05.5; robustezza A04.2 | P0; modelli semplici prima di estensioni; commit |
| **14/12 sera** | A06.1 e A06.2, completamento P0; P1 solo se margine | Confronto modelli, interpretazione, output e verifiche; commit |
| **15/12 ore 15:00** | Handoff finale, run riproducibile, figure/CSV/manifest, PR pronta | Niente nuovi esperimenti; risolvere QA e documentare limiti |
| **15/12 ore 16:52** | Merge e verifica congiunta completati | Riserva 1 h 52 min per review e integrazione |

**Uso risorse del PC:** una estrazione per pannello, salvare Parquet e riusare i dati per tutte le specifiche. Due lavori indipendenti leggeri possono convivere (es. grafici A04 mentre gira estrazione A05); non far partire contemporaneamente più scansioni SQL pesanti. Indicazione iniziale 4–8 thread CPU per modelli/tuning (non `n_jobs=-1` ovunque), limite Docker adeguato alla macchina e monitoraggio RAM/disco. Con 32 GB, una singola query che estrae decine di milioni di righe è inutile; la maggior parte dei modelli userà poche centinaia di osservazioni, non 43 milioni. Evitare nested parallelism (tuning e modello entrambi multi-thread massivi). Budget di calcolo per esperimento: partire con baseline e tuning limitato, registrare tempi, interrompere configurazioni non informative. Lavorare su due copie DB rende indipendente il calcolo e riduce contesa; non promette accelerazione 2× della ricerca, che include interpretazione e dipendenze.

Checkpoint giornaliero: messaggio a Stefano con ID conclusi/in corso/bloccati, copertura effettiva, principali risultati provvisori e commit. Condividere presto i pannelli aggregati o contratti, non aspettare l'ultimo giorno. Non aggiungere nuove sorgenti o ML costosi se il core non è concluso.

## 8. Git, consegna e merge

Branch esclusivo `phase3/colleague-demand-ev` già creato nel setup. Stefano lavorerà su un branch separato. Non cambiare root README, contratti DB o cartelle A01–A03 senza coordinamento. Evitare merge concorrenti su main. La directory comune del collega è isolata; al merge si armonizzeranno eventuali utility condivise. Non forzare push e non cancellare evidenze o sorgenti.

Esempio checkpoint (dopo aver verificato `git status` e gli output):

```powershell
Set-Location "$HOME\WDS-Fuel-Policy-Analysis"
git status --short
git add -- 03-statistical-ai-analysis/colleague-common `
    03-statistical-ai-analysis/04-fuel-demand `
    03-statistical-ai-analysis/05-ev-adoption
# Aggiungere anche 06-machine-learning/colleague e COLLEAGUE_HANDOFF.md quando esistono.
git diff --cached --stat
git diff --cached --check
git commit -m 'Phase 3: demand and EV analysis checkpoint'
git push -u origin phase3/colleague-demand-ev
```

Prima della PR finale: aggiungere soltanto i file assegnati, verificare che non ci siano credenziali, `.env`, backup, venv, cache, ZIP pesanti o dati sorgente copiati. Rigenerare almeno gli output P0 principali dai Parquet, confrontare i digest (tolleranze per non-determinismo dichiarate, figure se necessario confrontate per dati e non byte). Congelare requirements (`pip freeze` del venv di analisi), controllare README/RESULTS e link. `gh pr create --base main --head phase3/colleague-demand-ev --title "Phase 3: demand, EV adoption and interpretive ML" --body-file 03-statistical-ai-analysis/COLLEAGUE_HANDOFF.md` (solo quando pronto). Stefano effettuerà review/merge e integrazione dei finding, preservando la provenance dei due branch. Se il branch target cambia, coordinarsi prima di risolvere conflitti.

### Criterio di accettazione finale

- Tutti i P0 completati oppure, dove le evidenze lo impediscono, fallback descrittivo motivato e riproducibile; P1 esplicitamente marcati.
- Ogni analisi ha un risultato numerico reale, oppure un limite documentato con evidenza/QA; non forzare significatività.
- Ogni figura importante ha dati aggregati, fonte, unità, script e interpretazione. Consegna utilizzabile per report, slide e dashboard.
- Confronto puntuale con la literature review, separando repliche, estensioni e benchmark; limiti dei dati dichiarati. Nessun leakage, duplicazione di vintage o pseudo-replicazione.
- PR pronta, commit tracciabili, handoff univoco, nessuna modifica al DB di ricerca.

## Riferimenti interni da leggere

- [Fase 3 — README](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/blob/main/03-statistical-ai-analysis/README.md)
- [Fase 2 — sintesi e matrice repliche](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/blob/main/02-literature-review/SYNTHESIS.md) (22 studi; ST007, ST016, ST050, ST026, ST036, ST030, ST011, ST048, ST044 sono i riferimenti principali di questo ramo; risultati e disegni originali vanno citati dai record studio, non da questa guida).
- [ER fisico](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/blob/main/02.5-database-engineering/analytical/ER.md), [scope analitico](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/blob/main/02.5-database-engineering/analytical/ANALYSIS_SCOPE.md), [metodologia aggregazione](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/blob/main/02.5-database-engineering/analytical/AGGREGATION_METHODOLOGY.md).
- README delle categorie `electric-mobility`, `socioeconomic-demand`, `policies-and-incentives` e singoli dataset, per perimetri S09 e limiti. La certificazione globale più recente prevale sui vecchi stati di caricamento nei README storici.

**Nota di pianificazione:** la divisione P0/P1, scenari energetici, finestre, split e target temporali sono proposte operative per il limite di quattro giorni, non esiti già verificati. Le analisi e il restore su secondo PC devono ancora essere eseguiti. Il profilo Full e le repliche che richiedono microdati non fanno parte di questa consegna.

---

## Aggiornamento al piano (comunicato dopo la stesura della guida)

Includiamo anche il 2026 in tutte le analisi in cui la copertura dei dati lo consente. Manteniamo il 2019–2025 come periodo principale di riferimento e aggiungiamo il 2026 come estensione, confrontando periodi equivalenti negli anni precedenti.

Non confrontiamo anni interi con anni parziali e non annualizziamo artificialmente i dati mancanti. Per le regressioni possiamo aggiungere una stima estesa al 2026, mantenendo quella originale per confronto.

Salviamo i risultati aggiuntivi nelle rispettive sottocartelle `extensions/2026/`, con grafici, CSV, metodologia e manifest separati.
