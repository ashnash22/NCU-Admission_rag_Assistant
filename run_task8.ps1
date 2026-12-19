# ==============================================================================
# run_task8.ps1 — Master Execution Script for Task 8: Interactive RAG Answer Audit
# ==============================================================================
# Usage:
#   .\run_task8.ps1                   # Runs standard diagnostic stages
#   .\run_task8.ps1 -Interactive      # Opens interactive terminal question runner
#   .\run_task8.ps1 -Question 37      # Directly audits Question 37
#   .\run_task8.ps1 -Resume           # Resumes interactive audit from last question
#   .\run_task8.ps1 -Stage 2          # Runs specific numbered stage (1 to 10)
#   .\run_task8.ps1 -Menu             # Launches interactive console menu
#   .\run_task8.ps1 -Help             # Displays documentation
# ==============================================================================

param (
    [int]$Stage = 0,
    [int]$ResumeFrom = 1,
    [string]$Question = "",
    [switch]$Interactive,
    [switch]$Resume,
    [switch]$All,
    [switch]$Menu,
    [switch]$Help
)

$PythonExe = "E:\anaconda\python.exe"
$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path

if ($Help) {
    Write-Host @"
NCU Admission Assistant — Task 8 Interactive Answer Audit & Quality Improvement
Usage:
  .\run_task8.ps1                  Run verification stages (1 to 10)
  .\run_task8.ps1 -All             Execute single-command full audit across all 130 questions
  .\run_task8.ps1 -Interactive     Launch interactive terminal audit runner (Q1 onwards)
  .\run_task8.ps1 -Resume          Resume audit from last unfinished question
  .\run_task8.ps1 -Question <N>    Directly inspect question N (e.g. 37 or Q037)
  .\run_task8.ps1 -Stage <N>       Execute only stage N
  .\run_task8.ps1 -ResumeFrom <N>  Resume batch pipeline from stage N
  .\run_task8.ps1 -Menu            Launch interactive console selection menu
  .\run_task8.ps1 -Help            Display this documentation

Stages:
  1. 01_repository_audit.py
  2. 02_build_question_dataset.py
  3. 03_run_single_question.py
  4. 04_batch_evaluation.py
  5. 05_retrieval_diagnostics.py
  6. 06_chunk_level_analysis.py
  7. 07_root_cause_analysis.py
  8. 08_generate_reports.py
  9. 09_apply_manual_corrections.py
 10. 10_regression_tests.py
"@
    exit 0
}

if ($All) {
    Write-Host "Running single-command full audit across all 130 questions..." -ForegroundColor Cyan
    & $PythonExe "$ProjectRoot\scripts\task8\run_all_audit.py"
    exit $LASTEXITCODE
}

if ($Interactive) {
    Write-Host "Launching Interactive Terminal Answer Audit..." -ForegroundColor Cyan
    & $PythonExe "$ProjectRoot\scripts\task8\interactive_answer_audit.py" --start 1
    exit $LASTEXITCODE
}

if ($Resume) {
    Write-Host "Resuming Interactive Terminal Answer Audit from checkpoint..." -ForegroundColor Cyan
    & $PythonExe "$ProjectRoot\scripts\task8\interactive_answer_audit.py" --resume
    exit $LASTEXITCODE
}

if ($Question -ne "") {
    Write-Host "Inspecting Question $Question..." -ForegroundColor Cyan
    & $PythonExe "$ProjectRoot\scripts\task8\interactive_answer_audit.py" --question $Question
    exit $LASTEXITCODE
}

if ($Menu) {
    Write-Host "Launching Task 8 Interactive Console Menu..." -ForegroundColor Cyan
    & $PythonExe "$ProjectRoot\scripts\task8\run_task8.py"
    exit $LASTEXITCODE
}

$Stages = @(
    @{ Id = 1;  Script = "scripts\task8\01_repository_audit.py"; Title = "Stage 1: Repository & Pipeline Audit" },
    @{ Id = 2;  Script = "scripts\task8\02_build_question_dataset.py"; Title = "Stage 2: Benchmark Dataset Generation" },
    @{ Id = 3;  Script = "scripts\task8\03_run_single_question.py"; Title = "Stage 3: Single Question Traceability Check" },
    @{ Id = 4;  Script = "scripts\task8\04_batch_evaluation.py"; Title = "Stage 4: Automated Batch Evaluation" },
    @{ Id = 5;  Script = "scripts\task8\05_retrieval_diagnostics.py"; Title = "Stage 5: Retrieval & Ranking Diagnostics" },
    @{ Id = 6;  Script = "scripts\task8\06_chunk_level_analysis.py"; Title = "Stage 6: Chunk-Level Failure Analysis" },
    @{ Id = 7;  Script = "scripts\task8\07_root_cause_analysis.py"; Title = "Stage 7: Root Cause Diagnostics Synthesis" },
    @{ Id = 8;  Script = "scripts\task8\08_generate_reports.py"; Title = "Stage 8: Final Report Synthesis" },
    @{ Id = 9;  Script = "scripts\task8\09_apply_manual_corrections.py"; Title = "Stage 9: Guarded Corrections Review" },
    @{ Id = 10; Script = "scripts\task8\10_regression_tests.py"; Title = "Stage 10: Tasks 1–8 Full Regression Suite" }
)

Write-Host "============================================================" -ForegroundColor Cyan
Write-Host " STARTING TASK 8 INTERACTIVE AUDIT & DIAGNOSTIC PIPELINE" -ForegroundColor Cyan
Write-Host " Python Runtime: $PythonExe" -ForegroundColor Cyan
Write-Host " Working Dir:    $ProjectRoot" -ForegroundColor Cyan
Write-Host "============================================================" -ForegroundColor Cyan

$SuccessCount = 0
$FailureCount = 0

foreach ($s in $Stages) {
    if ($Stage -gt 0 -and $s.Id -ne $Stage) { continue }
    if ($s.Id -lt $ResumeFrom) { continue }

    Write-Host "`n>>> Running $($s.Title) ($($s.Script))..." -ForegroundColor Yellow
    $ScriptPath = Join-Path $ProjectRoot $s.Script

    & $PythonExe $ScriptPath
    if ($LASTEXITCODE -eq 0) {
        Write-Host "[PASSED] $($s.Title)" -ForegroundColor Green
        $SuccessCount++
    } else {
        Write-Host "[FAILED] $($s.Title) (Exit code: $LASTEXITCODE)" -ForegroundColor Red
        $FailureCount++
        Write-Host "`nPipeline halted at Stage $($s.Id)." -ForegroundColor Red
        exit $LASTEXITCODE
    }
}

Write-Host "`n============================================================" -ForegroundColor Cyan
Write-Host " TASK 8 PIPELINE EXECUTION SUMMARY" -ForegroundColor Cyan
Write-Host " Stages Passed: $SuccessCount" -ForegroundColor Green
Write-Host " Stages Failed: $FailureCount" -ForegroundColor $(if ($FailureCount -eq 0) { "Green" } else { "Red" })
Write-Host "============================================================" -ForegroundColor Cyan

exit 0
