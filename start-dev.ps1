[CmdletBinding()]
param()

$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest

$projectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$backendDir = Join-Path $projectRoot "backend"
$frontendDir = Join-Path $projectRoot "frontend"
$venvPython = Join-Path $backendDir ".venv\Scripts\python.exe"
$requirementsFile = Join-Path $backendDir "requirements-dev.txt"
$packageLockFile = Join-Path $frontendDir "package-lock.json"
$stateDir = Join-Path $projectRoot ".dev"
$stateFile = Join-Path $stateDir "processes.json"
$stopScript = Join-Path $projectRoot "stop-dev.ps1"

function Write-Step([string]$Message) {
    Write-Host "`n==> $Message" -ForegroundColor Cyan
}

function Test-ProcessAlive([int]$ProcessId) {
    return $null -ne (Get-Process -Id $ProcessId -ErrorAction SilentlyContinue)
}

function Test-PortListening([int]$Port) {
    return $null -ne (Get-NetTCPConnection -State Listen -LocalPort $Port -ErrorAction SilentlyContinue | Select-Object -First 1)
}

function Wait-ForUrl([string]$Url, [string]$Name, [int]$TimeoutSeconds = 60) {
    $deadline = (Get-Date).AddSeconds($TimeoutSeconds)
    do {
        try {
            $response = Invoke-WebRequest -Uri $Url -UseBasicParsing -TimeoutSec 2
            if ($response.StatusCode -ge 200 -and $response.StatusCode -lt 400) {
                Write-Host "$Name ready: $Url" -ForegroundColor Green
                return
            }
        }
        catch {
            Start-Sleep -Milliseconds 500
        }
    } while ((Get-Date) -lt $deadline)

    throw "$Name did not become ready within $TimeoutSeconds seconds."
}

function Ensure-VirtualEnvironment {
    if (Test-Path -LiteralPath $venvPython) {
        return
    }

    Write-Step "Creating the Python virtual environment"
    $launcher = Get-Command py.exe -ErrorAction SilentlyContinue
    if ($null -ne $launcher) {
        & $launcher.Source -3.12 -m venv (Join-Path $backendDir ".venv")
    }
    else {
        $python = Get-Command python.exe -ErrorAction SilentlyContinue
        if ($null -eq $python) {
            throw "Python 3.12 was not found. Install it from python.org, then run .\start-dev.ps1 again."
        }
        & $python.Source -m venv (Join-Path $backendDir ".venv")
    }

    if (-not (Test-Path -LiteralPath $venvPython)) {
        throw "The virtual environment could not be created at backend\.venv."
    }
}

function Ensure-EnvironmentFiles {
    $rootEnv = Join-Path $projectRoot ".env"
    $frontendEnv = Join-Path $frontendDir ".env.local"

    if (-not (Test-Path -LiteralPath $rootEnv)) {
        Copy-Item -LiteralPath (Join-Path $projectRoot ".env.example") -Destination $rootEnv
        Write-Host "Created .env from .env.example"
    }
    if (-not (Test-Path -LiteralPath $frontendEnv)) {
        Copy-Item -LiteralPath (Join-Path $frontendDir ".env.example") -Destination $frontendEnv
        Write-Host "Created frontend\.env.local from frontend\.env.example"
    }

    function Set-EnvValue([string]$Path, [string]$Name, [string]$Value) {
        $lines = [System.Collections.Generic.List[string]]::new()
        foreach ($line in [System.IO.File]::ReadAllLines($Path)) { $lines.Add($line) }
        $replacement = "$Name=$Value"
        $index = -1
        for ($i = 0; $i -lt $lines.Count; $i++) {
            if ($lines[$i] -match "^$([regex]::Escape($Name))=") { $index = $i; break }
        }
        if ($index -ge 0) { $lines[$index] = $replacement } else { $lines.Add($replacement) }
        [System.IO.File]::WriteAllLines($Path, $lines)
    }

    $databasePath = (Join-Path $backendDir "data\printeze_shop.db") -replace "\\", "/"
    $uploadPath = (Join-Path $backendDir "local_uploads") -replace "\\", "/"
    Set-EnvValue $rootEnv "APP_ENV" "development"
    Set-EnvValue $rootEnv "DATABASE_URL" "sqlite:///$databasePath"
    Set-EnvValue $rootEnv "FRONTEND_ORIGIN" "http://localhost:3000"
    Set-EnvValue $rootEnv "COOKIE_SECURE" "false"
    Set-EnvValue $rootEnv "STORAGE_BACKEND" "local"
    Set-EnvValue $rootEnv "LOCAL_UPLOAD_DIR" $uploadPath
    Set-EnvValue $rootEnv "ADMIN_API_KEY" "local-development-admin"
    Set-EnvValue $frontendEnv "NEXT_PUBLIC_API_URL" "http://localhost:8000/api/v1"
    Set-EnvValue $frontendEnv "NEXT_PUBLIC_SITE_URL" "http://localhost:3000"
}

