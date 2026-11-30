param(
    [Parameter(Mandatory=$true)][string]$Repo,
    [Parameter(Mandatory=$true)][string]$HandoffZip
)
$ErrorActionPreference = 'Stop'
$env:PYTHONUTF8 = '1'
$env:PYTHONDONTWRITEBYTECODE = '1'
$here = $PSScriptRoot
$Repo = (Resolve-Path -LiteralPath $Repo).Path
$HandoffZip = (Resolve-Path -LiteralPath $HandoffZip).Path
function Invoke-Checked([scriptblock]$cmd) {
    & $cmd
    if ($LASTEXITCODE -ne 0) { throw "Command failed ($LASTEXITCODE): $cmd" }
}
foreach ($line in Get-Content -LiteralPath "$here\SHA256SUMS") {
    if ($line -notmatch '^([a-f0-9]{64})  ([A-Za-z0-9_.-]+)$') { throw "Invalid checksum line" }
    $want = $Matches[1]; $file = Join-Path $here $Matches[2]
    if ((Get-FileHash -LiteralPath $file -Algorithm SHA256).Hash.ToLowerInvariant() -ne $want) { throw "Handoff member mismatch: $file" }
}
$remote = (git -C $Repo remote get-url origin).Trim()
if ($LASTEXITCODE -ne 0 -or $remote -notmatch 'github\.com[/:]StefanoGarzoni/WDS-Fuel-Policy-Analysis(?:\.git)?$') { throw 'Unexpected origin' }
Invoke-Checked { git -C $Repo fetch origin main }
$base = (git -C $Repo rev-parse origin/main).Trim()
if ($LASTEXITCODE -ne 0 -or $base -ne 'e9fe7cefa80039ffc1302d8d4d3cc9e65daa8ada') { throw "main changed: $base; return terminal before staging" }
$stamp = Get-Date -Format 'yyyyMMdd-HHmmss-fff'
$branch = "work/iea-affordability-s09-$stamp"
$out = Join-Path $HOME "Downloads\WDS_IEA_AFFORDABILITY_SQL_$stamp"
New-Item -ItemType Directory -Path $out | Out-Null
$work = Join-Path $out 'worktree'
Invoke-Checked { git -C $Repo worktree add -b $branch $work $base }
$prefix = '01-data-collection/electric-mobility'
$dataset = "$prefix/vehicle-affordability"
$schema = '01-data-collection/database/schema'
$target = Join-Path $work $dataset
$trend = Join-Path $work "$prefix/global-ev-trends"
$ddl = Join-Path $work "$schema/045_iea_affordability.sql"
if (Test-Path -LiteralPath $ddl) { throw 'Migration 045 already exists' }
$contract = Join-Path $here 'sql_candidate_manifest.json'
$publishedContract = Join-Path $target 'processed/sql_candidate_manifest.json'
if ((Get-FileHash -LiteralPath $publishedContract -Algorithm SHA256).Hash.ToLowerInvariant() -ne (Get-FileHash -LiteralPath $contract -Algorithm SHA256).Hash.ToLowerInvariant()) {
    # The Git checkout may convert the text contract's LF to CRLF. Verify canonical Git bytes rather than changing the hash.
    $gitBlob = (git -C $work rev-parse "HEAD:$dataset/processed/sql_candidate_manifest.json").Trim()
    $localBlob = (git -C $work hash-object --no-filters $contract).Trim()
    if ($gitBlob -ne $localBlob) { throw 'Main candidate contract differs' }
}
$inputs = Join-Path $out 'inputs'
New-Item -ItemType Directory -Path $inputs | Out-Null
foreach ($n in @('EV data by country 2026.xlsx','WDS_IEA_EV_20261129_185436_013878.zip')) {
    Copy-Item -LiteralPath (Join-Path $trend "raw/$n") -Destination $inputs
}
Copy-Item -LiteralPath (Join-Path $target 'raw/WDS_IEA_AFFORDABILITY_20261129_201556_887972.zip') -Destination $inputs
# Original bytes and previous trend exports come only from the reviewed Git tree.
$m = Get-Content -LiteralPath $contract -Raw | ConvertFrom-Json
foreach ($p in $m.input_sha256.PSObject.Properties) {
    if ((Get-FileHash -LiteralPath (Join-Path $inputs $p.Name) -Algorithm SHA256).Hash.ToLowerInvariant() -ne $p.Value) { throw "Input hash mismatch: $($p.Name)" }
}
& python -c "import fitz,sys;sys.exit(0 if fitz.VersionBind=='1.26.7' else 1)"
if ($LASTEXITCODE -ne 0) {
    $deps = Join-Path $out 'deps'
    Invoke-Checked { python -m pip install --disable-pip-version-check --target $deps 'PyMuPDF==1.26.7' }
    $env:PYTHONPATH = "$deps;$env:PYTHONPATH"
}
Invoke-Checked { python -c "import pyodbc;assert 'ODBC Driver 18 for SQL Server' in pyodbc.drivers()" }
$data = Join-Path $out 'data'
Invoke-Checked { python "$here\normalize_affordability.py" --inputs $inputs --trend-dir $trend --out $data }
Invoke-Checked { python "$here\run_affordability_sql_local.py" --data $data --trend (Join-Path $trend 'processed') --contract $contract --preflight-only }
Copy-Item -LiteralPath "$here\045_iea_affordability.sql" -Destination $ddl
Invoke-Checked { docker context use desktop-linux }
$proof = Join-Path $data 'sql_integration_evidence.json'
Invoke-Checked { python "$here\run_affordability_sql_local.py" --data $data --trend (Join-Path $trend 'processed') --contract $contract --repo $work --ddl $ddl --evidence $proof }
# Publish exact tested code, all frozen normalized exports, proof and historical handoff.
$proc = Join-Path $target 'processed'
$history = Join-Path $target 'replay/history'
$handoffs = Join-Path $history 'handoffs'
New-Item -ItemType Directory -Force -Path $handoffs | Out-Null
$files = @()
foreach ($n in @('normalize_affordability.py','run_affordability_sql_local.py','requirements-affordability.txt','stage_affordability.py')) {
    Copy-Item -LiteralPath (Join-Path $here $n) -Destination $target
    $files += "$dataset/$n"
}
Copy-Item -LiteralPath "$here\run_handoff.ps1" -Destination (Join-Path $history 'run_handoff.ps1')
$files += "$dataset/replay/history/run_handoff.ps1"
$zipName = 'WDS_IEA_AFFORDABILITY_S06_SQL_HANDOFF.zip'
Copy-Item -LiteralPath $HandoffZip -Destination (Join-Path $handoffs $zipName)
$files += "$dataset/replay/history/handoffs/$zipName"
foreach ($p in $m.exports.PSObject.Properties) {
    $src = Join-Path $data $p.Name
    if ((Get-FileHash -LiteralPath $src -Algorithm SHA256).Hash.ToLowerInvariant() -ne $p.Value) { throw "Export changed: $($p.Name)" }
    Copy-Item -LiteralPath $src -Destination $proc
    $files += "$dataset/processed/$($p.Name)"
}
Copy-Item -LiteralPath $proof -Destination $proc
$files += "$dataset/processed/sql_integration_evidence.json"
$files += "$schema/045_iea_affordability.sql"
$files += "$dataset/processed/sql_candidate_manifest.json"
# Exact byte attributes; preserve existing raw archive entries.
$attributes = Join-Path $target '.gitattributes'
$extra = @(
    '', '# S06 frozen exports and code',
    '*.py text eol=lf', '*.txt text eol=lf',
    '/processed/affordability_*.csv -text -filter -working-tree-encoding',
    '/processed/affordability_qa.json -text -filter -working-tree-encoding',
    '/processed/sql_candidate_manifest.json -text -filter -working-tree-encoding',
    '/processed/sql_integration_evidence.json -text -filter -working-tree-encoding',
    '/processed/s06_artifact_manifest.json -text -filter -working-tree-encoding',
    '/replay/history/run_handoff.ps1 -text -filter -working-tree-encoding',
    '/replay/history/handoffs/WDS_IEA_AFFORDABILITY_S06_SQL_HANDOFF.zip -text -filter -working-tree-encoding'
) -join "`n"
[IO.File]::WriteAllText($attributes, ([IO.File]::ReadAllText($attributes).Replace("`r`n","`n") + $extra + "`n"), [System.Text.UTF8Encoding]::new($false))
$files += "$dataset/.gitattributes"
# Replace checkout-only newline conversion with the exact frozen contract.
Copy-Item -LiteralPath $contract -Destination $publishedContract -Force
$filesFile = Join-Path $out 'staged_paths.json'
[IO.File]::WriteAllText($filesFile, (ConvertTo-Json -InputObject @($files) -Compress), [System.Text.UTF8Encoding]::new($false))
Invoke-Checked { python "$here\stage_affordability.py" --worktree $work --paths $filesFile }
Invoke-Checked { git -C $work commit -m 'test(affordability): frozen native exports and joint SQL regression evidence' }
Invoke-Checked { git -C $work push -u origin $branch }
Write-Host "CANDIDATE_BRANCH=$branch"
Write-Host "CANDIDATE_COMMIT=$((git -C $work rev-parse HEAD).Trim())"
Write-Host "LOCAL_EVIDENCE=$data"
Write-Host 'ALL_STEPS_PASS'
