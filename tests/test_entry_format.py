import asyncio
import importlib.util
import sys
import types
import unittest
from pathlib import Path


def load_bot_module():
    sys.modules.setdefault("feedparser", types.SimpleNamespace(parse=lambda _url: types.SimpleNamespace(entries=[])))
    sys.modules.setdefault("requests", types.SimpleNamespace())
    telegram_module = types.ModuleType("telegram")
    telegram_module.Bot = object
    constants_module = types.ModuleType("telegram.constants")
    constants_module.ParseMode = types.SimpleNamespace(MARKDOWN="Markdown")
    sys.modules["telegram"] = telegram_module
    sys.modules["telegram.constants"] = constants_module

    spec = importlib.util.spec_from_file_location(
        "rss_telegram_under_test",
        Path(__file__).resolve().parents[1] / "rss_telegram.py",
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class EntryFormatTests(unittest.TestCase):
    def test_builds_single_entry_read_on_message(self):
        bot = load_bot_module()
        bot.INCLUDE_DESCRIPTION = True

        message = bot.build_entry_message(
            {
                "title": "Example Case | Singapore Arbitration Case Law",
                "description": "<p>The court refused to revive a stale award challenge.</p>",
                "link": "https://arbitraldigest.com/document/example-case",
            },
        )

        self.assertEqual(
            message,
            "\n".join(
                [
                    "Example Case | Singapore Arbitration Case Law",
                    "",
                    "The court refused to revive a stale award challenge.",
                    "",
                    "[Read on Arbitral Digest](https://arbitraldigest.com/document/example-case)",
                ],
            ),
        )
        self.assertNotIn("New content from", message)
        self.assertNotIn("\n  https://arbitraldigest.com/document/example-case", message)

    def test_sends_entries_individually(self):
        bot = load_bot_module()
        bot.INCLUDE_DESCRIPTION = False
        bot.TELEGRAM_CHAT_ID = "chat"
        sent_messages = []

        async def fake_send(_bot, _chat_id, message):
            sent_messages.append(message)
            return True

        bot.send_telegram_message = fake_send

        async def run():
            await bot.send_grouped_messages(
                object(),
                {
                    "Arbitral Digest": [
                        {
                            "title": "First",
                            "description": "",
                            "link": "https://arbitraldigest.com/document/first",
                        },
                        {
                            "title": "Second",
                            "description": "",
                            "link": "https://arbitraldigest.com/document/second",
                        },
                    ],
                },
            )

        asyncio.run(run())

        self.assertEqual(len(sent_messages), 2)
        self.assertEqual(sent_messages[0], "First\n\n[Read on Arbitral Digest](https://arbitraldigest.com/document/first)")
        self.assertEqual(sent_messages[1], "Second\n\n[Read on Arbitral Digest](https://arbitraldigest.com/document/second)")


if __name__ == "__main__":
    unittest.main()
