param([Parameter(Mandatory=$true)][string]$Repo,[string]$Inputs="$HOME\Downloads")
$ErrorActionPreference = 'Stop'
$here = $PSScriptRoot
$stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
$branch = "work/iea-ev-trends-s09-$stamp"
$out = Join-Path $Inputs "WDS_IEA_SQL_$stamp"
New-Item -ItemType Directory -Path $out | Out-Null
function Invoke-Checked([scriptblock]$cmd) { & $cmd; if ($LASTEXITCODE -ne 0) { throw "Command failed ($LASTEXITCODE): $cmd" } }
$manifest = Get-Content -Raw -LiteralPath "$here\sql_candidate_manifest.json" | ConvertFrom-Json
foreach ($p in $manifest.input_sha256.PSObject.Properties) {
    $file = Join-Path $Inputs $p.Name
    if (!(Test-Path -LiteralPath $file)) { throw "Missing original: $file" }
    if ((Get-FileHash -LiteralPath $file -Algorithm SHA256).Hash.ToLowerInvariant() -ne $p.Value) { throw "Input hash mismatch: $file" }
}
# Use existing compatible PyMuPDF, or install pinned parser into isolated local directory.
& python -c "import fitz; import sys; sys.exit(0 if fitz.VersionBind=='1.26.7' else 1)"
if ($LASTEXITCODE -ne 0) {
    $deps = Join-Path $out 'deps'
    Invoke-Checked { python -m pip install --disable-pip-version-check --target $deps 'PyMuPDF==1.26.7' }
    $env:PYTHONPATH = "$deps;$env:PYTHONPATH"
}
$env:PYTHONUTF8 = '1'
$data = Join-Path $out 'data'
Invoke-Checked { python "$here\normalize_iea.py" --inputs $Inputs --output $data }
Invoke-Checked { python "$here\qa_iea.py" $data }
Invoke-Checked { python "$here\run_iea_sql_local.py" --data $data --contract "$here\sql_candidate_manifest.json" --preflight-only }
Invoke-Checked { git -C $Repo fetch origin main }
$base = (git -C $Repo rev-parse origin/main).Trim()
if ($LASTEXITCODE -ne 0) { throw 'Cannot resolve origin/main' }
if ($base -ne 'daf694a7a13b162be1102c40492299500925dbd1') { throw "main changed since preparation: $base; return output before staging" }
$work = Join-Path $out 'worktree'
Invoke-Checked { git -C $Repo worktree add -b $branch $work origin/main }
$schema = Join-Path $work '01-data-collection\database\schema'
$ddl = Join-Path $schema '043_iea_ev_observations.sql'
if (Test-Path -LiteralPath $ddl) { throw "Migration collision: $ddl" }
Copy-Item -LiteralPath "$here\043_iea_ev_observations.sql" -Destination $ddl
Invoke-Checked { docker context use desktop-linux }
$proof = Join-Path $data 'sql_integration_evidence.json'
Invoke-Checked { python "$here\run_iea_sql_local.py" --data $data --contract "$here\sql_candidate_manifest.json" --repo $work --ddl $ddl --evidence $proof }
$dest = Join-Path $work '01-data-collection\electric-mobility\global-ev-trends'
$processed = Join-Path $dest 'processed'
New-Item -ItemType Directory -Force -Path $processed | Out-Null
foreach ($n in @('README.md','DISCREPANCIES.md','acquire_iea_global_ev.py','recover_iea_global_ev.py','normalize_iea.py','extract_legacy.py','qa_iea.py','run_iea_sql_local.py','.gitattributes')) { Copy-Item -LiteralPath (Join-Path $here $n) -Destination $dest -Force }
foreach ($n in @('sql_candidate_manifest.json','qa_summary.json')) { Copy-Item -LiteralPath (Join-Path $here $n) -Destination $processed -Force }
Copy-Item -LiteralPath $proof -Destination $processed
# No restricted raw/derived tables or PDFs added to Git. The complete local evidence remains in $out/data.
Invoke-Checked { git -C $work add -- '01-data-collection/database/schema/043_iea_ev_observations.sql' '01-data-collection/electric-mobility/global-ev-trends' }
Invoke-Checked { git -C $work diff --cached --check }
Invoke-Checked { git -C $work commit -m 'test(iea-global-ev): frozen 2026 and legacy annexes with real SQL evidence' }
Invoke-Checked { git -C $work push -u origin $branch }
Write-Host "CANDIDATE_BRANCH=$branch"
Write-Host "LOCAL_EVIDENCE=$data"
Write-Host 'ALL_STEPS_PASS'
