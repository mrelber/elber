<div dir="rtl">

# روش تولید فیلم مستند

یک روش کار عملی برای ساخت فیلم مستند، از ایده تا انتشار: راهنمای مرحله‌به‌مرحله، قالب‌های آماده، چک‌لیست‌ها و یک اسکریپت برای کارهای تکراری. برای تیم‌های کوچک و فیلم‌سازان مستقل نوشته شده است.

## مراحل

| مرحله | خروجی | راهنما |
|---|---|---|
| ۱. ایده و تحقیق | طرح یک‌صفحه‌ای | [guide/01-idea-research.md](guide/01-idea-research.md) |
| ۲. پیش‌تولید | تریتمنت، بودجه، برنامه، رضایت‌نامه‌ها | [guide/02-preproduction.md](guide/02-preproduction.md) |
| ۳. تصویربرداری | راش‌های ثبت‌شده با نسخهٔ پشتیبان | [guide/03-production.md](guide/03-production.md) |
| ۴. تدوین | نسخهٔ نهایی تصویر و صدا | [guide/04-postproduction.md](guide/04-postproduction.md) |
| ۵. انتشار | فایل نهایی، زیرنویس، معرفی | [guide/05-release.md](guide/05-release.md) |

## شروع سریع

به پایتون ۳٫۹ یا بالاتر نیاز دارید. کتابخانهٔ دیگری لازم نیست.

</div>

```bash
git clone https://github.com/mrelber/elber.git
cd elber

# ساخت پوشهٔ یک مستند تازه
python3 tools/mostanad.py new my-film --title "عنوان فیلم"

# کپی راش‌ها از کارت حافظه، همراه با بررسی سلامت کپی
python3 tools/mostanad.py ingest my-film /path/to/card --label cam-a

# بررسی دوبارهٔ سلامت راش‌ها
python3 tools/mostanad.py verify my-film

# گزارش پیشرفت، حجم راش و بودجه
python3 tools/mostanad.py status my-film
```

<div dir="rtl">

در ویندوز به‌جای `python3` از `py` استفاده کنید.

دستور `new` قالب‌ها و چک‌لیست‌ها را در `projects/my-film` کپی می‌کند. نسخه‌های آنجا را پر کنید و موارد انجام‌شده را از `[ ]` به `[x]` تغییر دهید تا `status` پیشرفت را نشان دهد.

## حریم خصوصی

این مخزن عمومی است. پوشهٔ `projects` عمداً در `.gitignore` قرار دارد تا نام و شمارهٔ افراد، رضایت‌نامه‌ها و راش‌ها منتشر نشوند. از این پوشه جداگانه نسخهٔ پشتیبان بگیرید، چون در گیت‌هاب ذخیره نمی‌شود.

## ساختار مخزن

- `guide`: راهنمای پنج مرحله
- `templates`: قالب‌های طرح، تریتمنت، مصاحبه، رضایت‌نامه، بودجه و غیره
- `checklists`: چک‌لیست هر مرحله
- `tools`: اسکریپت `mostanad.py`
- `tests`: آزمون‌های اسکریپت، با دستور `python3 -m unittest discover tests`

</div>
