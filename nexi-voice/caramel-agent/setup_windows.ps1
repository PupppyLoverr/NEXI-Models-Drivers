[CmdletBinding()]
param([ValidateSet("0.5", "1.5", "1.7")][string]$Llm = "1.7")

$ErrorActionPreference = "Stop"
$Root = $PSScriptRoot
if (-not $Root) { $Root = (Get-Location).Path }

function Invoke-Checked {
    param([string]$Executable, [string[]]$Arguments)
    & $Executable @Arguments
    if ($LASTEXITCODE -ne 0) { throw "$Executable failed with exit code $LASTEXITCODE" }
}

$Venv = Join-Path $Root ".venv"
$Python = Join-Path $Venv "Scripts\python.exe"
if (-not (Test-Path -LiteralPath $Python)) {
    Invoke-Checked "py" @("-3.12", "-m", "venv", $Venv)
}
Invoke-Checked $Python @("-c", "import platform,sys; assert sys.version_info[:2] == (3,12) and platform.machine().lower() == 'amd64', 'Python 3.12 x64 is required'")
Invoke-Checked $Python @("-m", "pip", "install", "--only-binary=llama-cpp-python", "--extra-index-url",
                         "https://abetlen.github.io/llama-cpp-python/whl/cpu", "-r",
                         (Join-Path $Root "requirements.txt"))
Invoke-Checked $Python @((Join-Path $Root "download_models.py"), "--llm", $Llm)
Write-Host "Run .\.venv\Scripts\python.exe .\agent.py from $Root."
Write-Host "The selected $Llm brain is installed. Run download_models.py --llm 1.5 or --llm 0.5 before using --llm balanced or --llm fast."
