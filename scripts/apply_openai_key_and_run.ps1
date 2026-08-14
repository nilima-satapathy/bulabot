# Apply OpenAI key to .env, switch provider, test API, start bot.
# Usage:
#   .\scripts\apply_openai_key_and_run.ps1 -ApiKey "sk-..."
# Or after pasting into .env:
#   .\scripts\apply_openai_key_and_run.ps1

param(
    [string]$ApiKey = ""
)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
Set-Location $Root

$envFile = Join-Path $Root ".env"
if (-not (Test-Path $envFile)) {
    Copy-Item (Join-Path $Root ".env.example") $envFile
}

function Update-EnvLine([string]$content, [string]$key, [string]$value) {
    $pattern = "(?m)^(?:#\s*)?$([regex]::Escape($key))=.*$"
    $line = "$key=$value"
    if ($content -match $pattern) {
        return [regex]::Replace($content, $pattern, $line, 1)
    }
    return $content.TrimEnd() + "`n$line`n"
}

$raw = Get-Content $envFile -Raw -Encoding UTF8

if ($ApiKey) {
    $ApiKey = $ApiKey.Trim().Trim('"').Trim("'")
    $raw = Update-EnvLine $raw "OPENAI_API_KEY" $ApiKey
    Write-Host "Wrote OPENAI_API_KEY to .env (len=$($ApiKey.Length))"
}

$raw = Update-EnvLine $raw "LLM_PROVIDER" "openai"
if ($raw -notmatch '(?m)^OPENAI_MODEL=') {
    $raw = Update-EnvLine $raw "OPENAI_MODEL" "gpt-4o-mini"
}
Set-Content -Path $envFile -Value $raw -Encoding UTF8 -NoNewline
Write-Host "Set LLM_PROVIDER=openai"

# Stop old bots
Get-CimInstance Win32_Process -ErrorAction SilentlyContinue |
    Where-Object { $_.CommandLine -match 'bot\.py' -and $_.CommandLine -match 'python' } |
    ForEach-Object {
        Write-Host "Stopping PID $($_.ProcessId)"
        Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue
    }

# Test OpenAI key
Write-Host "Testing OpenAI API..."
& "$Root\.venv\Scripts\python.exe" -c @"
from dotenv import load_dotenv
import os, sys
from openai import OpenAI
load_dotenv(override=True)
key = (os.getenv('OPENAI_API_KEY') or '').strip()
model = (os.getenv('OPENAI_MODEL') or 'gpt-4o-mini').strip()
if not key:
    print('FAIL: OPENAI_API_KEY empty in .env')
    sys.exit(2)
client = OpenAI(api_key=key)
try:
    r = client.chat.completions.create(
        model=model,
        messages=[{'role':'user','content':'Reply with exactly: TravelBot OK'}],
        max_tokens=10,
    )
    print('API_OK:', (r.choices[0].message.content or '')[:80])
except Exception as e:
    print('API_FAIL:', type(e).__name__, str(e)[:300])
    sys.exit(1)
"@

if ($LASTEXITCODE -ne 0) {
    Write-Host ""
    Write-Host "OpenAI test failed. Common reasons:"
    Write-Host "  - No billing / free trial credits on platform.openai.com"
    Write-Host "  - Invalid key"
    Write-Host "  - Need to create key at https://platform.openai.com/api-keys"
    exit $LASTEXITCODE
}

Write-Host "Starting TravelBot..."
Start-Process -FilePath "$Root\.venv\Scripts\python.exe" -ArgumentList "bot.py" -WorkingDirectory $Root -WindowStyle Normal
Write-Host "Bot started in a new window. Open Telegram and send /start"
