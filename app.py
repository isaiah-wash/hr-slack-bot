#!/usr/bin/env python3
"""
HR Slack Bot - Monitors channels for inappropriate content and sends
educational DMs to users.
"""

from config import Config
from slack_handler import SlackHandler


def main():
    print("🤖 Starting HR Slack Bot...")

    # Validate configuration
    try:
        Config.validate()
    except ValueError as e:
        print(f"❌ Configuration error: {e}")
        print("\nPlease ensure your .env file contains all required variables.")
        print("See .env.example for the template.")
        return 1

    # Start the bot
    handler = SlackHandler()
    handler.start()

    return 0


if __name__ == "__main__":
    exit(main())
