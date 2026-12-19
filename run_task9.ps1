<#
.SYNOPSIS
    Task 9 — Deep Answer Synthesis & Quality Optimization Runner for NCU Admission Assistant.

.DESCRIPTION
    Provides automated and interactive commands to benchmark, evaluate, and inspect
    deep answer synthesis, context expansion, and completeness optimization.

.EXAMPLE
    .\run_task9.ps1
    .\run_task9.ps1 -Benchmark
    .\run_task9.ps1 -Interactive
    .\run_task9.ps1 -Resume
    .\run_task9.ps1 -Question 1
    .\run_task9.ps1 -Help
#>

[CmdletBinding()]
param (
    [switch]$Benchmark,
    [switch]$Interactive,
    [switch]$Resume,
    [string]$Question,
    [switch]$Diagnosis,
    [switch]$Help
)

$PythonExe = "E:\anaconda\python.exe"
$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path

if ($Help) {
    Write-Host @"
NCU Admission Assistant — Task 9 Deep Answer Synthesis & Quality Optimization
Usage:
  .\run_task9.ps1                  Run full regression test suite (75 tests across Tasks 5, 8, 9)
  .\run_task9.ps1 -Benchmark       Execute 130-question before/after quality benchmark
  .\run_task9.ps1 -Interactive     Launch interactive terminal side-by-side answer inspector
  .\run_task9.ps1 -Resume          Resume interactive inspection from last checkpoint
  .\run_task9.ps1 -Question <N>    Directly inspect question N (e.g. 1 or Q001)
  .\run_task9.ps1 -Diagnosis       View the pipeline diagnosis report
  .\run_task9.ps1 -Help            Display this documentation
"@
    exit 0
}

if ($Diagnosis) {
    Get-Content "$ProjectRoot\reports\task9\PIPELINE_DIAGNOSIS.md"
    exit 0
}

if ($Benchmark) {
    Write-Host "Running 130-question Before/After Answer Quality Benchmark..." -ForegroundColor Cyan
    & $PythonExe "$ProjectRoot\scripts\task9\run_quality_benchmark.py" --mode sparse --limit 130
    exit $LASTEXITCODE
}

if ($Interactive) {
    Write-Host "Launching Interactive Answer Comparison Runner (Q1 onwards)..." -ForegroundColor Cyan
    & $PythonExe "$ProjectRoot\scripts\task9\interactive_comparison_runner.py" --start 1
    exit $LASTEXITCODE
}

if ($Resume) {
    Write-Host "Resuming Interactive Answer Comparison Runner from checkpoint..." -ForegroundColor Cyan
    & $PythonExe "$ProjectRoot\scripts\task9\interactive_comparison_runner.py" --resume
    exit $LASTEXITCODE
}

if ($Question) {
    Write-Host "Inspecting Question $Question..." -ForegroundColor Cyan
    & $PythonExe "$ProjectRoot\scripts\task9\interactive_comparison_runner.py" --question $Question
    exit $LASTEXITCODE
}

# Default: Run Regression Suite
Write-Host "Executing Task 9 Full Regression Suite..." -ForegroundColor Cyan
& $PythonExe "$ProjectRoot\scripts\task9\run_task9_regression.py"
exit $LASTEXITCODE
