"""
app.py — Production Web API Service for NCU Admission Intelligence Assistant.

Exposes REST endpoints:
- GET  /health              -> Health check & subsystem status
- GET  /api/v1/info         -> Supported schools, programmes & endpoint metadata
- GET  /api/v1/metrics      -> Real-time operational metrics & latency statistics
- POST /api/v1/query        -> Stateless grounded admission query
- POST /api/v1/conversation -> Stateful multi-turn dialog turn
- POST /api/v1/session/reset-> Session memory cleanup
- GET  /api/v1/admin/audit  -> Administrative security audit log access (RBAC-protected)
- GET  /                    -> Interactive web UI
"""

import sys
import os
import json
import logging
from datetime import datetime
from pathlib import Path
from flask import Flask, request, jsonify, send_from_directory

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from src.api.service import AdmissionApiService
from src.security import (
    Role,
    get_current_role,
    require_permission,
    rate_limit_middleware,
    validate_input_query,
    check_prompt_injection,
    scrub_sensitive_information,
    apply_security_headers,
    log_security_event,
)

logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
logger = logging.getLogger("task7.api")

STATIC_DIR = PROJECT_ROOT / "src" / "static"

app = Flask(__name__, static_folder=str(STATIC_DIR))
app.config["MAX_CONTENT_LENGTH"] = 100 * 1024  # Max 100 KB payload limit to prevent DoS

service = AdmissionApiService()


@app.before_request
def before_request_security():
    """Applies IP/Key rate limiting on all incoming non-static requests."""
    # Allow static GET requests without rate limit
    if request.path in ["/", "/health"]:
        return None
    limit_res = rate_limit_middleware(request)
    if limit_res:
        log_security_event(
            event_type="RATE_LIMIT_EXCEEDED",
            client_ip=request.remote_addr or "127.0.0.1",
            role=get_current_role(request).value,
            endpoint=request.path,
        )
        return limit_res
    return None


@app.after_request
def after_request_security(response):
    """Injects CSP, HSTS, X-Frame-Options, and CORS headers into all responses."""
    return apply_security_headers(response)


@app.errorhandler(413)
def request_entity_too_large(error):
    log_security_event(
        event_type="PAYLOAD_TOO_LARGE",
        client_ip=request.remote_addr or "127.0.0.1",
        role=get_current_role(request).value,
        endpoint=request.path,
        details={"error": "Payload exceeds 100KB"},
    )
    return jsonify({"error": "Payload Too Large", "message": "Request entity exceeds maximum allowed size of 100KB."}), 413


@app.route("/", methods=["GET"])
def index():
    """Serves the interactive Admissions Assistant web UI."""
    return send_from_directory(str(STATIC_DIR), "index.html")


@app.route("/health", methods=["GET"])
def health():
    """Health check endpoint providing uptime and subsystem status."""
    return jsonify(service.get_health_status())


@app.route("/api/v1/info", methods=["GET"])
def info():
    """Metadata endpoint describing available schools, programmes, and endpoints."""
    return jsonify(service.get_service_info())


@app.route("/api/v1/metrics", methods=["GET"])
def metrics():
    """Operational metrics endpoint reporting latency, request counts, and system throughput."""
    return jsonify(service.get_metrics())


