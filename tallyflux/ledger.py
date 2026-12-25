"""One serialized SQLite transaction per bot update or dashboard request."""
import re
import sqlite3
import threading
import unicodedata
from contextlib import contextmanager
from datetime import date, datetime, timedelta, timezone

TEHRAN = timezone(timedelta(hours=3, minutes=30))
CATEGORIES = {
    "expense": {
        "food": "خوراک", "home": "خانه", "transport": "رفت‌وآمد",
        "shopping": "خرید", "health": "سلامت", "fun": "تفریح",
        "bills": "قبوض", "other": "سایر",
    },
    "income": {"salary": "حقوق", "freelance": "پروژه", "gift": "هدیه", "other": "سایر"},
}
MAX_AMOUNT = 999_999_999_999
MAX_TOTAL = 9_000_000_000_000_000
DIGITS = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩٬،يك", "01234567890123456789,,یک")


def today():
    return datetime.now(TEHRAN).date().isoformat()


def require(condition):
    if not condition:
        raise ValueError("invalid")


def check_date(value):
    require(isinstance(value, str) and re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value))
    require(1900 <= date.fromisoformat(value).year <= 2199)
    return value


def check_month(value):
    require(isinstance(value, str))
    return check_date(value + "-01")[:7]


def amount(value):
    raw = str(value).translate(DIGITS)
    require(re.fullmatch(r"(?:[0-9]{1,12}|[0-9]{1,3}(?:,[0-9]{3}){1,3})", raw))
    result = int(raw.replace(",", ""))
    require(0 < result <= MAX_AMOUNT)
    return result


def category(kind, key):
    require(isinstance(key, str))
    key = key.lower().translate(DIGITS).replace("\u200c", "")
    for slug, label in CATEGORIES[kind].items():
        if key in (slug, label.replace("\u200c", "")):
            return slug
    raise ValueError("category")


def clean_note(value):
    require(isinstance(value, str) and len(value) <= 80)
    require(all(unicodedata.category(c)[0] != "C" or c == "\u200c" for c in value))
    value.encode("utf-8")
    return value.strip()


SCHEMA = """
CREATE TABLE IF NOT EXISTS entries(
    id INTEGER PRIMARY KEY AUTOINCREMENT, owner INTEGER NOT NULL,
    kind TEXT NOT NULL, category TEXT NOT NULL, amount INTEGER NOT NULL,
    note TEXT NOT NULL, date TEXT NOT NULL, rev INTEGER NOT NULL DEFAULT 1
);
CREATE INDEX IF NOT EXISTS by_month ON entries(owner, date);
CREATE TABLE IF NOT EXISTS budgets(
    owner INTEGER, month TEXT, category TEXT, amount INTEGER NOT NULL,
    PRIMARY KEY(owner, month, category)
);
CREATE TABLE IF NOT EXISTS users(
    owner INTEGER PRIMARY KEY, language TEXT DEFAULT 'en', pending TEXT DEFAULT ''
);
CREATE TABLE IF NOT EXISTS updates(
    bot INTEGER, number INTEGER, stamp INTEGER DEFAULT (CAST(strftime('%s','now') AS INTEGER)),
    PRIMARY KEY(bot, number)
);
"""


class Ledger:
    def __init__(self, path=":memory:"):
        self.db = sqlite3.connect(path, check_same_thread=False, isolation_level=None)
        self.db.row_factory = sqlite3.Row
        self.db.executescript(SCHEMA)
        self.lock = threading.Lock()

    @contextmanager
    def transaction(self, owner):
        with self.lock:
            self.db.execute("BEGIN IMMEDIATE")
            try:
                yield Account(self.db, owner)
                self.db.commit()
            except BaseException:
                self.db.rollback()
                raise


class Account:
    def __init__(self, db, owner):
        self.db = db
        self.owner = owner

    def execute(self, sql, *params):
        return self.db.execute(sql, (self.owner, *params))

    def settings(self):
        self.execute("INSERT OR IGNORE INTO users(owner) VALUES(?)")
        return self.execute("SELECT * FROM users WHERE owner=?").fetchone()

    def preferences(self, lang, pending=""):
        self.execute("UPDATE users SET language=?2,pending=?3 WHERE owner=?1", lang, pending)

    def month(self, period):
        check_month(period)
        rows = self.execute(
            "SELECT id,kind,category,amount,note,date,rev FROM entries "
            "WHERE owner=? AND date BETWEEN ? AND ? ORDER BY date DESC,id DESC",
            period + "-01", period + "-31",
        )
        limits = self.execute("SELECT category,amount FROM budgets WHERE owner=? AND month=?", period)
        return {"rows": [dict(row) for row in rows], "limits": dict(limits), "today": today()}

    def find(self, key):
        require(type(key) is int and 0 < key <= 2**63 - 1)
        row = self.execute("SELECT * FROM entries WHERE owner=? AND id=?", key).fetchone()
        if row is None:
            raise ValueError("missing")
        return row

    def change(self, data):
        op = data.get("op")
        if op == "budget":
            period = check_month(data.get("month"))
            key = data.get("category")
            require(key == "all" or isinstance(key, str) and key in CATEGORIES["expense"])
            if data.get("amount") is None and "amount" in data:
                self.execute("DELETE FROM budgets WHERE owner=? AND month=? AND category=?", period, key)
            else:
                self.execute("INSERT OR REPLACE INTO budgets VALUES(?,?,?,?)",
                             period, key, amount(data.get("amount")))
            return
        require(op in ("add", "edit", "delete"))
        key = None
        if op != "add":
            key = data.get("id")
            if self.find(key)["rev"] != data.get("rev"):
                raise ValueError("stale")
            if op == "delete":
                self.execute("DELETE FROM entries WHERE owner=? AND id=?", key)
                return
        kind = data.get("kind")
        require(kind in ("expense", "income"))
        day = check_date(data.get("date"))
        args = (kind, category(kind, data.get("category")), amount(data.get("amount")),
                clean_note(data.get("note", "")), day)
        total = self.execute(
            "SELECT COALESCE(SUM(amount),0) FROM entries WHERE owner=? AND date BETWEEN ? AND ? AND id!=?",
            day[:7] + "-01", day[:7] + "-31", key or 0
        ).fetchone()[0]
        require(total + args[2] <= MAX_TOTAL)
        if op == "add":
            return self.execute(
                "INSERT INTO entries(owner,kind,category,amount,note,date) VALUES(?,?,?,?,?,?)",
                *args
            ).lastrowid
        self.execute("UPDATE entries SET kind=?2,category=?3,amount=?4,note=?5,date=?6,rev=rev+1 "
                     "WHERE owner=?1 AND id=?7", *args, key)
        return key
