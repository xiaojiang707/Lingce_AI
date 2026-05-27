param(
    [switch]$Quiet
)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
$BackendDir = Join-Path $Root "backend"
$FrontendDir = Join-Path $Root "frontend"
$RuntimeDir = Join-Path $Root ".runtime"
$Failures = New-Object System.Collections.Generic.List[string]

function Write-Check {
    param([string]$Message)
    if (-not $Quiet) {
        Write-Host $Message
    }
}

function Add-Failure {
    param([string]$Message)
    $Failures.Add($Message) | Out-Null
    Write-Check "FAIL: $Message"
}

function Test-RequiredPath {
    param([string]$RelativePath)
    $path = Join-Path $Root $RelativePath
    if (Test-Path $path) {
        Write-Check "OK:   $RelativePath"
        return $true
    }
    Add-Failure "Missing $RelativePath"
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

    return $null
}

function Get-EnvValue {
    param([string]$Name)
    $envFile = Join-Path $BackendDir ".env"
    if (-not (Test-Path $envFile)) {
        return $null
    }
    foreach ($line in Get-Content $envFile) {
        $trimmed = $line.Trim()
        if ($trimmed -and -not $trimmed.StartsWith("#") -and $trimmed.Contains("=")) {
            $parts = $trimmed.Split("=", 2)
            if ($parts[0].Trim() -eq $Name) {
                return $parts[1].Trim().Trim('"').Trim("'")
            }
        }
    }
    return $null
}

Write-Check "灵测AI local doctor"

if (-not (Test-Path $RuntimeDir)) {
    New-Item -ItemType Directory -Path $RuntimeDir | Out-Null
    Write-Check "OK:   created .runtime"
}

Test-RequiredPath "backend\requirements.txt" | Out-Null
Test-RequiredPath "backend\.env" | Out-Null
Test-RequiredPath "frontend\package.json" | Out-Null
Test-RequiredPath "frontend\node_modules\.bin\vite.cmd" | Out-Null

$pythonExe = Resolve-ProjectPython
if ($pythonExe) {
    Write-Check "OK:   Python runtime has fastapi, uvicorn, pymysql"
    Write-Check "      $pythonExe"
} else {
    Add-Failure "Python dependencies are missing. Run: python -m pip install -r backend\requirements.txt"
}

$dbBackend = Get-EnvValue "DB_BACKEND"
if ($dbBackend) {
    Write-Check "OK:   DB_BACKEND=$dbBackend"
} else {
    Write-Check "WARN: DB_BACKEND not set; backend will default to sqlite"
}

if ($dbBackend -eq "mysql") {
    $mysql = Get-Service -Name "MySQL" -ErrorAction SilentlyContinue
    if ($mysql) {
        Write-Check "OK:   MySQL service is $($mysql.Status)"
    } else {
        Add-Failure "DB_BACKEND=mysql but Windows service 'MySQL' was not found"
    }
}

foreach ($port in @(8000, 5173)) {
    $listeners = Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue
    if ($listeners) {
        $owners = ($listeners | Select-Object -ExpandProperty OwningProcess -Unique) -join ", "
        Write-Check "INFO: port $port is already listening (PID $owners)"
    } else {
        Write-Check "OK:   port $port is free"
    }
}

if ($Failures.Count -gt 0) {
    Write-Check ""
    Write-Check "Startup preflight failed with $($Failures.Count) issue(s)."
    exit 1
}

Write-Check "Startup preflight passed."
