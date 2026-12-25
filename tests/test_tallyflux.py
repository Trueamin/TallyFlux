import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from tallyflux.bot import process
from tallyflux.console import Pairing, serve
from tallyflux.ledger import Ledger, amount, today
from tallyflux.telegram import APIError, poll

MONTH = today()[:7]
ENTRY = dict(op="add", kind="expense", date="2024-02-29", category="food", amount=400)


class Tests(unittest.TestCase):
    def setUp(self):
        self.store, self.pairs = Ledger(), Pairing()
        self.addCleanup(self.store.db.close)
        self.sequence = 0

    def send(self, text, owner=7, chat="private", callback=False):
        self.sequence += 1
        message = {"chat": {"type": chat, "id": owner}, "from": {"id": owner}, "text": text}
        update = {"update_id": self.sequence, "message": message}
        if callback:
            update = {"update_id": self.sequence, "callback_query": {
                "message": message, "from": message["from"], "data": text}}
        return process(self.store, self.pairs, 3, update)

    def test_digits(self):
        self.assertEqual(amount("۱٬۲۳۴٬۵۶۷"), 1234567)
        self.assertEqual(amount("٤٥٦"), 456)
        for bad in ["1,25", "", "2.5", "-1", "0", "1e10", None, True, 10**12]:
            with self.assertRaises(ValueError):
                amount(bad)

    def test_validation(self):
        with self.store.transaction(1) as account:
            for field, value in [("date", "2024-02-30"), ("date", "20240229"), ("category", "salary"),
                                 ("note", "a"*81), ("note", "\u202e"), ("kind", "loan")]:
                with self.assertRaises(ValueError):
                    account.change({**ENTRY, field: value})
            self.assertFalse(account.month("2024-02")["rows"])

    def test_isolation(self):
        self.send("-500 food")
        self.send("/budget 1000")
        with self.store.transaction(2) as account:
            self.assertFalse(account.month(MONTH)["limits"])
            self.assertFalse(account.month(MONTH)["rows"])
            with self.assertRaises(ValueError):
                account.change(dict(op="delete", id=1, rev=1))
        self.assertIn("500", self.send("/list")["text"])

    def test_edit_move_and_stale_delete(self):
        with self.store.transaction(1) as a:
            key = a.change(ENTRY)
            a.change(dict(ENTRY, op="edit", id=key, rev=1, date="2024-03-01"))
            self.assertEqual(a.month("2024-02")["rows"], [])
            self.assertEqual(a.month("2024-03")["rows"][0]["rev"], 2)
            with self.assertRaisesRegex(ValueError, "stale"):
                a.change(dict(op="delete", id=key, rev=1))

    def test_rollback(self):
        with self.assertRaises(ValueError), self.store.transaction(1) as a:
            a.change(ENTRY)
            a.change({})
        with self.store.transaction(1) as a:
            self.assertFalse(a.month("2024-02")["rows"])

    def test_persistence(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "test.sqlite3"
            store = Ledger(path)
            with store.transaction(1) as a:
                a.change(ENTRY)
            store.db.close()
            store = Ledger(path)
            with store.transaction(1) as a:
                self.assertEqual(a.find(1)["amount"], 400)
            store.db.close()

    def test_budget_and_chart(self):
        self.send("/budget 1000")
        self.send("/budget 500 food")
        self.assertIn("100 T left", self.send("-400 food")["text"])
        self.assertIn("100 T over", self.send("-700 home")["text"])
        self.send("+5000 salary")
        self.assertIn("3,900 T", self.send("/report")["text"])
        self.assertIn("64%", self.send("/chart")["text"])

    def test_farsi_and_guided_input(self):
        self.send("/lang fa", callback=True)
        self.send("/expense food", callback=True)
        self.assertIn("ثبت شد", self.send("۴۸٬۰۰۰ شام")["text"])
        self.assertIn("۴۸٬۰۰۰", self.send("/report")["text"])
        self.assertIn("Expenses", self.send("/report", 19)["text"])
        self.send("/income salary", callback=True)
        self.send("/cancel")
        self.send("8000")
        self.assertNotIn("۸٬۰۰۰ تومان  حقوق", self.send("/list")["text"])

    def test_private_and_repeat(self):
        self.assertIsNone(self.send("-10 food", chat="group"))
        self.send("-10 food")
        self.sequence -= 1
        self.assertIsNone(self.send("-10 food"))
        self.assertIn("Expenses  10 T", self.send("/report")["text"])

    def test_previous_month_and_pagination(self):
        for i in range(7):
            self.send(f"/expense 20 home rent{i} @2025-01-05")
        self.assertIn("rent0", self.send("/list 2025-01 1")["text"])
        self.assertIn("2024-12", str(self.send("/report 2025-01")))
        self.assertNotIn("rent", self.send("/list 2025-02")["text"])

    def test_delete_prompt(self):
        self.send("-100 food")
        reply = self.send("/delete 1")
        self.assertIn("100 T", reply["text"])
        self.send(reply["reply_markup"]["inline_keyboard"][0][0]["callback_data"], callback=True)
        self.assertIn("No entries", self.send("/list")["text"])

    def test_cancel_invalidates_confirmation(self):
        self.send("-100 food")
        self.send("/confirm 1 1")
        reply = self.send("/delete 1")
        self.send("/cancel")
        self.send(reply["reply_markup"]["inline_keyboard"][0][0]["callback_data"], callback=True)
        self.assertIn("100 T", self.send("/list")["text"])

    def test_allowlist_and_callback_sender(self):
        msg = {"chat": {"type": "private", "id": 7}, "from": {"id": 7}, "text": "-100 food"}
        self.assertIsNone(process(self.store, self.pairs, 3, {"message": msg, "update_id": 1}, [8]))
        bad = {"message": msg, "from": {"id": 8}, "data": "/pair"}
        self.assertIsNone(process(self.store, self.pairs, 3, {"callback_query": bad, "update_id": 2}))

    def test_pairing(self):
        first = self.pairs.issue(7)
        second = self.pairs.issue(7)
        self.assertIsNone(self.pairs.exchange(first))
        token = self.pairs.exchange(second)
        self.assertIsNone(self.pairs.exchange(second))
        self.assertEqual(self.pairs.resolve(token), 7)
        code = self.pairs.issue(2)
        with patch("tallyflux.console.time.monotonic", return_value=10**14):
            self.assertIsNone(self.pairs.resolve(token))
            self.assertIsNone(self.pairs.exchange(code))

    def test_http_and_bot_roundtrip(self):
        srv = serve(self.store, self.pairs, 0)
        self.addCleanup(srv.server_close)
        self.addCleanup(srv.shutdown)
        url = f"http://127.0.0.1:{srv.server_port}/"
        headers = {"Content-Type": "application/json"}

        def call(route, data=None):
            body = json.dumps(data).encode() if data is not None else None
            with urlopen(Request(url + "api/" + route, body, headers), timeout=3) as response:
                return json.load(response)

        with urlopen(url, timeout=3) as res:
            self.assertIn(b"TallyFlux", res.read())
        with self.assertRaises(HTTPError) as err:
            call("month?m=2024-02")
        self.assertEqual(err.exception.code, 401)
        code = self.send("/pair")["text"].splitlines()[-1]
        headers["Authorization"] = "Bearer " + call("pair", {"code": code})["token"]
        call("change", ENTRY)
        self.assertIn("400 T", self.send("/report 2024-02")["text"])
        self.send("/budget 700 food 2024-02")
        self.assertEqual(call("month?m=2024-02")["limits"], {"food": 700})
        headers["Origin"] = "https://example.invalid"
        with self.assertRaises(HTTPError) as err:
            call("change", ENTRY)
        self.assertEqual(err.exception.code, 403)
        del headers["Origin"]
        call("logout", {})
        with self.assertRaises(HTTPError):
            call("month?m=2024-02")

    @patch("tallyflux.telegram.time.sleep")
    @patch("tallyflux.telegram.request")
    def test_polling(self, request, sleep):
        event = {"message": {"chat": {"type": "private", "id": 7},
                             "from": {"id": 7}, "text": "-100 food"}, "update_id": 25}
        request.side_effect = [{"username": "demo", "id": 3}, True, [event],
                               APIError(429, 5), True, KeyboardInterrupt]
        with self.assertRaises(KeyboardInterrupt):
            poll("", self.store, self.pairs, [7])
        sleep.assert_called_with(5)
        self.assertEqual(request.call_args.kwargs["offset"], 26)
        self.assertIn("100 T", self.send("/list")["text"])


if __name__ == "__main__":
    unittest.main()
