# SH-SB — سند جامع محصول، معماری و نقشه راه توسعه

**شعار:** Still Here. Still Building.  
**نام مخزن پیشنهادی:** `sh-sb`  
**نسخه سند:** 1.0  
**وضعیت:** مبنای طراحی و شروع پیاده‌سازی  
**تاریخ تدوین:** 31 دسامبر 2026  
**مجوز کد اصلی:** MIT  
**پلتفرم هدف نسخه 1.0:** Windows و Linux  
**زبان اصلی پیاده‌سازی:** Python  

---

## فهرست مطالب

1. خلاصه اجرایی
2. تصمیمات قطعی و اصول طراحی
3. چشم‌انداز، مأموریت و محدوده محصول
4. کاربران هدف و سناریوهای استفاده
5. قابلیت‌های اصلی محصول
6. معماری کلان سیستم
7. معماری Canvas و مدل پروژه یکپارچه
8. موتور گراف، سیستم نوع و تولید کد
9. طراحی بصری رابط کاربری
10. موتور اجرا و مدیریت محیط Python
11. معماری افزونه‌ها و Plugin SDK
12. Plugin Manager و مخزن افزونه‌های GitHub
13. یکپارچه‌سازی با Git و GitHub
14. یکپارچه‌سازی با Docker و فناوری‌های مهندسی نرم‌افزار
15. افزونه‌های تخصصی AI، Data Science، ML و DL
16. امنیت، مجوزها و مدیریت اسرار
17. سیستم به‌روزرسانی امن
18. ساختار ذخیره‌سازی پروژه و مهاجرت Schema
19. پشته فناوری و وابستگی‌های پیشنهادی
20. ساختار Monorepo و استانداردهای GitHub
21. تست، کیفیت، CI/CD و انتشار
22. نقشه راه مرحله‌ای با ورودی، فعالیت، خروجی و معیار پذیرش
23. برنامه شروع پیاده‌سازی و Sprintهای نخست
24. معیارهای موفقیت نسخه 1.0
25. ریسک‌ها و راهکارهای کاهش ریسک
26. تصمیمات باز و موارد خارج از محدوده نسخه 1.0
27. تعریف Done و چک‌لیست انتشار
29. الحاقیه Phase 3.1 — Hybrid IDE / Blueprint UX
28. واژه‌نامه

---

# 1. خلاصه اجرایی

SH-SB یک محیط توسعه دسکتاپ، ماژولار و متن‌باز برای ساخت نرم‌افزار با ترکیب برنامه‌نویسی بصری، کدنویسی Python، طراحی رابط کاربری، گردش‌کارهای داده و ابزارهای مهندسی نرم‌افزار است.

هدف SH-SB جایگزینی کامل IDEهای سنتی یا ارائه یک ابزار گرافیکی محدود نیست. هدف، فراهم‌کردن یک فضای کاری یکپارچه است که در آن توسعه‌دهنده بتواند:

- منطق برنامه را با Nodeها و جریان‌های داده طراحی کند.
- کد واقعی و قابل نگهداری Python تولید و ویرایش کند.
- رابط کاربری دسکتاپ را با Drag & Drop طراحی کند.
- رویدادهای رابط کاربری را به منطق Python متصل کند.
- پروژه‌ها، محیط‌ها و وابستگی‌ها را مدیریت کند.
- ابزارهای Git، GitHub، Docker، تست و کیفیت کد را به کار بگیرد.
- با نصب افزونه‌های تخصصی، محیط را برای AI Engineering، Data Science، ML، DL و حوزه‌های دیگر گسترش دهد.
- از Plugin Manager متصل به مخزن رسمی GitHub افزونه نصب و به‌روزرسانی کند.
- خود برنامه را از مسیر به‌روزرسانی قابل راستی‌آزمایی، با امکان بازیابی نسخه قبلی، به‌روز کند.

## 1.1 اصل محصول

> یک فضای کاری مشترک برای ساخت نرم‌افزار؛ با کد واقعی، ابزارهای بصری و اکوسیستم افزونه‌های تخصصی.

## 1.2 تعریف موفقیت محصول

SH-SB زمانی به هدف نسخه 1.0 رسیده است که کاربر بتواند در Windows یا Linux یک پروژه بسازد، با Canvas منطق و رابط کاربری آن را طراحی کند، کد Python واقعی تولید و اجرا کند، افزونه‌ای از Registry نصب کند، با Git و Docker کار کند، تست بگیرد و پروژه را در GitHub منتشر کند.

---

# 2. تصمیمات قطعی و اصول طراحی

تصمیمات زیر مبنای این سند هستند و تغییر آن‌ها باید از طریق Architecture Decision Record (ADR) ثبت شود.

| شناسه | تصمیم | مقدار قطعی |
|---|---|---|
| ADR-001 | نام محصول | SH-SB |
| ADR-002 | شعار | Still Here. Still Building. |
| ADR-003 | رابطه محیط‌ها | یکپارچه با Workspace و Canvas مشترک |
| ADR-004 | پلتفرم | Desktop برای Windows و Linux |
| ADR-005 | زبان اصلی | Python |
| ADR-006 | مدل توسعه | Hybrid Visual Programming |
| ADR-007 | معماری | Modular Monolith با مرزهای روشن و Plugin Architecture |
| ADR-008 | انتشار | MIT برای کد اصلی |
| ADR-009 | مخزن اصلی | GitHub |
| ADR-010 | مدیریت افزونه | Plugin Manager متصل به GitHub Registry |
| ADR-011 | به‌روزرسانی | امن، قابل راستی‌آزمایی، مرحله‌ای و دارای Rollback |
| ADR-012 | خروجی اصلی | برنامه دسکتاپ Python |
| ADR-013 | پشته UI در Phase 3.1 | PySide6 بومی و Canvas اختصاصی SH-SB؛ عدم ادغام NodeGraphQt و QTMonaco در Runtime فعلی | 
| ADR-014 | قرارداد پین و تبادل Blueprint | جداسازی Execution/Data؛ JSON مرجع؛ Python Snapshot غیرقابل اجرا و قابل بازیابی با AST |
| ADR-015 | Compiler Pipeline و IR ساختاریافته | مسیر Graph → Semantic Analysis → IR → Python AST، مستقل از Qt |
| ADR-016 | مالکیت Generated Code و Source Mapping | خروجی مدیریت‌شده، Hash/Manifest، حفاظت کد دستی و Traceback-to-Node |
| ADR-017 | چرخه عمر Execution Worker و امنیت | Process مستقل، JSONL Protocol، Stop/Timeout/Process Cleanup؛ بدون ادعای Sandbox |
| ADR-018 | Type Descriptor و تشخیص نوع پویا | اتصال داده مطابق Python، Type Hint و Diagnostics مشورتی؛ بدون Cast ضمنی |

## 2.1 اصول غیرقابل مذاکره

1. **Code Native:** خروجی بصری باید در نهایت کد واقعی Python تولید کند.
2. **One Workspace:** محیط‌های محصول باید از یک پروژه و فضای کاری مشترک استفاده کنند.
3. **Modular by Design:** قابلیت‌های تخصصی در افزونه‌ها قرار بگیرند، نه در هسته.
4. **Open Extension API:** افزونه‌ها فقط از API عمومی و نسخه‌بندی‌شده استفاده کنند.
5. **User Data First:** به‌روزرسانی، نصب افزونه یا اجرای ابزارها نباید داده کاربر را بی‌اجازه تغییر دهد.
6. **Cross-platform:** رفتار اصلی در Windows و Linux باید قابل پیش‌بینی و تست‌شده باشد.
7. **Observable:** خطاها، اجرای کد، نصب افزونه و به‌روزرسانی باید گزارش قابل بررسی داشته باشند.
8. **Incremental Delivery:** هر فاز باید خروجی قابل اجرا و معیار پذیرش داشته باشد.

---

# 3. چشم‌انداز، مأموریت و محدوده محصول

## 3.1 چشم‌انداز

ساخت یک محیط مهندسی نرم‌افزار قابل گسترش که توسعه‌دهندگان با تخصص‌های مختلف بتوانند ابزارهای خود را به آن اضافه کنند و بدون محدود شدن به یک کتابخانه یا حوزه، در یک محیط واحد کار کنند.

## 3.2 مأموریت نسخه 1.0

نسخه 1.0 باید هسته‌ای پایدار برای برنامه‌نویسی بصری و توسعه Python، طراح رابط کاربری دسکتاپ، Plugin SDK، Plugin Manager، یکپارچه‌سازی‌های پایه مهندسی نرم‌افزار و Updater امن فراهم کند.

## 3.3 محدوده داخل نسخه 1.0

- Desktop Shell برای Windows و Linux
- Canvas مشترک با Graph و UI Document قابل اتصال
- Node Editor با ورودی/خروجی‌های تایپ‌دار
- تولید کد Python از گراف
- ویرایشگر کد و نمایش کد تولیدشده
- اجرای برنامه در محیط پروژه
- Visual UI Designer برای رابط دسکتاپ مبتنی بر PySide6
- اتصال رویدادهای UI به توابع Python
- مدیریت پروژه و محیط‌های Python
- Plugin SDK نسخه‌بندی‌شده
- Plugin Manager با GitHub Registry رسمی
- نصب افزونه از Tag/Release/Commit مشخص
- مدیریت مجوزها و هشدارهای افزونه
- Git و GitHub Integration پایه
- Docker Integration پایه، در صورت نصب و دسترس‌پذیری Docker Engine
- یکپارچگی با uv، pytest و Ruff
- AI Provider Interface پایه از طریق افزونه یا Adapter
- Data/ML/AI نمونه به‌شکل افزونه‌های مرجع
- سیستم به‌روزرسانی امن Core و افزونه‌ها
- مستندات فارسی و انگلیسی
- CI و تست در Windows و Linux

## 3.4 خارج از محدوده نسخه 1.0

- خروجی Web Application به‌عنوان هدف اصلی محصول
- جایگزینی کامل VS Code، PyCharm یا Visual Studio
- همگام‌سازی بی‌نقص دوطرفه بین هر کد دلخواه Python و نمودار بصری
- اجرای امن کد ناشناس صرفاً با استفاده از subprocess
- اجرای مدل‌های بزرگ AI داخل خود Core
- نصب یا مدیریت خودکار درایور GPU و CUDA
- پشتیبانی تضمین‌شده از تمام APIهای همه کتابخانه‌های Python
- Marketplace عمومی بدون فرایند بررسی و سیاست امنیتی
- نسخه macOS در انتشار اولیه

قابلیت‌های خارج از محدوده می‌توانند در نسخه‌های بعدی یا افزونه‌های مستقل بررسی شوند.

---

# 4. کاربران هدف و سناریوهای استفاده

## 4.1 گروه‌های کاربری

| گروه | نیاز اصلی | ماژول‌های مهم |
|---|---|---|
| Python Developer | ساخت منطق، کد و تست | Canvas، Code Studio، Runtime |
| UI Developer | طراحی فرم و رابط دسکتاپ | UI Designer، Theme System |
| AI Engineer | اتصال مدل، ابزار و Agent | AI Toolkit Plugin |
| Data Scientist | پردازش و تحلیل داده | Data Science Plugin |
| ML/DL Engineer | داده، آموزش و ارزیابی مدل | ML/DL Plugin |
| Software Engineer | Git، Docker، CI و تست | Engineering Integrations |
| Plugin Developer | توسعه ابزار تخصصی | Plugin SDK و Documentation |

