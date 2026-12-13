"""AMIR GUARD - Rubika update-reception diagnostic.

This version only observes incoming updates. It does not delete messages,
warn users, or change group permissions.
"""

import asyncio
import os
import time

from rubka.asynco import Robot


def describe_update(update: dict) -> None:
    """Print safe metadata about an update without exposing message text."""
    update_type = update.get("type", "UNKNOWN")
    payload = (
        update.get("new_message")
        or update.get("updated_message")
        or update.get("inline_message")
        or {}
    )

    chat_id = update.get("chat_id") or payload.get("chat_id")
    chat_id_text = str(chat_id) if chat_id is not None else ""
    chat_prefix = chat_id_text[:1] if chat_id_text else "?"

    message_id = payload.get("message_id")
    raw_time = payload.get("time")
    age_text = "unknown"

    try:
        timestamp = float(raw_time)
        if timestamp > 10_000_000_000:
            timestamp /= 1000
        age_text = f"{max(0, time.time() - timestamp):.1f}s"
    except (TypeError, ValueError):
        pass

    print(
        "[RAW UPDATE]"
        f" type={update_type}"
        f" chat_prefix={chat_prefix}"
        f" message_id_present={bool(message_id)}"
        f" age={age_text}"
        f" payload_keys={sorted(payload.keys())}"
    )


async def main() -> None:
    token = os.getenv("RUBIKA_BOT_TOKEN", "").strip()

    if not token:
        token = input("توکن ربات روبیکا را وارد کن: ").strip()

    if not token:
        print("توکن وارد نشده؛ برنامه متوقف شد.")
        return

    bot = Robot(token=token)

    # Log updates before the library filters or dispatches them.
    original_fetch_updates = bot._fetch_updates

    async def traced_fetch_updates(update_limit: int):
        updates = await original_fetch_updates(update_limit)

        for update in updates:
            if isinstance(update, dict):
                describe_update(update)

        return updates

    bot._fetch_updates = traced_fetch_updates

    @bot.on_message_group()
    async def group_message(bot: Robot, message):
        print(
            "[GROUP HANDLER OK]"
            f" chat_prefix={str(message.chat_id)[:1]}"
            f" message_id_present={bool(message.message_id)}"
            f" text_present={bool(message.text)}"
        )

    print("AMIR GUARD diagnostic mode is starting.")
    print("Send a NEW test message in the target group after startup.")
    print("This test does not delete messages or send warnings.")

    try:
        await bot.run(sleep_time=0.5)
    finally:
        await bot.close()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nAMIR GUARD stopped.")
