# bootstrap.ps1 — rebuild the Python & runtime environment for deep-research-loop
# Usage: powershell -ExecutionPolicy Bypass -File bootstrap.ps1 [-Python path\to\python.exe] [-CoreOnly] [-SkipTests] [-WithRuntime] [-RuntimeRepo owner/repo] [-RuntimeFile path\to\zip]

param(
    [string] $Python = "",
    [switch] $CoreOnly,
    [switch] $SkipTests,
    [switch] $WithRuntime,
    [string] $RuntimeRepo = "",
    [string] $RuntimeFile = ""
)

$ErrorActionPreference = "Stop"
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$venv = Join-Path $here ".venv"

Write-Host "=== deep-research-loop environment bootstrap ==="
Write-Host "Package dir: $here"

function Resolve-PythonCommand {
    param([string] $Requested)
    if ($Requested) { return ,@($Requested) }
    $candidates = @(@("python"), @("py", "-3.13"), @("py", "-3.12"), @("py", "-3.11"), @("py", "-3.10"), @("py", "-3"))
    $prev = $ErrorActionPreference
    $ErrorActionPreference = "Continue"
    try {
        foreach ($cand in $candidates) {
            $exe = $cand[0]
            if (-not (Get-Command $exe -ErrorAction SilentlyContinue)) { continue }
            $extra = if ($cand.Count -gt 1) { $cand[1..($cand.Count - 1)] } else { @() }
            & $exe @extra -c "import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)" 2>$null
            if ($LASTEXITCODE -eq 0) { return ,$cand }
        }
    } finally { $ErrorActionPreference = $prev }
    return $null
}

$pyCmd = Resolve-PythonCommand -Requested $Python
if (-not $pyCmd) { throw "No Python 3.10+ found. Install Python 3.10+ or pass -Python path\to\python.exe." }
$pyExe = $pyCmd[0]
$pyExtra = if ($pyCmd.Count -gt 1) { $pyCmd[1..($pyCmd.Count - 1)] } else { @() }

if (-not (Test-Path $venv)) {
    Write-Host "Creating venv at $venv ..."
    & $pyExe @pyExtra -m venv $venv
    if ($LASTEXITCODE -ne 0) { throw "venv creation failed" }
}

$py = Join-Path $venv "Scripts\python.exe"
if (-not (Test-Path $py)) { $py = Join-Path $venv "bin\python" }

if ($WithRuntime -or $RuntimeRepo -or $RuntimeFile) {
    $rtArgs = @(Join-Path $here "setup_runtime.py")
    if ($RuntimeFile) { $rtArgs += @("--from-file", $RuntimeFile) }
    elseif ($RuntimeRepo) { $rtArgs += @("--repo", $RuntimeRepo) }
    & $py @rtArgs
    if ($LASTEXITCODE -ne 0) { throw "setup_runtime.py failed" }
}

Write-Host "Upgrading pip ..."
& $py -m pip install --upgrade pip 2>&1 | Select-Object -Last 3

$reqFile = if ($CoreOnly) { "requirements-core.txt" } else { "requirements.txt" }
$req = Join-Path $here $reqFile
Write-Host "Installing dependencies from $reqFile ..."
& $py -m pip install -r $req 2>&1 | Select-Object -Last 15
if ($LASTEXITCODE -ne 0) { throw "pip install -r $reqFile failed" }

$patchedWhl = Join-Path $here "assets\agent-reach\wheels\agent_reach-1.6.1-py3-none-any.whl"
if (Test-Path $patchedWhl) {
    & $py -m pip install --no-deps --force-reinstall $patchedWhl 2>&1 | Select-Object -Last 3
}

Write-Host ""
Write-Host "=== Verifying ==="
& $py (Join-Path $here "scripts\drl.py") list | Select-Object -First 5
if ($LASTEXITCODE -ne 0) { throw "drl.py list check failed" }

if (-not $SkipTests) {
    Push-Location $here
    try {
        & $py -m pytest -q tests/test_hygiene_3_1.py --no-header
        if ($LASTEXITCODE -ne 0) { throw "Verification tests failed" }
    } finally { Pop-Location }
}

Write-Host "=== Done ==="