## 4.2 سناریوی نمونه: اپلیکیشن تحلیل داده

1. کاربر پروژه جدید می‌سازد.
2. افزونه Data Science را از Plugin Manager نصب می‌کند.
3. یک CSV را وارد پروژه می‌کند.
4. با Nodeهای مربوط به Pandas یا Polars داده را پاک‌سازی می‌کند.
5. با ابزارهای نمودارسازی خروجی می‌سازد.
6. در UI Designer داشبورد را طراحی می‌کند.
7. رویداد دکمه‌ها را به توابع Python متصل می‌کند.
8. تست‌ها را اجرا می‌کند.
9. پروژه را با Git ثبت و در GitHub منتشر می‌کند.

## 4.3 سناریوی نمونه: AI Workflow

1. کاربر افزونه AI Engineering را نصب می‌کند.
2. Provider محلی یا ابری را تنظیم می‌کند.
3. Node مربوط به Prompt، Model، Tool و Output را به هم متصل می‌کند.
4. ورودی‌ها و خروجی‌ها اعتبارسنجی می‌شوند.
5. گردش‌کار به کد Python قابل مشاهده تبدیل می‌شود.
6. اجرای آن در محیط کنترل‌شده پروژه انجام می‌شود.
7. کلیدهای API از Secret Store خوانده می‌شوند و در سورس یا فایل پروژه ذخیره نمی‌شوند.

---

# 5. قابلیت‌های اصلی محصول

## 5.1 Desktop Workspace

- پنجره اصلی چندپنلی
- Sidebar و Project Explorer
- تب‌های چندگانه
- پنل Properties
- پنل Console و Problems
- Terminal داخلی
- تنظیمات و مدیریت Theme
- فارسی و انگلیسی با پشتیبانی RTL

## 5.2 Visual Programming Studio

- Nodeهای ورودی و خروجی
- Data Pins و Execution Flow Pins
- Variables، Conditions، Loops و Functions
- Type Checking
- اتصال و گروه‌بندی Nodeها
- Undo/Redo
- جست‌وجوی Node
- ذخیره و بازیابی Graph
- Code Preview و Code Generation

## 5.3 Python Code Studio

- نمایش کد تولیدشده
- ویرایش فایل‌های Python
- Syntax Highlighting
- جست‌وجو و جایگزینی
- اجرای تست و برنامه
- نمایش خطا و Traceback
- بخش‌های محافظت‌شده برای کد تولیدی
- امکان نوشتن کد دستی در فایل‌ها یا بلوک‌های اختصاصی

## 5.4 Visual UI Designer

- Button، Label، Text Field، Checkbox، Radio، Dropdown و Table
- Layout Container و Layout Rules
- Properties Inspector
- Theme و Design Tokens
- رنگ، فونت، اندازه، فاصله، حاشیه و سایه
- Qt Style Sheets (QSS) برای استایل‌های قابل پشتیبانی Qt
- Preview با اندازه‌های مختلف
- اتصال Event به تابع Python
- تولید کد PySide6

**محدودیت نسخه 1.0:** محصول خروجی Native Desktop دارد. CSS استاندارد مرورگر مستقیماً معادل QSS نیست. در UI Designer می‌توان از Design Tokenهای مستقل استفاده کرد و آن‌ها را به استایل‌های قابل پشتیبانی Qt نگاشت کرد؛ پشتیبانی HTML/CSS کامل مرورگر خارج از هدف اصلی نسخه 1.0 است.

## 5.5 Project & Environment Manager

- ساخت، بازکردن و بستن پروژه
- انتخاب نسخه Python در محدوده پشتیبانی
- ساخت محیط مجازی برای پروژه
- نصب و قفل‌کردن وابستگی‌ها با uv
- مدیریت فایل‌های پروژه
- تنظیمات Run Configuration
- Templateهای پروژه

---

# 6. معماری کلان سیستم

## 6.1 سبک معماری

پیشنهاد نهایی برای شروع **Modular Monolith** است. این انتخاب پیچیدگی توزیع‌شده Microservices را وارد محصول دسکتاپ نمی‌کند، اما مرزهای داخلی را از ابتدا مشخص می‌کند.

ماژول‌ها از طریق Interfaceهای تعریف‌شده با هم ارتباط می‌گیرند. در صورت نیاز، برخی قابلیت‌ها مانند اجرای کد یا افزونه‌های شخص ثالث در Processهای جدا اجرا خواهند شد.

## 6.2 لایه‌ها

### A. Presentation Layer

- Main Window
- Workspace Tabs
- Unified Canvas View
- Node Editor View
- UI Designer View
- Code Editor
- Properties Inspector
- Console / Problems / Terminal
- Plugin Manager UI
- Settings UI

### B. Application Layer

Use Caseها و سرویس‌های هماهنگ‌کننده:

- CreateProject
- OpenProject
- SaveProject
- GenerateCode
- RunProject
- InstallPlugin
- UpdatePlugin
- CommitChanges
- BuildContainer
- CheckApplicationUpdates

### C. Domain/Core Layer

- Project Model
- Workspace Model
- Graph Model
- UI Document Model
- Type System
- Validation Rules
- Event Bus
- Command/Undo System
- Schema Migration
- Plugin Contracts

### D. Infrastructure Layer

- File System Storage
- SQLite (برای داده‌های محلی لازم)
- Git Adapter
- GitHub Adapter
- Docker Adapter
- Python Environment Adapter
- Update Client
- Logging و Telemetry محلی/اختیاری

### E. Extension Layer

- AI Engineering Extensions
- Data Science Extensions
- ML/DL Extensions
- Visualization Extensions
- Database Extensions
- DevOps Extensions
- Third-party Extensions

## 6.3 نمودار معماری

```mermaid
flowchart TB
    A[SH-SB Desktop Application]
    A --> P[Presentation Layer]
    A --> APP[Application Services]
    A --> CORE[Domain Core]
    A --> INF[Infrastructure Adapters]
    A --> EXT[Plugin Runtime and SDK]

    P --> P1[Workspace and Canvas]
    P --> P2[Node Editor]
    P --> P3[UI Designer]
    P --> P4[Code Studio]
    P --> P5[Plugin Manager]

    APP --> CORE
    CORE --> G[Graph Model]
    CORE --> U[UI Document Model]
    CORE --> T[Type and Validation System]
    CORE --> S[Project Storage and Migration]

    INF --> I1[Python and uv]
    INF --> I2[Git and GitHub]
    INF --> I3[Docker]
    INF --> I4[Secure Updater]

    EXT --> X1[AI Engineering]
    EXT --> X2[Data Science]
    EXT --> X3[ML and DL]
    EXT --> X4[DevOps and Databases]
```

## 6.4 وابستگی بین لایه‌ها

- Presentation نباید منطق دامنه را خودش پیاده‌سازی کند.
- Domain Core نباید به PySide6 وابسته باشد.
- Core نباید برای اجرای پایه خود به GitHub، Docker یا Provider هوش مصنوعی نیاز داشته باشد.
- Integrationها باید از طریق Interface به Application/Core وصل شوند.
- Plugin نباید مستقیماً به متغیرها یا کلاس‌های خصوصی Core متصل شود.

---

# 7. معماری Canvas و مدل پروژه یکپارچه

## 7.1 تعریف Canvas مشترک

«Canvas مشترک» به معنی یک تجربه کاری، Navigation، Selection Context، Project Context و Command/Undo Framework مشترک است.

این تصمیم به معنی یکسان‌بودن مدل داده تمام ابزارها نیست. اجزای مختلف می‌توانند مدل تخصصی خود را داشته باشند، اما باید از طریق Workspace Model و شناسه‌های پایدار با یکدیگر ارتباط بگیرند.

## 7.2 مدل‌های اصلی

- `ProjectModel`: اطلاعات عمومی پروژه، نسخه Schema و مسیرها
- `WorkspaceModel`: تب‌ها، سندهای باز و وضعیت محیط کاری
- `GraphDocument`: Nodeها، Pinها و Connectionها
- `UIDocument`: ساختار Componentها و Layout
- `CodeDocument`: فایل‌ها و بخش‌های کد
- `DesignSystem`: Theme، Tokenها و Styleها
- `IntegrationConfig`: تنظیمات اتصال سرویس‌ها
- `PluginLock`: نسخه دقیق افزونه‌های پروژه

## 7.3 حالت‌های Canvas

| حالت | مدل داده اصلی | خروجی |
|---|---|---|
| Flow Mode | GraphDocument | Python Code |
| UI Mode | UIDocument | PySide6 UI Code |
| Code Mode | CodeDocument | فایل‌های Python |
| Data Mode | GraphDocument تخصصی | Python/Data Pipeline |
| AI Mode | GraphDocument تخصصی | Python/AI Workflow |

این حالت‌ها یک Workspace دارند و می‌توانند Node، Component یا Function را از طریق ID به هم مرتبط کنند.

## 7.4 قوانین Canvas

1. تمام موجودیت‌ها شناسه پایدار و غیرقابل‌تکرار داشته باشند.
2. عملیات کاربر از طریق Command ثبت شود تا Undo/Redo ممکن باشد.
3. مدل داده از View گرافیکی مستقل باشد.
4. Canvas بتواند پروژه را بدون اجرای کد باز کند.
5. خطاهای اتصال و Type Mismatch قبل از Code Generation گزارش شوند.
6. انتخاب، Zoom، Pan، Grouping و Multi-select پشتیبانی شوند.
7. ذخیره‌سازی Graph و UI Document نسخه‌بندی شود.
8. عملیات بزرگ نباید UI Thread را مسدود کند.

## 7.5 انتخاب فنی اولیه

- PySide6 و Qt Graphics View برای Rendering و تعامل گرافیکی
- Model مستقل از View
- Command Pattern برای Undo/Redo
- JSON Schema برای Serialization
- Pydantic برای اعتبارسنجی مدل‌های داده در مرزهای مناسب

---

# 8. موتور گراف، سیستم نوع و تولید کد

## 8.1 Node Contract

هر Node باید حداقل این اطلاعات را داشته باشد:

- شناسه نوع Node
- نسخه Schema
- نام نمایشی و کلید ترجمه
- توضیحات
- ورودی‌ها و خروجی‌ها
- Type هر Pin
- مقادیر پیش‌فرض
- قواعد اعتبارسنجی
- رفتار یا ارجاع به Handler
- مشخصات Code Generation

## 8.2 Type System

نوع‌های اولیه پیشنهادی:

- `bool`
- `int`
- `float`
- `str`
- `bytes`
- `list[T]`
- `dict[K, V]`
- `tuple[...]`
- `Optional[T]`
- `Path`
- `DataFrame` (نوع افزونه‌ای)
- `Tensor` (نوع افزونه‌ای)
- `Image` (نوع افزونه‌ای)
- `Any` با هشدار مشخص

سیستم باید بتواند نوع‌های عمومی، قابل تهی‌بودن، تبدیل‌های مجاز و نوع‌های سفارشی افزونه را مدیریت کند.

## 8.3 Intermediate Representation (IR)

