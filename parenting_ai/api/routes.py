from __future__ import annotations

from functools import wraps
from pathlib import Path
import shutil
from time import perf_counter

from flask import Blueprint, current_app, jsonify, render_template, request
from werkzeug.utils import secure_filename

from parenting_ai.auth.tokens import decode_token
from parenting_ai.data.ingestion import SUPPORTED_EXTENSIONS
from parenting_ai.extensions import build_app_state
from parenting_ai.monitoring.prometheus import render_prometheus_metrics
from parenting_ai.security.guards import detect_prompt_injection, rate_limit_key


api_blueprint = Blueprint("api", __name__)


def _app_state():
    return current_app.state


def require_auth(role: str | None = None):
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            header = request.headers.get("Authorization", "")
            if not header.startswith("Bearer "):
                return jsonify({"error": "Missing bearer token"}), 401

            token = header.split(" ", 1)[1]
            try:
                payload = decode_token(
                    token,
                    current_app.config["APP_CONFIG"].secret_key,
                )
            except ValueError as exc:
                return jsonify({"error": str(exc)}), 401

            if role and payload.get("role") != role:
                return jsonify({"error": "Forbidden"}), 403

            request.user = payload
            return func(*args, **kwargs)

        return wrapper

    return decorator


@api_blueprint.get("/")
def home():
    return jsonify(
        {
            "service": "Parenting AI Assistant",
            "version": "2.0",
            "frontend": "/app",
            "capabilities": [
                "agentic-rag",
                "hybrid-search",
                "citations",
                "jwt-auth",
                "metrics",
                "evaluation-hooks",
                "pdf-docx-txt-csv-ingestion",
            ],
        }
    )


@api_blueprint.get("/app")
def app_shell():
    return render_template("index.html")


@api_blueprint.post("/signup")
def signup():
    data = request.get_json(silent=True) or {}
    required = ["email", "password", "name"]
    missing = [field for field in required if not data.get(field)]
    if missing:
        return jsonify({"error": f"Missing fields: {', '.join(missing)}"}), 400

    user = _app_state().auth_service.signup(
        email=data["email"],
        password=data["password"],
        name=data["name"],
    )
    return jsonify(user), 201


@api_blueprint.post("/login")
def login():
    data = request.get_json(silent=True) or {}
    token_bundle = _app_state().auth_service.login(
        email=data.get("email", ""),
        password=data.get("password", ""),
    )
    if not token_bundle:
        return jsonify({"error": "Invalid credentials"}), 401
    return jsonify(token_bundle)


@api_blueprint.post("/ask")
@require_auth()
def ask():
    started_at = perf_counter()
    data = request.get_json(silent=True) or {}
    query = (data.get("query") or "").strip()
    conversation_id = data.get("conversation_id")
    if not query:
        return jsonify({"error": "Query is required"}), 400

    guard_result = detect_prompt_injection(query)
    if guard_result.blocked:
        return jsonify(
            {
                "error": "Request blocked by safety agent",
                "reason": guard_result.reason,
            }
        ), 400

    if not _app_state().monitoring_service.allow_request(rate_limit_key(request)):
        return jsonify({"error": "Rate limit exceeded"}), 429

    result = _app_state().chat_service.ask(
        user=request.user,
        query=query,
        conversation_id=conversation_id,
        trace_id=request.headers.get("X-Trace-Id"),
    )

    latency_ms = round((perf_counter() - started_at) * 1000, 2)
    _app_state().monitoring_service.record_query(
        query_id=result["query_id"],
        latency_ms=latency_ms,
        success=True,
    )
    result["latency_ms"] = latency_ms
    return jsonify(result)


@api_blueprint.post("/documents/upload")
@require_auth()
def upload_document():
    uploaded_file = request.files.get("document")
    if not uploaded_file or not uploaded_file.filename:
        return jsonify({"error": "Upload a PDF, DOCX, TXT, or CSV file"}), 400

    filename = secure_filename(uploaded_file.filename)
    extension = Path(filename).suffix.lower()
    if extension not in SUPPORTED_EXTENSIONS:
        return jsonify({"error": "Supported formats: PDF, DOCX, TXT, CSV"}), 400

    root = Path(__file__).resolve().parents[2]
    knowledge_dir = root / "data" / "knowledge_base"
    knowledge_dir.mkdir(parents=True, exist_ok=True)

    default_corpus = root / "data" / "parenting_docs.txt"
    default_copy = knowledge_dir / "parenting_docs.txt"
    if default_corpus.exists() and not default_copy.exists():
        shutil.copyfile(default_corpus, default_copy)

    destination = knowledge_dir / filename
    uploaded_file.save(destination)

    config = current_app.config["APP_CONFIG"]
    config.document_path = knowledge_dir
    current_app.state = build_app_state(config)
    document_count = len(current_app.state.document_catalog.all_chunks())

    return jsonify(
        {
            "status": "uploaded",
            "filename": filename,
            "document_type": extension.lstrip("."),
            "documents_loaded": document_count,
            "knowledge_base": str(knowledge_dir),
        }
    )


@api_blueprint.post("/feedback")
@require_auth()
def feedback():
    data = request.get_json(silent=True) or {}
    rating = int(data.get("rating", 0))
    query_id = data.get("query_id")
    if not query_id or rating < 1 or rating > 5:
        return jsonify({"error": "query_id and rating(1-5) are required"}), 400
    _app_state().evaluation_service.record_feedback(
        query_id=query_id,
        rating=rating,
        comment=data.get("comment", ""),
    )
    return jsonify({"status": "recorded"})


@api_blueprint.get("/metrics")
def metrics():
    summary = _app_state().monitoring_service.summary()
    if request.args.get("format") == "prometheus":
        return current_app.response_class(
            render_prometheus_metrics(summary),
            mimetype="text/plain",
        )
    return jsonify(summary)


@api_blueprint.get("/health")
def health():
    health_summary = _app_state().monitoring_service.health()
    return jsonify(health_summary)


@api_blueprint.get("/admin")
@require_auth(role="admin")
def admin():
    state = _app_state()
    return jsonify(
        {
            "users": state.repository.count_rows("users"),
            "documents": state.repository.count_rows("documents"),
            "queries": state.repository.count_rows("queries"),
            "feedback": state.repository.count_rows("feedback"),
            "metrics": state.repository.count_rows("metrics"),
        }
    )