# پیله پروانه | Pile Parvaneh

> **مستند واحد محصول، توسعه، عملیات و همکاری با هوش مصنوعی**
> **Single source of documentation for product owners, developers, operators, and AI assistants**
>
> Updated: 2026-10-25 · Documentation baseline: the current `pile3` Django codebase **plus the subsequent project patches discussed through 2026-10-25**.
> وضعیت: **در حال توسعه / In development** — not a claim of production readiness.

**فارسی:** [معرفی](#fa-overview) · [راهنمای مدیر](#fa-user-guide) · [قواعد کسب‌وکار](#fa-domain) · [راهنمای فنی](#fa-developer) · [استقرار](#fa-deploy) · [راهنمای GPT](#fa-ai)
**English:** [Overview](#en-overview) · [User guide](#en-user-guide) · [Domain rules](#en-domain) · [Developer guide](#en-developer) · [Deployment](#en-deploy) · [AI handoff](#en-ai)

---

<a id="fa-overview"></a>
# بخش اول — مستند فارسی

## ۱. معرفی و هدف محصول

**پیله پروانه** سامانه مدیریت مجموعه‌های آموزشی و فعالیت‌های کودک است: تعریف دسته‌بندی خدمات و اجرای واقعی خدمات، اتاق‌ها، مربیان، سانس‌ها، تقویم و جلسات، والدین و کودکان، سرنخ و پیگیری، ثبت‌نام و پرداخت، حضور و غیاب، پیام‌رسانی و گزارش‌ها. مجموعه‌ها و داده‌هایشان از هم تفکیک می‌شوند؛ کاربران هر مجموعه بر اساس نقش و مجوز خود به امکانات دسترسی دارند.

**مخاطبان این README:**

- **مدیر و کارفرما:** بفهمد سامانه چه کاری انجام می‌دهد و مسیر روزانه استفاده چیست.
- **توسعه‌دهنده و DevOps:** معماری، اجرای محلی و Docker، مدل داده، API، تغییرات و آزمون‌ها را پیدا کند.
- **GPT و دستیارهای کدنویسی:** واژگان محصول، قراردادهای مهم، مرز امنیتی، محل کد و روش اعتبارسنجی را درست تشخیص دهد.

**نکته نسخه:** پکیج قدیمی `PileParvaneh_RC16_4_13_FULL_HANDOFF_STAGING_ONLY` حاوی یک پروژه تاریخی Google Apps Script/Google Sheets، گزارش‌های RC و مستندات handoff است. آن معماری **مبنای اجرایی این نسخه نیست**. سورس مورد بحث اکنون **Django + Django REST Framework + قالب‌های Django + JavaScript/CSS** است. گزارش‌های تاریخی صرفاً مرجع سابقه‌اند؛ در تعارض‌ها، **کد فعلی، migrationها، تست‌ها و تصمیمات جدید محصول** مقدم‌اند.

## ۲. واژگان محصول — بسیار مهم

| واژه در UI فارسی | مدل فنی | معنی |
| --- | --- | --- |
| **دسته‌بندی خدمات** | `operations.Service` | یک عنوان/دسته پایه مثل «مادر و کودک»، «کارگاه»، «کودک مستقل»، «موسیقی»، «مشاوره». |
| **خدمات** (یک خدمت قابل اجرا) | `scheduling.Program` | اجرای قابل ثبت‌نام یک دسته با عنوان، شهریه، ظرفیت، بازه سنی، تاریخ، مربی، اتاق و سانس‌ها. |
| **سانس ۱، سانس ۲، …** | `scheduling.ProgramSchedule` | زمان‌بندی‌های زیرمجموعه یک خدمت؛ نام دستی ذخیره نمی‌شود؛ برچسب بر اساس ترتیب است. |
| **جلسه** | `scheduling.Session` | یک رویداد واقعی تقویمی که می‌تواند ویرایش، لغو یا جبرانی شود. |
| **مربی خدمت / مربی جلسه** | `ProgramInstructor` / `SessionInstructor` | تخصیص مربی در سطح خدمت یا در اجرای یک جلسه خاص. |
| **ثبت‌نام** | `crm.Registration` | نسبت کودک و والد با یک خدمت مشخص، وضعیت مالی و وضعیت قطعی‌شدن. |
| **حضور و غیاب** | `crm.Attendance` | وضعیت کودک در یک جلسه مشخص. |

**مدل مفهومی اصلی:**

```text
مجموعه (Organization)
  ├── دسته‌بندی خدمات (Service)
  │     └── خدمت اجرایی (Program)
  │           ├── سانس ۱، سانس ۲، ... (ProgramSchedule)
  │           ├── مربیان تخصیص‌یافته (ProgramInstructor)
  │           └── جلسات واقعی (Session)
  │                 ├── مربی جلسه (SessionInstructor)
  │                 └── حضور و غیاب (Attendance)
  ├── اتاق‌ها (Room)
  ├── مربیان عضو سامانه یا خارج از سامانه (Instructor)
  └── خانواده ← والد ← کودک ← ثبت‌نام در یک خدمت
```

- موجودیت «**نوع برنامه**» از محصول حذف شده است؛ نباید در فرم، مدل جدید یا API دوباره ساخته شود.
- «**الگوی سانس خدمت/دسته‌بندی**» حذف شده است؛ سانس‌ها **فقط روی `Program`** هستند.
- «**نام سانس**» وجود ندارد؛ شماره سانس از `position` به دست می‌آید.
- **ظرفیت، شهریه و حداقل/حداکثر سن** متعلق به `Program` هستند، نه `Service`.
- توضیحات عمومی `Service` و الگوی وابستگی شهریه/ظرفیت به آن حذف شده‌اند.
- نام‌های انگلیسی مدل و مسیر API لزوماً با برچسب UI برابر نیستند؛ **نام کلاس‌ها/URLها را به صرف تغییر متن UI تغییر ندهید**.

<a id="fa-user-guide"></a>
## ۳. سفر کاربری مدیر مجموعه

### ۳.۱. راه‌اندازی اولیه

1. با حساب دارای دسترسی وارد `/login/` شوید و به `/panel/` بروید.
2. از **تنظیمات ← دسته‌بندی خدمات** دسته‌ها را بسازید؛ برای مثال «مادر و کودک»، «کارگاه» و «موسیقی»؛ در صورت نیاز اتاق‌های پیشنهادی را تعیین کنید.
3. از **تنظیمات ← اتاق‌ها** فضاها را ثبت کنید.
4. از **تنظیمات ← مربیان** مربی تعریف کنید: یا **از کاربران عضو مجموعه** انتخاب کنید یا **مربی خارج از سامانه** را با نام و نام خانوادگی بسازید. مربی خارجی لزوماً حساب سایت یا عضویت رسمی ندارد اما برای همان مجموعه قابل تخصیص است.
5. محدودیت‌های زمانی مربی را از **همان فرم ایجاد/ویرایش مربی** تنظیم کنید؛ صفحه مستقل محدودیت مربی در منوی اصلی وجود ندارد.
6. از بخش **خدمات**، یک خدمت اجرایی بسازید. دسته‌بندی، عنوان، ظرفیت، شهریه، حداقل/حداکثر سن، اتاق، مربیان و سانس‌های آن را تعیین کنید.
7. نحوه برگزاری را **تک‌جلسه‌ای** یا **تکرارشونده** انتخاب کنید؛ این تنظیم متعلق به خود خدمت اجرایی (`Program`) است. می‌توانید چند سانس به ترتیب «سانس ۱»، «سانس ۲» و ... داشته باشید.
8. خدمت را ابتدا **پیش‌نویس** ذخیره کنید؛ تخصیص مربی هنگام ایجاد اختیاری است و بعداً در ویرایش پیش‌نویس قابل انجام است. سپس از فرایند پیش‌نمایش تداخل/فعال‌سازی، جلسات را بسازید.

> توجه: «پیش‌نویس» الزاماً جلسه قابل حضور و غیاب ندارد. برای ایجاد جلسات واقعی، خدمت باید در مسیر مربوطه فعال شود. برای برخی تغییرات خدمات فعال ممکن است محدودیت یا فرایند مدیریت جلسه وجود داشته باشد.

### ۳.۲. مدیریت تقویم و جلسات

- در **تقویم اصلی** هر خانه روز، شمارش بر اساس **دسته‌بندی خدمات** نمایش داده می‌شود؛ نمونه: «۲ مادر و کودک» و در خط بعد «۳ کارگاه».
- با کلیک روی روز، **سایدبار کشویی سمت چپ** باز می‌شود و جلسه‌های همان روز **به ترتیب ساعت** دیده می‌شوند؛ سایدبار اسکرول مستقل دارد.
- روی یک جلسه کلیک کنید تا **جزئیات همان جلسه زیر همان ردیف** باز شود؛ باز کردن جلسه بعدی، جزئیات قبلی را می‌بندد (accordion تک‌باز).
- جزئیات شامل نام خدمت، شماره جلسه **مثلاً ۳ از ۸**، زمان ۲۴ساعته، اتاق، مربی و وضعیت است؛ نمایش فیلدها تابع مجوز است.
- بسته به مجوز و وضعیت جلسه، از همان جزئیات می‌توان **زمان جلسه را تغییر داد، مربی جلسه را تغییر داد، جلسه را لغو کرد، بعد از لغو جلسه جبرانی ساخت، یا مستقیماً به حضور و غیاب همان جلسه رفت**.
- شماره جلسه جبرانی با جلسه اصلی مرتبط می‌ماند. لغو/جبرانی نیز باید از سرویس‌های موجود عبور کنند تا حضور و غیاب و تخصیص مربی سازگار بماند.
- عدد روزهای تقویم بزرگ و «امروز» با دایره رنگی و عدد سفید متمایز است.
- تعطیلات رسمی ایران با عنوان مناسبت روی تقویم و در جزئیات روز نشان داده می‌شوند.

### ۳.۳. والد، کودک، ثبت‌نام و حضور و غیاب

```text
خانواده‌ها ← ایجاد والد ← پرونده خانواده ← افزودن کودک
                                            ↓
                      «ثبت‌نام در خدمت» کودک
                 یا «ثبت‌نام‌ها ← ثبت‌نام جدید»
                                            ↓
               انتخاب کودک + خدمت فعال مناسب
                                            ↓
                  ثبت‌نام در انتظار بررسی
                                            ↓
                 تأیید مالی / رسید توسط مسئول
                                            ↓
                        قطعی‌کردن ثبت‌نام
                                            ↓
                ایجاد حضور و غیاب برای جلسات
                                            ↓
       تقویم ← روز ← جلسه ← حضور و غیاب همان جلسه
```

- مشتری می‌تواند از فرم عمومی ثبت‌نام یا از مسیر **سرنخ و پیگیری** نیز وارد شود.
- ثبت‌نام مستقیم کودک از پرونده کودک و از فهرست ثبت‌نام‌ها پشتیبانی می‌شود.
- تأیید حسابداری و **قطعی‌شدن ثبت‌نام** دو مرحله مجزا هستند. صرف ساخت والد/کودک یا ثبت‌نام «در انتظار بررسی»، حضور و غیاب تولید نمی‌کند.
- بعد از ثبت‌نام قطعی، برای جلسه‌های خدمت رکورد حضور و غیاب ساخته می‌شود؛ وضعیت‌هایی مانند «ثبت‌نشده»، «حاضر»، «غایب» و «جبرانی» در گردش‌کار به‌کار می‌روند.
- مسیر اصلی ورود عملیاتی به حضور و غیاب، **تقویم ← جلسه ← حضور و غیاب** است؛ گزینه حضور و غیاب نیز در **تنظیمات** قرار دارد.
- اگر حضور و غیاب خالی است، به ترتیب **فعال‌بودن خدمت، ساخته‌شدن جلسه، ثبت‌نام کودک، تأیید مالی، قطعی‌بودن ثبت‌نام و مجوز دسترسی** را بررسی کنید.

### ۳.۴. تنظیمات و سایر بخش‌های پنل

- **سایدبار اصلی:** داشبورد، تقویم، خدمات، سرنخ‌ها، پیگیری‌ها، ثبت‌نام‌ها، خانواده‌ها، کاربران، درخواست‌های دسترسی، اختلال‌ها و جبرانی‌ها، پیام‌ها و گزارش‌ها (بسته به نقش).
- **زیرمنوی تنظیمات:** حضور و غیاب، دسته‌بندی خدمات، مربیان، اتاق‌ها، تعطیلی‌ها/استثناهای تقویم، مجموعه‌ها (بر اساس مجوز).
- گزینه مستقل **«جلسات»** و دکمه جداگانه **«مربیان برنامه»** در منوی اصلی/فرم مدیریت خدمت نباید مسیر ضروری استفاده باشند؛ این کارها از فرم خدمت یا تقویم مدیریت می‌شوند. URLهای قدیمی ممکن است برای سازگاری کد باقی باشند.
- **پیام‌ها:** کاربران مجاز مجموعه، صندوق شخصی پیام‌های ارسالی/دریافتی خود را می‌بینند؛ ارسال یا دیدن اطلاعات مدیریتی پیام‌ها مجوز جداگانه دارد.
- **کاربران و نقش‌ها:** هنگام مدیریت دسترسی کاربر می‌توان یک یا چند نقش فارسی و قابل‌فهم به او تخصیص داد؛ جدول فنی طولانی `Can add/change/view` از UI معمول حذف شده است.
- نام نقش‌های پایه: «مدیر مجموعه» (`organization_admin`)، «برنامه‌ریز» (`scheduler`)، «مسئول پذیرش و ثبت‌نام» (`crm_operator`) و «مشاهده‌گر» (`viewer`).

<a id="fa-domain"></a>
## ۴. قواعد کسب‌وکار و ملاحظات مهم

### ۴.۱. زمان‌بندی

- **تک‌جلسه‌ای / One-time:** همان اجرای موردنظر؛ روزهای هفته در مدل می‌توانند لیست خالی باشند (`weekdays=[]`).
- **تکرارشونده / Recurring:** دارای روزهای هفته و قواعد تکرار است؛ در کد گزینه‌هایی مانند «تعداد مشخص»، «تا پایان ماه» و «قابل تمدید» وجود دارند.
- هر خدمت اجرایی یک یا چند `ProgramSchedule` دارد؛ برنامه‌ریز برای هر سانس، روز(ها)، ساعت شروع و مدت برگزاری را تعیین می‌کند.
- «تعداد جلسات» در زمان‌بندی چندسانسه در حالت تعداد مشخص، **جمع جلسات تمام سانس‌ها** است؛ دو سانس روی روزهای مشترک در ترتیب زمانی ترکیب می‌شوند.
- سانس‌های هم‌زمان یا دارای هم‌پوشانی در همان خدمت مجاز نیستند؛ اعتبارسنجی باید هم در API/مدل و هم در UI حفظ شود.
- تاریخ‌ها در UI **شمسی با تقویم انتخابی** هستند؛ مرز API/مدل از فرمت تاریخ قابل‌پردازش توسط Django استفاده می‌کند. ساعت‌ها در UI **۲۴ ساعته** و به‌صورت picker انتخابی‌اند.
- تقویم شمسی باید امکان انتخاب **سال، ماه و روز** داشته باشد. ورودی‌های اضافه‌شده به‌صورت پویا نیز باید از کامپوننت یکسان استفاده کنند.

### ۴.۲. تداخل‌ها و محدودیت‌ها

- **تداخل داخلی سانس‌ها:** هم‌پوشانی دو سانس یک خدمت نباید ذخیره شود.
- **مربی:** برنامه‌های پیش‌نویس نیز هنگام تخصیص مربی/تغییر زمان با برنامه‌های دیگر آن مربی بررسی می‌شوند؛ وضعیت جلسه‌های فعال هم در نظر گرفته می‌شود.
- **اتاق و مربی در سطح جلسه:** زمان جلسه با منابع و جلسات موجود مقایسه می‌شود.
- **عدم‌دسترسی مربی:** حالت‌های «فقط یک روز/ساعت»، «تا پایان ماه» و «تا پایان سال»؛ در دو حالت آخر روز هفته برای تکرار انتخاب می‌شود.
- **تقویم/ساعات کاری/تعطیلات رسمی و محلی/اختلال‌ها/ثبت‌نام کودک:** جزو قواعد مربوط به بررسی تعارض‌اند.
- تداخل‌ها بسته به نوعشان **سخت/غیرقابل عبور** یا **قابل Override با مجوز و دلیل** هستند. این دسته‌بندی را از کد سرویس‌های تداخل بخوانید؛ هیچ تعارضی را به‌صورت کلی مجاز به Override فرض نکنید.
- تغییر در یک جلسه فعال باید از همان عملیات و اعتبارسنجی مخصوص جلسه عبور کند؛ ویرایش فیلدها به شکل مستقیم در DB می‌تواند حضور و غیاب/مربی/اتاق را ناسازگار کند.

### ۴.۳. تعطیلات رسمی ایران

- جدول/مدل `OfficialHoliday` تعطیلات سراسری را با تاریخ و عنوان مناسبت نگهداری می‌کند.
- داده سال **۱۴۰۵** همراه migration/داده همراه پروژه وجود دارد. برای سال‌های جدید، سامانه هنگام تقویم یا نیاز موتور تداخل تلاش می‌کند اطلاعات را از منبع JSON قابل‌خواندن دریافت و **در دیتابیس cache** کند؛ در صورت خطای شبکه، تقویم نباید از کار بیفتد و تلاش بعدی با فاصله انجام می‌شود.
- **تقویم رسمی منتشرشده** مرجع نهایی تطبیق است؛ منبع JSON آنلاین صرفاً mirror/adapter است و رسمی بودن تک‌تک داده‌های آن به‌صورت مستقل تضمین نمی‌شود. پس قبل از استفاده حقوقی/عملیاتی، تعطیلات سال جدید باید کنترل شوند.
- مدیر مجاز از پنل می‌تواند دریافت مجدد را درخواست کند. مسیر fallback دستی برای توسعه‌دهنده:

```bash
python manage.py sync_official_holidays --year 1406 --file holidays_1406.json
```

- وجود تعطیل رسمی لزوماً به معنای توقف همیشگی همه مجموعه‌ها نیست: **استثنای بازبودن** و نقش قوانین تقویم مجموعه باید لحاظ شود.

### ۴.۴. نقش‌ها و امنیت داده

- کاربر عادی باید به **مجموعه مشخص** وصل باشد؛ مدیرکل (superuser) استثنا است.
- نقش‌ها بر پایه Group و Permissionهای Django هستند و با `python manage.py sync_roles` ساخته/هماهنگ می‌شوند. انتخاب چند نقش مجاز است.
- UI فقط ابزار نمایش است؛ **فیلتر مجموعه و کنترل مجوز باید در API/سرویس بک‌اند نیز اعمال شود**.
- مربی خارج از سامانه، بدون `User` و بدون عضویت رسمی می‌تواند برای همان مجموعه تعریف شود. او را در فهرست و تداخل‌ها مانند مربی قابل برنامه‌ریزی در نظر بگیرید، ولی به حساب کاربری یا گروه مجوز متصل نکنید.
- حساب و صندوق پیام کاربران نباید به سایر مجموعه‌ها نشت کند. مشاهده شخصی پیام با مجوز ارسال یا دیدن گزارش مدیریتی پیام یکی نیست.
- فایل‌های رسید، شماره تماس، مشخصات کودک و والد **داده حساس عملیاتی** محسوب می‌شوند؛ در نمونه‌کد و تست، داده ساختگی استفاده کنید.

<a id="fa-developer"></a>
## ۵. معماری فنی و نقشه سورس

| مسیر | مسئولیت |
| --- | --- |
| `src/settings.py`, `src/urls.py` | تنظیمات Django، درگاه‌های URL، تنظیم دیتابیس و امنیت |
| `accounts/` | کاربران، نقش‌ها/دسترسی‌ها، ورود، بازیابی رمز، درخواست دسترسی |
| `organizations/` | مجموعه‌ها و زمینه tenant |
| `operations/` | دسته‌بندی خدمات (`Service`)، اتاق، مربی، مربی خارجی/عضویت مجموعه |
| `scheduling/` | خدمات اجرایی (`Program`)، سانس، جلسه، مربی جلسه، تقویم، تعطیلات و تداخل‌ها |
| `crm/` | خانواده، والد، کودک، سرنخ، پیگیری، ثبت‌نام، پرداخت و حضور و غیاب |
| `messaging/` | صندوق پیام‌ها، مقصد پیام‌رسان بله، ارسال‌ها، یادآوری و گزارش زمان‌بندی‌شده |
| `reports/` | API/سرویس‌های گزارش |
| `core/` | صفحات پنل، نمایه/URL، جست‌وجو، تقویم شمسی کمکی، لاگ و سلامت |
| `templates/` | قالب‌های HTML سرور (پنل و صفحات عمومی) |
| `static/js/`, `static/css/` | تعاملات فرانت‌اند، date/time picker، modal، drawer، calendar و CSS |
| `<app>/migrations/` | تاریخچه schema و انتقال داده؛ **فایل‌های قدیمی را حذف یا بازنویسی نکنید** |
| `deploy/`, `Dockerfile`, `compose.yaml` | Docker، Nginx، systemd، وظایف زمان‌بندی، backup |

**فناوری:** Python، Django **6.1**، Django REST Framework **3.18**، SimpleJWT، drf-spectacular/OpenAPI، Django templates + JavaScript/CSS، PostgreSQL برای production و امکان SQLite در development، Gunicorn/Nginx، پکیج‌های تاریخ شمسی. نسخه‌های دقیق در `requirements.txt` هستند.

**نقاط ورودی مهم:**

```text
/                       صفحه عمومی
/login/                 ورود پنل
/panel/                 داشبورد
/panel/programs/        خدمات اجرایی (Program)
/panel/services/        دسته‌بندی خدمات (Service)
/panel/calendar/        تقویم و مدیریت جلسه
/panel/customers/       خانواده‌ها، والد و کودک
/panel/registrations/   ثبت‌نام‌ها
/panel/attendance/      حضور و غیاب
/panel/users/           کاربران و نقش‌ها
/panel/messages/        پیام‌ها
/admin/                 مدیریت Django
/api/docs/              Swagger/OpenAPI
/api/redoc/             ReDoc
/api/schema/            OpenAPI schema
/health/                سلامت سرویس
```

**APIهای پایه:** `/api/users/`, `/api/services/`, `/api/rooms/`, `/api/instructors/`, `/api/programs/`, `/api/sessions/`, `/api/parents/`, `/api/children/`, `/api/registrations/`, `/api/attendance/`, `/api/leads/`, `/api/messages/`. مسیرهای action و permissionهای واقعی در `<app>/urls.py` و viewsetهای مربوطه قرار دارند. **برای endpoint خاص به Swagger و سورس مراجعه کنید؛ از روی نام حدس نزنید.**

### ۵.۱. اجرا در محیط توسعه بدون Docker

پیش‌نیازها: Python سازگار با `requirements.txt`، `pip`، در صورت استفاده از PostgreSQL سرور دیتابیس، و Git. فرمان‌های زیر از **ریشه کنار `manage.py`** اجرا می‌شوند:

```bash
python -m venv .venv
source .venv/bin/activate             # Windows: .venv\Scripts\activate
pip install -r requirements.txt
# .env را مطابق تنظیمات محیط بسازید/بازبینی کنید؛ فایل secret را commit نکنید.
python manage.py migrate
python manage.py sync_roles
python manage.py createsuperuser       # فقط اگر حساب مدیرکل وجود ندارد
python manage.py check
python manage.py runserver
```

در اجرای مستقیم `manage.py`، فایل `.env` **به‌طور خودکار بارگذاری نمی‌شود**؛ `src/settings.py` متغیرها را از `os.environ` می‌خواند. مقادیر موردنیاز را در shell صادر (`export`) کنید یا با سازوکار امن مدیر سرویس وارد محیط کنید. Docker Compose فایل `.env` را به کانتینر تزریق می‌کند. در development، اگر `POSTGRES_DB` تنظیم نباشد، تنظیمات به‌صورت پیش‌فرض SQLite را انتخاب می‌کنند. برای PostgreSQL از `POSTGRES_*` استفاده کنید. **نسخه بررسی‌شده سورس، فایل `.env.example` ندارد**؛ بنابراین اگر در branch شما موجود نیست، از آن `cp` نگیرید: فایل `.env` را با کلیدهای لازم از روی `src/settings.py` و سیاست secrets بسازید. پروژه در حالت development می‌تواند از کلید مخفی موقت داخلی استفاده کند اما **هرگز در production این کار مجاز نیست**.

در روند عادی توسعه، `collectstatic` لازم نیست؛ با تغییر CSS/JS ممکن است **hard refresh** مرورگر و restart سرور ضروری باشد. تغییر مدل/مایگریشن نیاز به `migrate` دارد.

### ۵.۲. کلیدهای پیکربندی پرکاربرد (بدون مقادیر محرمانه)

| گروه | کلیدهای نمونه |
| --- | --- |
| Django | `DJANGO_ENV`, `DJANGO_DEBUG`, `DJANGO_SECRET_KEY`, `DJANGO_ALLOWED_HOSTS`, `DJANGO_TIME_ZONE` |
| HTTPS / CORS | `DJANGO_CSRF_TRUSTED_ORIGINS`, `DJANGO_CORS_ALLOWED_ORIGINS`, `DJANGO_BEHIND_HTTPS_PROXY`, `DJANGO_SECURE_SSL_REDIRECT` |
| DB | `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_HOST`, `POSTGRES_PORT` |
| SMTP | `EMAIL_BACKEND`, `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, `DEFAULT_FROM_EMAIL` |
| Bale | `BALE_BOT_TOKEN`, `BALE_API_BASE`, `BALE_REQUEST_TIMEOUT` |
| Docker | `APP_PORT`, `DOCKER_DJANGO_ENV`, `GUNICORN_WORKERS`, `MESSAGING_POLL_SECONDS`, `REPORT_POLL_SECONDS` |
| تعطیلات | سرویس `scheduling/services/official_holiday_sync.py` مقدار Django setting به نام `OFFICIAL_HOLIDAY_SYNC_URL_TEMPLATE` را می‌خواند؛ در کد بررسی‌شده نگاشت مستقیمی از `.env` برای آن تعریف نشده است. |

**هشدار مهم:** بعضی بسته‌های سورس ممکن است `.env` یا `db.sqlite3` واقعی همراه داشته باشند. آن‌ها را وارد Git عمومی نکنید؛ هر credential افشاشده را rotate کنید و قبل از اشتراک بسته، داده والدین/کودکان/رسیدها را پاک‌سازی کنید. **این README هیچ secret واقعی ندارد.**

<a id="fa-deploy"></a>
## ۶. Docker، استقرار Production، پشتیبان‌گیری

### ۶.۱. Docker Compose

```bash
docker compose up -d --build
# UI: http://localhost:8000  (یا APP_PORT)
docker compose ps
docker compose logs -f
docker compose exec web python manage.py test
docker compose exec web python manage.py createsuperuser
docker compose down
```

سرویس‌های `compose.yaml`: **`db`** (PostgreSQL)، **`web`** (Django/Gunicorn)، **`nginx`** (HTTP و static/media)، **`scheduler-messages`** (ارسال پیام/یادآوری) و **`scheduler-reports`** (گزارش‌های زمان‌بندی‌شده). هنگام آغاز `web`، `deploy/docker/entrypoint.sh` به ترتیب **`migrate --noinput`، `sync_roles` و `collectstatic --noinput`** اجرا می‌کند. `nginx` درخواست‌های web و فایل‌های static/media را سرو می‌کند. دیتابیس و رسانه روی Docker named volume ذخیره می‌شوند؛ فایل `db.sqlite3` محلی **خودکار** وارد PostgreSQL کانتینر نمی‌شود.

> **خطر از دست‌رفتن داده:** `docker compose down -v` دیتابیس و media داخل named volume را حذف می‌کند. فقط اگر عمداً می‌خواهید داده‌های محیط را پاک کنید اجرا کنید.

برای اجرای دستور Django در کانتینر: `docker compose exec web python manage.py <command>`.

### ۶.۲. چک‌لیست استقرار واقعی

1. محیط تولید را از توسعه جدا کنید. از secrets امن خارج مخزن استفاده کنید و برای user اجرای سرویس محدودیت دسترسی فایل در نظر بگیرید.
2. PostgreSQL مستقل با کاربر و رمز قوی آماده کنید. در `DJANGO_ENV=production` وجود `DJANGO_SECRET_KEY`، `DJANGO_ALLOWED_HOSTS` و تنظیم DB الزامی است.
3. `python manage.py migrate` و سپس `python manage.py sync_roles` را اجرا کنید؛ در Production نیز `python manage.py collectstatic --noinput` لازم است.
4. `python manage.py check --deploy` و تست‌ها را روی PostgreSQL اجرا کنید؛ محدودیت‌های HTTPS، CSRF، CORS، cookies و HSTS را با دامنه واقعی تنظیم کنید.
5. تنظیمات Gunicorn/systemd زیر `deploy/systemd/` و Nginx زیر `deploy/nginx/pile-parvaneh.conf` یا مسیر Compose را برای دامنه و TLS تنظیم کنید.
6. سلامت `GET /health/`، ورود، ریست رمز، نقش‌ها، تقویم، ثبت‌نام/حضور و غیاب، SMTP و بات Bale را در staging بررسی کنید.
7. زمان‌بندی jobهای پیام و گزارش را فعال کرده و لاگ/شکست‌های آن‌ها را پایش کنید.
8. اجرای منظم `deploy/scripts/backup.sh` را تنظیم کنید؛ **بازگردانی آزمایشی** PostgreSQL dump و archive رسانه را انجام دهید. متغیرهای `BACKUP_DIR`، `MEDIA_DIR`، `BACKUP_RETENTION_DAYS` و PostgreSQL در اسکریپت کاربرد دارند.
9. قبل از انتشار، دسترسی‌های مجموعه‌ها، آپلود رسیدها، محدودیت حجم/نوع فایل، خطاهای API، وضعیت sync تعطیلات، و استفاده از HTTPS را بررسی کنید.

### ۶.۳. اجرای آزمون‌ها و تحویل تغییر

```bash
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test
python manage.py check --deploy         # در تنظیم production مناسب
```

برای هر تغییر: **ایراد را بازتولید کنید ← اصلاح کنید ← تست regression اضافه کنید ← syntax/test را اجرا کنید ← فرم RTL موبایل/دسکتاپ را دستی بررسی کنید ← گزارش صادقانه تحویل دهید**. بدون اجرای تست واقعی Django ادعای «همه تست‌ها پاس شدند» نکنید. تست‌های اصلی در `accounts/tests.py`, `operations/tests.py`, `scheduling/tests.py`, `crm/tests.py`, `messaging/tests.py` و فایل‌های `test_*.py` مرتبط‌اند.

### ۶.۴. پچ‌های پروژه

- پچ‌ها روی ترتیب مشخصی از پچ‌های قبلی نوشته شده‌اند؛ قبل از اعمال، وضعیت Git را ثبت و نسخه پشتیبان تهیه کنید.
- **فایل ZIP اولیه (`pile3.zip`) تمام تغییرات بعدی را ندارد.** این README معماری موردنظر بعد از آن تغییرات را توصیف می‌کند؛ اگر پچ‌ها را هنوز اعمال نکرده‌اید، تفاوت README با branch خود را بررسی کنید.
- برای patch جدید از ریشه پروژه:

```bash
git status --short
git apply --check path/to/change.patch
git apply path/to/change.patch
python manage.py migrate               # فقط در صورت اضافه‌شدن migration
python manage.py check
python manage.py test
```

- برای کم‌ریسک بودن، فایل‌های migration **تاریخی را بازنویسی نکنید**، مجوزها و فیلتر مجموعه را بعد از UI refactor دوباره تست کنید و هر رفتار دامنه‌ای را در لایه backend نیز اعتبارسنجی کنید.

## ۷. عیب‌یابی سریع

| مشکل | مسیر بررسی |
| --- | --- |
| حضور و غیاب خالی است | خدمت فعال است؟ جلسه ساخته شده؟ ثبت‌نام کودک قطعی و پرداخت تأیید شده؟ فیلتر جلسه/مجوز درست است؟ |
| کاربر در فهرست مربی انتخابی نیست | کاربر فعال و عضو **همان مجموعه** است؟ قبلاً مربی شده؟ سوپریوزر است؟ مجموعه انتخاب شده؟ |
| مربی خارجی در انتخاب‌ها نیست | به مجموعه جاری وصل است؟ فعال است؟ queryset روی عضویت رسمی محدود نشده؟ |
| ذخیره خدمت تک‌جلسه‌ای خطای «فیلد خالی» می‌دهد | `Program.weekdays` در migration جدید `blank=True` باشد؛ برای one-time لیست خالی معتبر است. |
| تداخل مربی تشخیص داده نمی‌شود | مقایسه برنامه‌های Draft، جلسات فعال، پنجره زمانی و ثبت تخصیص همزمان با ذخیره را بررسی کنید. |
| تعطیلی رسمی سال جدید دیده نمی‌شود | منبع feed آنلاین، cache، لاگ sync و داده `OfficialHoliday` سال را بررسی کنید؛ از sync دستی به عنوان fallback استفاده کنید. |
| پیام‌ها برای کاربر عادی دیده نمی‌شوند | عضویت فعال در مجموعه، permissionهای explicit deny، policy صندوق شخصی و رندر سایدبار را بررسی کنید. |
| خطای ۵۰۰ بعد از ریست رمز | مسیر `accounts/views/password_reset.py` و خروجی `set_new_password`/ثبت security event بررسی شود؛ احتمالاً رمز تغییر کرده اما پاسخ ۵۰۰ شده است. |
| تقویم/فرم بعد از patch ظاهر قدیمی دارد | در توسعه hard refresh، بررسی فایل static، load/console مرورگر و restart سرور. |
| `git apply --check` fail | بررسی ترتیب patchها، تفاوت branch و تغییرات محلی؛ **از `--reject` یا force بدون بررسی استفاده نکنید**. |

<a id="fa-ai"></a>
## ۸. قرارداد همکاری با GPT / دستیار کدنویسی

هنگام دریافت این پروژه، مراحل زیر را انجام بده:

1. ابتدا **همین README** و سپس کد `src/urls.py`، مدل‌ها، serializerها، viewsetها، سرویس‌ها، migrationها و تست‌های ماژول درگیر را بخوان.
2. اصطلاح‌های UI را با مدل‌ها تطبیق بده: `Service` = دسته‌بندی خدمات و `Program` = خدمت اجرایی؛ نسخه قدیمی «نوع برنامه/سانس خدمت» را دوباره وارد نکن.
3. فرض نکن همه پچ‌های تاریخ گفتگو روی branch واقعاً نصب شده‌اند؛ وضعیت `git status`, migration graph و تغییرات را بررسی کن.
4. در هر تغییر منطق دامنه، **API، فرانت، permission، فیلتر مجموعه، داده تاریخی، migration و تست regression** را یکپارچه بررسی کن.
5. امنیت: بدون دسترسی مجاز، داده مجموعه‌های دیگر، رمزها، tokenها، اطلاعات والد/کودک و رسیدها را افشا نکن؛ هیچ secret را وارد log، patch، نمونه کد یا README نکن.
6. تاریخ‌ها را از لحاظ **شمسی/میلادی** و ساعت را از لحاظ **۲۴ ساعته/منطقه زمانی** بررسی کن. در روزهای مرزی تعطیل و پایان ماه/سال سناریوی تست بساز.
7. برای تست تداخل حداقل سناریوهای مربی مشترک بین دو Draft، مربی Draft/فعال، اتاق مشترک، عدم‌دسترسی هفتگی، تعطیل رسمی، Override غیرمجاز و کودک دارای دو ثبت‌نام را پوشش بده.
8. در پاسخ نهایی گزارش بده: **علت مسئله، فایل‌های تغییرکرده، migration لازم، نحوه اعمال، آزمون‌های واقعاً اجراشده و محدودیت‌های باقی‌مانده**.
9. به‌جای بازنویسی بزرگ، تغییر کوچک و قابل برگشت بساز؛ تا جای ممکن کد قدیمی را به‌خاطر وابستگی migration تاریخی حفظ کن.
10. source of truth در اختلافات: **کد اجرایی و تست/migration جاری > قرارداد محصول این README > مستندات تاریخی archive**. اگر رفتار واقعی با README متفاوت شد، هر دو را شفاف گزارش کن و README را بعد از تأیید تغییر به‌روز کن.

---

<a id="en-overview"></a>
# Part II — English documentation

## 1. Product overview and documentation scope

**Pile Parvaneh** is a multi-organization operations platform for children's educational and activity centers. It covers service categories, scheduled offerings, rooms, instructors, calendar sessions, parents and children, leads and follow-ups, enrollments and payments, attendance, messaging, reporting, and operational controls. Data visibility and actions are constrained by the user's organization and roles/permissions.

This README is intended to be usable **on its own** by the **business owner**, a **developer/operator**, and an **AI coding assistant**. The application is still **under development**; nothing here implies production certification.

**Architecture warning:** the separate historical `PileParvaneh_RC16_4_13_FULL_HANDOFF_STAGING_ONLY` archive documents an earlier **Google Apps Script + Google Sheets** prototype, with release-specific regressions and staging procedures. **Do not apply that runtime architecture to the current Django repository.** Historical handoff reports are useful context, not authoritative implementation contracts. Current source, migrations, tests, and accepted new product decisions take precedence.

## 2. Canonical terminology

| Persian UI | Code model | Description |
| --- | --- | --- |
| دسته‌بندی خدمات (Service Category) | `operations.Service` | A category such as Mother & Child, Workshop, Music, Counseling. |
| خدمات (Offering / Scheduled Service) | `scheduling.Program` | A schedulable, enrollable offering with title, room, tuition, capacity, age bounds, instructors and dates. |
| سانس ۱، سانس ۲ (Schedule 1, 2) | `scheduling.ProgramSchedule` | One of one or more schedule slots inside an offering; its label is generated by `position`, never typed/stored as a title. |
| جلسه (Session) | `scheduling.Session` | An actual dated calendar occurrence, including cancellation/makeup operations. |
| Instructor assignments | `ProgramInstructor` / `SessionInstructor` | Offering-level or occurrence-level instructor assignment. |
| Enrollment / Registration | `crm.Registration` | A child's enrollment, with parent, payment and confirmation states. |
| Attendance | `crm.Attendance` | A child's attendance state for an actual session. |

```text
Organization
  ├─ Service (category)
  │    └─ Program (actual offering)
  │         ├─ ProgramSchedule(s)  → "سانس ۱", "سانس ۲", ...
  │         ├─ ProgramInstructor(s)
  │         └─ Session occurrences
  │              ├─ SessionInstructor(s)
  │              └─ Attendance records
  ├─ Room(s)
  ├─ Instructor(s), including external instructors
  └─ Parent → Child → confirmed Registration in a Program
```

**Design invariants:** there is **no `ProgramType` entity**; scheduling cadence (`one_time` or `recurring`) belongs to `Program`; the old service-level schedule template was removed; capacity, tuition and age bounds belong to `Program`, **not `Service`**; there is no free-text schedule title; the older `Service` description has been removed. Technical class names and API endpoints intentionally retain `Service` and `Program` despite the newer Persian UI labels.

<a id="en-user-guide"></a>
## 3. Business owner / staff user journey

### 3.1. Initial configuration and creating offerings

1. Sign in via `/login/` and open the `/panel/` dashboard.
2. Under **Settings → Service Categories (دسته‌بندی خدمات)**, create categories (e.g., Mother & Child, Music, Workshops); optionally select suggested rooms.
3. Under **Settings → Rooms**, create the facility's rooms.
4. Under **Settings → Instructors**, either select an **eligible existing website user belonging to the organization** or create an **external instructor** with first/last name. External instructors can be scheduled without a user account or formal organization membership.
5. Add instructor unavailability inside **the instructor create/edit form**. There is no required separate unavailability-management screen.
6. Under **Offerings/Services (خدمات)**, create a `Program`: category, title, capacity, tuition, age minimum/maximum, room, optional instructor(s), and one or more schedule slots.
7. Choose whether it is **one-time or recurring**. For recurrence, configure weekdays and recurrence mode/count. Schedule slots are automatically labeled “سانس ۱”, “سانس ۲”, etc.
8. Save a **draft** if necessary; optional instructor assignments can be added later while editing a draft. Preview conflicts and **activate** the offering to generate actual sessions.

A draft is not the same thing as an active offering with real session records. The UI and backend may restrict instructor/time edits after activation; use session-level management where appropriate.

### 3.2. Calendar and attendance workflow

- In the main calendar, each date shows **counts grouped by service category**, one category per line rather than displaying all individual offering names.
- Clicking a date opens a **scrollable left-side drawer** listing that day's sessions in chronological order.
- Clicking a session expands its **full detail inline underneath that row**; expanding another closes the previous row (single-open accordion).
- Detail contains its offering, an ordinal such as **Session 3 of 8**, 24-hour start/end time, room, instructors and status (subject to permissions).
- Depending on permission/state, staff can reschedule a single session, change its instructor, cancel it, create a makeup session for a canceled regular session, or jump to **attendance filtered to that session**.
- Official Iranian holidays/occasions appear on calendar dates; today's date is visually highlighted with a colored circular badge.

### 3.3. Parents, children, direct enrollment, and attendance

```text
Families → Create parent → Open family record → Add child
                                    ↓
                "Enroll in offering" from child record
             or Registrations → "New registration"
                                    ↓
                     Select child and active offering
                                    ↓
                        Registration pending review
                                    ↓
                       Accounting confirms payment
                                    ↓
                     Confirm the registration itself
                                    ↓
                      Attendance rows are generated
                                    ↓
              Calendar → Day → Session → Attendance
```

Public registration and lead/follow-up conversion also exist. **Creating a child or a pending registration does not, by itself, produce attendance.** The accounting-confirmed payment and confirmed enrollment are separate states. If attendance is empty, verify that the offering is active, sessions exist, payment is approved, enrollment is confirmed, and the viewer has access. A new session created for an already-confirmed enrollment should receive an attendance record through the existing domain service.

### 3.4. Navigation, roles, and messaging

Typical main sidebar items include Dashboard, Calendar, Offerings (خدمات), Leads, Follow-ups, Registrations, Families, Users, Access Requests, Disruptions/Makeups, Messages and Reports. The **Settings** submenu groups **Attendance, Service Categories, Instructors, Rooms, Calendar Holidays/Overrides, and Organizations**, according to permissions. Standalone Sessions and Program Instructors buttons are not intended as core navigation flows, though compatibility URLs/APIs may remain.

The user access interface lets administrators select **one or more human-readable Persian roles** instead of exposing the complete developer-style `Can add/change/view ...` matrix. Initial groups: **Organization Admin** (`organization_admin`), **Scheduler** (`scheduler`), **CRM Operator** (`crm_operator`), and **Viewer** (`viewer`). Group synchronization is performed by the `sync_roles` management command.

Ordinary eligible organization users should see **their own sent/received messages**. Permission to send new messages, inspect delivery metadata, or view other users' messages is not implied merely by mailbox visibility. Explicit denials and organization boundaries still apply.

<a id="en-domain"></a>
## 4. Scheduling and domain contracts

- A `Program` has cadence `one_time` or `recurring` and can hold **multiple `ProgramSchedule` rows** with weekdays, start time, duration and position. Do **not** restore a service-level schedule template or a manually editable schedule name.
- `one_time` may legitimately use an empty `weekdays=[]`; the model/migration must allow it. `recurring` requires the appropriate weekday/repeat settings.
- With a fixed recurrence count and multiple schedules, the session count is the **total across schedules**, ordered chronologically, not the count per schedule.
- Overlapping schedules inside a single offering must be rejected. Conflict checks also cover instructor/room occupancy, instructor unavailability, facility hours, calendar closures, disruptions and child overlaps as applicable.
- Instructor assignment conflicts must be detected even between **two drafts**, not only between generated live sessions. Editing a draft's time must not bypass assigned-instructor conflict checks.
- Instructor unavailability has **three user-facing modes**: one specific day/time; through the end of the Jalali month; through the end of the Jalali year. For month/year modes the weekly recurrence day is chosen explicitly.
- Some conflicts are **hard blockers**, others may be overridden only with proper permission and a reason. Always read the authoritative conflict service; do not assume every conflict is overrideable.
- Updating an active session or creating a makeup must use existing domain services so attendance, assignment, original/makeup linkage and audit behavior remain consistent.
- **Dates in UI are Jalali** and picked via a month/year/day picker. The backend accepts Django-compatible date/time representations. Time pickers are **24-hour**, selectable rather than free-typed, with no AM/PM. Test locale, timezone, month/year boundaries, and dynamically inserted fields.

### 4.1. Official Iranian holidays

`OfficialHoliday` persists dates and occasion names. The project bundles official-holiday data for **Jalali 1405**. For other years, calendar/conflict code **attempts automatic fetch and local database caching** using a machine-readable JSON feed (the URL is obtained from the `OFFICIAL_HOLIDAY_SYNC_URL_TEMPLATE` Django setting, falling back to the built-in URL; it is not mapped directly from an environment variable in the inspected settings file); transient failures should not break the calendar and retry is delayed. Authorized operators may request a refresh from Settings. The public JSON mirror is **not itself an authoritative government API**; verify new-year holidays against the officially published Iranian calendar, particularly before consequential scheduling. Local calendar overrides can mark a facility exceptionally open. Manual fallback:

```bash
python manage.py sync_official_holidays --year 1406 --file holidays_1406.json
```

### 4.2. Tenant isolation, access and privacy

Normal users are assigned to an organization; a superuser is exceptional. Backend queryset filters, serializer/service checks and permissions must enforce this; hiding a sidebar item alone is **not access control**. An **external instructor** is associated with the using organization but has no linked `User`/formal membership. Never expose cross-organization records through scheduling, search, messaging or reporting. Use synthetic parent/child/contact data in demos and tests. Do not commit `.env`, DB snapshots, passwords, API keys, bot tokens, uploaded receipts, or user data.

<a id="en-developer"></a>
## 5. Architecture and development

| Location | Purpose |
| --- | --- |
| `src/` | Django settings and top-level URL routing |
| `accounts/` | Users, authentication/password reset, access requests, roles/permissions |
| `organizations/` | Organization models and tenancy context |
| `operations/` | Service categories, rooms, instructors, external/organization assignments |
| `scheduling/` | Programs, schedules, sessions, conflicts, instructor unavailability, calendar closures and holidays |
| `crm/` | Families/parents/children, leads/follow-ups, registrations/payments, attendance |
| `messaging/` | Mailbox, notifications, Bale targets, report scheduling/delivery |
| `reports/` | Reporting APIs |
| `core/` | Dashboard/pages, public endpoints, cross-cutting views, audits, Jalali helpers |
| `templates/` | Server-rendered HTML (panel and public) |
| `static/` | CSS and vanilla JavaScript UI behavior |
| `<app>/migrations/` | Schema/data migrations, historical compatibility |
| `deploy/`, `Dockerfile`, `compose.yaml` | Runtime packaging and operations |

Pinned packages in `requirements.txt` include **Django 6.1**, **DRF 3.18**, SimpleJWT, drf-spectacular, PostgreSQL driver, Gunicorn, WhiteNoise and Jalali/date utilities. Production uses PostgreSQL; local development may fall back to SQLite when PostgreSQL environment configuration is absent. The frontend is Django templates with JavaScript/CSS, not a separately deployed SPA.

Important routes: `/login/`, `/panel/`, `/panel/programs/` (offerings), `/panel/services/` (categories), `/panel/calendar/`, `/panel/customers/`, `/panel/registrations/`, `/panel/attendance/`, `/panel/users/`, `/panel/messages/`, `/health/`, `/admin/`, `/api/docs/`, `/api/redoc/`, `/api/schema/`.

Principal REST endpoints include `/api/services/`, `/api/programs/`, `/api/sessions/`, `/api/instructors/`, `/api/rooms/`, `/api/parents/`, `/api/children/`, `/api/registrations/`, `/api/attendance/`, `/api/messages/`, and `/api/users/`; discover actual action routes and expected payloads in OpenAPI and each module's `urls.py`/viewsets. Do not infer a writable operation merely from a list URL.

### 5.1. Local non-Docker setup

From the repository root (beside `manage.py`):

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
# Supply a local .env securely as required by your shell/environment.
python manage.py migrate
python manage.py sync_roles
python manage.py createsuperuser    # only if needed
python manage.py check
python manage.py runserver
```

`src/settings.py` is the canonical configuration reference. **A direct `python manage.py` invocation does not automatically load `.env`**: settings read `os.environ`, so explicitly export values via your shell/service manager; Docker Compose injects its `.env` through `env_file`. Environment keys include `DJANGO_ENV`, `DJANGO_DEBUG`, `DJANGO_SECRET_KEY`, `DJANGO_ALLOWED_HOSTS`, PostgreSQL `POSTGRES_*`, SMTP `EMAIL_*`, `BALE_BOT_TOKEN`, `DJANGO_TIME_ZONE`, CSRF/CORS and HTTPS proxy/security settings. **The inspected source archive did not contain `.env.example`**; create a safe `.env` if the checkout does not include a template, rather than relying on a nonexistent file. Never reuse or share credentials from a bundled `.env`.

`collectstatic` is **not normally needed** for local `runserver` development. After CSS/JS changes perform a browser hard refresh; restart the app when needed. Execute migrations when the patch introduces model/schema changes.

### 5.2. Test and patch discipline

```bash
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test
# production-configured environment only:
python manage.py check --deploy
```

Apply sequential patches only against the expected code baseline:

```bash
git status --short
git apply --check some-change.patch
git apply some-change.patch
python manage.py migrate          # only if required by the patch
python manage.py check
python manage.py test
```

**Caution:** the original `pile3.zip` predates many changes summarized here. Verify the actual checkout/migration history rather than assuming conversation patches were applied. Never rewrite historical migrations casually; a compatibility function may still be imported by older migrations. Add regression tests for bugs and execute both backend tests and relevant RTL/mobile/desktop browser scenarios. Report unexecuted checks honestly.

<a id="en-deploy"></a>
## 6. Docker and production operations

### 6.1. Docker Compose

```bash
docker compose up -d --build
docker compose ps
docker compose logs -f
docker compose exec web python manage.py test
docker compose exec web python manage.py createsuperuser
docker compose down
```

Open `http://localhost:8000` (or the port configured by `APP_PORT`). `compose.yaml` defines:

- **`db`**: PostgreSQL 17 Alpine.
- **`web`**: Django via Gunicorn; container entrypoint runs `migrate --noinput`, `sync_roles`, and `collectstatic --noinput` when `RUN_STARTUP_TASKS=1`.
- **`nginx`**: HTTP reverse proxy serving static and uploaded media.
- **`scheduler-messages`**: periodic scheduled message processing.
- **`scheduler-reports`**: periodic scheduled report sending.

PostgreSQL, static and media are stored in **named Docker volumes**. Existing SQLite/local PostgreSQL data is **not migrated automatically** into the Docker DB. `docker compose down -v` **deletes the volumes and their DB/media data**; never run it on a non-disposable deployment without an intentional, verified backup.

Commands inside the web container use `docker compose exec web python manage.py <command>`. Compose local defaults suppress HTTPS/HSTS and include localhost origins; for production set `DOCKER_*` options, TLS, secure cookies, CSRF, allowed hosts and secrets appropriately.

### 6.2. Production checklist

1. Create a secure deployment environment, dedicated service account and least-privilege PostgreSQL credentials. Keep secrets outside version control.
2. Set `DJANGO_ENV=production`; configure **required** `DJANGO_SECRET_KEY`, `DJANGO_ALLOWED_HOSTS` and PostgreSQL variables, plus TLS/CSRF/CORS/security settings.
3. Run `python manage.py migrate`, `python manage.py sync_roles`, `python manage.py collectstatic --noinput`, `python manage.py check --deploy`, and the test suite against PostgreSQL.
4. Configure either Docker/Nginx or `deploy/systemd/` sample units with `deploy/nginx/pile-parvaneh.conf`, secure HTTPS and validate `/health/` returns HTTP 200.
5. Configure/test SMTP and Bale integration before allowing external notifications. Verify the message and report schedulers are active and monitored.
6. Schedule `deploy/scripts/backup.sh` to back up PostgreSQL (custom-format `pg_dump`) and a compressed media archive; validate an actual **restore**, not merely backup creation. The script uses `BACKUP_DIR`, `MEDIA_DIR`, `BACKUP_RETENTION_DAYS`, and PostgreSQL variables.
7. Before go-live, verify organization isolation, roles, login/password reset, session conflicts, official holidays, payment/attendance flow, receipt security, and operational log monitoring in staging.

<a id="en-ai"></a>
## 7. Instructions for GPT and coding assistants

**Treat these as change-management rules rather than speculative features:**

1. Read this README and then inspect **actual current code** for the affected modules: models, serializers, views, domain services, migrations, tests, templates and JS/CSS.
2. Map Persian UI language accurately: `Service` means **category**, `Program` means **offering**, and `ProgramSchedule` is **one of the offering's schedule slots**. Do not resurrect `ProgramType`, service schedule templates or custom schedule names.
3. Verify local branch, `git status`, schema and the full patch chain. The base ZIP is older than the accumulated patch history.
4. Preserve tenant isolation, authorized role behavior, data integrity and backwards migration compatibility. UI hiding is insufficient for security.
5. For calendar changes, cover Jalali↔Gregorian conversions, 24-hour picker behavior, timezone boundaries, recurrence, conflict detection, cancellation/makeup linkage, and attendance consistency.
6. For permissions, distinguish superuser, organization membership, external instructors, explicit permission denials, mailbox-only visibility and assignment-specific powers.
7. Use test data only; never include sensitive customer data or secrets in prompts, logs, patch files or generated archives.
8. Prefer small, reversible changes and new migrations over rewriting applied migrations. Add regression tests for observed bugs and run whatever checks the environment permits.
9. Every delivery report should specify **root cause, changed files, migrations, commands, actual tests/evidence, risks and remaining uncertainties**. Do not claim successful browser tests when only syntax checks were run.
10. In any conflict of descriptions, prioritize **verified active code and migration/test behavior**, then **accepted product rules here**, then **historical staging handoff documents**. Update this README whenever the canonical behavior changes.

---

## Documentation provenance / سابقه یکپارچه‌سازی

- **Current Django source Markdown documents consolidated into this single README:** `DEPLOYMENT.md` and `DOCKER.md` (their installation, Docker and production content is retained above, without duplicated/obsolete cross-links).
- **Additional contextual sources:** recent feature/bug-fix patch history through **2026-10-25** and current Django source modules. Their product decisions are summarized in the domain and user-guide sections; they are **not claimed to be fully verified end-to-end deployment tests**.
- **Legacy archive:** `PileParvaneh_RC16_4_13_FULL_HANDOFF_STAGING_ONLY` includes duplicate baseline/project RC-era Markdown reports and Apps Script/Sheets-era handoff materials. Their durable guidelines (staging-first, secret hygiene, reproducible tests, regressions and reversible updates) are incorporated here. Historical release-specific descriptions are intentionally **not copied verbatim** because they conflict with the active Django architecture and user-facing names.
- **Single-document policy:** Keep this project's active documentation in **`README.md`**. For new substantial features, update the relevant Persian **and** English sections together rather than creating another disconnected Markdown guide. Keep code/API/migrations as the ultimate technical reference.