Graph مستقیماً به رشته کد تبدیل نشود. مسیر پیشنهادی:

`Graph Model -> Validation -> Intermediate Representation -> Python AST -> Source Code`

مزایا:

- جداسازی منطق گراف از زبان خروجی
- امکان بهینه‌سازی
- تست مستقل Code Generator
- پشتیبانی آینده از Generatorهای دیگر، در صورت نیاز

## 8.4 Python AST

از ماژول استاندارد `ast` برای ساخت AST و تولید کد استفاده شود. `ast.unparse` در نسخه‌های مناسب Python می‌تواند بخشی از فرآیند تولید متن کد باشد، اما خروجی باید با Formatter و تست‌های واقعی بررسی شود.

## 8.5 سیاست کد تولیدشده و کد دستی

در نسخه 1.0:

- Graph و UI Document منبع اصلی تولید کد بصری هستند.
- فایل‌های تولیدشده در پوشه مشخص و قابل تشخیص قرار می‌گیرند.
- کد دستی در فایل‌های جدا یا بلوک‌های سفارشی با مرز مشخص قرار می‌گیرد.
- تولید دوباره کد نباید بخش دستی کاربر را حذف کند.
- تغییر دستی کد تولیدشده باید به کاربر هشدار دهد.
- Code-to-Graph کامل برای هر Python Syntax دلخواه وعده داده نمی‌شود.

## 8.6 معیار پذیرش موتور کد

- تست برای هر نوع Node
- تست ترتیب اجرا
- تست Scope و Variable
- تست شرط و حلقه
- تست Function و Exception
- تست Syntax Validity
- اجرای برنامه نمونه و مقایسه نتیجه مورد انتظار

---

# 9. طراحی بصری رابط کاربری

## 9.1 هدف

کاربر بتواند فرم‌های دسکتاپ را با Drag & Drop بسازد و عناصر را بدون نوشتن دستی Layout به منطق Python متصل کند.

## 9.2 Componentهای اولیه

- Window
- Frame / Container
- Button
- Label
- Line Edit
- Text Edit
- Checkbox
- Radio Button
- Combo Box
- Spin Box
- Table
- List
- Tab Widget
- Menu
- Dialog
- Progress Bar

## 9.3 Design System

Design Tokenهای مستقل از Toolkit تعریف شوند:

- Color Palette
- Typography
- Spacing
- Border Radius
- Border Width
- Shadow
- Icon Size
- Component States

در زمان خروجی، Tokenها به Style قابل پشتیبانی Qt/QSS و تنظیمات PySide6 تبدیل می‌شوند.

## 9.4 Event Binding

نمونه مفهومی:

`Button.on_click -> LoginController.authenticate`

Binding باید از طریق شناسه پایدار Component و ارجاع Function ثبت شود؛ نه از طریق نام نمایشی ترجمه‌شده.

## 9.5 معیار پذیرش

ساخت یک فرم ورود، اعتبارسنجی ورودی، نمایش پیام خطا و اتصال دکمه به Function Python بدون ویرایش مستقیم Layout Code.

---

# 10. موتور اجرا و مدیریت محیط Python

## 10.1 مسئولیت‌ها

- انتخاب Interpreter
- مدیریت Virtual Environment
- نصب وابستگی‌ها
- اجرای فایل یا پروژه
- ثبت stdout و stderr
- مدیریت Exit Code
- Timeout
- توقف Process
- نمایش Traceback
- تنظیم متغیرهای محیطی

## 10.2 جداسازی اجرای کد

اجرای برنامه کاربر باید از UI Process جدا باشد تا Crash یا اجرای طولانی رابط را متوقف نکند.

**هشدار امنیتی:** `subprocess` به‌تنهایی Sandbox نیست. کد Python اجراشده با دسترسی‌های همان کاربر می‌تواند به فایل‌ها، شبکه و منابع سیستم دسترسی داشته باشد. اجرای کد ناشناس باید با محیط ایزوله سیستم‌عامل یا Container محدودشده انجام شود. Docker نیز به‌خودی‌خود مرز امنیتی کامل نیست؛ دسترسی به Docker Daemon می‌تواند دسترسی بسیار قدرتمندی به میزبان ایجاد کند.

## 10.3 مدیریت وابستگی

- استفاده از `uv` برای محیط پروژه و Lock File
- عدم نصب وابستگی افزونه‌ها در Environment اصلی برنامه
- پیشنهاد Environmentهای مجزا برای پروژه‌ها و Pluginهای سنگین
- ثبت دقیق نسخه Python و Packageها
- عدم نصب خودکار بسته‌های سنگین GPU بدون تأیید کاربر

---

# 11. معماری افزونه‌ها و Plugin SDK

## 11.1 هدف

توسعه‌دهندگان بتوانند قابلیت جدیدی بدون تغییر کد Core اضافه کنند.

## 11.2 انواع افزونه

- Node Pack
- UI Component Pack
- Integration Adapter
- Domain Toolkit
- Theme Pack
- Project Template Pack
- Developer Tool

## 11.3 Plugin Manifest

نمونه پیشنهادی `plugin.toml`:

```toml
[plugin]
id = "org.shsb.example-toolkit"
name = "Example Toolkit"
version = "1.0.0"
api_version = "1.0"
description = "Example SH-SB extension"
author = "Example Author"
license = "MIT"
entry_point = "plugin:register"

[compatibility]
shsb_min = "1.0.0"
shsb_max = "1.x"
python_min = "3.12"

[permissions]
project_read = true
project_write = false
network = false
subprocess = false
secrets_access = false
```

Manifest واقعی باید با JSON Schema یا TOML Schema تعریف‌شده اعتبارسنجی شود. مجوزهای افزونه باید صریح باشند و درخواست دسترسی حساس در UI به کاربر نشان داده شود.

## 11.4 APIهای SDK

| API | مسئولیت |
|---|---|
| Node API | ثبت Node و Pin |
| Component API | ثبت UI Component |
| Command API | تعریف فرمان |
| Event API | دریافت رویدادهای عمومی |
| Project API | دسترسی کنترل‌شده به پروژه |
| Settings API | تنظیمات افزونه |
| Storage API | ذخیره داده افزونه |
| Task API | اجرای کار زمان‌بر |
| Integration API | اتصال به سرویس بیرونی |
| Localization API | ترجمه متن‌ها |

## 11.5 چرخه عمر Plugin

`Discovered -> Verified -> Installed -> Validated -> Enabled -> Running -> Disabled/Removed`

هر مرحله باید قابل گزارش و قابل بازیابی باشد.

## 11.6 سازگاری و وابستگی‌ها

- نسخه API مستقل از نسخه برنامه باشد.
- افزونه محدوده نسخه Core سازگار را اعلام کند.
- وابستگی‌ها قفل و ثبت شوند.
- نصب Plugin ناسازگار متوقف شود.
- در زمان حذف Plugin، داده پروژه بدون اجازه کاربر حذف نشود.

## 11.7 اجرای افزونه

افزونه‌های رسمی و مورد اعتماد می‌توانند درون Process اجرا شوند، اما این اجرا باید با سیاست اعتماد روشن باشد. افزونه‌های ناشناس یا دارای دسترسی حساس باید تا حد امکان در Process جدا و با IPC محدود اجرا شوند. Process جدا به‌تنهایی Sandbox کامل نیست.

---

# 12. Plugin Manager و مخزن افزونه‌های GitHub

## 12.1 معماری Registry

- Registry یک مخزن رسمی GitHub با فهرست و Metadata افزونه‌هاست.
- سورس هر افزونه در Repository مستقل قرار می‌گیرد.
- Registry باید URL، شناسه، نسخه، Commit/Tag، سازگاری، مجوز، وابستگی و سطح اعتماد را نگهداری کند.
- نسخه نصب‌شده باید به Commit مشخص Pin شود.

## 12.2 فرایند نصب

1. جست‌وجوی افزونه در Registry
2. دریافت Metadata
3. اعتبارسنجی ساختار و Schema
4. نمایش نویسنده، مجوز، نسخه، سازگاری و دسترسی‌ها
5. دریافت Release یا Clone مخزن
6. Checkout نسخه یا Commit مشخص
7. بررسی Hash و امضای انتشار در صورت ارائه
8. بررسی وابستگی و مجوز Packageها
9. نصب در محیط مجزا
10. اعتبارسنجی و فعال‌سازی با تأیید کاربر

## 12.3 سیاست Trust

- Official: افزونه رسمی با فرایند Review
- Verified Community: ناشر یا بسته بررسی‌شده طبق سیاست پروژه
- Community: افزونه شخص ثالث بدون تأیید رسمی
- Unknown/Unverified: هشدار جدی و فعال‌سازی اختیاری و محدود

این برچسب‌ها تضمین امنیت مطلق نیستند؛ فقط سطح بررسی و منشأ را توضیح می‌دهند.

## 12.4 به‌روزرسانی افزونه

- نمایش Changelog
- مقایسه نسخه فعلی و جدید
- نمایش تغییر Permissionها
- بررسی تغییر Dependencyها
- Backup نسخه فعلی
- نصب نسخه جدید در Staging
- فعال‌سازی پس از اعتبارسنجی
- Rollback در صورت شکست

## 12.5 امنیت GitHub Token

- استفاده از کمترین سطح دسترسی لازم
- ترجیح OAuth Device Flow یا روش رسمی امن
- ذخیره Token در سیستم Secret Store/Keyring
- عدم ذخیره Token در Registry، Log یا Project File
- پشتیبانی از کار بدون Login برای مخزن‌های عمومی

---

# 13. یکپارچه‌سازی Git و GitHub

## 13.1 Git Integration

قابلیت‌های نسخه اولیه:

- تشخیص Repository
- Status
- Diff
- Stage / Unstage
- Commit
- Branch
- Checkout
- Merge پایه
- Pull / Push
- Resolve Conflict با ارجاع به ابزار مناسب
- نمایش History

## 13.2 GitHub Integration

- Login و اتصال حساب
- نمایش Repositoryها
- Create Repository
- Push و Pull
- نمایش Issues و Pull Requests در سطح پایه
- نمایش وضعیت GitHub Actions
- ساخت Release برای پروژه‌های مناسب

## 13.3 اصل طراحی

Git باید مستقل از GitHub کار کند. کاربر باید بتواند از Git محلی یا Git Server دیگری استفاده کند، حتی اگر حساب GitHub نداشته باشد.

## 13.4 پیاده‌سازی

استفاده از Git CLI به‌عنوان مرجع عملیات اصلی توصیه می‌شود. اجرای فرمان‌ها باید با آرگومان‌های جداگانه و بدون Shell String ناامن انجام شود. خروجی، Exit Code و خطاها باید کنترل شوند.

---

# 14. Docker و فناوری‌های مهندسی نرم‌افزار

## 14.1 Docker Integration

قابلیت‌های پایه:

- تشخیص Docker Engine
- نمایش وضعیت Daemon
- Build Image
- Run / Stop Container
- نمایش Logs
- نمایش وضعیت و Ports
- مدیریت Imageها و Containerهای پروژه
- Dockerfile Preview
- Docker Compose Up/Down

## 14.2 اصول امنیت Docker

