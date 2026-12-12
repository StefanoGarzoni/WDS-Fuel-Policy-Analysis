param(
 [Parameter(Mandatory=$true)][string]$Base,
 [Parameter(Mandatory=$true)][string]$Downloads,
 [ValidateSet("all","timesfm25","timesfm30","chronos2")][string]$Model="all"
)
$ErrorActionPreference="Stop"
$cache=Join-Path $Base "phase45-weights"
$s01=Join-Path $Downloads "WDS_P4_S01_R2_20261212-112830_EVIDENCE.zip"
$s06=Join-Path $Downloads "WDS_P3_S06_20261211-221602_EVIDENCE.zip"
$runner=Join-Path $PSScriptRoot "run_multivariate.py"
$env:HF_HOME=Join-Path $Base "phase45-hf-cache"
$env:HF_HUB_OFFLINE="1"
$env:TRANSFORMERS_OFFLINE="1"
$env:HF_HUB_DISABLE_TELEMETRY="1"
$env:CUDA_VISIBLE_DEVICES=""
$env:OMP_NUM_THREADS="8"
$env:MKL_NUM_THREADS="8"
$env:JAX_PLATFORMS="cpu"
$env:PYTHONNOUSERSITE="1"
$env:PIP_DISABLE_PIP_VERSION_CHECK="1"
$names=@("chronos2","timesfm30","timesfm25")
if ($Model -ne "all") {$names=@($Model)}
$fail=@()
foreach ($name in $names) {
 try {
    $py=Join-Path $Base ("venv-phase45-"+$name+"\Scripts\python.exe")
    if (!(Test-Path $py)) {throw "Existing certified environment missing"}
    if ($name -eq "timesfm25") {
        # Only optional XReg dependencies; freeze every existing S01 package.
        $constraints=Join-Path (Split-Path $PSScriptRoot -Parent) "01-local-model-setup\outputs\timesfm25\pip-freeze.txt"
        if (!(Test-Path $constraints)) {throw "Archived freeze missing"}
        & $py -m pip install --constraint $constraints "jax==0.4.38" "jaxlib==0.4.38" "scipy==1.15.3" "scikit-learn==1.6.1"
        if ($LASTEXITCODE -ne 0) {throw "XReg optional dependency installation failed"}
        & $py -m pip check
        if ($LASTEXITCODE -ne 0) {throw "XReg dependency check failed"}
    }
    $stamp=Get-Date -Format "yyyyMMdd-HHmmss"
    $out=Join-Path $Downloads ("WDS_P45_S03_"+$name+"_"+$stamp)
    & $py -B $runner --model $name --downloads $Downloads --s01 $s01 --s06 $s06 --cache $cache --out $out
    if ($LASTEXITCODE -ne 0) {throw "S03 run failed"}
    Write-Host "P45_S03_MODEL_PASS $name"
 } catch {
    Write-Host "P45_S03_MODEL_PARTIAL $name $($_.Exception.Message)"
    $fail+=$name
 }
}
if ($fail.Count -gt 0) {Write-Host "P45_S03_FAILED_MODELS: $($fail -join ',')";exit 2}
Write-Host "P45_S03_ALL_PASS"
exit 0
