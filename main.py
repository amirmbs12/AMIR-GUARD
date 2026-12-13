"""AMIR GUARD - safe Rubika update diagnostics.

This stage only observes updates. It does not delete messages, warn users,
or change group permissions.
"""

import asyncio
import os
import time
from typing import Any

try:
    from rubka.asynco import Robot
except ImportError as exc:
    raise SystemExit(
        "کتابخانه Rubka نصب نیست یا درست نصب نشده است. "
        "دستور «pip install -r requirements.txt» را اجرا کن."
    ) from exc


def _get_message_payload(update: dict) -> dict:
    for key in ("new_message", "updated_message", "inline_message"):
        payload = update.get(key)
        if isinstance(payload, dict):
            return payload
    return {}


def describe_update(update: dict) -> None:
    """Print diagnostic fields needed to identify incoming group updates."""
    payload = _get_message_payload(update)
    chat_id = update.get("chat_id") or payload.get("chat_id") or "نامشخص"
    sender_id = (
        payload.get("sender_id")
        or payload.get("author_guid")
        or payload.get("from_id")
        or "نامشخص"
    )
    message_id = payload.get("message_id") or "نامشخص"
    message_text = payload.get("text") or ""

    raw_time = payload.get("time")
    age_text = "نامشخص"
    try:
        timestamp = float(raw_time)
        if timestamp > 10_000_000_000:
            timestamp /= 1000
        age_text = f"{max(0, time.time() - timestamp):.1f} ثانیه"
    except (TypeError, ValueError):
        pass

    print("\n========== RUBIKA UPDATE ==========")
    print(f"نوع آپدیت: {update.get('type', 'نامشخص')}")
    print(f"شناسه گپ: {chat_id}")
    print(f"شناسه فرستنده: {sender_id}")
    print(f"شناسه پیام: {message_id}")
    print(f"سن پیام: {age_text}")
    print(f"متن پیام: {message_text if message_text else '[بدون متن یا پیام رسانه‌ای]'}")
    print("===================================\n")


async def main() -> None:
    token = os.getenv("RUBIKA_BOT_TOKEN", "").strip()
    if not token:
        token = input("توکن ربات روبیکا را وارد کن: ").strip()

    if not token:
        print("توکن وارد نشده؛ برنامه متوقف شد.")
        return

    bot = Robot(token=token, max_msg_age=60)

    # Log the raw updates before Rubka processes them.
    original_fetch_updates = bot._fetch_updates

    async def traced_fetch_updates(update_limit: int):
        updates = await original_fetch_updates(update_limit)
        for update in updates:
            if isinstance(update, dict):
                describe_update(update)
        return updates

    bot._fetch_updates = traced_fetch_updates

    # IMPORTANT: use the general message handler for this diagnostic build.
    # This deliberately bypasses Rubka's is_group filter so we can see whether
    # the update reaches the handler and what Rubka thinks the chat type is.
    @bot.on_message()
    async def any_message(_bot: Robot, message: Any):
        chat_id = getattr(message, "chat_id", "نامشخص")
        sender_id = (
            getattr(message, "sender_id", None)
            or getattr(message, "author_guid", None)
            or "نامشخص"
        )
        message_id = getattr(message, "message_id", "نامشخص")
        is_group = getattr(message, "is_group", "ویژگی موجود نیست")
        is_channel = getattr(message, "is_channel", "ویژگی موجود نیست")
        is_private = getattr(message, "is_private", "ویژگی موجود نیست")
        message_text = getattr(message, "text", "") or ""

        print("\n========== HANDLER RECEIVED ==========")
        print(f"شناسه گپ: {chat_id}")
        print(f"شناسه فرستنده: {sender_id}")
        print(f"شناسه پیام: {message_id}")
        print(f"is_group: {is_group}")
        print(f"is_channel: {is_channel}")
        print(f"is_private: {is_private}")
        print(f"متن پیام: {message_text if message_text else '[بدون متن یا پیام رسانه‌ای]'}")
        print("======================================\n")

    print("AMIR GUARD | تست تشخیصی دریافت پیام")
    print("ربات را در گروه آزمایشی نگه دار و بعد از شروع، یک پیام تازه بفرست.")
    print("این نسخه فقط اطلاعات را چاپ می‌کند؛ هیچ پیامی حذف نمی‌شود و اخطاری نمی‌دهد.")

    try:
        me = await bot.get_me()
        if not isinstance(me, dict) or me.get("status") != "OK":
            print(f"دریافت اطلاعات ربات موفق نبود: {me}")
            return

        print("اتصال اولیه به API روبیکا موفق بود.")
        await bot.run(sleep_time=0.5, update_limit=100)
    except KeyboardInterrupt:
        print("\nربات متوقف شد.")
    except Exception as exc:
        print(f"خطای اجرای ربات: {type(exc).__name__}: {exc}")
    finally:
        await bot.close()


if __name__ == "__main__":
    asyncio.run(main())
