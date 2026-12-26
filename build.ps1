# Cross-platform entry point; Java 21 JDK and Python 3 must be installed.
param([switch]$Test)
$ErrorActionPreference = 'Stop'
$compiler = Get-Command python -ErrorAction Stop
$buildArgs = @((Join-Path $PSScriptRoot 'tools/build.py'))
if ($Test) { $buildArgs += '--test' }
& $compiler.Source @buildArgs
if ($LASTEXITCODE -ne 0) { throw 'TheGhost build failed' }
