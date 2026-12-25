"""Private-chat command handlers, shared with the offline terminal."""
from datetime import date, timedelta
from time import time

from .ledger import CATEGORIES, DIGITS, category, check_month, require, today

COMMANDS = {
    "start": "Open menu", "expense": "Record an expense", "income": "Record income",
    "budget": "Set a monthly limit", "report": "Monthly cash flow and budgets",
    "chart": "Spending by category", "list": "Browse transactions", "delete": "Review a deletion",
    "lang": "English / فارسی", "pair": "Connect the local dashboard", "help": "Examples",
    "cancel": "Cancel input",
}


def shift(month, delta):
    first = date.fromisoformat(month + "-01")
    return (first + timedelta(days=32 if delta > 0 else -1)).isoformat()[:7]


def spending(rows):
    totals = {"all": 0}
    for row in rows:
        if row["kind"] == "expense":
            key = row["category"]
            totals[key] = totals.get(key, 0) + row["amount"]
            totals["all"] += row["amount"]
    return totals


class Dialogue:
    def __init__(self, account, pairing):
        self.account = account
        self.pairing = pairing
        settings = account.settings()
        self.pending = settings["pending"]
        self.lang = settings["language"]

    def t(self, en, fa):
        return fa if self.lang == "fa" else en

    def money(self, n):
        value = f"{n:,}"
        return self.t(value + " T", value.translate(str.maketrans("0123456789,", "۰۱۲۳۴۵۶۷۸۹٬")) + " تومان")

    def label(self, slug):
        if slug == "all":
            return self.t("Overall", "کل ماه")
        return self.t(slug.title(), (CATEGORIES["expense"] | CATEGORIES["income"])[slug])

    def reply(self, text, buttons=None):
        t = self.t
        if buttons is None:
            buttons = [
                [(t("− Expense", "ثبت هزینه"), "/expense"), (t("+ Income", "ثبت درآمد"), "/income")],
                [(t("Report", "گزارش"), "/report"), (t("Chart", "نمودار"), "/chart"),
                 (t("Budget", "بودجه"), "/budget")],
                [(t("Transactions", "تراکنش‌ها"), "/list"), (t("Help", "راهنما"), "/help"),
                 (t("فارسی", "English"), "/lang " + t("fa", "en"))],
            ]
        return {"text": text, "reply_markup": {"inline_keyboard": [
            [{"text": title, "callback_data": data} for title, data in row] for row in buttons
        ]}}

    def handle(self, raw):
        try:
            return self.dispatch(raw.strip())
        except ValueError as exc:
            if str(exc) in ("missing", "stale"):
                return self.reply(self.t("Entry changed or missing. Try /list again.",
                                         "تراکنش تغییر کرده یا حذف شده است. دوباره /list را بزنید."))
            return self.reply(self.t(
                "Check the amount, category and Gregorian date. Try\n/expense 125000 food\n/help",
                "مبلغ، دسته و تاریخ میلادی را بررسی کنید. نمونه\n/expense ۱۲۵۰۰۰ خوراک\n/help"))

    def dispatch(self, raw):
        t = self.t
        current = today()[:7]
        if raw.startswith(("+", "-")):
            raw = ("/income " if raw[0] == "+" else "/expense ") + raw[1:].strip()
        elif not raw.startswith("/") and self.pending and not self.pending.startswith("confirm "):
            cmd, key = self.pending.split()
            parts = raw.split(maxsplit=1)
            require(parts)
            raw = " ".join(["/" + cmd, parts[0], key, *parts[1:]])
        words = raw.split()
        require(words)
        cmd = words[0].split("@")[0].lower()
        args = words[1:]
        self.account.preferences(self.lang)
        if cmd == "/lang":
            if not args:
                return self.reply("Language · زبان", [[("English", "/lang en"), ("فارسی", "/lang fa")]])
            require(args in (["en"], ["fa"]))
            self.lang = args[0]
            self.account.preferences(self.lang)
            cmd = "/start"
        if cmd in ("/start", "/cancel"):
            return self.reply(t("TallyFlux • Personal ledger\nAmounts in whole tomans. Try\n-85000 food Lunch",
                                "دفتر مالی شخصی TallyFlux\nمبلغ را به تومان وارد کنید. نمونه\n-۸۵۰۰۰ خوراک ناهار"))
        if cmd == "/pair":
            code = self.pairing.issue(self.account.owner)
            return self.reply(t("Enter this code on the bot computer within 2 minutes. Keep it private.",
                                "این کد را تا دو دقیقه روی رایانهٔ میزبان ربات وارد کنید. آن را به کسی ندهید.") + "\n" + code)
        if cmd in ("/income", "/expense", "/budget"):
            mode = cmd[1:]
            kind = "expense" if mode == "budget" else mode
            keys = list(CATEGORIES[kind])
            if mode == "budget":
                keys.insert(0, "all")
            if not args:
                items = [(self.label(k), cmd + " " + k) for k in keys]
                return self.reply(t("Choose a category", "دسته را انتخاب کنید"),
                                  [items[i:i + 2] for i in range(0, len(items), 2)] +
                                  [[(t("Cancel", "لغو"), "/cancel")]])
            if len(args) == 1 and args[0] in keys:
                self.account.preferences(self.lang, mode + " " + args[0])
                hint = (t("Send the monthly limit in tomans.", "سقف ماه را به تومان بفرستید.")
                        if mode == "budget" else t("Send tomans and an optional note.", "مبلغ به تومان و در صورت تمایل یادداشت را بفرستید."))
                return self.reply(self.label(args[0]) + " · " + hint, [[(t("Cancel", "لغو"), "/cancel")]])
            if mode == "budget":
                require(len(args) <= 3)
                key = "all" if len(args) == 1 or args[1] == "all" else category(kind, args[1])
                month = args[2].translate(DIGITS) if len(args) == 3 else current
                self.account.change(dict(op="budget", month=month, category=key, amount=args[0]))
                return self.overview("/report", month)
            require(len(args) >= 2)
            day = args.pop()[1:].translate(DIGITS) if args[-1].startswith("@") else today()
            require(len(args) >= 2)
            key = category(kind, args[1])
            number = self.account.change(dict(op="add", kind=kind, category=key,
                                              amount=args[0], note=" ".join(args[2:]), date=day))
            row = self.account.find(number)
            text = t("Saved", "ثبت شد") + " ✓  " + self.line(row)
            if kind == "expense":
                state = self.account.month(day[:7])
                totals = spending(state["rows"])
                for slug in ("all", key):
                    limit = state["limits"].get(slug)
                    if limit and totals[slug] * 5 >= limit * 4:
                        diff = limit - totals[slug]
                        text += "\n⚠ " + self.label(slug) + " · " + self.remaining(diff)
            return self.reply(text)
        if cmd in ("/report", "/chart", "/list"):
            require(len(args) <= (2 if cmd == "/list" else 1))
            month = check_month(args[0].translate(DIGITS)) if args else current
            return self.overview(cmd, month, int(args[1]) if len(args) > 1 else 0)
        if cmd in ("/delete", "/confirm"):
            if not args:
                return self.reply(t("Use /delete ID or select an entry in /list.",
                                    "از /delete ID استفاده کنید یا یک تراکنش را از /list انتخاب کنید."))
            row = self.account.find(int(args[0]))
            if cmd == "/delete":
                self.account.preferences(self.lang, f"confirm {row['id']} {row['rev']}")
                return self.reply(t("Delete this entry?", "این تراکنش حذف شود؟") + "\n" + self.line(row),
                                  [[(t("Delete", "حذف"), f"/confirm {row['id']} {row['rev']}"),
                                    (t("Cancel", "لغو"), "/cancel")]])
            require(len(args) == 2 and self.pending == "confirm " + " ".join(args))
            self.account.change(dict(op="delete", id=row["id"], rev=int(args[1])))
            return self.reply(t("Deleted.", "حذف شد."))
        return self.reply(t("Whole tomans · Gregorian dates · UTC+03:30\nExamples",
                            "تومان کامل · تاریخ میلادی · ساعت تهران\nنمونه‌ها") +
                          "\n/expense 75000 food Lunch @2026-12-05\n/income 8000000 salary"
                          "\n/budget 6000000\n/budget 1200000 food 2026-12\n/report 2026-12"
                          "\n/chart\n/list\n/delete 1\n/lang\n/pair\n/cancel\n\n" +
                          "\n".join(t(k.title(), fa) + " · " + ", ".join(self.label(c) for c in values)
                                    for (k, values), fa in zip(CATEGORIES.items(), ["هزینه", "درآمد"])))

    def remaining(self, value):
        label = self.t("left", "مانده") if value >= 0 else self.t("over", "بیش از بودجه")
        return self.money(abs(value)) + " " + label

    def line(self, row):
        sign = "+" if row["kind"] == "income" else "−"
        return (f"#{row['id']} · {row['date']} · {self.label(row['category'])}\n"
                f"{sign}{self.money(row['amount'])}  {row['note']}").strip()

    def overview(self, cmd, month, page=0):
        t = self.t
        state = self.account.month(month)
        rows = state["rows"]
        totals = spending(rows)
        expense = totals.pop("all")
        income = sum(r["amount"] for r in rows if r["kind"] == "income")
        lines = ["TallyFlux  /  " + month]
        buttons = []
        if cmd == "/list":
            require(0 <= page <= len(rows) // 6)
            subset = rows[page * 6:page * 6 + 6]
            lines.extend(self.line(row) for row in subset)
            if not subset:
                lines.append(t("No entries.", "تراکنشی وجود ندارد."))
            else:
                items = [(t("Delete", "حذف") + f" #{r['id']}", f"/delete {r['id']}") for r in subset]
                buttons.extend(items[i:i + 3] for i in range(0, len(items), 3))
            pages = [(str(i + 1), f"/list {month} {i}") for i in (page - 1, page + 1)
                     if 0 <= i * 6 < len(rows)]
            if pages:
                buttons.append(pages)
        elif cmd == "/chart":
            lines.append(t("Spending", "هزینه‌ها") + " · " + self.money(expense))
            for key, n in sorted(totals.items(), key=lambda item: -item[1]):
                count = round(n / expense * 12)
                lines.extend([self.label(key) + "  " + self.money(n),
                              "▰" * count + "▱" * (12 - count) + f"  {n / expense:.0%}"])
        else:
            for title, n in [(t("Income", "درآمد"), income), (t("Expenses", "هزینه"), expense),
                             (t("Net", "خالص"), income - expense)]:
                lines.append(title + "  " + self.money(n))
            for key, cap in state["limits"].items():
                used = expense if key == "all" else totals.get(key, 0)
                lines.append(f"{self.label(key)} · {self.money(used)} / {self.money(cap)} · " +
                             self.remaining(cap - used))
        buttons.append([(label, cmd + " " + shift(month, i)) for i, label in
                        [(-1, t("Previous", "ماه قبل")), (1, t("Next", "ماه بعد"))]
                        if "1900-01" <= shift(month, i) <= "2199-12"])
        buttons.append([(t("Menu", "منو"), "/start"), (t("Report", "گزارش"), "/report " + month),
                        (t("Chart", "نمودار"), "/chart " + month)])
        return self.reply("\n".join(lines), buttons)


def process(store, pairing, bot_id, update, allowed=None):
    query = update.get("callback_query", {})
    message = query.get("message", {}) if query else update.get("message", {})
    chat = message.get("chat", {})
    owner = chat.get("id")
    sender = (query or message).get("from", {})
    if (chat.get("type") != "private" or not owner or sender.get("id") != owner
            or sender.get("is_bot") or (allowed is not None and owner not in allowed)):
        return
    raw = query.get("data") if query else message.get("text")
    if not isinstance(raw, str) or not raw.strip():
        return
    with store.transaction(owner) as account:
        account.db.execute("DELETE FROM updates WHERE stamp < ?", (int(time()) - 172800,))
        inserted = account.db.execute("INSERT OR IGNORE INTO updates(bot, number) VALUES(?,?)",
                                      (bot_id, update["update_id"]))
        if inserted.rowcount:
            return {"chat_id": owner, **Dialogue(account, pairing).handle(raw)}
