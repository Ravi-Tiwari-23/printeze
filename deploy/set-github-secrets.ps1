param(
    [string]$Repository = 'printeze/printeze-shop',
    [string]$KeyPath = 'C:\Users\mercu\.ssh\velox0'
)
$ErrorActionPreference = 'Stop'
if (-not (Get-Command gh -ErrorAction SilentlyContinue)) {
    throw 'Install GitHub CLI (winget install --id GitHub.cli), then run gh auth login and rerun this script.'
}
gh auth status
if ($LASTEXITCODE -ne 0) { throw 'Run gh auth login, then rerun this script.' }
if (-not (Test-Path -LiteralPath $KeyPath -PathType Leaf)) { throw 'SSH private key not found.' }
$values = @{ SSH_HOST = '3.25.27.130'; SSH_USER = 'ec2-user'; SSH_PORT = '22'; APP_DIR = '/printeze-shop' }
foreach ($name in $values.Keys) {
    gh secret set $name --repo $Repository --body $values[$name]
    if ($LASTEXITCODE -ne 0) { throw "Failed to set $name" }
}
# Pipe the key directly to GitHub CLI; never print it or put it in process arguments.
Get-Content -LiteralPath $KeyPath -Raw | gh secret set SSH_SECRET_KEY --repo $Repository
if ($LASTEXITCODE -ne 0) { throw 'Failed to set SSH_SECRET_KEY' }
gh secret list --repo $Repository
if ($LASTEXITCODE -ne 0) { throw 'Failed to verify secret names' }
