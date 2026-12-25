import argparse
import getpass
import os
import re
from pathlib import Path

from .bot import Dialogue
from .console import Pairing, serve
from .ledger import Ledger
from .telegram import poll


def terminal(store, pairs):
    print("Offline • Temporary ledger • /pair for dashboard • /quit to exit")
    line = "/start"
    while line != "/quit":
        with store.transaction(1) as account:
            reply = Dialogue(account, pairs).handle(line)
        print(reply["text"])
        for row in reply["reply_markup"]["inline_keyboard"]:
            print("  ".join(b["callback_data"] for b in row))
        line = input("tallyflux > ").strip()


def main():
    parser = argparse.ArgumentParser(description="TallyFlux • Trueaminm")
    parser.add_argument("mode", choices=["demo", "run"])
    parser.add_argument("--port", type=int, default=8791)
    parser.add_argument("--allow", type=int, nargs="+", help="Telegram user IDs")
    args = parser.parse_args()
    if not 0 <= args.port <= 65535:
        parser.error("Invalid port")
    path = ":memory:"
    if args.mode == "run":
        token = os.getenv("BOT_TOKEN") or getpass.getpass("BotFather token (hidden): ").strip()
        if not re.fullmatch(r"[0-9]+:[a-zA-Z0-9_-]+", token):
            parser.error("Invalid token format")
        directory = Path(__file__).resolve().parent.parent / "data"
        directory.mkdir(mode=0o700, exist_ok=True)
        path = directory / "ledger.sqlite3"
        if not args.allow:
            print("All private chats enabled. Use --allow ID to restrict access.")
    store, pairs = Ledger(path), Pairing()
    try:
        server = serve(store, pairs, args.port)
    except OSError:
        raise SystemExit("Could not start dashboard. Try --port 8792.") from None
    print(f"TallyFlux • Trueaminm • http://127.0.0.1:{server.server_port}", flush=True)
    try:
        if args.mode == "demo":
            terminal(store, pairs)
        else:
            poll(token, store, pairs, args.allow)
    except (KeyboardInterrupt, EOFError):
        print("\nStopped.")
    finally:
        server.shutdown()
        server.server_close()


if __name__ == "__main__":
    main()
