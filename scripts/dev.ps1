<#
.SYNOPSIS
    CareerPilot AI local development helper script.
.DESCRIPTION
    Manages Docker PostgreSQL 18, FastAPI backend (via `uv run` to prevent
    WindowsApps\python.exe PATH shadowing), Vite frontend, Alembic migrations,
    and backend/frontend test suites.
.EXAMPLE
    .\scripts\dev.ps1 -Task db-up
    .\scripts\dev.ps1 -Task migrate
    .\scripts\dev.ps1 -Task backend
    .\scripts\dev.ps1 -Task test-backend -k health
#>
[CmdletBinding()]
param(
    [Parameter(Mandatory = $true, Position = 0)]
    [ValidateSet(
        'db-up',
        'db-down',
        'backend',
        'frontend',
        'migrate',
        'test-backend',
        'test-frontend'
    )]
    [string]$Task,

    [Parameter(ValueFromRemainingArguments = $true)]
    [string[]]$ExtraArgs
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

$RepoRoot = Split-Path -Parent $PSScriptRoot
$ComposeFile = Join-Path $RepoRoot 'infra\docker-compose.yml'
$EnvFile = Join-Path $RepoRoot '.env'
$BackendDir = Join-Path $RepoRoot 'backend'
$FrontendDir = Join-Path $RepoRoot 'frontend'

function Resolve-ToolPath {
    param(
        [Parameter(Mandatory = $true)][string]$Name,
        [string[]]$FallbackPaths = @()
    )

    $cmd = Get-Command $Name -ErrorAction SilentlyContinue
    if ($cmd) {
        return $cmd.Source
    }

    foreach ($candidate in $FallbackPaths) {
        if ($candidate -and (Test-Path $candidate)) {
            return $candidate
        }
    }

    throw "Required tool '$Name' was not found on PATH or in known install locations."
}

function Invoke-InDirectory {
    param(
        [Parameter(Mandatory = $true)][string]$Path,
        [Parameter(Mandatory = $true)][scriptblock]$Action
    )

    if (-not (Test-Path $Path)) {
        throw "Directory not found: '$Path'."
    }

    Push-Location $Path
    try {
        & $Action
    }
    finally {
        Pop-Location
    }
}

function Invoke-Compose {
    param(
        [Parameter(Mandatory = $true)][string[]]$Arguments
    )

    $composeArgs = @()
    if (Test-Path $EnvFile) {
        $composeArgs += @('--env-file', $EnvFile)
    }
    $composeArgs += @('-f', $ComposeFile)
    $composeArgs += $Arguments

    $docker = Get-Command 'docker' -ErrorAction SilentlyContinue
    if ($docker) {
        $null = & $docker.Source 'compose' 'version' 2>$null
        if ($LASTEXITCODE -eq 0) {
            & $docker.Source 'compose' @composeArgs
            if ($LASTEXITCODE -ne 0) {
                exit $LASTEXITCODE
            }
            return
        }
    }

    $dockerCompose = Resolve-ToolPath -Name 'docker-compose'
    & $dockerCompose @composeArgs
    if ($LASTEXITCODE -ne 0) {
        exit $LASTEXITCODE
    }
}

function Invoke-UvInBackend {
    param(
        [Parameter(Mandatory = $true)][string[]]$Arguments
    )

    $uv = Resolve-ToolPath -Name 'uv' -FallbackPaths @(
        (Join-Path $env:USERPROFILE '.local\bin\uv.exe')
    )

    Invoke-InDirectory -Path $BackendDir -Action {
        & $uv 'run' @Arguments
        if ($LASTEXITCODE -ne 0) {
            exit $LASTEXITCODE
        }
    }
}

function Invoke-NpmInFrontend {
    param(
        [Parameter(Mandatory = $true)][string[]]$Arguments
    )

    $npm = Resolve-ToolPath -Name 'npm'
    Invoke-InDirectory -Path $FrontendDir -Action {
        & $npm @Arguments
        if ($LASTEXITCODE -ne 0) {
            exit $LASTEXITCODE
        }
    }
}

switch ($Task) {
    'db-up' {
        $argsList = @('up', '-d')
        if ($ExtraArgs) { $argsList += $ExtraArgs }
        Invoke-Compose -Arguments $argsList
    }
    'db-down' {
        $argsList = @('down')
        if ($ExtraArgs) { $argsList += $ExtraArgs }
        Invoke-Compose -Arguments $argsList
    }
    'backend' {
        $argsList = @('uvicorn', 'app.main:app', '--reload', '--host', '127.0.0.1', '--port', '8000', '--loop', 'asyncio:SelectorEventLoop')
        if ($ExtraArgs) { $argsList += $ExtraArgs }
        Invoke-UvInBackend -Arguments $argsList
    }
    'frontend' {
        $argsList = @('run', 'dev')
        if ($ExtraArgs) { $argsList += @('--') + $ExtraArgs }
        Invoke-NpmInFrontend -Arguments $argsList
    }
    'migrate' {
        $argsList = @('alembic', 'upgrade', 'head')
        if ($ExtraArgs) { $argsList = @('alembic') + $ExtraArgs }
        Invoke-UvInBackend -Arguments $argsList
    }
    'test-backend' {
        $argsList = @('pytest')
        if ($ExtraArgs) { $argsList += $ExtraArgs }
        Invoke-UvInBackend -Arguments $argsList
    }
    'test-frontend' {
        $argsList = @('test')
        if ($ExtraArgs) { $argsList += @('--') + $ExtraArgs }
        Invoke-NpmInFrontend -Arguments $argsList
    }
}