function Ensure-BackendDependencies {
    $hash = (Get-FileHash -LiteralPath $requirementsFile -Algorithm SHA256).Hash
    $stamp = Join-Path $stateDir "backend-requirements.sha256"
    $installedHash = if (Test-Path -LiteralPath $stamp) { (Get-Content -LiteralPath $stamp -Raw).Trim() } else { "" }

    if ($hash -eq $installedHash) {
        Write-Host "Backend dependencies are current."
        return
    }

    Write-Step "Installing backend dependencies"
    & $venvPython -m pip install -r $requirementsFile
    if ($LASTEXITCODE -ne 0) { throw "Backend dependency installation failed." }
    Set-Content -LiteralPath $stamp -Value $hash -NoNewline
}

function Ensure-FrontendDependencies {
    $hash = (Get-FileHash -LiteralPath $packageLockFile -Algorithm SHA256).Hash
    $stamp = Join-Path $stateDir "frontend-package-lock.sha256"
    $installedHash = if (Test-Path -LiteralPath $stamp) { (Get-Content -LiteralPath $stamp -Raw).Trim() } else { "" }
    $nodeModules = Join-Path $frontendDir "node_modules"

    if ((Test-Path -LiteralPath $nodeModules) -and $hash -eq $installedHash) {
        Write-Host "Frontend dependencies are current."
        return
    }

    Write-Step "Installing frontend dependencies"
    Push-Location $frontendDir
    try {
        & npm.cmd ci
        if ($LASTEXITCODE -ne 0) { throw "Frontend dependency installation failed." }
    }
    finally {
        Pop-Location
    }
    Set-Content -LiteralPath $stamp -Value $hash -NoNewline
}

Set-Location $projectRoot
New-Item -ItemType Directory -Force -Path $stateDir, (Join-Path $backendDir "data"), (Join-Path $backendDir "local_uploads") | Out-Null

if (Test-Path -LiteralPath $stateFile) {
    try {
        $existing = Get-Content -LiteralPath $stateFile -Raw | ConvertFrom-Json
        if ((Test-ProcessAlive $existing.BackendPid) -and (Test-ProcessAlive $existing.FrontendPid)) {
            Write-Host "Printeze Shop is already running." -ForegroundColor Yellow
            Write-Host "Frontend: http://localhost:3000"
            Write-Host "API:      http://localhost:8000"
            Write-Host "Docs:     http://localhost:8000/docs"
            exit 0
        }
    }
    catch {
        Write-Warning "Ignoring a stale development process file."
    }
    & $stopScript -Quiet
}

if (Test-PortListening 8000) { throw "Port 8000 is already in use. Stop that process or run .\stop-dev.ps1 if it belongs to Printeze Shop." }
if (Test-PortListening 3000) { throw "Port 3000 is already in use. Stop that process or run .\stop-dev.ps1 if it belongs to Printeze Shop." }

