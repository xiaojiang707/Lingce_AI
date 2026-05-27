param(
    [switch]$ForceRestart
)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
$BackendDir = Join-Path $Root "backend"
$FrontendDir = Join-Path $Root "frontend"
$RuntimeDir = Join-Path $Root ".runtime"
$PidFile = Join-Path $RuntimeDir "aitestflow-pids.json"
$DoctorScript = Join-Path $Root "scripts\doctor-local.ps1"
$BackendLog = Join-Path $RuntimeDir "backend.log"
$BackendErrorLog = Join-Path $RuntimeDir "backend.err.log"
$FrontendLog = Join-Path $RuntimeDir "frontend.log"
$FrontendErrorLog = Join-Path $RuntimeDir "frontend.err.log"

function Stop-PortListener {
    param([int]$Port)
    $listeners = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue
    foreach ($conn in $listeners) {
        Stop-Process -Id $conn.OwningProcess -Force -ErrorAction SilentlyContinue
    }
}

function Wait-HttpOk {
    param([string]$Url, [int]$Seconds = 20)
    $deadline = (Get-Date).AddSeconds($Seconds)
    while ((Get-Date) -lt $deadline) {
        try {
            $response = Invoke-WebRequest -Uri $Url -UseBasicParsing -TimeoutSec 3
            if ($response.StatusCode -ge 200 -and $response.StatusCode -lt 400) {
                return $true
            }
        } catch {
            Start-Sleep -Milliseconds 700
        }
    }
    return $false
}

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

    throw "Python dependencies are missing. Run: python -m pip install -r backend\requirements.txt"
}

function Normalize-ProcessPathEnvironment {
    $environment = [System.Environment]::GetEnvironmentVariables("Process")
    $pathNames = @($environment.Keys | Where-Object { $_ -is [string] -and $_ -ieq "Path" })
    if ($pathNames.Count -le 1) {
        return
    }

    $segments = New-Object System.Collections.Generic.List[string]
    foreach ($name in $pathNames) {
        $value = [string]$environment[$name]
        foreach ($segment in ($value -split ";")) {
            $trimmed = $segment.Trim()
            if ($trimmed -and -not $segments.Contains($trimmed)) {
                $segments.Add($trimmed) | Out-Null
            }
        }
    }

    foreach ($name in $pathNames) {
        [System.Environment]::SetEnvironmentVariable($name, $null, "Process")
    }
    [System.Environment]::SetEnvironmentVariable("Path", ($segments -join ";"), "Process")
}

function Show-LogTail {
    param([string]$Path)
    if (Test-Path $Path) {
        Write-Host "---- $Path ----"
        Get-Content -Path $Path -Tail 30
    }
}

if (-not (Test-Path $RuntimeDir)) {
    New-Item -ItemType Directory -Path $RuntimeDir | Out-Null
}

$mysql = Get-Service -Name "MySQL" -ErrorAction SilentlyContinue
if ($mysql -and $mysql.Status -ne "Running") {
    Start-Service -Name "MySQL"
    Start-Sleep -Seconds 2
}

& powershell -NoProfile -ExecutionPolicy Bypass -File $DoctorScript

if ($ForceRestart) {
    Stop-PortListener -Port 8000
    Stop-PortListener -Port 5173
}

$pythonExe = Resolve-ProjectPython
Normalize-ProcessPathEnvironment

$backendProcess = Start-Process -FilePath $pythonExe `
    -ArgumentList "-m","uvicorn","app.main:app","--host","127.0.0.1","--port","8000" `
    -WorkingDirectory $BackendDir `
    -WindowStyle Hidden `
    -RedirectStandardOutput $BackendLog `
    -RedirectStandardError $BackendErrorLog `
    -PassThru

$frontendProcess = Start-Process -FilePath (Join-Path $FrontendDir "node_modules\.bin\vite.cmd") `
    -ArgumentList "--host","127.0.0.1","--port","5173" `
    -WorkingDirectory $FrontendDir `
    -WindowStyle Hidden `
    -RedirectStandardOutput $FrontendLog `
    -RedirectStandardError $FrontendErrorLog `
    -PassThru

@{
    backend = $backendProcess.Id
    frontend = $frontendProcess.Id
    started_at = (Get-Date).ToString("s")
} | ConvertTo-Json | Set-Content -Path $PidFile -Encoding UTF8

$backendOk = Wait-HttpOk -Url "http://127.0.0.1:8000/api/health"
$frontendOk = Wait-HttpOk -Url "http://127.0.0.1:5173/dashboard"

Write-Host "灵测AI local services"
Write-Host "Backend PID:  $($backendProcess.Id)"
Write-Host "Frontend PID: $($frontendProcess.Id)"
Write-Host "Backend:      http://127.0.0.1:8000"
Write-Host "Frontend:     http://127.0.0.1:5173"
Write-Host "Backend OK:   $backendOk"
Write-Host "Frontend OK:  $frontendOk"
Write-Host "Backend log:  $BackendLog"
Write-Host "Frontend log: $FrontendLog"

if (-not $backendOk -or -not $frontendOk) {
    Show-LogTail -Path $BackendErrorLog
    Show-LogTail -Path $FrontendErrorLog
    exit 1
}
