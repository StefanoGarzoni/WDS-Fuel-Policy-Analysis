param(
    [Parameter(Mandatory=$true)][string]$Repo,
    [Parameter(Mandatory=$true)][string]$R3Archive,
    [Parameter(Mandatory=$true)][string]$HandoffZip,
    [switch]$Capture
)
$ErrorActionPreference = 'Stop'
function Run { param([scriptblock]$Command) & $Command; if ($LASTEXITCODE -ne 0) { throw "Command failed ($LASTEXITCODE): $Command" } }
function CheckHash($Path,$Hash) {
    if ((Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash.ToLowerInvariant() -ne $Hash) { throw "SHA mismatch: $Path" }
}
$here = $PSScriptRoot
$R3Archive = (Resolve-Path -LiteralPath $R3Archive).Path
$HandoffZip = (Resolve-Path -LiteralPath $HandoffZip).Path
CheckHash $R3Archive '2c92042ede36ccd08e376af18d9f3ab13271b77bfd768e3ec6bfb6750f960ee3'
CheckHash "$here\profile_eafo_r3.py" 'f9cd5d7dafee7f9cf1d1111e4e1ac36c331d2421a3d02916cd903941d8997a7c'
CheckHash "$here\resume_eafo_r4.py" 'a2ac6d8087e279b7e0b1a18f7debebde944c61eb1e28f07d7be8e7e83ecf7a66'
$stamp = (Get-Date -Format 'yyyyMMdd-HHmmss') + '-' + ([guid]::NewGuid().ToString('N').Substring(0,8))
$branch = "work/eafo-gap-r3-r4-$stamp"
$work = Join-Path $env:TEMP "WDS_EAFO_R3R4_$stamp"
Run { git -C $Repo fetch origin main }
Run { git -C $Repo worktree add -b $branch $work origin/main }
$d = '01-data-collection/electric-mobility/charging-infrastructure'
$root = Join-Path $work $d
$g = Join-Path $root 'gap-recovery'
$e = Join-Path $g 'recovery_20261130'
$h = Join-Path $g 'replay/history'
New-Item -ItemType Directory -Path $e,$h -Force | Out-Null
$original = 'WDS_EAFO_GAP_R3_20261130-105407.zip'
$files = @("$d/raw/$original", "$d/gap-recovery/profile_eafo_r3.py", "$d/gap-recovery/resume_eafo_r4.py", "$d/gap-recovery/recovery_20261130/r3_profile.json", "$d/gap-recovery/replay/history/run_r3_r4_handoff.ps1", "$d/gap-recovery/replay/history/WDS_EAFO_R3_R4_HANDOFF.zip")
foreach ($p in $files) { if (Test-Path (Join-Path $work $p)) { throw "Would overwrite $p" } }
Copy-Item -LiteralPath $R3Archive -Destination "$root\raw\$original"
Copy-Item -LiteralPath "$here\profile_eafo_r3.py" -Destination $g
Copy-Item -LiteralPath "$here\resume_eafo_r4.py" -Destination $g
Copy-Item -LiteralPath $PSCommandPath -Destination $h
Copy-Item -LiteralPath $HandoffZip -Destination "$h\WDS_EAFO_R3_R4_HANDOFF.zip"
Run { python "$g\profile_eafo_r3.py" --archive "$root\raw\$original" --out "$e\r3_profile.json" }
CheckHash "$e\r3_profile.json" 'c08fb712932578ce0791dd13fdcdc90d5e9d9bb9cb98f7737c1ed2573057e3d1'
Run { python "$g\resume_eafo_r4.py" --r3 "$root\raw\$original" --plan-only }
function StageExact([string[]]$Paths) {
    Run { git -C $work add -- $Paths }
    foreach ($p in $Paths) {
        $a = (git -C $work hash-object --no-filters -- $p).Trim(); if ($LASTEXITCODE -ne 0) { throw "hash-object failed: $p" }
        $b = (git -C $work rev-parse ":$p").Trim(); if ($LASTEXITCODE -ne 0 -or $a -ne $b) { throw "Git index bytes mismatch: $p" }
    }
}
StageExact $files
Run { git -C $work commit -m 'data(eafo): preserve R3 originals and reproducible workbook and chart profile' }
Run { git -C $work push -u origin $branch }
if ($Capture) {
    $out = Join-Path "$HOME\Downloads" "WDS_EAFO_GAP_R4_$stamp"
    Run { python "$g\resume_eafo_r4.py" --r3 "$root\raw\$original" --out $out --delay 20 --max-requests 20 }
    $zip = "$out.zip"
    if (!(Test-Path $zip)) { throw 'R4 bundle missing' }
    $name = Split-Path -Leaf $zip
    if (Test-Path "$root\raw\$name") { throw 'R4 destination exists' }
    Copy-Item -LiteralPath $zip -Destination "$root\raw\$name"
    StageExact @("$d/raw/$name")
    Run { git -C $work commit -m 'data(eafo): preserve bounded R4 source capture and attempt log' }
    Run { git -C $work push }
}
Write-Output "CANDIDATE_BRANCH=$branch"
Write-Output "CANDIDATE_COMMIT=$(git -C $work rev-parse HEAD)"
Write-Output 'R3_PRESERVATION_CANDIDATE_PASS'
