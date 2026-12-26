$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
& (Join-Path $root 'build.ps1') -Test
if ($LASTEXITCODE -ne 0) { throw 'TheGhost self-test failed' }
