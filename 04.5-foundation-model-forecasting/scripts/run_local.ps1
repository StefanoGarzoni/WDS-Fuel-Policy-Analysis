param(
    [Parameter(Mandatory=$true)][string]$Base,
    [Parameter(Mandatory=$true)][string]$Python,
    [Parameter(Mandatory=$true)][string]$S01,
    [Parameter(Mandatory=$true)][string]$Downloads,
    [ValidateSet("all","timesfm25","timesfm30","chronos2")][string]$Model="all",
    [switch]$PrepareOnly
)
$ErrorActionPreference="Stop"
$runner=Join-Path $PSScriptRoot "run_foundation.py"
if (!(Test-Path $S01)) { throw "S01 archive missing" }
if (!(Test-Path $Python)) { throw "Python missing" }
& $Python -c "import sys,struct; assert sys.version_info[:2]==(3,11) and struct.calcsize('P')==8"
if ($LASTEXITCODE -ne 0) { throw "Need Python 3.11 x64" }
$cache=Join-Path $Base "phase45-weights"
New-Item -ItemType Directory -Force -Path $cache | Out-Null
$env:HF_HOME=Join-Path $Base "phase45-hf-cache"
$env:HF_HUB_DISABLE_TELEMETRY="1"
$env:HF_HUB_DISABLE_SYMLINKS_WARNING="1"
$env:CUDA_VISIBLE_DEVICES=""
$env:LOKY_MAX_CPU_COUNT="20"
$env:OMP_NUM_THREADS="8"
$env:MKL_NUM_THREADS="8"
$env:PYTHONNOUSERSITE="1"
$env:PIP_DISABLE_PIP_VERSION_CHECK="1"
$specs=@{timesfm25="timesfm==2.0.2";timesfm30="timesfm==3.0.2";chronos2="chronos-forecasting==2.3.2"}
$names=@("timesfm25","timesfm30","chronos2")
if ($Model -ne "all") { $names=@($Model) }
$fail=@()
foreach ($name in $names) {
    try {
        $venv=Join-Path $Base "venv-phase45-$name"
        $py=Join-Path $venv "Scripts\python.exe"
        if (!(Test-Path $py)) {
            & $Python -m venv $venv
            if ($LASTEXITCODE -ne 0) { throw "venv creation failed" }
        }
        & $py -m pip install --index-url https://download.pytorch.org/whl/cpu "torch==2.8.0"
        if ($LASTEXITCODE -ne 0) { throw "Torch install failed" }
        & $py -m pip install "numpy==2.2.6" "pandas==2.2.3" "psutil==7.0.0" "torch==2.8.0" $specs[$name]
        if ($LASTEXITCODE -ne 0) { throw "Model dependency installation failed" }
        & $py -m pip check
        if ($LASTEXITCODE -ne 0) { throw "Dependency check failed" }
        $stamp=Get-Date -Format "yyyyMMdd-HHmmss"
        $prep=Join-Path $Downloads ("WDS_P45_S01_"+$name+"_"+$stamp)
        $env:HF_HUB_OFFLINE="0"
        $env:TRANSFORMERS_OFFLINE="0"
        & $py -B $runner --model $name --stage prepare --cache $cache --out $prep
        if ($LASTEXITCODE -ne 0) { throw "Prepare failed" }
        if (!$PrepareOnly) {
            $stamp=Get-Date -Format "yyyyMMdd-HHmmss"
            $out=Join-Path $Downloads ("WDS_P45_S02_"+$name+"_"+$stamp)
            $env:HF_HUB_OFFLINE="1"
            $env:TRANSFORMERS_OFFLINE="1"
            & $py -B $runner --model $name --stage benchmark --cache $cache --receipt (Join-Path $prep "receipt.json") --s01 $S01 --out $out
            if ($LASTEXITCODE -ne 0) { throw "Benchmark failed" }
        }
        Write-Host "P45_MODEL_PASS $name"
    } catch {
        Write-Host "P45_MODEL_PARTIAL $name $($_.Exception.Message)"
        $fail+= $name
    }
}
if ($fail.Count -gt 0) { Write-Host "P45_FAILED_MODELS: $($fail -join ',')";exit 2 }
Write-Host "P45_LOCAL_RUN_PASS"
exit 0
