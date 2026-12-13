param(
    [int]$BackendPort = 8000,
    [int]$FrontendPort = 8501,
    [switch]$SkipInstall,
    [switch]$StopExisting
)

$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

$env:PYTHONPATH = "$PSScriptRoot\src;$PSScriptRoot\backend"
if (-not $env:NO_PROXY) {
    $env:NO_PROXY = "127.0.0.1,localhost,::1"
} elseif ($env:NO_PROXY -notmatch "127\.0\.0\.1") {
    $env:NO_PROXY = "127.0.0.1,localhost,::1,$env:NO_PROXY"
}
$env:no_proxy = $env:NO_PROXY
$env:OASISGUARD_API_URL = "http://127.0.0.1:$BackendPort"

function Get-PortOwnerPid([int]$Port) {
    $conn = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue | Select-Object -First 1
    if ($conn) { return [int]$conn.OwningProcess }
    return $null
}

function Test-BackendHealth([int]$Port) {
    $res = python -c "import requests; s=requests.Session(); s.trust_env=False; r=s.get('http://127.0.0.1:$Port/api/v1/health', timeout=2); d=r.json() if r.status_code==200 else {}; print(d.get('version','') if d.get('status')=='ok' else '')" 2>$null
    return $res
}

if (-not $SkipInstall) {
    $missing = python -c "import importlib.util; mods=['fastapi','uvicorn','pydantic','pydantic_settings','httpx','numpy','pandas','sklearn','pytest','streamlit','plotly','yaml','requests']; print(','.join([m for m in mods if importlib.util.find_spec(m) is None]))"
    if ($missing) {
        Write-Host "Installing missing dependencies ($missing)..."
        python -m pip install -r requirements.txt
        if ($LASTEXITCODE -ne 0) { throw "Dependency installation failed" }
    } else {
        Write-Host "All Python dependencies already installed."
    }
}

# Handle existing listeners on BackendPort and FrontendPort
foreach ($port in @($BackendPort, $FrontendPort)) {
    $ownerPid = Get-PortOwnerPid $port
    if ($ownerPid) {
        $proc = Get-CimInstance Win32_Process -Filter "ProcessId=$ownerPid" -ErrorAction SilentlyContinue
        $cmd = if ($proc) { $proc.CommandLine } else { "" }
        if ($StopExisting -and $cmd -match "uvicorn|streamlit") {
            Write-Host "Stopping existing OasisGuard process on port $port (PID $ownerPid)..."
            Stop-Process -Id $ownerPid -Force -ErrorAction SilentlyContinue
            Start-Sleep -Milliseconds 700
        } elseif ($port -eq $BackendPort) {
            $ver = Test-BackendHealth $BackendPort
            if ($ver) {
                Write-Host "Reusing healthy OasisGuard backend on http://127.0.0.1:$BackendPort (v$ver, PID $ownerPid)."
            } else {
                throw "Port $BackendPort is occupied by unresponsive/other process (PID $ownerPid). Re-run with -StopExisting or choose -BackendPort 8001."
            }
        } else {
            throw "Port $FrontendPort is already in use (PID $ownerPid). Re-run with -StopExisting or choose -FrontendPort 8502."
        }
    }
}

# Start FastAPI backend if not already listening
if (-not (Get-PortOwnerPid $BackendPort)) {
    Write-Host "Starting FastAPI backend on http://127.0.0.1:$BackendPort ..."
    # Environment variables (including any Gemini API key) are inherited automatically without being logged or passed in CLI args.
    $backendCmd = "Set-Location '$PSScriptRoot'; `$env:PYTHONPATH='$PSScriptRoot\src;$PSScriptRoot\backend'; `$env:NO_PROXY='$env:NO_PROXY'; python -m uvicorn app.main:create_app --factory --app-dir backend --host 127.0.0.1 --port $BackendPort"
    Start-Process powershell -ArgumentList "-NoExit", "-Command", $backendCmd
}

Write-Host "Waiting for FastAPI backend on http://127.0.0.1:$BackendPort/api/v1/health ..."
$readyVersion = ""
for ($i = 0; $i -lt 30; $i++) {
    $readyVersion = Test-BackendHealth $BackendPort
    if ($readyVersion) { break }
    Start-Sleep -Seconds 1
}

if (-not $readyVersion) {
    throw "FastAPI backend did not become healthy on http://127.0.0.1:$BackendPort within 30s."
}

$copilotSummary = python -c "import requests; s=requests.Session(); s.trust_env=False; r=s.get('http://127.0.0.1:$BackendPort/api/v1/copilot/status', timeout=4); d=r.json() if r.ok else {}; print(f\"provider={d.get('provider')} model={d.get('model')} api_key_configured={d.get('api_key_configured')}\")" 2>$null
Write-Host "FastAPI v$readyVersion ready ($copilotSummary)."
Write-Host "Launching Streamlit on http://127.0.0.1:$FrontendPort -> API http://127.0.0.1:$BackendPort ..."

python -m streamlit run app.py --server.address 127.0.0.1 --server.port $FrontendPort