@app.route("/api/v1/query", methods=["POST"])
@require_permission("query")
def query():
    """Stateless grounded query endpoint."""
    data = request.get_json(force=True, silent=True) or {}
    q = data.get("query", "").strip()
    
    valid, err_msg = validate_input_query(q)
    if not valid:
        return jsonify({"error": f"Missing required field: 'query'" if not q else err_msg}), 400

    # Prompt injection check
    if check_prompt_injection(q):
        log_security_event(
            event_type="PROMPT_INJECTION_BLOCKED",
            client_ip=request.remote_addr or "127.0.0.1",
            role=get_current_role(request).value,
            endpoint="/api/v1/query",
            details={"suspicious_query": q[:100]},
        )
        return jsonify({
            "query": q,
            "answer": "I could not find sufficient verified information in the available university documents to answer this question reliably.",
            "category": "SECURITY_DEFENSE",
            "citations": [],
            "conflicts": [],
            "abstained": True,
            "abstention_reason": "Adversarial prompt injection or system directive override detected.",
            "grounding_score": 0.0,
            "latency_ms": 0.5,
            "model_used": "security-gateway",
            "provider_used": "security-middleware",
        })

    programme = data.get("programme")
    raw_top_k = data.get("top_k", 5)
    try:
        top_k = max(1, min(20, int(raw_top_k)))
    except (TypeError, ValueError):
        return jsonify({"error": "Invalid 'top_k' parameter; must be an integer between 1 and 20."}), 400
    retrieval_mode = data.get("retrieval_mode", "hybrid")
    if retrieval_mode not in ("hybrid", "dense", "sparse"):
        return jsonify({"error": "Invalid 'retrieval_mode'; expected 'hybrid', 'dense', or 'sparse'."}), 400

    result = service.handle_query(
        query=q,
        programme=programme,
        top_k=top_k,
        retrieval_mode=retrieval_mode,
    )
    # Scrub any accidental internal paths or tokens from the output text
    result["answer"] = scrub_sensitive_information(result["answer"])
    return jsonify(result)


@app.route("/api/v1/conversation", methods=["POST"])
@require_permission("conversation")
def conversation():
    """Stateful multi-turn conversation endpoint."""
    data = request.get_json(force=True, silent=True) or {}
    session_id = data.get("session_id", "").strip()
    message = data.get("message", "").strip()

    if not session_id:
        return jsonify({"error": "Missing required field: 'session_id'"}), 400
    
    valid, err_msg = validate_input_query(message)
    if not valid:
        return jsonify({"error": f"Missing required field: 'message'" if not message else err_msg}), 400

    if check_prompt_injection(message):
        log_security_event(
            event_type="PROMPT_INJECTION_BLOCKED",
            client_ip=request.remote_addr or "127.0.0.1",
            role=get_current_role(request).value,
            endpoint="/api/v1/conversation",
            details={"session_id": session_id, "suspicious_message": message[:100]},
        )
        return jsonify({
            "session_id": session_id,
            "query": message,
            "answer": "I could not find sufficient verified information in the available university documents to answer this question reliably.",
            "category": "SECURITY_DEFENSE",
            "citations": [],
            "conflicts": [],
            "abstained": True,
            "abstention_reason": "Adversarial prompt injection or system directive override detected.",
            "grounding_score": 0.0,
            "latency_ms": 0.5,
            "model_used": "security-gateway",
            "provider_used": "security-middleware",
            "active_programme": None,
            "turn_count": 0,
        })

    programme = data.get("programme")

    result = service.handle_conversation(
        session_id=session_id,
        message=message,
        programme=programme,
    )
    result["answer"] = scrub_sensitive_information(result["answer"])
    return jsonify(result)


@app.route("/api/v1/session/reset", methods=["POST"])
@require_permission("session_reset")
def session_reset():
    """Resets the conversation history for a given session."""
    data = request.get_json(force=True, silent=True) or {}
    session_id = data.get("session_id", "").strip()
    if not session_id:
        return jsonify({"error": "Missing required field: 'session_id'"}), 400

    success = service.reset_session(session_id)
    return jsonify({
        "status": "RESET_SUCCESS" if success else "SESSION_NOT_FOUND",
        "session_id": session_id,
    })