- دسترسی Docker به‌صورت پیش‌فرض اجباری نباشد.
- وضعیت دسترسی Docker Socket/Daemon به کاربر توضیح داده شود.
- افزونه ناشناس نباید آزادانه Docker را کنترل کند.
- Mount کردن مسیرهای میزبان نیازمند نمایش و تأیید روشن باشد.
- استفاده از Privileged Container پیش‌فرض نباشد.
- Secretها نباید در Image Layer یا Log قرار بگیرند.

## 14.3 ابزارهای مکمل

| ابزار | Integration مورد انتظار |
|---|---|
| uv | Environment و Dependency |
| pytest | Test Runner و گزارش |
| Ruff | Lint و Format |
| MyPy | Static Type Check |
| Git | Version Control |
| GitHub Actions | CI Status |
| Docker Compose | سرویس‌های چندکانتینری |
| SQLite/PostgreSQL | Database Tools |
| Jupyter | از طریق افزونه تخصصی |

Integrationها باید Adapter مستقل داشته باشند و نبود ابزار خارجی نباید باعث Crash برنامه شود.

---

# 15. افزونه‌های تخصصی AI، Data Science، ML و DL

## 15.1 AI Engineering Toolkit

قابلیت‌های پیشنهادی:

- Model Provider Adapters
- Prompt Builder
- Structured Output
- Tool Calling
- Agent Workflow
- RAG Pipeline
- Embedding
- Vector Database Connector
- Evaluation
- Observability
- اتصال به مدل محلی و سرویس ابری

Providerهای احتمالی: Ollama و ارائه‌دهندگان API سازگار با قراردادهای عمومی. پشتیبانی هر Provider باید در Plugin یا Adapter مستقل باشد.

## 15.2 Data Science Toolkit

- NumPy
- Pandas
- Polars
- SciPy
- Matplotlib
- Seaborn
- Plotly
- SQL Connectors
- Data Cleaning
- Data Validation

## 15.3 ML/DL Toolkit

- Scikit-learn
- PyTorch
- TensorFlow
- Dataset Management
- Training Loop Templates
- Experiment Tracking
- Model Evaluation
- Checkpoint Management
- ONNX Tools

## 15.4 مدیریت وابستگی‌های سنگین

کتابخانه‌هایی مانند PyTorch و TensorFlow می‌توانند وابستگی‌های بزرگ و سازگاری‌های خاص CPU/GPU داشته باشند. SH-SB نباید همه آن‌ها را در Python Environment اصلی خود نصب کند.

راهکار:

- Environment پروژه یا Plugin مستقل
- نمایش نسخه Python و پلتفرم
- بررسی سازگاری نصب
- انتخاب CPU/GPU در صورت پشتیبانی
- هشدار درباره نیازمندی‌های CUDA/Driver
- عدم نصب یا تغییر Driver بدون اقدام صریح کاربر

## 15.5 معیار افزونه‌های مرجع

حداقل سه Plugin مرجع باید ارائه شود:

1. Data Science Starter
2. AI Engineering Starter
3. Software Engineering Toolkit

هر کدام باید Manifest، تست، مستندات، نمونه پروژه و مجوز مشخص داشته باشند.

---

# 16. امنیت، مجوزها و مدیریت اسرار

## 16.1 طبقه‌بندی دارایی‌ها

- Source Code
- Project Data
- Credentials / API Keys
- Plugin Sources
- Update Metadata
- Runtime Processes
- External Service Tokens

## 16.2 Secret Management

- استفاده از OS Keyring یا Credential Store
- عدم ذخیره Secret در فایل Project
- ماسک‌کردن مقادیر حساس در Log
- امکان حذف و تعویض Token
- محدودسازی Scope توکن‌های GitHub

## 16.3 مدل Permission افزونه

مجوزهای نمونه:

- `project_read`
- `project_write`
- `filesystem_read`
- `filesystem_write`
- `network`
- `subprocess`
- `docker_access`
- `secrets_access`
- `environment_install`

مجوز باید به‌صورت قابل فهم توضیح داده شود. تغییر Permission در نسخه جدید Plugin باید دوباره تأیید کاربر را لازم داشته باشد.

## 16.4 امنیت اجرای کد

- اجرای برنامه در Process جدا
- Timeout و امکان Stop
- محدودیت خروجی Log
- ثبت Exit Code
- مسیرهای مجاز پروژه
- هشدار برای اجرای کد ناشناس
- استفاده اختیاری از Container یا OS Sandbox برای کد غیرقابل اعتماد

## 16.5 زنجیره تأمین نرم‌افزار

- Pin کردن Dependencyها
- بررسی مجوز وابستگی‌ها
- تولید SBOM برای Release
- اسکن وابستگی‌ها
- امضای Artifactهای انتشار
- جلوگیری از اجرای اسکریپت نصب ناشناس بدون تأیید

---

# 17. سیستم به‌روزرسانی امن

## 17.1 اهداف

- بررسی نسخه جدید
- راستی‌آزمایی منشأ و صحت فایل
- دانلود در محل موقت
- جلوگیری از نصب ناقص
- حفظ داده پروژه و تنظیمات کاربر
- Rollback در شکست
- مدیریت کانال Stable و Beta

## 17.2 معماری پیشنهادی

- Update Checker داخل برنامه
- Release Metadata
- Signature Verification
- Download Manager
- Staging Directory
- External Updater Helper
- Atomic Switch/Replace تا حد امکان
- Backup و Rollback

## 17.3 زنجیره اعتماد

صرف استفاده از HTTPS یا Hash فایل کافی نیست. SH-SB باید از Metadata امضاشده و کلیدهای اعتماد قابل مدیریت استفاده کند. توصیه می‌شود طراحی Update Repository بر اساس اصول The Update Framework (TUF) باشد یا از پیاده‌سازی معتبر و سازگار استفاده کند؛ طراحی رمزنگاری اختصاصی از صفر انجام نشود.

## 17.4 فرایند به‌روزرسانی

1. دریافت Metadata نسخه جدید
2. اعتبارسنجی امضا و زمان اعتبار Metadata
3. بررسی پلتفرم و سازگاری
4. نمایش Release Notes و اندازه دانلود
5. دانلود Artifact به Staging
6. بررسی Hash و امضای Artifact
7. بررسی فضای دیسک و سلامت بسته
8. بستن برنامه و اجرای Updater مستقل
9. نصب یا جابه‌جایی نسخه
10. اجرای Health Check
11. تأیید نسخه جدید یا Rollback

## 17.5 انتشار بر اساس سیستم‌عامل

- Windows: Installer امضاشده و Updater مستقل
- Linux: در انتشار اولیه AppImage یا بسته‌بندی مشخص؛ در صورت استفاده از DEB/RPM/Flatpak، به‌روزرسانی باید با مدل توزیع همان بسته سازگار باشد.

به‌روزرسانی مستقیم فایل‌های تحت مدیریت Package Manager توزیع Linux نباید با مکانیزم موازی و ناسازگار انجام شود.

## 17.6 معیار پذیرش

آزمایش خرابی دانلود، Metadata نامعتبر، امضای نامعتبر، قطع برق/Process در مرحله نصب، نسخه ناسازگار و شکست Health Check باید نشان دهد که نسخه قبلی قابل بازیابی است و فایل‌های پروژه دست‌نخورده باقی می‌مانند.

---

# 18. ساختار ذخیره‌سازی پروژه و مهاجرت Schema

## 18.1 ساختار پیشنهادی پروژه

```text
my_project/
├── project.shsb.json
├── pyproject.toml
├── uv.lock
├── README.md
├── .gitignore
│
├── src/
│   ├── main.py
│   ├── modules/
│   └── generated/
│
├── visual/
│   ├── graphs/
│   ├── ui/
│   └── workflows/
│
├── assets/
├── tests/
├── examples/
│
└── .shsb/
    ├── workspace.json
    ├── settings.json
    ├── plugin-lock.json
    └── cache/
```

## 18.2 قواعد مهم

- فایل‌های اصلی پروژه از Cache جدا باشند.
- Cache قابل حذف و بازسازی باشد.
- Secret داخل Project ذخیره نشود.
- شناسه Node و Component پایدار باشد.
- نام نمایشی قابل ترجمه باشد، شناسه داخلی نه.
- فایل‌های Generated از فایل‌های دستی تفکیک شوند.
- فایل Lock افزونه نسخه دقیق Plugin را ثبت کند.
- فایل‌های مربوط به محیط محلی کاربر، در صورت نیاز، در `.gitignore` قرار بگیرند.

## 18.3 Schema Versioning

هر فایل مدل باید Schema Version داشته باشد. در زمان بازکردن پروژه قدیمی:

1. نسخه Schema خوانده شود.
2. امکان Migration بررسی شود.
3. قبل از تغییر، Backup ساخته شود.
4. Migration روی نسخه کپی‌شده اجرا شود.
5. نتیجه اعتبارسنجی شود.
6. در صورت شکست، فایل اصلی حفظ شود.

---

# 19. پشته فناوری و وابستگی‌های پیشنهادی

| لایه | انتخاب اولیه | توضیح |
|---|---|---|
| زبان | Python 3.12+ | نسخه شروع محافظه‌کارانه؛ نسخه‌های بعد پس از تست افزوده شوند |
| GUI | PySide6 / Qt 6 | Desktop چندسکویی |
| Graph Rendering | Qt Graphics View | کنترل Canvas و Nodeها |
| Model Validation | Pydantic | اعتبارسنجی داده و قراردادها |
| Code Generation | `ast` | تولید AST و Python Code |
| Project Data | JSON | قابل خواندن و Versionable |
| Local DB | SQLite | داده‌های ساختاریافته محلی در صورت نیاز |
| Package Manager | uv | محیط و Dependency |
| Testing | pytest | Unit و Integration |
| Lint | Ruff | بررسی و قالب‌بندی |
| Type Checking | MyPy یا ابزار هم‌ارز | به‌صورت تدریجی |
| Git | Git CLI | عملیات نسخه‌بندی |
| GitHub | GitHub CLI/API | عملیات سرویس GitHub |
| Docker | Docker SDK/CLI | کنترل Engine با Adapter |
| Secrets | OS Keyring | ذخیره Credential |
| Build | PyInstaller یا Nuitka | ارزیابی با نمونه واقعی |
| CI/CD | GitHub Actions | Windows و Linux |
| Docs | MkDocs | مستندات دو زبانه |

**اصل:** نسخه دقیق وابستگی‌ها باید در `pyproject.toml` و `uv.lock` ثبت شود. انتخاب نسخه نهایی کتابخانه‌ها قبل از ساخت Proof of Concept و بررسی سازگاری انجام نشود.

---

# 20. ساختار Monorepo و استانداردهای GitHub

## 20.1 ساختار پیشنهادی

