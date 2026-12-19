# ==============================================================================
# run_task7.ps1 — Master Execution Script for Task 7: Production Readiness
# ==============================================================================
# Usage:
#   .\run_task7.ps1                  # Runs all stages 1 to 10
#   .\run_task7.ps1 -Stage 3         # Runs stage 3 only
#   .\run_task7.ps1 -ResumeFrom 5    # Resumes from stage 5 onwards
#   .\run_task7.ps1 -Help            # Shows help menu
# ==============================================================================

param (
    [int]$Stage = 0,
    [int]$ResumeFrom = 1,
    [switch]$Help
)

$PythonExe = "E:\anaconda\python.exe"
$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path

if ($Help) {
    Write-Host @"
NCU Admission Assistant — Task 7 Master Execution Script
Usage:
  .\run_task7.ps1                  Run all stages (1 to 10)
  .\run_task7.ps1 -Stage <N>       Execute only stage N
  .\run_task7.ps1 -ResumeFrom <N>  Resume pipeline from stage N
  .\run_task7.ps1 -Help            Display this documentation

Stages:
  1. 01_repository_audit.py
  2. 02_data_governance_audit.py
  3. 03_security_hardening.py
  4. 04_production_configuration.py
  5. 05_performance_benchmark.py
  6. 06_reliability_tests.py
  7. 07_independent_evaluation.py
  8. 08_load_testing.py
  9. 09_deployment_validation.py
 10. 10_final_verification.py
"@
    exit 0
}

$Stages = @(
    @{ Id = 1; Script = "scripts\task7\01_repository_audit.py"; Title = "Stage 1: Repository Audit" },
    @{ Id = 2; Script = "scripts\task7\02_data_governance_audit.py"; Title = "Stage 2: Data Governance Audit" },
    @{ Id = 3; Script = "scripts\task7\03_security_hardening.py"; Title = "Stage 3: Security Hardening" },
    @{ Id = 4; Script = "scripts\task7\04_production_configuration.py"; Title = "Stage 4: Production Configuration" },
    @{ Id = 5; Script = "scripts\task7\05_performance_benchmark.py"; Title = "Stage 5: Performance Benchmark" },
    @{ Id = 6; Script = "scripts\task7\06_reliability_tests.py"; Title = "Stage 6: Reliability & Resilience Tests" },
    @{ Id = 7; Script = "scripts\task7\07_independent_evaluation.py"; Title = "Stage 7: Independent Evaluation" },
    @{ Id = 8; Script = "scripts\task7\08_load_testing.py"; Title = "Stage 8: Production Load Testing" },
    @{ Id = 9; Script = "scripts\task7\09_deployment_validation.py"; Title = "Stage 9: Live Deployment Validation" },
    @{ Id = 10; Script = "scripts\task7\10_final_verification.py"; Title = "Stage 10: Final Verification & Certification" }
)

Write-Host "============================================================" -ForegroundColor Cyan
Write-Host " STARTING TASK 7 PRODUCTION READINESS PIPELINE" -ForegroundColor Cyan
Write-Host " Python Runtime: $PythonExe" -ForegroundColor Cyan
Write-Host " Working Dir:    $ProjectRoot" -ForegroundColor Cyan
Write-Host "============================================================" -ForegroundColor Cyan

foreach ($s in $Stages) {
    if ($Stage -ne 0 -and $s.Id -ne $Stage) {
        continue
    }
    if ($s.Id -lt $ResumeFrom) {
        Write-Host "Skipping $($s.Title) (ResumeFrom: $ResumeFrom)..." -ForegroundColor Yellow
        continue
    }

    Write-Host "`n>>> Running $($s.Title) ($($s.Script))..." -ForegroundColor Green
    $scriptPath = Join-Path $ProjectRoot $s.Script

    & $PythonExe $scriptPath
    if ($LASTEXITCODE -ne 0) {
        Write-Host "`n❌ Error: $($s.Title) failed with exit code $LASTEXITCODE" -ForegroundColor Red
        exit $LASTEXITCODE
    }
    Write-Host "✔ $($s.Title) completed successfully." -ForegroundColor Green
}

Write-Host "`n============================================================" -ForegroundColor Cyan
Write-Host " ALL TASK 7 STAGES COMPLETED SUCCESSFULLY ✅" -ForegroundColor Cyan
Write-Host " Completion Marker: data\production\TASK7_COMPLETE.json" -ForegroundColor Cyan
Write-Host " Reports Directory: reports\task7\" -ForegroundColor Cyan
Write-Host "============================================================" -ForegroundColor Cyan
exit 0