@app.route("/api/v1/admin/audit", methods=["GET"])
@require_permission("admin_audit")
def admin_audit():
    """Administrative security audit log endpoint (requires ADMINISTRATOR role)."""
    audit_file = PROJECT_ROOT / "reports" / "task7" / "security_audit.jsonl"
    logs = []
    if audit_file.exists():
        with open(audit_file, "r", encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    try:
                        logs.append(json.loads(line))
                    except Exception:
                        pass
    return jsonify({
        "total_security_events": len(logs),
        "events": logs[-50:],  # return latest 50 events
    })




@app.route("/api/v1/auth/whoami", methods=["GET"])
def auth_whoami():
    """Returns the resolved RBAC role for the caller's X-API-Key or Bearer token."""
    role = get_current_role(request)
    return jsonify({
        "role": role.value.upper(),
        "authenticated": role != Role.APPLICANT,
    })


@app.route("/api/v1/programmes", methods=["GET"])
def programmes():
    """Provides structured catalogue of academic programmes, fees, and eligibility
    aligned with the four approved 2026-27 admission policy documents."""
    programmes_list = [
        {
            "id": "btech-cse",
            "name": "BTech Computer Science & Engineering",
            "school": "School of Engineering and Technology (SOET)",
            "degree_level": "UG",
            "duration_years": 4,
            "annual_fee_inr": 327500,
            "fee_breakdown": {
                "tuition_fee": 262000,
                "development_fee": 65500,
                "total_annual_fee": 327500,
                "caution_deposit": 10000,
                "source": "SOET Admission Policy Table 15.1 & Section 15.2"
            },
            "historical_fees": [],
            "eligibility_summary": "Minimum 50% aggregate marks in 10+2 with Physics, Mathematics, and Chemistry/CS.",
            "accepted_exams": ["JEE Main", "CUET-UG", "NCU Entrance Test"],
            "intake": "400 seats (SOET Admission Policy Table 2.1)",
            "has_conflict": False,
        },
        {
            "id": "btech-ece",
            "name": "BTech Electronics & Communication Engineering",
            "school": "School of Engineering and Technology (SOET)",
            "degree_level": "UG",
            "duration_years": 4,
            "annual_fee_inr": 412000,
            "fee_breakdown": {
                "tuition_fee": 329600,
                "development_fee": 82400,
                "total_annual_fee": 412000,
                "caution_deposit": 10000,
                "source": "SOET Admission Policy Table 15.1 & Section 15.2"
            },
            "historical_fees": [],
            "eligibility_summary": "Minimum 50% in 10+2 with PCM subjects from recognized board.",
            "accepted_exams": ["JEE Main", "CUET-UG", "NCU Entrance Test"],
            "intake": "30 seats (SOET Admission Policy Table 2.1)",
            "has_conflict": False,
        },
        {
            "id": "bba-llb",
            "name": "BBA-LL.B (Hons) Integrated Law",
            "school": "School of Law (SOL)",
            "degree_level": "Integrated",
            "duration_years": 5,
            "annual_fee_inr": 213000,
            "fee_breakdown": {
                "tuition_fee": 170400,
                "development_fee": 42600,
                "total_annual_fee": 213000,
                "caution_deposit": 10000,
                "source": "SOL Admission Policy Table 14.1 & Section 14.2"
            },
            "historical_fees": [],
            "eligibility_summary": "10+2 examination in any stream with minimum 50% aggregate marks.",
            "accepted_exams": ["CLAT", "LSAT-India", "CUET-UG", "AILET"],
            "intake": "100 seats (SOL Admission Policy Table 2.1)",
            "has_conflict": False,
        },
        {
            "id": "mba",
            "name": "Master of Business Administration (MBA)",
            "school": "School of Business (SOB)",
            "degree_level": "PG",
            "duration_years": 2,
            "annual_fee_inr": 464000,
            "fee_breakdown": {
                "tuition_fee": 371200,
                "development_fee": 92800,
                "total_annual_fee": 464000,
                "caution_deposit": 10000,
                "source": "SOB Admission Policy Table 14.1 & Section 14.2"
            },
            "historical_fees": [],
            "eligibility_summary": "Bachelor degree in any discipline with minimum 50% aggregate marks.",
            "accepted_exams": ["CAT", "MAT", "XAT", "GMAT", "CMAT", "NMAT", "CUET-PG"],
            "intake": "120 seats (SOB Admission Policy Table 2.1)",
            "has_conflict": False,
        },
        {
            "id": "bca",
            "name": "Bachelor of Computer Applications (BCA)",
            "school": "School of Engineering and Technology (SOET)",
            "degree_level": "UG",
            "duration_years": 3,
            "annual_fee_inr": 165000,
            "fee_breakdown": {
                "tuition_fee": 132000,
                "development_fee": 33000,
                "total_annual_fee": 165000,
                "caution_deposit": 10000,
                "source": "SOET Admission Policy Table 15.1"
            },
            "historical_fees": [],
            "eligibility_summary": "10+2 examination with minimum 50% marks having English and Mathematics.",
            "accepted_exams": ["CUET-UG", "Merit-Based (10+2)"],
            "intake": "60 seats (SOET Admission Policy Table 2.3)",
            "has_conflict": False,
        },
        {
            "id": "bba",
            "name": "Bachelor of Business Administration (BBA)",
            "school": "School of Management and Liberal Studies (SOM)",
            "degree_level": "UG",
            "duration_years": 3,
            "annual_fee_inr": 241000,
            "historical_fees": [],
            "eligibility_summary": "10+2 in any stream with minimum 50% aggregate marks.",
            "accepted_exams": ["CUET-UG", "Merit-Based"],
            "intake": "60 seats General / 120 Total (SOM Admission Policy Table 2.1)",
            "has_conflict": False,
        },
        {
            "id": "ba-psychology",
            "name": "BA (Hons) Psychology",
            "school": "School of Management and Liberal Studies (SOM)",
            "degree_level": "UG",
            "duration_years": 3,
            "annual_fee_inr": 125000,
            "historical_fees": [],
            "eligibility_summary": "10+2 in any stream from recognized board with 50% marks.",
            "accepted_exams": ["CUET-UG", "Merit-Based"],
            "intake": "20 seats (SOM Admission Policy Table 2.1)",
            "has_conflict": False,
        },
        {
            "id": "mtech-cse",
            "name": "MTech Computer Science & Engineering",
            "school": "School of Engineering and Technology (SOET)",
            "degree_level": "PG",
            "duration_years": 2,
            "annual_fee_inr": 190500,
            "historical_fees": [],
            "eligibility_summary": "BTech/BE in CSE/IT or MCA/MSc CS with minimum 55% marks.",
            "accepted_exams": ["GATE", "CUET-PG", "NCU Entrance Test"],
            "intake": "20 seats (SOET Admission Policy Table 2.2)",
            "has_conflict": False,
        },
    ]

    return jsonify({"total": len(programmes_list), "programmes": programmes_list})


@app.route("/api/v1/conflicts", methods=["GET"])
def conflicts():
    """Provides transparent institutional conflict register.
    All data is exclusively sourced from the 4 official approved admission policies (0 active conflicts)."""
    return jsonify({"total_conflicts": 0, "conflicts": []})


@app.route("/api/v1/feedback", methods=["POST"])
def feedback():
    """Records user query satisfaction feedback for continuous model and retrieval evaluation."""
    data = request.get_json(force=True, silent=True) or {}
    feedback_file = PROJECT_ROOT / "reports" / "task7_5" / "user_feedback.jsonl"
    feedback_file.parent.mkdir(parents=True, exist_ok=True)
    entry = {
        "timestamp": datetime.now().isoformat(),
        "query": data.get("query", ""),
        "answer": data.get("answer", "")[:200],
        "rating": data.get("rating", "neutral"),
        "comment": data.get("comment", ""),
        "client_ip": request.remote_addr or "127.0.0.1",
    }
    with open(feedback_file, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry) + "\n")
    return jsonify({"status": "FEEDBACK_LOGGED", "timestamp": entry["timestamp"]})


@app.route("/classic", methods=["GET"])
def classic_ui():
    """Serves the original Task 6 & 7 single-file interactive admissions interface."""
    return send_from_directory(str(STATIC_DIR), "index_classic.html")


@app.route("/<path:path>", methods=["GET"])
def spa_fallback(path):
    """Serves compiled static assets or falls back to SPA index.html for client-side routing."""
    target_path = STATIC_DIR / path
    if target_path.exists() and target_path.is_file():
        return send_from_directory(str(STATIC_DIR), path)
    return send_from_directory(str(STATIC_DIR), "index.html")


def create_app():
    return app


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8000))
    host = os.environ.get("HOST", "127.0.0.1")
    logger.info(f"Starting NCU Admission Assistant Production API Server on http://{host}:{port}")
    app.run(host=host, port=port, debug=False)
