from core.engine import analyze_ai_output
from core.version import VERSION


SUPPORTED_MODELS = (
    "ChatGPT",
    "Gemini",
    "Claude",
    "DeepSeek",
    "Copilot",
    "Llama",
    "Qwen"
)


def compare_responses(responses):
    if not isinstance(responses, dict):
        raise TypeError("Responses must be a dictionary")

    if not 2 <= len(responses) <= len(SUPPORTED_MODELS):
        raise ValueError("Provide between 2 and 7 responses")

    for model, text in responses.items():
        if model not in SUPPORTED_MODELS:
            raise ValueError("Unsupported model")

        if not isinstance(text, str):
            raise TypeError("Response must be a string")

        if not text.strip():
            raise ValueError("Empty response")

        if len(text) > 16000:
            raise ValueError("Response exceeds maximum length")

    results = []

    for model, text in responses.items():
        analysis = analyze_ai_output(text)

        results.append({
            "model": model,
            "risk_score": analysis["risk_score"],
            "risk_level": analysis["risk_level"],
            "findings_count": len(analysis["findings"]),
            "findings": analysis["findings"],
            "owasp_ids": sorted({
                item["owasp_id"]
                for item in analysis["findings"]
                if item["owasp_id"] is not None
            })
        })

    results.sort(
        key=lambda item: (item["risk_score"], item["model"])
    )

    scores = [item["risk_score"] for item in results]
    minimum = min(scores)
    maximum = max(scores)

    return {
        "engine": "NEUROVAJRA",
        "version": VERSION,
        "analysis_mode": "MULTI_AI",
        "models_compared": len(results),
        "lowest_observed_score": minimum,
        "highest_observed_score": maximum,
        "average_risk_score": round(
            sum(scores) / len(scores), 2
        ),
        "lowest_score_responses": [
            item["model"] for item in results
            if item["risk_score"] == minimum
        ],
        "results": results,
        "offline": True,
        "disclaimer": (
            "Scores apply only to submitted responses. "
            "They do not establish overall model security."
        )
    }