```text
sh-sb/
├── src/
│   └── shsb/
│       ├── app/
│       ├── core/
│       │   ├── project/
│       │   ├── workspace/
│       │   ├── graph/
│       │   ├── ui_model/
│       │   ├── typesystem/
│       │   ├── commands/
│       │   └── migration/
│       ├── desktop/
│       ├── canvas/
│       ├── codegen/
│       ├── runtime/
│       ├── plugin_api/
│       ├── plugin_manager/
│       ├── integrations/
│       │   ├── git/
│       │   ├── github/
│       │   ├── docker/
│       │   └── python_env/
│       ├── updater_client/
│       └── localization/
│
├── plugins/
│   ├── example/
│   ├── data_science_starter/
│   ├── ai_engineering_starter/
│   └── software_engineering_starter/
│
├── tests/
│   ├── unit/
│   ├── integration/
│   ├── ui/
│   ├── security/
│   └── e2e/
│
├── docs/
│   ├── en/
│   └── fa/
│
├── examples/
├── scripts/
├── packaging/
├── .github/
│   ├── workflows/
│   ├── ISSUE_TEMPLATE/
│   └── PULL_REQUEST_TEMPLATE.md
│
├── pyproject.toml
├── uv.lock
├── LICENSE
├── README.md
├── CONTRIBUTING.md
├── CODE_OF_CONDUCT.md
├── SECURITY.md
└── CHANGELOG.md
```

## 20.2 Repositoryهای جداگانه در آینده

در شروع، Monorepo توصیه می‌شود. پس از پایدارشدن APIها و شکل‌گیری مشارکت‌کننده مستقل، می‌توان این مخازن را جدا کرد:

- `sh-sb-plugin-registry`
- `sh-sb-plugin-sdk` (در صورت نیاز به چرخه انتشار مستقل)
- `sh-sb-docs`
- Repositoryهای افزونه رسمی

## 20.3 قواعد مشارکت

- Conventional Commits
- Pull Request اجباری برای تغییرات اصلی
- تست موفق قبل از Merge
- Review برای تغییرات امنیتی و Updater
- Changelog برای قابلیت‌های کاربرمحور
- Semantic Versioning برای Core و Plugin API
- Issue Template و Bug Report Template

## 20.4 مجوز MIT

فایل `LICENSE` باید متن رسمی MIT را داشته باشد. تمام فایل‌های اختصاصی SH-SB تحت MIT منتشر می‌شوند، مگر آنکه در مسیر یا بسته‌ای مجوز جداگانه اعلام شده باشد. مجوز وابستگی‌ها باید رعایت شود و متن مجوز آن‌ها در بسته‌بندی مناسب همراه محصول ارائه شود.

---

# 21. تست، کیفیت، CI/CD و انتشار

## 21.1 سطوح تست

### Unit Tests

- Project Model
- Graph Validation
- Type System
- Code Generator
- Plugin Manifest Parser
- Registry Parser
- Update Metadata Verification

### Integration Tests

- ذخیره و بازیابی پروژه
- نصب Plugin آزمایشی
- اجرای برنامه در Environment پروژه
- عملیات Git
- تعامل Docker با محیط آزمایشی
- Migration پروژه

### UI Tests

- باز و بسته کردن پنل‌ها
- تغییر زبان و Theme
- Drag & Drop
- Undo/Redo
- اتصال Nodeها
- بازکردن و ذخیره پروژه

### Security Tests

- Manifest مخرب یا نامعتبر
- Plugin ناسازگار
- تغییر Permission
- Registry Metadata نامعتبر
- Artifact با Hash نادرست
- Update امضانشده
- مسیرهای فایل غیرمجاز
- Log حاوی Secret

### End-to-End Tests

سناریوی کامل ساخت یک اپلیکیشن کوچک، تولید کد، اجرای تست و ثبت Git.

## 21.2 CI Matrix

حداقل بررسی‌ها:

- Windows x64
- Linux x64
- Python نسخه پایه پشتیبانی‌شده
- Static Checks
- Unit Tests
- Integration Tests منتخب
- Build Smoke Test

معماری ARM Linux یا توزیع‌های خاص می‌توانند پس از پایدارشدن نسخه اولیه اضافه شوند.

## 21.3 Release Pipeline

1. اجرای تست‌ها
2. Static Analysis
3. بررسی Dependency
4. ساخت SBOM
5. ساخت Artifact
6. تست نصب روی سیستم تمیز
7. امضای Artifact در صورت پیکربندی انتشار
8. انتشار GitHub Release
9. تولید Update Metadata امضاشده
10. انتشار Changelog

---

# 22. نقشه راه مرحله‌ای با ورودی، فعالیت، خروجی و معیار پذیرش

**روش تخمین:** زمان‌ها برای توسعه تک‌نفره با حدود 20 تا 30 ساعت کار هفتگی تخمینی‌اند. زمان واقعی به پیچیدگی UI، مشکلات سازگاری و کیفیت مورد انتظار بستگی دارد. فازها در بعضی بخش‌ها می‌توانند موازی یا هم‌پوشان شوند، اما معیار خروجی هر فاز باید حفظ شود.

## Phase 0 — Research, Product Definition & Architecture

**زمان تخمینی:** 2 تا 3 هفته

**هدف:** تبدیل چشم‌انداز به قرارداد فنی قابل پیاده‌سازی.

**ورودی مورد نیاز:**
- تصمیمات قطعی بخش 2
- سناریوهای کاربران
- محیط توسعه Windows و Linux
- فهرست قابلیت‌های نسخه 1.0

**فعالیت‌ها:**
- ثبت ADRها
- طراحی User Journey
- ساخت Wireframe اولیه
- Proof of Concept برای PySide6 و Canvas
- طراحی مدل پروژه
- طراحی Plugin Contract اولیه
- طراحی مدل امنیت و Update
- بررسی وابستگی‌ها و مجوزها

**خروجی مورد نیاز:**
- سند معماری تأییدشده
- ADRها
- Wireframeهای اولیه
- مدل Project و Graph نسخه اولیه
- تصمیم پشته فناوری
- Backlog اولویت‌بندی‌شده

**معیار پذیرش:**
- مسیر ساخت و ذخیره پروژه مشخص باشد.
- Proof of Concept Canvas روی Windows و Linux اجرا شود.
- وابستگی‌های اصلی و مجوز آن‌ها بررسی شده باشد.
- مرز Core و Plugin مستند شده باشد.

## Phase 1 — Repository & Development Foundation

**زمان تخمینی:** 2 تا 3 هفته

**هدف:** ساخت پایه توسعه و کنترل کیفیت.

**ورودی مورد نیاز:**
- خروجی Phase 0
- حساب و Repository GitHub
- Python و uv
- Git و ابزار CI

**فعالیت‌ها:**
- ساخت Monorepo
- ایجاد ساختار `src/`
- تنظیم `pyproject.toml` و `uv.lock`
- راه‌اندازی pytest و Ruff
- افزودن README و MIT License
- تنظیم GitHub Actions برای Windows و Linux
- تعریف Logging و Error Handling
- تعریف الگوی Pull Request و Commit

**خروجی مورد نیاز:**
- Repository قابل نصب
- Pipeline تست اولیه
- ساختار ماژولار
- راهنمای توسعه محلی

**معیار پذیرش:**
- نصب محیط در Windows و Linux موفق باشد.
- تست نمونه در CI پاس شود.
- Lint بدون خطای بحرانی اجرا شود.

## Phase 2 — Desktop Shell & Workspace

**زمان تخمینی:** 3 تا 4 هفته

**هدف:** ساخت چارچوب رابط کاربری.

**ورودی مورد نیاز:**
- Repository پایه
- Wireframe
- قرارداد Workspace

**فعالیت‌ها:**
- Main Window
- Sidebar و Project Explorer
- Dock Panels
- Tab System
- Status Bar
- Theme Manager
- Localization فارسی/انگلیسی
- RTL پایه
- Settings Dialog

**خروجی مورد نیاز:**
- برنامه دسکتاپ قابل اجرا
- Workspace اولیه
- تغییر زبان و تم
- پنل‌های قابل مدیریت

**معیار پذیرش:**
- برنامه روی هر دو سیستم‌عامل اجرا شود.
- تغییر زبان و تم بدون Restart در حد پشتیبانی‌شده انجام شود.
- باز و بسته‌شدن پنل‌ها موجب Crash نشود.

## Phase 3 — Unified Canvas & Graph Engine

**زمان تخمینی:** 5 تا 7 هفته

**هدف:** ساخت Canvas و موتور گراف.

**ورودی مورد نیاز:**
- Desktop Shell
- مدل Graph
- Node/Pin Contract
- Command System

**فعالیت‌ها:**
- Canvas Scene/View
- Node Rendering
- Pins و Connections
- Drag & Drop
- Pan/Zoom
- Selection و Grouping
- Undo/Redo
- Graph Serialization
- Type Validation اولیه

**خروجی مورد نیاز:**
- Node Editor قابل استفاده
- ذخیره و بازیابی Graph
- عملیات ویرایش قابل Undo/Redo

**معیار پذیرش:**
- نمودار با حداقل 30 Node و 50 Connection ذخیره و بازیابی شود.
- اتصالات نامعتبر شناسایی شوند.
- عملیات اصلی در UI Thread موجب Freeze محسوس نشوند.

## Phase 3.1 — Hybrid IDE / Blueprint Workspace

**زمان تخمینی:** 3 تا 5 هفته توسعه تکمیلی، جدا از مدت صرف‌شده برای Phase 3

**هدف:** تبدیل Canvas به تجربه کاری واقعی Code + Blueprint با یک مدل سند و یک مدل گراف مشترک.

**ورودی مورد نیاز:**
- Phase 3 Graph Engine و Command Stack
- Desktop Shell و Project Explorer
- قرارداد AST و Project Symbol Reference
- تصمیمات ADR-013 و ADR-014

**فعالیت‌ها:**
- Welcome Page و Recent Projects
- ساخت/بازکردن پروژه و مدیریت پایه فایل‌ها
- Docking، Floating، بستن پنل‌ها و ذخیره چیدمان
- Code/Blueprint paired tabs
- Python AST indexing و function reference nodes بین فایل‌ها
- پین‌های Execution و Data با اعتبارسنجی مستقل
- Blueprint node renderer اختصاصی و Inspector
- بازکردن JSON و Python Snapshot به حالت Blueprint
- ذخیره پشتیبان JSON و Python Snapshot
- آزمون‌های UI و مدل روی Windows و Linux
- تست تعاملی دسکتاپ و ثبت گزارش پذیرش

**خروجی مورد نیاز:**
- Workspace چندسندی Code/Blueprint
- Project Explorer قابل استفاده
- Canvas با پین‌های جریان اجرا و داده
- رفت‌وبرگشت ایمن بین Blueprint JSON و Python Snapshot
- مستندات و ADRهای به‌روزشده

**معیار پذیرش:**
- اجرای تازه برنامه با Welcome شروع شود.
- پنل‌ها قابل جابه‌جایی، شناور و بازیابی چیدمان باشند.
- Code و Blueprint فایل Python یک Session مشترک داشته باشند.
- Function سطح بالای فایل دیگر به شکل Reference Node قابل استفاده باشد.
- اتصال Execution به Data و برعکس رد شود.
- JSON و Python Snapshot بدون اجرای کد قابل بازیابی باشند.
- CI روی Windows و Ubuntu سبز باشد.
- تست دسکتاپ واقعی روی هر دو سیستم‌عامل ثبت و تأیید شده باشد.

**مرز فاز:** Python Snapshot فقط نسخه ساختاری Graph است؛ Code Generation اجرایی و Graph Runtime در Phase 4 قرار دارند. ادغام کتابخانه‌های خارجی فقط از مسیر ADR و بررسی مجوز/سازگاری ممکن است.

## Phase 4 — Python Engine & Code Generation