Write-Step "Checking development tools"
Ensure-VirtualEnvironment
$pythonVersion = & $venvPython -c "import sys; print('.'.join(map(str, sys.version_info[:3])))"
if ($LASTEXITCODE -ne 0) { throw "The Python virtual environment is not usable." }
$npmCommand = Get-Command npm.cmd -ErrorAction SilentlyContinue
if ($null -eq $npmCommand) { throw "npm was not found. Install Node.js, reopen PowerShell, and try again." }
$nodeCommand = Get-Command node.exe -ErrorAction SilentlyContinue
if ($null -eq $nodeCommand) { throw "Node.js was not found. Install Node.js, reopen PowerShell, and try again." }
$nodeVersion = (& $nodeCommand.Source --version).Trim()
Write-Host "Python $pythonVersion"
Write-Host "Node $nodeVersion"

Ensure-EnvironmentFiles
Ensure-BackendDependencies
Ensure-FrontendDependencies

Write-Step "Applying database migrations"
Push-Location $backendDir
try {
    & $venvPython -m alembic upgrade head
    if ($LASTEXITCODE -ne 0) { throw "Alembic migration failed." }

    Write-Step "Seeding the demo catalogue"
    & $venvPython seed.py
    if ($LASTEXITCODE -ne 0) { throw "Demo catalogue seeding failed." }
}
finally {
    Pop-Location
}

$backendProcess = $null
$frontendProcess = $null
try {
    Write-Step "Starting FastAPI and Next.js"
    $backendProcess = Start-Process -FilePath $venvPython -ArgumentList @("-m", "uvicorn", "app.main:app", "--reload", "--host", "127.0.0.1", "--port", "8000") -WorkingDirectory $backendDir -NoNewWindow -PassThru
    $frontendProcess = Start-Process -FilePath $npmCommand.Source -ArgumentList @("run", "dev", "--", "--hostname", "127.0.0.1", "--port", "3000") -WorkingDirectory $frontendDir -NoNewWindow -PassThru

    @{
        BackendPid = $backendProcess.Id
        BackendStartedTicks = $backendProcess.StartTime.ToUniversalTime().Ticks
        FrontendPid = $frontendProcess.Id
        FrontendStartedTicks = $frontendProcess.StartTime.ToUniversalTime().Ticks
        ProjectRoot = $projectRoot
    } | ConvertTo-Json | Set-Content -LiteralPath $stateFile

    # Match the IPv4 addresses used by both development servers. On some Windows
    # systems localhost resolves to ::1 first, while these processes bind to 127.0.0.1.
    Wait-ForUrl "http://127.0.0.1:8000/health" "Backend"
    Wait-ForUrl "http://127.0.0.1:3000" "Frontend" 180

    Write-Host "`nPrinteze Shop development environment is ready." -ForegroundColor Green
    Write-Host "Frontend: http://localhost:3000"
    Write-Host "API:      http://localhost:8000"
    Write-Host "Docs:     http://localhost:8000/docs"
    Write-Host "Database: backend\data\printeze_shop.db"
    Write-Host "Uploads:  backend\local_uploads"
    Write-Host "`nPress Ctrl+C to stop both servers." -ForegroundColor Yellow

    while ($true) {
        if (-not (Test-Path -LiteralPath $stateFile)) { break }
        if ($backendProcess.HasExited) { throw "The backend process exited with code $($backendProcess.ExitCode)." }
        if ($frontendProcess.HasExited) { throw "The frontend process exited with code $($frontendProcess.ExitCode)." }
        Start-Sleep -Seconds 1
    }
}
finally {
    if ($null -ne $backendProcess -or $null -ne $frontendProcess) {
        & $stopScript -Quiet
        Write-Host "`nPrinteze Shop development servers stopped." -ForegroundColor Yellow
    }
}
