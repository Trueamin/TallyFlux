![TallyFlux • Personal finance for Telegram by Trueaminm](docs/images/banner.png)

# TallyFlux — Personal finance for Telegram

[راهنمای فارسی](#persian)

Send `-85000 food Lunch` to your bot. TallyFlux records an expense, checks your monthly limits and shows the remaining budget when you reach 80%. Open the local dashboard to see your cash flow, correct a transaction or export the month.

## Gallery

Design previews with sample transactions and the bundled Vazir font. Select an image to enlarge it.

| Matrix · Monthly cash flow | Dracula · Persian budget view |
| --- | --- |
| [![Monthly net flow and category chart](docs/images/matrix.png)](docs/images/matrix.png) | [![Right-to-left budget limits](docs/images/persian.png)](docs/images/persian.png) |
| **Amber · Edit an entry** | **Cyan · Telegram commands and chat preview** |
| [![Transaction editor](docs/images/amber.png)](docs/images/amber.png) | [![Command reference](docs/images/cyan.png)](docs/images/cyan.png) |

## Features

- Use inline buttons or short text in a private chat. Each Telegram user has a separate ledger and language setting.
- Set one overall spending cap and optional category limits per month. A transaction counts once toward the total. The bot flags each applicable limit at or above 80% when you log an expense in chat.
- Browse monthly income, expenses and net cash flow. See a category bar chart in Telegram and a cumulative daily chart and donut chart in the dashboard.
- Search notes, filter entries, correct dates and amounts, confirm deletions and export filtered results as UTF-8 CSV.
- Switch between English and right-to-left Persian. The dashboard remembers language and theme locally. Choose Matrix, Amber, Cyan or Dracula.

## Requirements

Python 3.10+ with SQLite support and a modern browser. The bot uses the Python standard library and Telegram Bot API long polling. The dashboard uses HTML, CSS, JavaScript and local fonts. No pip or npm installation is required.

## Try it offline

From the extracted folder containing this README, run the following command. Windows users can substitute `py -3` for `python3`.

```bash
python3 -m tallyflux demo
```

Enter these lines one at a time in the terminal. The demo prints the commands behind the chat buttons.

```text
+8500000 salary
/budget 1000000 food
-850000 food Groceries
/report
/chart
/pair
```

Open [the dashboard](http://127.0.0.1:8791) on the same computer. Paste the one-time pairing code within two minutes. The demo starts empty and stores its ledger in memory. Exit with `/quit` to discard the demo data.

## Connect Telegram

1. Open [@BotFather](https://t.me/BotFather), send `/newbot` and follow the prompts. Use a dedicated bot without a webhook or another polling process.
2. Run `python3 -m tallyflux run` from the project root. Paste your token at the hidden prompt. For unattended operation, supply it via the `BOT_TOKEN` environment variable.
3. For personal use, restrict the bot to your own numeric Telegram ID with `python3 -m tallyflux run --allow YOUR_ID`. Replace the placeholder before running. Without this option, any private chat can use a separate ledger. Groups are ignored.
4. Send `/start` to your bot. Use `/lang fa` or `/lang en` in the chat. Run `/pair` to open your ledger in the browser on the bot computer. Use the exact loopback address printed at startup.
5. Keep the process running with internet access. Stop it with **Ctrl+C**. To change the dashboard port, append `--port 8792` to either startup command.

## Chat reference

| Input | Effect |
| --- | --- |
| `/income` or `/expense` | Pick a category, then send the amount and optional note |
| `+12000000 salary` | Record income today |
| `/expense 125000 food Lunch @2026-12-05` | Record a dated expense |
| `/budget 9000000` | Set the overall limit for the current month |
| `/budget 2000000 food 2026-12` | Set a category limit for December |
| `/report`, `/chart`, `/list` | Open the current month or append a month such as `2026-12` |
| `/delete 12` | Review entry 12 and confirm with the button |
| `/cancel`, `/help` | Cancel a prompt or display examples |

Amounts are positive whole **tomans** up to 12 digits. The leading sign in shortcuts selects the transaction type. English, Persian and Arabic digits are accepted. Dates follow the Gregorian calendar, with a fixed UTC+03:30 offset for today. Months run from the first to the last calendar date. Net cash flow is income minus expenses within the selected month, including any future-dated entries. No balance or limit carries forward.

**Expense categories** — `food`, `home`, `transport`, `shopping`, `health`, `fun`, `bills`, `other`.  
**Income categories** — `salary`, `freelance`, `gift`, `other`. Notes are optional and limited to 80 characters.

## Dashboard

- Select the month name to jump to a month or use the arrows. Press **N** to add an entry and **Esc** to close the editor.
- Select a transaction to edit or delete it. In **Transactions**, the CSV export includes all matches, even those below the current page.
- Edit or remove limits in **Budgets**. **Telegram** shows command examples and a local preview using the selected month. It does not send messages.
- The overview refreshes every 30 seconds while visible. Reload to retrieve changes in other views. A session lasts one hour. Select **Sign out** on a shared computer.

## Storage and privacy

Live data resides in `data/ledger.sqlite3`. The database is **unencrypted** and the machine operator can read all ledgers. Stop the process before copying the file to private backup storage. To restore, stop the bot, keep a copy of the current database and replace it with your backup. CSV exports contain transaction data only.

Treat your bot token and pairing codes as secrets. Telegram receives the messages you send. Avoid card numbers, credentials or sensitive notes. Do not expose the local HTTP server to the internet. Use a separate project directory and database for each bot. If a reply fails, check `/list` before resending. Duplicate Telegram update IDs are ignored for 48 hours.

## Development

The [ledger](tallyflux/ledger.py) validates and stores entries. The [dialogue](tallyflux/bot.py) serves both the offline terminal and [Telegram transport](tallyflux/telegram.py). The [local server](tallyflux/console.py) connects the [dashboard](web/index.html) to the same database.

```bash
python3 -m unittest discover -s tests -v
```

An optional dashboard logic check uses Node.js 20+ and a stub DOM. Run `node tests/dashboard.cjs`. The tests use temporary ledgers, a loopback server and a simulated Telegram API.

[Vazir 16.1.0 font license](web/fonts/LICENSE.txt) · **Trueaminm** · [GitHub](https://github.com/Trueamin)

---

<a name="persian"></a>
<div dir="rtl" lang="fa">

<h2>تَلی‌فلاکس، ربات مدیریت مالی شخصی تلگرام</h2>

<p>هزینه یا درآمد را در گفت‌وگوی خصوصی ربات ثبت کنید. اگر با ثبت هزینه به ۸۰ درصد بودجهٔ ماه یا دسته برسید یا از آن عبور کنید، ربات مانده یا میزان اضافه‌خرج را نشان می‌دهد. در داشبورد محلی می‌توانید روند خالص ماه و سهم دسته‌ها از هزینه‌ها را ببینید، تراکنش‌ها را اصلاح کنید و خروجی بگیرید.</p>

<h3>پیش‌نیازها و اجرای آزمایشی</h3>

<p>پایتون نسخهٔ ۳٫۱۰ یا جدیدتر با پشتیبانی از SQLite و مرورگر به‌روز کافی است. ربات با کتابخانه‌های استاندارد پایتون کار می‌کند. فایل‌ها را استخراج کنید و در پوشه‌ای که README قرار دارد ترمینال را باز کنید. در ویندوز می‌توانید به جای <code dir="ltr">python3</code> از <code dir="ltr">py -3</code> استفاده کنید.</p>

<pre dir="ltr"><code>python3 -m tallyflux demo</code></pre>

<p>فرمان‌های زیر را یکی‌یکی در ترمینال وارد کنید. برای این حالت نیازی به توکن یا اینترنت نیست.</p>

<pre dir="ltr"><code>+۸۵۰۰۰۰۰ حقوق
/budget ۱۰۰۰۰۰۰ خوراک
-۸۵۰۰۰۰ خوراک خرید
/report
/chart
/pair</code></pre>

<p>روی همان رایانه <a href="http://127.0.0.1:8791">داشبورد محلی</a> را باز کنید و کد یک‌بارمصرف را حداکثر تا دو دقیقه وارد کنید. با فرمان <code dir="ltr">/quit</code> حالت آزمایشی بسته می‌شود و داده‌های موقت از بین می‌رود.</p>

<h3>اتصال به تلگرام</h3>

<ol>
<li>به <a href="https://t.me/BotFather" dir="ltr">@BotFather</a> پیام <code dir="ltr">/newbot</code> بفرستید و مراحل ساخت ربات را طی کنید. ربات نباید وب‌هوک فعال یا برنامهٔ دیگری برای دریافت پیام داشته باشد.</li>
<li>برای استفادهٔ شخصی فرمان زیر را با جایگزین کردن شناسهٔ عددی تلگرام خود اجرا کنید. توکن را در ورودی مخفی ترمینال وارد کنید. برای اجرای خودکار می‌توانید متغیر محیطی <code>BOT_TOKEN</code> را تنظیم کنید.</li>
</ol>
<pre dir="ltr"><code>python3 -m tallyflux run --allow YOUR_ID</code></pre>
<p>اگر <code dir="ltr">--allow YOUR_ID</code> را حذف کنید، هر کاربر در چت خصوصی دفتر جداگانه‌ای خواهد داشت. ربات در گروه‌ها پاسخ نمی‌دهد.</p>
<ol start="3">
<li>در گفت‌وگوی خصوصی ربات، ابتدا <code dir="ltr">/start</code> و سپس <code dir="ltr">/lang fa</code> را بفرستید. برای اتصال داشبورد از <code dir="ltr">/pair</code> استفاده کنید. آدرس چاپ‌شده در ترمینال را روی رایانهٔ میزبان باز کنید.</li>
<li>برای دریافت پیام‌ها، برنامه و اتصال اینترنت باید فعال بمانند. با <code dir="ltr">Ctrl+C</code> برنامه را متوقف کنید. برای تغییر پورت، <code dir="ltr">--port 8792</code> را به انتهای فرمان اجرا اضافه کنید.</li>
</ol>

<h3>ثبت و گزارش‌گیری</h3>

<p>مبالغ به تومان کامل، مثبت و حداکثر ۱۲ رقمی هستند. ارقام فارسی، عربی و انگلیسی پذیرفته می‌شوند. علامت مثبت یا منفی ابتدای پیام، درآمد یا هزینه را مشخص می‌کند. تاریخ‌ها میلادی هستند و تاریخ امروز با اختلاف ثابت سه ساعت و نیم از زمان جهانی تعیین می‌شود. خالص ماه برابر مجموع درآمد منهای هزینهٔ همان ماه است و تراکنش‌های آیندهٔ ثبت‌شده در آن ماه را هم در بر می‌گیرد. بودجه و مانده به ماه بعد منتقل نمی‌شوند.</p>

<ul>
<li>با <code dir="ltr">/income</code> یا <code dir="ltr">/expense</code> دسته را انتخاب کنید و سپس مبلغ و یادداشت اختیاری تا ۸۰ نویسه را بفرستید.</li>
<li>برای ثبت با تاریخ دلخواه، تاریخ را در پایان پیام مانند نمونهٔ زیر بنویسید.</li>
</ul>
<pre dir="ltr"><code>/expense 125000 food Lunch @2026-12-05
/budget 9000000
/budget 2000000 food 2026-12</code></pre>
<p>دو فرمان آخر به‌ترتیب سقف کل ماه جاری و سقف خوراک در دسامبر ۲۰۲۶ را تعیین می‌کنند. هزینهٔ هر دسته یک بار در مجموع هزینه‌ها محاسبه می‌شود.</p>
<ul>
<li>با <code dir="ltr">/report</code> گزارش، با <code dir="ltr">/chart</code> نمودار میله‌ای و با <code dir="ltr">/list</code> فهرست تراکنش‌ها را ببینید. برای ماه دیگر، سال و ماه را مانند <code dir="ltr">/report 2026-12</code> اضافه کنید.</li>
<li>برای حذف، دکمهٔ تراکنش را از فهرست انتخاب کنید یا مثلاً <code dir="ltr">/delete 12</code> بفرستید و سپس تأیید کنید. فرمان <code dir="ltr">/cancel</code> مراحل جاری را لغو می‌کند و <code dir="ltr">/help</code> نمونه‌ها را نشان می‌دهد.</li>
<li>دسته‌های هزینه شامل خوراک، خانه، رفت‌وآمد، خرید، سلامت، تفریح، قبوض و سایر هستند. دسته‌های درآمد شامل حقوق، پروژه، هدیه و سایر هستند.</li>
</ul>

<h3>داشبورد و تنظیمات</h3>

<p>نام ماه را برای انتخاب مستقیم ماه بزنید. با کلید N تراکنش جدید ثبت کنید و با Esc فرم را ببندید. برای ویرایش یا حذف روی یک تراکنش بزنید. در بخش تراکنش‌ها، با جست‌وجو و فیلتر دسته یا نوع، همهٔ نتایج منطبق را در قالب CSV دریافت کنید. در بخش بودجه‌ها می‌توانید سقف‌ها را تغییر دهید یا حذف کنید. بخش تلگرام یک پیش‌نمایش محلی از گزارش است و پیامی نمی‌فرستد.</p>
<p>زبان داشبورد و تم‌های Matrix، Amber، Cyan و Dracula در مرورگر ذخیره می‌شوند. تنظیم زبان ربات جداگانه است. نمای کلی در حالت فعال هر ۳۰ ثانیه به‌روز می‌شود. برای دریافت تغییرات در بخش‌های دیگر، صفحه را تازه کنید. نشست یک ساعت اعتبار دارد. روی رایانهٔ مشترک حتماً از حساب خارج شوید.</p>

<h3>ذخیره‌سازی و حریم خصوصی</h3>

<p>پایگاه دادهٔ اصلی در <code dir="ltr">data/ledger.sqlite3</code> ذخیره می‌شود. این فایل رمزگذاری نشده و مدیر رایانه به همهٔ دفترها دسترسی دارد. پیش از تهیه یا بازیابی نسخهٔ پشتیبان برنامه را ببندید. برای بازیابی، فایل فعلی را در جای امن نگه دارید و نسخهٔ پشتیبان را جایگزین کنید. خروجی CSV فقط شامل تراکنش‌ها است.</p>
<p>پیام‌ها از تلگرام عبور می‌کنند. شماره کارت، رمز یا اطلاعات حساس را در یادداشت‌ها ننویسید. کد ورود و توکن را محرمانه نگه دارید، داشبورد محلی را روی اینترنت عمومی قرار ندهید و برای هر ربات پوشه و پایگاه دادهٔ جدا داشته باشید. اگر پاسخی نرسید، پیش از تکرار تراکنش، فهرست را بررسی کنید. شناسه‌های تکراری پیام دریافتی تا ۴۸ ساعت نادیده گرفته می‌شوند.</p>

<h3>آزمون‌ها</h3>
<pre dir="ltr"><code>python3 -m unittest discover -s tests -v</code></pre>
<p>آزمون‌ها از پایگاه موقت، سرور محلی و ارتباط شبیه‌سازی‌شده با تلگرام استفاده می‌کنند. برای بررسی اختیاری منطق داشبورد با محیط شبیه‌سازی‌شدهٔ صفحه، فرمان <code dir="ltr">node tests/dashboard.cjs</code> را با نسخهٔ ۲۰ یا جدیدتر Node.js اجرا کنید.</p>

<p><a href="web/fonts/LICENSE.txt">مجوز فونت وزیر ۱۶٫۱٫۰</a> · توسعه‌دهنده <a href="https://github.com/Trueamin">Trueaminm</a></p>
</div>
