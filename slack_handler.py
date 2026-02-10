import logging
from datetime import datetime

from slack_bolt import App
from slack_bolt.adapter.socket_mode import SocketModeHandler

from config import Config
from content_analyzer import ContentAnalyzer, AnalysisResult

# Set up minimal incident logging
incident_logger = logging.getLogger("incidents")
incident_logger.setLevel(logging.INFO)
file_handler = logging.FileHandler(Config.LOG_FILE)
file_handler.setFormatter(
    logging.Formatter("%(asctime)s - %(message)s", datefmt="%Y-%m-%d %H:%M:%S")
)
incident_logger.addHandler(file_handler)


DM_TEMPLATE = """Hi there! 👋

I'm the HR assistant bot. I noticed a message you posted in #{channel} that might unintentionally come across as {severity_text}.

**Why this matters:** {reason}

**A friendly suggestion:** {suggestion}

This is just a gentle, private heads-up to help maintain a welcoming environment for everyone. No one else has been notified, and this message is just between us.

We all say things sometimes that don't land the way we intended - it happens! If you have any questions or think this feedback missed the mark, feel free to reach out to HR directly.

Thanks for helping keep our workplace inclusive! 🙌"""


SEVERITY_TEXT = {
    "low": "slightly insensitive",
    "medium": "potentially hurtful",
    "high": "inappropriate",
}


class SlackHandler:
    def __init__(self):
        self.app = App(token=Config.SLACK_BOT_TOKEN)
        self.analyzer = ContentAnalyzer()
        self.channel_id_cache = {}

        self._register_handlers()

    def _register_handlers(self):
        """Register Slack event handlers."""

        @self.app.event("message")
        def handle_message(event, client, logger):
            self._process_message(event, client, logger)

    def _get_channel_name(self, client, channel_id: str) -> str:
        """Get channel name from ID, using cache."""
        if channel_id not in self.channel_id_cache:
            try:
                result = client.conversations_info(channel=channel_id)
                self.channel_id_cache[channel_id] = result["channel"]["name"]
            except Exception:
                self.channel_id_cache[channel_id] = "unknown"

        return self.channel_id_cache[channel_id]

    def _process_message(self, event, client, logger):
        """Process an incoming message event."""
        # Ignore bot messages and message edits/deletions
        if event.get("bot_id") or event.get("subtype"):
            return

        channel_id = event.get("channel")
        user_id = event.get("user")
        message_text = event.get("text", "")

        if not channel_id or not user_id or not message_text:
            return

        # Check if this channel is monitored
        channel_name = self._get_channel_name(client, channel_id)
        print(f"📨 Message in #{channel_name}: {message_text[:50]}...")

        if channel_name not in Config.MONITORED_CHANNELS:
            print(f"   ⏭️  Skipping - channel not monitored")
            return

        # Analyze the message
        print(f"   🔍 Analyzing message...")
        result = self.analyzer.analyze(message_text)
        print(f"   📊 Result: flagged={result.flagged}, severity={result.severity}")

        if result.flagged:
            print(f"   📤 Sending DM to user...")
            self._send_dm(client, user_id, channel_name, result)
            self._log_incident(user_id, channel_name, result.severity)
            print(f"   ✅ DM sent!")
        else:
            print(f"   ✅ Message OK - no action needed")

    def _send_dm(
        self, client, user_id: str, channel_name: str, result: AnalysisResult
    ):
        """Send a private DM to the user with feedback."""
        try:
            # Open a DM channel with the user
            dm_response = client.conversations_open(users=[user_id])
            dm_channel = dm_response["channel"]["id"]

            # Format and send the message
            message = DM_TEMPLATE.format(
                channel=channel_name,
                severity_text=SEVERITY_TEXT.get(result.severity, "potentially inappropriate"),
                reason=result.reason,
                suggestion=result.suggestion,
            )

            client.chat_postMessage(channel=dm_channel, text=message)

        except Exception as e:
            logging.error(f"Failed to send DM to user {user_id}: {e}")

    def _log_incident(self, user_id: str, channel_name: str, severity: str):
        """Log incident with minimal information (no message content)."""
        incident_logger.info(
            f"user={user_id} | channel={channel_name} | severity={severity}"
        )

    def start(self):
        """Start the bot using Socket Mode."""
        handler = SocketModeHandler(self.app, Config.SLACK_APP_TOKEN)
        print("⚡ HR Bot is running!")
        print(f"📡 Monitoring channels: {', '.join(Config.MONITORED_CHANNELS)}")
        handler.start()
