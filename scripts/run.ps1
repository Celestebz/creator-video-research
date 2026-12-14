$ResearchRoot = Split-Path -Parent $PSScriptRoot
$ResearchPython = Join-Path $ResearchRoot '.venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $ResearchPython)) { $ResearchPython = 'python' }
& $ResearchPython (Join-Path $PSScriptRoot 'research.py') @args
exit $LASTEXITCODE