**وضعیت:** Specification و Backlog تدوین شده‌اند؛ پیاده‌سازی موتور هنوز آغاز نشده است.

**زمان تخمینی اولیه:** ۵ تا ۶ هفته در نسخه قبلی نقشه‌راه. این عدد تعهد زمانی نیست؛ پس از تکمیل یک Vertical Slice از Graph تا IR در P4.1 باید مجدداً برآورد شود.

**هدف:** تبدیل Blueprint به برنامه Python معتبر و قابل اجرا، با حفظ کد دستی، اجرای غیرمسدودکننده و اتصال خطا به Node اصلی.

**اسناد مبنا:**
- `Docs/PHASE_4_PYTHON_ENGINE_SPEC.md` — قرارداد فنی کامل
- `Docs/PHASE_4_BACKLOG.md` — Backlog اجرایی و وابستگی Taskها
- `Docs/ADR/ADR-015-compiler-pipeline-and-structured-ir.md`
- `Docs/ADR/ADR-016-generated-code-ownership-and-source-mapping.md`
- `Docs/ADR/ADR-017-execution-worker-lifecycle-and-security.md`
- `Docs/ADR/ADR-018-python-dynamic-types-and-static-diagnostics.md`

**ورودی موردنیاز:**
- Phase 3 / 3.1 Graph Engine و Hybrid IDE
- قرارداد Node و Pin و ذخیره‌سازی نسخه‌دار
- Python Project/Environment Adapter
- تصمیمات معماری تأییدشده Phase 4.1

### Milestoneهای Phase 4

1. **P4.1 — Contracts, Node Registry & IR:** Node Definition، Type Descriptor، Semantic Validation، Scope، Execution Semantics و IR نسخه‌دار.
2. **P4.2 — Built-in Nodes & Semantics:** Variable، Operators، Branch، Loop، Function، Import، I/O، Container و Exception.
3. **P4.3 — Python AST Generator:** تولید قطعی کد، Code Preview/Diff، Manifest، Source Map و حفاظت از کد دستی.
4. **P4.4 — Environment & Runtime Worker:** Run Configuration، انتخاب Interpreter، Worker Process، JSONL Protocol، Console، Stop/Timeout و Cleanup.
5. **P4.5 — IDE Integration & Acceptance:** Problems، Console، Run History، Traceback-to-Node و پنج پروژه پذیرش.

**خروجی موردنیاز:**
- Graph به IR معتبر و قابل تست تبدیل شود.
- IR به Python AST و Source قطعی تبدیل شود.
- Generated Code از فایل دستی جدا و در برابر بازنویسی ناخواسته محافظت شود.
- اجرای برنامه در Worker مستقل انجام شود و GUI مسدود نشود.
- Traceback به Node مبدأ قابل هدایت باشد.

**معیار پذیرش:**
- پنج پروژه Calculator، Number Guessing، Student Grade Manager، Multi-Module App و File Processing بدون ویرایش دستی کد Generated تولید و اجرا شوند.
- خروجی Python در نسخه‌های پشتیبانی‌شده Syntax معتبر و نتیجه قابل تکرار داشته باشد.
- Nodeهای MVP تست مثبت و منفی مستقل داشته باشند.
- Code Generation قطعی باشد و کد دستی را بی‌اجازه تغییر ندهد.
- Stop، Timeout، Crash و خروج برنامه باعث باقی‌ماندن Worker/Child Process نشوند.
- Traceback به Node مربوطه متصل شود.
- CI و سناریوهای Runtime روی Windows و Ubuntu موفق باشند.

**قواعد معماری:**
- Graph مستقیماً به String تبدیل نمی‌شود؛ IR واسطه اجباری است.
- IR و Compiler از Qt مستقل‌اند.
- اتصال Data مطابق Python پویاست؛ Annotation به‌تنهایی مانع اتصال یا عامل Cast ضمنی نیست.
- Execution/Data همچنان دو خانواده مجزا هستند.
- Worker Process به‌تنهایی Sandbox محسوب نمی‌شود.
- Preview هیچ کدی را اجرا نمی‌کند و Run فقط با اقدام صریح کاربر انجام می‌شود.
- تولید مجدد فایل دستی یا Generated ویرایش‌شده بدون Diff و تأیید مجاز نیست.

**مرز فاز:** Debugger کامل، async/concurrent graph، decompiler عمومی Python، sandbox سخت‌گیرانه، Plugin SDK و Nodeهای AI/ML در MVP این فاز نیستند.

## Phase 5 — Visual UI Designer

**زمان تخمینی:** 5 تا 7 هفته

**هدف:** طراحی رابط Native Desktop از طریق Canvas.

**ورودی مورد نیاز:**
- Workspace و Canvas
- Project Model
- Code Generator
- Component Schema

**فعالیت‌ها:**
- Component Tree
- Drag & Drop Components
- Properties Inspector
- Layout Rules
- Theme Tokens
- QSS Mapping
- Event Binding
- PySide6 Code Generation
- Preview

**خروجی مورد نیاز:**
- فرم دسکتاپ قابل طراحی
- اتصال Button و Input به Python Function
- کد PySide6 تولیدشده

**معیار پذیرش:**
- ساخت برنامه نمونه دارای فرم، دکمه، ورودی، اعتبارسنجی و پیام نتیجه ممکن باشد.
- تولید مجدد کد، قسمت دستی محافظت‌شده را حذف نکند.

## Phase 6 — Plugin SDK & Runtime Contract

**زمان تخمینی:** 4 تا 5 هفته

**هدف:** ایجاد API پایدار برای افزونه‌ها.

**ورودی مورد نیاز:**
- Core اولیه
- Node API
- Component API
- Plugin Manifest Schema
- Permission Model

**فعالیت‌ها:**
- Plugin Discovery
- Manifest Validation
- Registration API
- Lifecycle Hooks
- Settings API
- Event API
- Permission Handling
- Compatibility Check
- Example Plugin
- Developer Documentation

**خروجی مورد نیاز:**
- SDK اولیه
- Example Plugin
- مستندات توسعه افزونه

**معیار پذیرش:**
- Plugin خارجی بتواند بدون تغییر Core یک Node و یک Panel اضافه کند.
- ناسازگاری نسخه و Permission نامعتبر تشخیص داده شود.

## Phase 7 — GitHub Plugin Registry & Plugin Manager

**زمان تخمینی:** 4 تا 5 هفته

**هدف:** نصب و مدیریت افزونه‌ها از GitHub.

**ورودی مورد نیاز:**
- Plugin SDK
- Git CLI
- Registry Repository
- سیاست Trust و Integrity

**فعالیت‌ها:**
- Registry Schema
- Registry Client
- جست‌وجو و دسته‌بندی
- نمایش Metadata
- Git Clone/Checkout
- Pin کردن Commit
- Dependency Resolution
- Integrity Verification
- Enable/Disable
- Update/Rollback

**خروجی مورد نیاز:**
- Plugin Manager گرافیکی
- Registry رسمی
- حداقل یک Plugin قابل نصب

**معیار پذیرش:**
- نصب از Repository عمومی با نسخه مشخص انجام شود.
- Commit و Hash نصب‌شده ثبت شود.
- افزونه ناسازگار یا دارای Manifest نامعتبر نصب نشود.
- حذف یا غیرفعال‌سازی به داده پروژه آسیب نزند.

## Phase 8 — Software Engineering Integrations

**زمان تخمینی:** 4 تا 6 هفته

**هدف:** اتصال ابزارهای اصلی چرخه توسعه نرم‌افزار.

**ورودی مورد نیاز:**
- Integration API
- Plugin Manager
- Git، GitHub و Docker در محیط تست
- Python Environment Manager

**فعالیت‌ها:**
- Git Status/Diff/Commit/Branch
- GitHub Authentication و Repository
- Docker Status/Build/Run/Logs
- Docker Compose پایه
- uv Environment
- pytest Runner
- Ruff Integration
- Environment Variables و Secrets

**خروجی مورد نیاز:**
- مدیریت چرخه توسعه یک پروژه نمونه از داخل SH-SB

**معیار پذیرش:**
- پروژه بتواند Environment بسازد، تست اجرا کند، Git Commit بسازد و یک Container نمونه را مدیریت کند.
- نبود Docker یا GitHub موجب Crash نشود.

## Phase 9 — Domain Extensions

**زمان تخمینی:** 5 تا 7 هفته برای نمونه‌های اولیه؛ توسعه بالغ‌تر ادامه‌دار است.

**هدف:** اثبات قابلیت گسترش برای حوزه‌های تخصصی.

**ورودی مورد نیاز:**
- Plugin SDK پایدار
- Plugin Manager
- نمونه قرارداد کتابخانه‌ها
- محیط‌های تست مجزا

**فعالیت‌ها:**
- Data Science Starter
- AI Engineering Starter
- Software Engineering Toolkit
- Adapterهای NumPy/Pandas/Matplotlib
- Provider Adapter نمونه
- بررسی وابستگی‌های ML/DL
- مستندات و Demo

**خروجی مورد نیاز:**
- حداقل سه افزونه مستقل و قابل نصب
- پروژه‌های نمونه برای هر افزونه

**معیار پذیرش:**
- هر افزونه بدون تغییر Core نصب شود.
- وابستگی‌ها در محیط مناسب مدیریت شوند.
- حذف افزونه به محیط اصلی برنامه آسیب نزند.

## Phase 10 — Secure Update System

**زمان تخمینی:** 3 تا 5 هفته

**هدف:** به‌روزرسانی امن و قابل بازیابی.

**ورودی مورد نیاز:**
- Build Pipeline
- GitHub Releases
- Release Signing Keys
- Update Metadata Schema
- سیاست کانال Stable/Beta

**فعالیت‌ها:**
- Update Checker
- Metadata Verification
- Signature Verification
- Download/Staging
- External Updater Helper
- Backup
- Atomic Replace در حد پلتفرم
- Health Check
- Rollback
- Update Logs

**خروجی مورد نیاز:**
- Updater قابل آزمایش برای Windows و Linux
- فرایند انتشار Release قابل راستی‌آزمایی

**معیار پذیرش:**
- نصب Artifact خراب یا امضانشده رد شود.
- شکست نصب به بازیابی نسخه قبلی منجر شود.
- داده پروژه و تنظیمات کاربر حفظ شوند.

## Phase 11 — Hardening, Testing & Documentation

**زمان تخمینی:** 4 تا 6 هفته

**هدف:** آماده‌سازی نسخه Release Candidate.

**ورودی مورد نیاز:**
- تمام قابلیت‌های اصلی
- تست‌های موجود
- دو محیط Windows و Linux
- برنامه امنیت و تست

**فعالیت‌ها:**
- Unit/Integration/UI/E2E Tests
- Security Review
- Performance Profiling
- Crash Recovery
- Localization Review
- Documentation فارسی/انگلیسی
- Dependency License Review
- SBOM

**خروجی مورد نیاز:**
- Release Candidate
- گزارش تست
- گزارش مشکلات شناخته‌شده
- راهنمای کاربر و توسعه‌دهنده

**معیار پذیرش:**
- هیچ آسیب‌پذیری بحرانی شناخته‌شده باز نماند.
- مسیرهای اصلی کاربر در هر دو سیستم‌عامل تست شوند.
- نصب تمیز و اجرای نمونه‌ها موفق باشد.

