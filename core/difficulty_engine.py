from core.analytics import (
    compute_stats,
    compute_scores,
    load_logs,
    detect_depth_signal,
)

DEPTH_THRESHOLD = 7


def get_current_scores():
    logs = load_logs()

    if not logs:
        return None

    stats = compute_stats(logs)
    scores = compute_scores(stats)

    return scores


def escalate_response(original_response, user_query, mode=None):
    scores = get_current_scores()

    if not scores:
        return original_response

    # Do not interfere with code generation
    if mode == "Code":
        return original_response

    depth_score = scores.get("depth_score", 0)

    user_is_deep = detect_depth_signal(user_query)

    if user_is_deep:
        return original_response

    if depth_score >= DEPTH_THRESHOLD:
        return original_response

    if len(user_query.split()) < 4:
        return original_response

    escalation = (
        "\n\n🧠 Adaptive Challenge:\n"
        "Try approaching this more deeply.\n"
        "- Add mathematical reasoning\n"
        "- Analyze complexity\n"
        "- Discuss limitations and optimizations"
    )

    return original_response + escalation