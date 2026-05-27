$ErrorActionPreference = "Continue"
$Root = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
$BackendDir = Join-Path $Root "backend"
$RuntimeDir = Join-Path $Root ".runtime"
$PidFile = Join-Path $RuntimeDir "aitestflow-pids.json"
$DoctorScript = Join-Path $Root "scripts\doctor-local.ps1"
$BackendLog = Join-Path $RuntimeDir "backend.log"
$BackendErrorLog = Join-Path $RuntimeDir "backend.err.log"
$FrontendLog = Join-Path $RuntimeDir "frontend.log"
$FrontendErrorLog = Join-Path $RuntimeDir "frontend.err.log"

function Test-PythonPackage {
    param([string]$PythonExe, [string]$PackageName)
    $previousErrorActionPreference = $ErrorActionPreference
    $ErrorActionPreference = "Continue"
    try {
        & $PythonExe -c "import $PackageName" *> $null
        return $LASTEXITCODE -eq 0
    } finally {
        $ErrorActionPreference = $previousErrorActionPreference
    }
}

function Resolve-ProjectPython {
    $candidates = New-Object System.Collections.Generic.List[string]
    $venvPython = Join-Path $Root ".runtime\venv\Scripts\python.exe"
    if (Test-Path $venvPython) {
        $candidates.Add($venvPython) | Out-Null
    }

    $pythonCommand = Get-Command python -ErrorAction SilentlyContinue
    if ($pythonCommand) {
        $candidates.Add($pythonCommand.Source) | Out-Null
    }

    foreach ($candidate in $candidates) {
        $ok = $true
        foreach ($package in @("fastapi", "uvicorn", "pymysql")) {
            if (-not (Test-PythonPackage -PythonExe $candidate -PackageName $package)) {
                $ok = $false
                break
            }
        }
        if ($ok) {
            return $candidate
        }
    }

    return $null
}

Write-Host "灵测AI local status"

try {
    & powershell -NoProfile -ExecutionPolicy Bypass -File $DoctorScript -Quiet
    if ($LASTEXITCODE -eq 0) {
        Write-Host "Startup doctor: passed"
    } else {
        Write-Host "Startup doctor: failed with exit code $LASTEXITCODE"
    }
} catch {
    Write-Host "Startup doctor: failed - $($_.Exception.Message)"
}

if (Test-Path $PidFile) {
    $pids = Get-Content $PidFile -Raw | ConvertFrom-Json
    Write-Host "PID file: backend=$($pids.backend), frontend=$($pids.frontend), started_at=$($pids.started_at)"
} else {
    Write-Host "PID file: not found"
}

$mysql = Get-Service -Name "MySQL" -ErrorAction SilentlyContinue
if ($mysql) {
    Write-Host "MySQL service: $($mysql.Status)"
} else {
    Write-Host "MySQL service: not found"
}

try {
    $health = Invoke-WebRequest -Uri "http://127.0.0.1:8000/api/health" -UseBasicParsing -TimeoutSec 5
    Write-Host "Backend health: $($health.StatusCode) $($health.Content)"
} catch {
    Write-Host "Backend health: failed - $($_.Exception.Message)"
}

try {
    $frontend = Invoke-WebRequest -Uri "http://127.0.0.1:5173/dashboard" -UseBasicParsing -TimeoutSec 5
    Write-Host "Frontend page: $($frontend.StatusCode)"
} catch {
    Write-Host "Frontend page: failed - $($_.Exception.Message)"
}

Push-Location $BackendDir
try {
$pythonExe = Resolve-ProjectPython
if (-not $pythonExe) {
    Write-Host "Database backend: skipped - Python dependencies are missing"
} else {
@'
from app.database.session import database_backend, get_connection
print("Database backend:", database_backend())
with get_connection() as conn:
    print("requirements:", conn.execute("SELECT COUNT(*) AS count FROM requirements").fetchone()["count"])
    print("bugs:", conn.execute("SELECT COUNT(*) AS count FROM bugs").fetchone()["count"])
    print("test_cases:", conn.execute("SELECT COUNT(*) AS count FROM test_cases").fetchone()["count"])
'@ | & $pythonExe -
}
} finally {
    Pop-Location
}

foreach ($logPath in @($BackendLog, $BackendErrorLog, $FrontendLog, $FrontendErrorLog)) {
    if (Test-Path $logPath) {
        $item = Get-Item $logPath
        Write-Host "Log: $($item.FullName) ($($item.Length) bytes)"
    }
}
