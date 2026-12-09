# Windows PowerShell 5.1; fixed PC only; no SQL mutations.
param(
    [string]$Repo = "$HOME\Desktop\WDS-Fuel-Policy-Analysis",
    [string]$Base = "$env:LOCALAPPDATA\WDS"
)
$ErrorActionPreference = "Stop"
$commit = "f24f7daf2292ca41f95008d008ba38672bf8bcd8"
$cache = "$Base\build-cache-20261203"
$originalPython = "$Base\venv-py311\Scripts\python.exe"
$venv = "$Base\venv-opt-analytical"
$python = "$venv\Scripts\python.exe"
$stamp = Get-Date -Format "yyyyMMdd-HHmmss"
$work = "$Base\opt-fixed-runner-$stamp"
$out = "$HOME\Downloads\WDS_OPT_FIXED_$stamp"
if (!(Test-Path $Repo -PathType Container)) { throw "Fixed-PC repository not found" }
if (!(Test-Path $originalPython -PathType Leaf)) { throw "Fixed-PC Python not found" }
if (!(Test-Path $cache -PathType Container)) { throw "Existing B01 cache not found" }
if (Test-Path "$cache\b03_lock") { throw "DB02 lock remains; inspect before running, do not delete it" }
git -C $Repo fetch origin main
if ($LASTEXITCODE -ne 0) { throw "Git fetch failed" }
git -C $Repo merge-base --is-ancestor $commit origin/main
if ($LASTEXITCODE -ne 0) { throw "Pinned commit not on main" }
if (!(Test-Path $python -PathType Leaf)) {
    & $originalPython -m venv $venv
    if ($LASTEXITCODE -ne 0) { throw "Venv creation failed" }
}
& $python -m pip install "duckdb==1.4.3"
if ($LASTEXITCODE -ne 0) { throw "Dependency installation failed" }
gh auth status
if ($LASTEXITCODE -ne 0) { throw "GitHub authentication failed" }
New-Item -ItemType Directory -Path $work,$out | Out-Null
@'
import hashlib, json, subprocess, sys
from pathlib import Path
repo, commit, dest = sys.argv[1:]
root = "02.5-database-engineering/analytical/"
pins = {
 "aggregate_mimit.py": "5df7368f00f4a68e28b955913343d3a9ab987179",
 "pack_hicp.py": "8dc37ad4afb182188d832ee27afccb11729e65d1",
 "manifests/hicp_pins.json": "d2e1d4b2f84d89524bd776cc2b544ae767099ca2",
}
for path, expected in pins.items():
    raw = subprocess.check_output(["git","-C",repo,"cat-file","blob",commit+":"+root+path])
    got = hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()
    if got != expected: raise RuntimeError("Blob mismatch "+path)
    if path.endswith(".py"): compile(raw,path,"exec")
    else: json.loads(raw)
    (Path(dest)/Path(path).name).write_bytes(raw)
print("OPT_RUNNER_INTEGRITY_PASS")
'@ | & $python -B - $Repo $commit $work
if ($LASTEXITCODE -ne 0) { throw "Runner integrity failed" }
& $python -B "$work\aggregate_mimit.py" --self-test
if ($LASTEXITCODE -ne 0) { throw "MIMIT fixture failed" }
& $python -B "$work\pack_hicp.py" --self-test
if ($LASTEXITCODE -ne 0) { throw "HICP fixture failed" }

$reuse = "$HOME\Downloads\WDS_B03F0_RESULT_20261208-170723\work"
$price = "$reuse\prices.csv.gz"
$registry = "$reuse\registry.csv.gz"
$extra = @()
if ((Test-Path $price -PathType Leaf) -and (Test-Path $registry -PathType Leaf)) {
    $pSha = (Get-FileHash $price -Algorithm SHA256).Hash.ToLowerInvariant()
    $rSha = (Get-FileHash $registry -Algorithm SHA256).Hash.ToLowerInvariant()
    if (($pSha -eq "2b33b3950f7653250859a3ccdf8e0f22e44392915725a8ee18fdaada6b5c0260") -and
        ($rSha -eq "7ebedf512ac29f549c80cf99a8230e983c61fb32b1d5256c9e7db2af849d30ee")) {
        $extra = @("--normalized-dir",$reuse)
    }
}
Write-Host "OPT_FIXED_REUSE_NORMALIZED: $($extra.Count -gt 0)"
$mr = -1
$hr = -1
try {
    & $python -B "$work\aggregate_mimit.py" --repo $Repo --cache $cache --out "$out\mimit" --quarter 2019Q1 --threads 8 --memory-gib 12 @extra
    $mr = $LASTEXITCODE
    if ($mr -ne 0) { throw "MIMIT pilot returned $mr" }

    $tag = "cat4-open-statistical-inputs-20261207"
    $name = "WDS_CAT4_OPEN_STRUCTURED.zip"
    $sha = "56501a0bfe98ab01dda8e5d35c509b9369868d0063aae6c82e50a228ee7933c3"
    $folder = "$cache\releases\$tag"
    $archive = "$folder\$name"
    New-Item -ItemType Directory -Force -Path $folder | Out-Null
    if (!(Test-Path $archive -PathType Leaf)) {
        $download = "$work\asset"
        New-Item -ItemType Directory -Path $download | Out-Null
        gh release download $tag --repo StefanoGarzoni/WDS-Fuel-Policy-Analysis --pattern $name --dir $download
        if ($LASTEXITCODE -ne 0) { throw "HICP asset download failed" }
        $candidate = "$download\$name"
        if (((Get-Item $candidate).Length -ne 128603602) -or ((Get-FileHash $candidate -Algorithm SHA256).Hash.ToLowerInvariant() -ne $sha)) { throw "HICP asset pin mismatch" }
        Move-Item -LiteralPath $candidate -Destination $archive
    }
    if (((Get-Item $archive).Length -ne 128603602) -or ((Get-FileHash $archive -Algorithm SHA256).Hash.ToLowerInvariant() -ne $sha)) { throw "HICP cached asset pin mismatch" }
    & $python -B "$work\pack_hicp.py" --archive $archive --pins "$work\hicp_pins.json" --out "$out\hicp"
    $hr = $LASTEXITCODE
    if ($hr -ne 0) { throw "HICP pilot returned $hr" }
}
finally {
    $receipt = "$out\receipt"
    New-Item -ItemType Directory -Force -Path $receipt | Out-Null
    foreach ($f in @("$out\mimit\WDS_OPT_MIMIT_EVIDENCE.zip","$out\hicp\summary.json")) {
        if (Test-Path $f -PathType Leaf) { Copy-Item -LiteralPath $f -Destination $receipt }
    }
    @{
        source_commit = $commit
        mimit_result = $mr
        hicp_result = $hr
        normalized_reuse = ($extra.Count -gt 0)
        output = $out
    } | ConvertTo-Json | Set-Content -LiteralPath "$receipt\fixed_run.json" -Encoding UTF8
    $zip = "$out\WDS_OPT_FIXED_EVIDENCE.zip"
    Compress-Archive -Path "$receipt\*" -DestinationPath $zip
    Get-FileHash $zip -Algorithm SHA256
    Write-Host "EVIDENCE: $zip"
    Write-Host "PRESERVE_OUTPUT_DIRECTORY: $out"
    Write-Host "MIMIT_RESULT: $mr"
    Write-Host "HICP_RESULT: $hr"
}
if ($mr -eq 0 -and $hr -eq 0) { Write-Host "OPT_FIXED_BOTH_PILOTS_PASS" }
