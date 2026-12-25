"""Minimal Telegram Bot API transport. Avoid logging URLs, messages and tokens."""
import json
import time
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
from http.client import HTTPException

from .bot import COMMANDS, process


class APIError(Exception):
    def __init__(self, status, wait=0):
        self.status = status
        self.wait = wait


def request(token, method, **params):
    url = f"https://api.telegram.org/bot{token}/{method}"
    req = Request(url, json.dumps(params).encode(), {"Content-Type": "application/json"})
    try:
        with urlopen(req, timeout=45) as response:
            data = json.load(response)
    except HTTPError as exc:
        try:
            data = json.load(exc)
        except (ValueError, OSError, HTTPException):
            raise APIError(exc.code) from None
    except (URLError, OSError, ValueError, HTTPException):
        raise APIError(0) from None
    if not data.get("ok"):
        raise APIError(data.get("error_code", 0), data.get("parameters", {}).get("retry_after", 0))
    return data["result"]


def poll(token, store, pairs, allowed):
    offset = None
    bot_id = None
    delay = 1
    while True:
        try:
            if bot_id is None:
                identity = request(token, "getMe")
                request(token, "setMyCommands", commands=[
                    {"command": name, "description": desc} for name, desc in COMMANDS.items()
                ])
                bot_id = identity["id"]
                print("Telegram connected • @" + identity["username"], flush=True)
            params = {"timeout": 30, "allowed_updates": ["message", "callback_query"]}
            if offset is not None:
                params["offset"] = offset
            updates = request(token, "getUpdates", **params)
            delay = 1
            for update in updates:
                reply = process(store, pairs, bot_id, update, allowed)
                offset = update["update_id"] + 1
                if "callback_query" in update:
                    try:
                        request(token, "answerCallbackQuery", callback_query_id=update["callback_query"]["id"])
                    except APIError:
                        pass
                if reply:
                    try:
                        request(token, "sendMessage", **reply)
                    except APIError as err:
                        if err.status == 429:
                            time.sleep(max(1, err.wait))
                            request(token, "sendMessage", **reply)
                        else:
                            print("Reply failed. Check /list before retrying.", flush=True)
        except APIError as err:
            if err.status in (401, 404, 409):
                raise SystemExit("Check the bot token, active webhook and other polling processes.") from None
            print("Telegram unavailable. Retrying…", flush=True)
            time.sleep(max(delay, err.wait))
            delay = min(delay * 2, 60)