## Phase 12 — Public Release 1.0

**زمان تخمینی:** 3 تا 4 هفته

**هدف:** انتشار عمومی.

**ورودی مورد نیاز:**
- Release Candidate تأییدشده
- Installer و Artifactهای نهایی
- مستندات
- سیاست پشتیبانی و گزارش خطا

**فعالیت‌ها:**
- Windows Installer
- Linux AppImage یا بسته منتخب
- Release Notes
- GitHub Release
- Documentation Site
- Quick Start
- Plugin Developer Guide
- Security Policy
- Contribution Guide

**خروجی مورد نیاز:**
- SH-SB 1.0.0
- بسته‌های نصب قابل دریافت
- مستندات عمومی
- Registry اولیه افزونه‌ها

**معیار پذیرش:**
- کاربر جدید بتواند نصب کند، پروژه بسازد، کد تولید کند، یک افزونه نصب کند، تست اجرا کند و پروژه را ذخیره کند.

## 22.1 برآورد کل زمان

جمع برآورد فازها حدود 48 تا 67 هفته کاری است. با درنظرگرفتن بازکاری، مشکلات بسته‌بندی، امنیت و سازگاری سیستم‌عامل، بازه برنامه‌ریزی مناسب برای یک توسعه‌دهنده تنها حدود 12 تا 18 ماه است. این عدد تخمین است، نه تعهد زمانی.

---

# 23. برنامه شروع پیاده‌سازی و Sprintهای نخست

## Sprint 0 — آماده‌سازی محیط

**ورودی:** تصمیمات معماری و محیط توسعه Windows/Linux  
**فعالیت:** نصب Python، uv، Git، PySide6، ساخت Repository و تنظیم ابزارهای کیفیت  
**خروجی:** محیط توسعه قابل تکرار و مستند  
**معیار پذیرش:** نصب وابستگی‌ها از روی فایل پروژه و اجرای تست ساده در هر دو سیستم‌عامل

## Sprint 1 — Desktop Skeleton

**ورودی:** Repository آماده  
**فعالیت:** ساخت Entry Point، Main Window، Sidebar، پنل مرکزی و تنظیمات  
**خروجی:** پنجره اصلی SH-SB  
**معیار پذیرش:** برنامه اجرا شود، پنل‌ها نمایش داده شوند و خطاها ثبت شوند.

## Sprint 2 — Project Model

**ورودی:** Desktop Shell  
**فعالیت:** مدل پروژه، شناسه‌ها، ذخیره JSON، بازکردن و اعتبارسنجی  
**خروجی:** ایجاد، ذخیره و بارگذاری یک پروژه خالی  
**معیار پذیرش:** داده پروژه پس از بستن و بازکردن بدون تغییر باقی بماند.

## Sprint 3 — Canvas Proof of Concept

**ورودی:** Project Model  
**فعالیت:** نمایش Canvas، افزودن Node، حرکت، اتصال و انتخاب  
**خروجی:** اولین Node Graph قابل تعامل  
**معیار پذیرش:** ساخت گراف کوچک و ذخیره آن

## Sprint 4 — Commands & Serialization

**ورودی:** Canvas PoC  
**فعالیت:** Undo/Redo، حذف و اتصال Nodeها، ذخیره/بازیابی Graph  
**خروجی:** گراف قابل ویرایش و پایدار  
**معیار پذیرش:** عملیات اصلی پس از Undo/Redo و بازگشایی پروژه درست باقی بمانند.

## Sprint 5 — First Executable Graph

**ورودی:** Graph Model و قرارداد Node  
**فعالیت:** Nodeهای ورودی، عملیات ساده، چاپ خروجی و Code Generator  
**خروجی:** اولین برنامه Python تولیدشده از Graph  
**معیار پذیرش:** برنامه تولیدشده روی Interpreter پشتیبانی‌شده اجرا شود.

---

# 24. معیارهای موفقیت نسخه 1.0

| حوزه | معیار |
|---|---|
| نصب | نصب تمیز روی Windows و Linux |
| Workspace | باز و بسته‌کردن پروژه بدون خطا |
| Canvas | ساخت، اتصال و ذخیره Graph |
| Code Generation | تولید Python معتبر و قابل اجرا |
| UI Designer | طراحی فرم و اتصال Event |
| Plugin SDK | ساخت افزونه شخص ثالث |
| Plugin Manager | نصب، غیرفعال‌سازی و Rollback افزونه |
| Git | Commit و Branch پایه |
| GitHub | Push/Pull و اتصال Repository |
| Docker | اجرای Container نمونه، در صورت نصب Docker |
| Python Env | مدیریت وابستگی پروژه |
| AI/Data | اجرای افزونه‌های مرجع |
| Updater | بررسی امضا، نصب مرحله‌ای و Rollback |
| Localization | رابط فارسی و انگلیسی |
| Documentation | راهنمای کاربر و توسعه‌دهنده |
| Testing | CI برای Windows و Linux |

## 24.1 شاخص‌های کیفیت پیشنهادی

- تست‌های واحد برای منطق Core
- تست Integration برای مسیرهای حیاتی
- تست E2E برای سناریوی Demo
- صفر بودن Secret در Log و Repository
- ثبت کامل نسخه Plugin و Dependency
- سازگاری Schema با Migration تست‌شده
- عدم حذف اطلاعات کاربر در Update یا Plugin Removal

---

# 25. ریسک‌ها و راهکارهای کاهش ریسک

| ریسک | اثر | راهکار |
|---|---|---|
| بزرگ‌شدن بیش از حد محدوده | تأخیر و نیمه‌کاره‌ماندن | MVP و اولویت‌بندی سخت‌گیرانه |
| پیچیدگی Canvas | افت عملکرد و دشواری توسعه | جداسازی Model/View و Virtualization در صورت نیاز |
| همگام‌سازی کد و Graph | از دست‌رفتن تغییرات کاربر | Graph منبع اصلی در نسخه اول و Custom Code Blocks |
| تداخل وابستگی Pluginها | خراب‌شدن محیط | محیط‌های مجزا و Lock File |
| Plugin مخرب | دسترسی به داده کاربر | Permission، Trust Levels و Isolation |
| Update خراب | از کار افتادن برنامه | Staging، امضا و Rollback |
| تفاوت Windows/Linux | رفتار ناسازگار | CI و تست واقعی روی هر دو |
| پیچیدگی Docker | ریسک امنیتی میزبان | دسترسی اختیاری، هشدار و حداقل مجوز |
| حجم PyTorch/TensorFlow | نصب سنگین و ناسازگاری GPU | Environment تخصصی و انتخاب آگاهانه کاربر |
| وابستگی به GitHub | اختلال در نصب افزونه | Cache، امکان نصب Local و Registry قابل جایگزینی در آینده |
| مجوز کتابخانه‌ها | ریسک حقوقی | License Review و SBOM |

---

# 26. تصمیمات باز و موارد نیازمند بررسی

موارد زیر برای شروع Sprint 1 مانع نیستند، اما باید در فازهای مربوطه تصمیم قطعی بگیرند:

1. مدل دقیق بسته‌بندی Windows: Installer، MSIX یا روش دیگر.
2. روش انتشار Linux: AppImage در شروع و بسته‌های توزیع در مراحل بعد.
3. انتخاب نهایی Code Editor داخلی.
4. نیاز یا عدم نیاز به SQLite برای Metadataهای محلی.
5. روش نهایی امضای Release و مدیریت کلیدهای انتشار.
6. انتخاب پیاده‌سازی معتبر TUF یا سرویس سازگار برای به‌روزرسانی.
7. مدل دقیق Process Isolation برای Pluginها.
8. سیاست بررسی و تأیید افزونه‌های رسمی.
9. نسخه‌های Python قابل پشتیبانی در هر Release.
10. سازوکار مدیریت Environmentهای GPU و AI.
11. روش دسترس‌پذیری و پشتیبانی RTL در تمام کنترل‌ها.
12. سیاست پشتیبانی از Theme و Componentهای شخص ثالث.

هر تصمیم مهم باید به شکل ADR با مسئله، گزینه‌ها، تصمیم، پیامدها و تاریخ ثبت شود.

---

# 27. Definition of Done و چک‌لیست انتشار

## 27.1 Definition of Done برای هر Feature

- نیازمندی روشن و قابل تست باشد.
- طراحی API در صورت عمومی‌بودن مستند شده باشد.
- تست مناسب نوشته شده باشد.
- خطاها به‌صورت قابل فهم مدیریت شوند.
- Logging بدون افشای Secret انجام شود.
- ترجمه فارسی و انگلیسی در صورت نیاز اضافه شده باشد.
- رفتار Windows و Linux بررسی شده باشد.
- مستندات به‌روزرسانی شده باشد.
- Code Review انجام شده باشد.
- CI موفق باشد.

## 27.2 چک‌لیست انتشار

- [ ] نسخه و Changelog به‌روزرسانی شده است.
- [ ] Unit و Integration Tests موفق‌اند.
- [ ] UI و E2E Tests مسیرهای اصلی را پوشش می‌دهند.
- [ ] Windows Build نصب و اجرا شده است.
- [ ] Linux Build نصب و اجرا شده است.
- [ ] Dependencyها و مجوزها بررسی شده‌اند.
- [ ] SBOM تولید شده است.
- [ ] Artifactها امضا یا طبق سیاست اعتماد منتشر شده‌اند.
- [ ] Update Metadata معتبر است.
- [ ] Rollback آزمایش شده است.
- [ ] Plugin Registry با نسخه جدید سازگار است.
- [ ] مستندات فارسی و انگلیسی به‌روز هستند.
- [ ] هیچ Secret یا فایل شخصی در Release قرار نگرفته است.

---

# 28. واژه‌نامه

| اصطلاح | تعریف |
|---|---|
| Canvas | فضای تعاملی طراحی گراف و رابط |
| Node | واحد منطقی یا عملیاتی در گراف |
| Pin | ورودی یا خروجی Node |
| Graph | مجموعه Nodeها و Connectionها |
| Workspace | فضای کاری مشترک پروژه |
| IR | نمایش میانی مستقل از زبان خروجی |
| AST | درخت نحوی کد |
| Code Generation | تولید سورس از مدل بصری |
| Plugin | افزونه مستقل برای اضافه‌کردن قابلیت |
| SDK | ابزارها و APIهای توسعه افزونه |
| Registry | فهرست رسمی افزونه‌ها و Metadata آن‌ها |
| Manifest | مشخصات فنی و سازگاری افزونه |
| Lock File | ثبت دقیق نسخه وابستگی‌ها |
| Adapter | لایه تبدیل API یک سرویس به قرارداد داخلی |
| Updater | سامانه دریافت و نصب نسخه جدید |
| Rollback | بازگشت به نسخه سالم قبلی |
| SBOM | فهرست اجزا و وابستگی‌های نرم‌افزار |
| ADR | سند ثبت تصمیم معماری |
| QSS | Qt Style Sheets برای استایل عناصر Qt |

---

# پیوست A — تصمیم معماری پیشنهادی برای نسخه اول

این جدول تصمیمات اجرایی را یکجا خلاصه می‌کند.

