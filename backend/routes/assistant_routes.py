"""RetailMind AI Conversational NL-to-SQL Assistant routes."""
from __future__ import annotations

from flask import Blueprint, g, jsonify, request
from backend.auth import require_auth
from backend.config import Config
from backend.db import execute, query_all
from backend.gemini_service import answer_question
from backend.sql_guard import SQLValidationError

bp = Blueprint("assistant", __name__, url_prefix="/api/assistant")

SUGGESTED_QUESTIONS = [
    "Which products generated the highest revenue?",
    "Which products are likely to go out of stock next week?",
    "Which customers have not purchased recently?",
    "Show monthly sales by category.",
    "Which store performed best this month?",
    "Show top product bundles discovered by Market Basket mining.",
    "Which products have the highest return count?",
    "Summarize customer segments and churn risk.",
]


@bp.get("/meta")
@require_auth
def meta():
    history = query_all(
        """SELECT conv_id, question, generated_sql, engine_mode, explanation,
                  row_count, execution_ms, chart_type, status, created_at
           FROM ai_conversations ORDER BY conv_id DESC LIMIT 20"""
    )
    return jsonify({
        "gemini_configured": Config.gemini_configured(),
        "gemini_model": Config.GEMINI_MODEL,
        "suggested_questions": SUGGESTED_QUESTIONS,
        "history": history,
    })


@bp.post("/ask")
@require_auth
def ask():
    body = request.get_json(silent=True) or {}
    question = (body.get("question") or "").strip()
    if not question:
        return jsonify({"error": "Please enter a question for RetailMind AI."}), 400
    try:
        result = answer_question(question)
        execute(
            """INSERT INTO ai_conversations
               (user_id, question, generated_sql, engine_mode, explanation, row_count, execution_ms, chart_type, status)
               VALUES (%s,%s,%s,%s,%s,%s,%s,%s,'success')""",
            (
                g.current_user["user_id"], question, result["sql"],
                result["engine_mode"], result["explanation"],
                result["row_count"], result["execution_ms"], result["chart_type"],
            ),
        )
        return jsonify(result)
    except SQLValidationError as exc:
        execute(
            "INSERT INTO ai_conversations (user_id, question, engine_mode, explanation, status) VALUES (%s,%s,'sql-guard',%s,'blocked')",
            (g.current_user["user_id"], question, str(exc)),
        )
        return jsonify({"error": f"SQL Security Guard blocked query: {exc}"}), 400
    except Exception as exc:
        return jsonify({"error": f"Could not execute assistant query: {exc}"}), 500


@bp.delete("/history")
@require_auth
def clear_history():
    execute("DELETE FROM ai_conversations WHERE user_id = %s", (g.current_user["user_id"],))
    return jsonify({"message": "Conversation history cleared."})
