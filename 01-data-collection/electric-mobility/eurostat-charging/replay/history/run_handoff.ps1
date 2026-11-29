param([Parameter(Mandatory=$true)][string]$Repo,[Parameter(Mandatory=$true)][string]$Archive)
$ErrorActionPreference = 'Stop'
$env:PYTHONDONTWRITEBYTECODE = '1'
$expectedArchive='cea438963b66bf98f033bcccdf66098f83b36b0f6dd73e18196a3c662cb4b6b1'
if (!(Test-Path -LiteralPath $Archive)) { throw 'Original archive missing' }
$Archive=(Resolve-Path -LiteralPath $Archive).Path
if ((Get-FileHash -LiteralPath $Archive -Algorithm SHA256).Hash.ToLowerInvariant() -ne $expectedArchive) { throw 'Original archive SHA mismatch' }
Set-Location -LiteralPath $Repo
function Assert-Exit([string]$Message) { if ($LASTEXITCODE -ne 0) { throw $Message } }
git fetch origin main
Assert-Exit 'Git fetch failed'
git merge-base --is-ancestor dd85a445914b738d9b188d8285bb320f6cc7416e origin/main
Assert-Exit 'Main no longer contains the audited Motus checkpoint'
$stamp=Get-Date -Format 'yyyyMMdd-HHmmss'
$branch="work/eurostat-charging-s09-$stamp"
$work=Join-Path $env:TEMP "WDS-eurostat-charging-$stamp"
git worktree add -b $branch $work origin/main
Assert-Exit 'Worktree failed'
$dir='01-data-collection/electric-mobility/eurostat-charging'
$schemaDir='01-data-collection/database/schema'
$target=Join-Path $work $dir
$schema=Join-Path $work $schemaDir
$ddl=Join-Path $schema '042_eurostat_charging.sql'
if (Test-Path -LiteralPath $ddl) { throw 'Migration 042 already exists; do not overwrite' }
Get-ChildItem -LiteralPath (Join-Path $PSScriptRoot 'dataset') -Force | Copy-Item -Destination $target -Recurse -Force
Copy-Item -LiteralPath (Join-Path $PSScriptRoot 'schema/042_eurostat_charging.sql') -Destination $ddl
$motus=Join-Path $work '01-data-collection/electric-mobility/motus-e-charging/processed/sql_integration_evidence.json'
python "$target\run_eurostat_sql_local.py" --archive $Archive --schema $schema --motus-evidence $motus --preflight-only
Assert-Exit 'Candidate preflight failed'
python "$target\recover_tsv.py"
Assert-Exit 'TSV recovery script failed unexpectedly'
docker context use desktop-linux
Assert-Exit 'Docker context failed'
python "$target\run_eurostat_sql_local.py" --archive $Archive --schema $schema --motus-evidence $motus
Assert-Exit 'Real SQL validation failed'
if (!(Test-Path -LiteralPath "$target\processed\sql_integration_evidence.json")) { throw 'SQL evidence missing' }
Push-Location $work
try {
    git add -f -- $dir
    Assert-Exit 'Git add dataset failed'
    git add -- "$schemaDir/042_eurostat_charging.sql"
    Assert-Exit 'Git add schema failed'
    $staged=@(git diff --cached --name-only)
    Assert-Exit 'Git staged diff failed'
    foreach ($path in $staged) { if (!(($path.StartsWith("$dir/")) -or $path -eq "$schemaDir/042_eurostat_charging.sql")) { throw "Unexpected staged path $path" } }
    if ($staged.Count -lt 12) { throw 'Unexpected candidate file census' }
    git commit -m 'test(eurostat-charging): frozen JSON-stat pipeline and real SQL evidence'
    Assert-Exit 'Commit failed'
    git push origin $branch
    Assert-Exit 'Push failed'
    Write-Host "CANDIDATE_BRANCH=$branch"
    Write-Host 'ALL_STEPS_PASS'
} finally { Pop-Location }