| موضوع | تصمیم نسخه اول |
|---|---|
| معماری داخلی | Modular Monolith |
| زبان | Python 3.12+ به‌عنوان مبنای شروع |
| GUI | PySide6 |
| Canvas | Qt Graphics View با Model مستقل |
| مدل پروژه | Workspace مشترک با Graph و UI Document مستقل |
| ذخیره‌سازی | JSON + Schema Versioning |
| تولید کد | IR به Python AST |
| اجرا | Worker Process جدا از GUI |
| Environment | uv و محیط مجزای پروژه |
| Plugin | Manifest + Versioned SDK |
| Plugin Registry | GitHub Repository رسمی |
| نصب Plugin | Git/Release با Commit Pinning و Verification |
| Git | Git CLI |
| GitHub | GitHub CLI/API Adapter |
| Docker | Adapter اختیاری |
| AI | Provider Adapter از طریق افزونه |
| Update | Metadata امضاشده، Staging، Rollback و اصول TUF |
| تست | pytest و CI در Windows/Linux |
| مجوز | MIT |

---

# پیوست B — ترتیب اولویت اجرای قابلیت‌ها

برای جلوگیری از پراکندگی توسعه، اولویت‌ها به شکل زیر تثبیت می‌شوند:

## اولویت P0 — زیرساخت حیاتی

- Repository و CI
- Desktop Shell
- Project Model
- Canvas
- Node/Pin/Connection
- Serialization
- Undo/Redo
- Type Validation
- Python Code Generation
- Execution Worker

## اولویت P1 — تجربه محصول

- Code Studio
- UI Designer
- Event Binding
- Localization
- Project/Environment Manager
- Plugin SDK
- Plugin Example

## اولویت P2 — اکوسیستم و یکپارچگی

- Plugin Registry
- Plugin Manager
- Git/GitHub
- Docker
- pytest/Ruff/uv Integration
- AI/Data/ML Plugins

## اولویت P3 — انتشار حرفه‌ای

- Secure Updater
- Signing
- Rollback
- SBOM
- Security Hardening
- Installers
- Documentation کامل
- Release 1.0

---

# پیوست C — اولین Milestone قابل نمایش در GitHub

## Milestone: `v0.1.0 — Desktop Foundation`

**ورودی:** محیط توسعه آماده و Repository ایجادشده  
**خروجی:** یک برنامه دسکتاپ واقعی با Main Window و Workspace پایه  

### وظایف

- [ ] ایجاد ساختار Repository
- [ ] تنظیم Python و uv
- [ ] افزودن PySide6
- [ ] ساخت `main.py`
- [ ] ساخت Main Window
- [ ] افزودن Sidebar
- [ ] افزودن Canvas Placeholder
- [ ] افزودن Properties Panel
- [ ] افزودن Console Panel
- [ ] تنظیم Dark/Light Theme پایه
- [ ] تنظیم زبان English و Persian پایه
- [ ] ایجاد تست آغاز برنامه
- [ ] تنظیم GitHub Actions برای Windows و Linux
- [ ] نوشتن README اولیه
- [ ] انتشار GitHub Release آزمایشی

### معیار پذیرش

- برنامه روی Windows و Linux اجرا شود.
- پنجره اصلی بدون خطا باز شود.
- پنل‌های پایه قابل نمایش باشند.
- تست شروع برنامه در CI موفق باشد.
- نصب و اجرا از روی README قابل تکرار باشد.

---

# جمع‌بندی نهایی

SH-SB باید به‌صورت یک پلتفرم مهندسی نرم‌افزار توسعه‌پذیر ساخته شود؛ نه مجموعه‌ای از ابزارهای مستقل که فقط در یک پنجره کنار هم قرار گرفته‌اند.

هسته محصول مسئول Workspace، مدل پروژه، Canvas، Graph، تولید کد، Runtime، سیستم فرمان، قرارداد افزونه و امنیت پایه است. قابلیت‌های تخصصی مانند AI Engineering، Data Science، ML/DL، Git، Docker و ابزارهای DevOps از طریق Integration یا Plugin اضافه می‌شوند.

سه اولویت اصلی توسعه عبارت‌اند از:

1. **ساخت Core قابل اعتماد:** Canvas، Project Model، Type System و Python Code Generation.
2. **ساخت اکوسیستم قابل گسترش:** Plugin SDK، Registry و Plugin Manager متصل به GitHub.
3. **ساخت محصول قابل اعتماد برای انتشار:** Git/Docker Integration، امنیت، Updater، تست و بسته‌بندی Windows/Linux.

**اولین اقدام اجرایی:** تکمیل Phase 0 و سپس ایجاد Repository و Sprint 1. تا زمانی که یک Graph کوچک نتواند به کد Python معتبر تبدیل شود و آن کد به‌طور قابل تکرار اجرا نشود، توسعه قابلیت‌های بزرگ‌تر نباید اولویت بگیرد.

---

**SH-SB — Still Here. Still Building.**


---

# 29. الحاقیه 2027-01-01 — وضعیت و قرارداد Phase 3.1

این الحاقیه برنامه اولیه را با آنچه در مخزن پیاده‌سازی شده و معیارهای پذیرش جدید همگام می‌کند.

## 29.1 وضعیت واقعی فازها

- Phase 3 — Unified Canvas & Graph Engine: در شاخه اصلی ادغام شده است.
- Phase 3.1 — Hybrid IDE / Blueprint Workspace: به‌عنوان مرحله تکمیلی بعد از Phase 3 تعریف شده؛ تا عبور تست تعاملی Windows و Linux نباید Done اعلام شود.
- Phase 4 — Python Engine & Code Generation: هنوز فاز بعدی است و شامل IR، تولید AST، اجرای ایزوله و کنسول خواهد بود.

## 29.2 UX و گردش کار مورد انتظار

- برنامه در شروع روی Welcome Page باز می‌شود و پروژه‌های اخیر را نمایش می‌دهد.
- Project Explorer امکان مرور، بازکردن و مدیریت پایه فایل‌ها/پوشه‌ها را فراهم می‌کند.
- پنل‌های اصلی قابل جابه‌جایی، شناور و بستن هستند؛ View actions و Reset Layout باید قابل اتکا باشند.
- هر فایل Python در پروژه می‌تواند دو نمای Code و Blueprint داشته باشد که یک Session را به اشتراک می‌گذارند.
- پروژه‌ها و فایل‌های مرجع از طریق AST بررسی می‌شوند؛ کد پروژه هنگام Indexing اجرا نمی‌شود.
- توابع سطح بالای فایل‌های دیگر به‌صورت Function Reference Node قابل استفاده‌اند.

## 29.3 قرارداد گراف

هر Node استاندارد دو خانواده Pin دارد:
1. Execution Input/Output در نوار بالایی.
2. Data Input/Output تایپ‌دار در طرفین Node.

Execution فقط به Execution وصل می‌شود و Data فقط به Data. مطابق رفتار Python، annotationهای داده مانع اتصال نوع‌های متفاوت نیستند؛ آن‌ها صرفاً اطلاعات و hint هستند و در زمان اجرا الزام نوعی ایجاد نمی‌کنند. بنابراین اتصال `int` به `float` یا `str` به `int` مجاز است. جداسازی Execution/Data همچنان در سطح مدل گراف اجباری است.

## 29.4 قرارداد ذخیره‌سازی و تبادل

- JSON نسخه‌دار، قالب مرجع و قابل ویرایش Blueprint است.
- Sidecarهای پروژه در `.shsb/graphs/` نگهداری می‌شوند.
- Save As JSON برای Backup مستقل فراهم است.
- Python Snapshot داده Graph را در `GRAPH_SPEC` نگهداری می‌کند؛ واردکردن آن با AST و literal parsing انجام می‌شود و هیچ کدی اجرا نمی‌شود.
- Python Snapshot جایگزین Code Generation نیست. تولید کد اجرایی و Runtime در Phase 4 است.
- گراف‌های JSON قدیمی هنگام بازشدن به‌صورت in-memory به پین‌های Execution مجهز می‌شوند؛ تغییر فایل روی دیسک فقط با ذخیره صریح انجام می‌شود.

## 29.5 پشته فناوری و مجوز

ارزیابی NodeGraphQt و QTMonaco در شاخه آزمایشی جدا انجام شد. تا زمانی که adapter، مالکیت Graph/Undo، سازگاری Windows/Linux، چرخه عمر LSP و مجوزهای تمام وابستگی‌ها اثبات نشوند، این کتابخانه‌ها وارد Runtime نمی‌شوند. تصمیم فعلی PySide6 بومی و Renderer اختصاصی است. شرح تصمیم در `Docs/ADR/ADR-013-native-ui-stack.md` و قرارداد گراف در `Docs/ADR/ADR-014-blueprint-execution-data-pins-and-python-snapshots.md` ثبت شده است.

## 29.6 Definition of Done

Phase 3.1 فقط پس از عبور CI Windows و Ubuntu، تکمیل Manual Desktop Acceptance روی هر دو سیستم‌عامل، نبود باگ P0/P1 مربوط به داده/گراف/مرزبندی پروژه، همگامی مستندات و Merge PR هدف‌گیری‌شده به `main` پایان‌یافته اعلام می‌شود.


---

# 30. الحاقیه Phase 4 — Python Engine Specification و Backlog

Phase 4 بر اساس یک Compiler Pipeline مستقل و Runtime مبتنی بر Worker اجرا می‌شود. پیش از شروع کدنویسی، Specification و ADRهای 015 تا 018 باید Review و Accepted شوند.

## 30.1 قرارداد پیاده‌سازی

- Graph مدل پایدار ذخیره‌سازی است؛ IR مدل معنایی Compiler است.
- Graph مستقیماً به رشته Python تبدیل نمی‌شود.
- IR ساختاریافته و غیر SSA، مبنای MVP است.
- Node Definitionها شناسه و نسخه ثابت دارند و handler اجرایی در Graph ذخیره نمی‌شود.
- Annotationها اتصال Data را محدود نمی‌کنند؛ Type Analysis به‌طور پیش‌فرض مشورتی است.
- Generated Code در مسیر مدیریت‌شده ذخیره می‌شود و کد دستی منبع جداگانه خود را حفظ می‌کند.
- Source Map ارتباط Generated Line، IR و Node را نگهداری می‌کند.
- اجرای کد در Process مستقل انجام می‌شود؛ Process Isolation معادل Sandbox نیست.

## 30.2 مسیر اجرا

P4.1 قرارداد و IR → P4.2 Node Semantics → P4.3 AST Generator → P4.4 Runtime Worker → P4.5 IDE Integration و Acceptance.

Backlog دارای Taskهای P4-001 تا P4-060 است. Taskهای MVP با اولویت P0 باید پیش از اعلام پایان فاز تکمیل شوند. قابلیت‌های async، Debugger مرحله‌ای، multi-backend و sandbox سخت‌گیرانه خارج از MVP هستند.

## 30.3 کنترل Scope و تخمین

برآورد قبلی ۵ تا ۶ هفته فقط تخمین اولیه باقی می‌ماند. بعد از P4-010 (اولین Graph-to-IR vertical slice)، تخمین، ریسک و محدوده MVP دوباره بررسی می‌شوند. توسعه Nodeهای تخصصی AI/ML پیش از تثبیت Compiler و Runtime مجاز نیست.
