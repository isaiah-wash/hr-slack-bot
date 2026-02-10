import json
from dataclasses import dataclass
from anthropic import Anthropic

from config import Config


@dataclass
class AnalysisResult:
    flagged: bool
    severity: str  # "low", "medium", "high"
    reason: str
    suggestion: str


MODERATION_PROMPT = """You are an HR content moderator for a professional workplace Slack channel.
Analyze the following message for potentially insensitive, inappropriate, or unprofessional content.

Consider the following types of issues:
- Discriminatory language (based on race, gender, age, religion, disability, etc.)
- Microaggressions or exclusionary language
- Sexual harassment or inappropriate comments
- Bullying, hostility, or personal attacks
- Unprofessional language that creates a hostile work environment

Important guidelines:
- Be thoughtful and avoid false positives on casual, friendly workplace banter
- Consider context - something said in jest among friends might still be inappropriate in a professional channel
- Focus on language that could make colleagues feel unwelcome, uncomfortable, or disrespected
- Do NOT flag normal workplace complaints, frustrations, or disagreements expressed professionally

Respond with a JSON object containing:
- "flagged": boolean - true if the message contains problematic content
- "severity": string - "low", "medium", or "high" (only if flagged)
- "reason": string - brief explanation of why this is problematic (only if flagged)
- "suggestion": string - a kind, constructive suggestion for alternative phrasing (only if flagged)

If the message is fine, respond with:
{"flagged": false, "severity": "none", "reason": "", "suggestion": ""}

Message to analyze:
"""


class ContentAnalyzer:
    def __init__(self):
        self.client = Anthropic(api_key=Config.ANTHROPIC_API_KEY)

    def analyze(self, message_text: str) -> AnalysisResult:
        """Analyze a message for inappropriate content using Claude."""
        if not message_text or not message_text.strip():
            return AnalysisResult(
                flagged=False, severity="none", reason="", suggestion=""
            )

        response = self.client.messages.create(
            model="claude-sonnet-4-20250514",
            max_tokens=500,
            messages=[
                {"role": "user", "content": f"{MODERATION_PROMPT}\n\n{message_text}"}
            ],
        )

        try:
            result_text = response.content[0].text
            result = json.loads(result_text)

            return AnalysisResult(
                flagged=result.get("flagged", False),
                severity=result.get("severity", "none"),
                reason=result.get("reason", ""),
                suggestion=result.get("suggestion", ""),
            )
        except (json.JSONDecodeError, IndexError, KeyError):
            # If parsing fails, assume the message is fine
            return AnalysisResult(
                flagged=False, severity="none", reason="", suggestion=""
            )
