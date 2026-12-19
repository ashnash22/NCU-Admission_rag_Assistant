# run_task7_5.ps1 — Master Execution Orchestrator for Task 7.5
param (
    [int]$Stage = 0,
    [int]$FromStage = 1
)

$ErrorActionPreference = "Stop"
$PythonExe = "E:\anaconda\python.exe"
$ScriptDir = "E:\Admission\scripts\task7_5"

$Stages = @(
    @{ Id = 1;  Script = "01_frontend_audit.py";                Desc = "Stage 01: Mandatory Frontend Audit & Architecture Decision" },
    @{ Id = 2;  Script = "02_frontend_setup.py";                Desc = "Stage 02: React + TypeScript + Vite Setup & Dependencies" },
    @{ Id = 3;  Script = "03_build_design_system.py";           Desc = "Stage 03: Atomic Design System & Shared Component Library" },
    @{ Id = 4;  Script = "04_build_application_layout.py";      Desc = "Stage 04: Main Layout, Sidebar, TopNav & Router" },
    @{ Id = 5;  Script = "05_build_admission_assistant.py";     Desc = "Stage 05: Production AI Admission Assistant & Citations" },
    @{ Id = 6;  Script = "06_build_programme_explorer.py";      Desc = "Stage 06: Programme Explorer & Comparison Matrix" },
    @{ Id = 7;  Script = "07_build_fees_eligibility.py";         Desc = "Stage 07: Fees, Scholarships & Eligibility Portals" },
    @{ Id = 8;  Script = "08_build_admin_dashboard.py";         Desc = "Stage 08: RBAC Admin Dashboard & Telemetry Monitor" },
    @{ Id = 9;  Script = "09_integrate_backend_apis.py";        Desc = "Stage 09: Backend API Integration & Bundle Deployment" },
    @{ Id = 10; Script = "10_frontend_security_accessibility.py"; Desc = "Stage 10: Security Hardening & WCAG 2.2 AA Audit" },
    @{ Id = 11; Script = "11_frontend_performance_audit.py";    Desc = "Stage 11: Performance Audit, Gzip & Core Web Vitals" },
    @{ Id = 12; Script = "12_frontend_test_suite.py";           Desc = "Stage 12: Frontend Unit & Integration Test Suite" },
    @{ Id = 13; Script = "13_browser_e2e_tests.py";             Desc = "Stage 13: Browser E2E & Multi-Viewport Automation" },
    @{ Id = 14; Script = "14_generate_final_report.py";         Desc = "Stage 14: Comprehensive Final Delivery Documentation" },
    @{ Id = 15; Script = "15_final_verification.py";            Desc = "Stage 15: Final Quality Verification & Certification Marker" }
)

Write-Host "========================================================================" -ForegroundColor Cyan
Write-Host "TASK 7.5 — NCU ADMISSION INTELLIGENCE PORTAL EXECUTION ORCHESTRATOR" -ForegroundColor Cyan
Write-Host "========================================================================" -ForegroundColor Cyan

foreach ($s in $Stages) {
    if ($Stage -gt 0 -and $s.Id -ne $Stage) { continue }
    if ($s.Id -lt $FromStage) { continue }

    Write-Host "`n>>> Running: $($s.Desc) [$($s.Script)]..." -ForegroundColor Yellow
    $scriptPath = Join-Path $ScriptDir $s.Script

    & $PythonExe $scriptPath
    if ($LASTEXITCODE -ne 0) {
        Write-Host "`n[ERROR] $($s.Desc) failed with exit code $LASTEXITCODE. Halting execution." -ForegroundColor Red
        exit $LASTEXITCODE
    }
    Write-Host "[SUCCESS] $($s.Desc) completed successfully.`n" -ForegroundColor Green
}

Write-Host "========================================================================" -ForegroundColor Cyan
Write-Host "TASK 7.5 COMPLETED SUCCESSFULLY: ALL MANDATORY STAGES PASSED." -ForegroundColor Cyan
Write-Host "Marker: E:\Admission\data\production\TASK7_5_COMPLETE.json" -ForegroundColor Green
Write-Host "========================================================================" -ForegroundColor Cyan

