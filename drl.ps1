# UTF-8 safe launcher for deep-research-loop on Windows.
#   .\drl.ps1 calc --spec calc.json --output-dir out --state research-state.json
# Fixes the three recurring Windows friction points:
#   1. heredoc ($bash '<<PY') does not exist -> pass JSON via --payload - / --payload-file
#   2. console codepage GBK garbles Chinese output -> force UTF-8 in and out
#   3. Out-File defaults to UTF-16 and breaks json.load -> python always writes UTF-8 itself
$ErrorActionPreference = 'Stop'
$env:PYTHONUTF8 = '1'
$env:PYTHONIOENCODING = 'utf-8'
try { chcp 65001 > $null } catch {}
try { [Console]::OutputEncoding = [System.Text.Encoding]::UTF8 } catch {}

$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$entry = Join-Path $root 'scripts\drl.py'
if (-not (Test-Path $entry)) { Write-Error "drl.py not found at $entry"; exit 2 }

$python = if ($env:DRL_PYTHON) { $env:DRL_PYTHON } else { 'python' }
& $python $entry @args
exit $LASTEXITCODE
