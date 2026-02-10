import os
from dotenv import load_dotenv

load_dotenv()


class Config:
    # Slack credentials
    SLACK_BOT_TOKEN = os.getenv("SLACK_BOT_TOKEN")
    SLACK_APP_TOKEN = os.getenv("SLACK_APP_TOKEN")

    # Anthropic API
    ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY")

    # Channels to monitor (comma-separated in env, parsed to list)
    MONITORED_CHANNELS = [
        ch.strip()
        for ch in os.getenv("MONITORED_CHANNELS", "").split(",")
        if ch.strip()
    ]

    # Logging configuration
    LOG_FILE = os.getenv("LOG_FILE", "hr_bot_incidents.log")

    @classmethod
    def validate(cls):
        """Validate that all required configuration is present."""
        missing = []

        if not cls.SLACK_BOT_TOKEN:
            missing.append("SLACK_BOT_TOKEN")
        if not cls.SLACK_APP_TOKEN:
            missing.append("SLACK_APP_TOKEN")
        if not cls.ANTHROPIC_API_KEY:
            missing.append("ANTHROPIC_API_KEY")
        if not cls.MONITORED_CHANNELS:
            missing.append("MONITORED_CHANNELS")

        if missing:
            raise ValueError(
                f"Missing required environment variables: {', '.join(missing)}"
            )

        return True
