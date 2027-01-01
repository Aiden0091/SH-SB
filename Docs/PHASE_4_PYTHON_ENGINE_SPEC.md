# مشخصات فنی Phase 4 — Python Engine & Code Generation

- **وضعیت سند:** پیش‌نویس برای بازبینی معماری (Proposed)
- **نسخه:** 0.1
- **تاریخ:** 2027-01-01
- **شاخه مبنا:** \`feat/phase-3-1-clean-main\`
- **وابستگی:** تکمیل و پذیرش Phase 3.1
- **دامنه:** قرارداد Node، معنای اجرایی گراف، IR، تولید Python، مدیریت خروجی Generated و اجرای Process مستقل
- **خارج از دامنه:** Plugin SDK عمومی، Visual UI Designer، اجرای موازی/توزیع‌شده و Debugger کامل

این سند قرارداد طراحی Phase 4 است. وجود این مشخصات به معنی پیاده‌سازی قابلیت‌ها نیست. هر بخش باید طبق Backlog، تست و معیار پذیرش خود وارد محصول شود.

---

## 1. هدف و تعریف Done

Phase 4 باید SH-SB را از یک Graph Editor به یک محیط Hybrid Programming تبدیل کند که در آن یک Graph معتبر بتواند بدون ویرایش دستی به کد Python قابل‌خواندن و قابل‌اجرا تبدیل شود.

خروجی صرفاً «کدی که Syntax آن درست است» نیست. خروجی باید معنای گراف را حفظ کند، قابل بازتولید باشد، به Nodeهای منبع قابل ردیابی بماند و در Process جدا از رابط کاربری اجرا شود.

### 1.1 اهداف اجباری

1. قرارداد نسخه‌بندی‌شده و مستقل از UI برای Node Definitionها.
2. معنای دقیق Control Flow، Data Flow، Scope، Function و Exception.
3. Pipeline قطعی از Graph به Semantic IR و سپس Python AST.
4. تولید کد خوانا و Deterministic همراه Source Map.
5. پیش‌نمایش، Diff و محافظت از فایل‌های دستی و Generated.
6. اجرای Python با Interpreter و Environment مشخص در Process مستقل.
7. مدیریت Input/Output، Exit Code، Timeout، Stop و Process Cleanup.
8. تبدیل خطاهای Python به Diagnostics قابل اتصال به Node اصلی.
9. تست‌های واحد، قراردادی، Property-based در صورت توجیه، Integration و End-to-End روی Windows و Linux.

### 1.2 معیار کلی پایان

Phase 4 فقط زمانی Done است که پنج پروژه پذیرش تعریف‌شده در سند تست، از Graph ساخته، تولید و بدون ویرایش دستی اجرا شوند؛ خروجی آن‌ها با Expected Output تطبیق کند؛ تست‌های منفی و قطع اجرا عبور کنند؛ Source Map به Node درست برسد؛ و CI روی Windows و Linux سبز باشد.

---

## 2. اصول معماری غیرقابل مذاکره

- **Graph remains canonical:** فایل Graph/Sidecar مرجع ساختار Blueprint است؛ IR و Python خروجی مشتق‌شده‌اند.
- **Python semantics first:** زبان خروجی Python است؛ رفتارهای زبان نباید با قواعد نوع‌دهی ساختگی محدود شوند.
- **Annotations are not runtime gates:** Annotation داده، Hint و Metadata است؛ اتصال دو Data Pin به برابری نوع وابسته نیست. جداسازی Execution/Data همچنان سخت است.
- **Explicit execution order:** ترتیب اجرا از اتصال‌های Execution و Nodeهای کنترلی می‌آید، نه از مختصات Canvas، ترتیب ایجاد Node یا ترتیب پیمایش Dictionary.
- **No arbitrary eval:** Preview و Generate هیچ کدی را اجرا نمی‌کنند. تولید Expression با Python AST انجام می‌شود؛ از \`eval\`، \`exec\` یا اجرای Module در مرحله Compile استفاده نمی‌شود.
- **Deterministic generation:** Graph، تنظیمات و نسخه Generator یکسان باید خروجی یکسان تولید کنند.
- **No silent overwrite:** فایل دستی یا فایل Generated تغییرکرده بدون Diff و تأیید صریح جایگزین نمی‌شود.
- **UI never blocks:** اجرای کاربر در Process جداست و عملیات طولانی Compiler/Validation در صورت نیاز خارج از Thread رابط انجام می‌شود.
- **Process isolation is not a sandbox:** اجرای Process جدا فقط از مسدودشدن UI و بخشی از خرابی‌های Process جلوگیری می‌کند؛ دسترسی سیستم‌عامل را محدود نمی‌کند.
- **Cross-platform by contract:** جزئیات Process، مسیر و Signal باید از Adapterهای قابل تست عبور کنند، نه شرط‌های پراکنده در UI.
- **Stable identity:** Node ID، Pin ID، Connection ID و Node Definition ID در IR و Source Map حفظ می‌شوند.

---

## 3. مدل سندها و مالکیت کد

Phase 4 دو Workflow رسمی دارد. این دو نباید در یک فایل بدون قرارداد با هم مخلوط شوند.

### 3.1 Blueprint-first

- Graph منبع حقیقت است.
- کاربر Generate را اجرا می‌کند و ابتدا Preview می‌بیند.
- خروجی پیش‌فرض پیشنهادی: فایل قابل‌مشاهده در مسیر \`generated/<blueprint_name>.py\`؛ مسیر نهایی قابل انتخاب توسط کاربر است.
- Metadata تولید، Hash خروجی، نسخه Generator و Source Map در زیرپوشه \`.shsb/\` نگهداری می‌شود.
- فایل Generated یک فایل Python عادی است و کاربر می‌تواند آن را بخواند و اجرا کند.
- Regenerate فقط وقتی بدون هشدار مجاز است که Hash فایل فعلی با آخرین Hash تولیدشده برابر باشد.
- اگر فایل پس از آخرین Generate دستی تغییر کرده باشد، ابزار باید Diff/Conflict نشان دهد و بدون تصمیم کاربر overwrite نکند.

### 3.2 Code-first / Hybrid

- فایل Python موجود منبع حقیقت کد باقی می‌ماند.
- Graph Sidecar نمای Blueprint و Referenceها را نگه می‌دارد.
- Phase 4 فقط محدوده‌های مشخص و مدیریت‌شده را تغییر می‌دهد.
- قرارداد Markerهای Phase 3.1 برای بلوک Import/Call حفظ می‌شود، اما Generator جدید حق بازنویسی کامل فایل را ندارد.
- اگر Markerها حذف، جابه‌جا یا دستی تغییر کرده باشند، Apply متوقف و Conflict گزارش می‌شود.
- Diff قبل از Apply اجباری است.
- تغییر خارج از محدوده مدیریت‌شده باید byte-for-byte حفظ شود؛ تست این شرط الزامی است.

### 3.3 سیاست Save

- Generate به‌تنهایی فایل را ذخیره نمی‌کند؛ ابتدا Preview/Validate انجام می‌شود.
- Save یا Apply یک اقدام صریح کاربر است.
- نوشتن فایل باید Atomic باشد: فایل موقت در همان File System، Flush، سپس Replace.
- پیش از Replace، Hash نسخه روی دیسک دوباره بررسی می‌شود تا External Modification بی‌صدا بازنویسی نشود.
- Backup/Recovery برای فایل مقصد موجود و Manifest تولید الزامی است.

---

## 4. Node Definition و Built-in Node Registry

### 4.1 Node Instance در برابر Node Definition

Node Instance یک نمونه در Graph است. Node Definition قرارداد نوع Node است. UI فقط Definition را نمایش می‌دهد و نباید منطق Compiler را در Widgetها نگه دارد.

هر Definition حداقل این فیلدها را دارد:

| فیلد | معنا |
|---|---|
| \`definition_id\` | شناسه پایدار و Namespaceدار، مانند \`core.flow.branch\` |
| \`definition_version\` | نسخه قرارداد Pin/رفتار Node |
| \`display_name\` | نام قابل نمایش |
| \`category\` | گروه Node |
| \`inputs\` / \`outputs\` | Pin Definitionهای پایدار |
| \`cardinality\` | تعداد اتصال مجاز به هر Pin |
| \`defaults\` | مقدار پیش‌فرض و سیاست مقدار خالی |
| \`evaluation_kind\` | Expression، Statement یا Control |
| \`effect\` | Pure یا Impure |
| \`lowering_id\` | Handler مشخص برای تبدیل به IR |
| \`diagnostics\` | قواعد Validation و پیام‌ها |
| \`migration\` | مسیر مهاجرت نسخه‌های قدیمی |

Registry داخلی Phase 4 فقط Built-inها را ثبت می‌کند. این Registry **Plugin API عمومی نیست**؛ API خارجی در Phase 6 تصمیم‌گیری می‌شود.

### 4.2 قرارداد Pin

- Pin ID در هر Definition یکتا و پایدار است.
- نام Pin برای نمایش است؛ Compiler فقط به ID تکیه می‌کند.
- Execution Pin از Data Pin جداست.
- Data Pin از نظر Annotation محدودیت اتصال ندارد.
- Scalar Input به‌صورت پیش‌فرض حداکثر یک ورودی دارد.
- Inputهای چندمقداری باید صریحاً Variadic تعریف شوند و ترتیب آن‌ها در Graph ذخیره شود.
- Fan-out خروجی داده مجاز است.
- Fan-out اجرای عادی پیش‌فرض یک اتصال است؛ چند مسیر باید با Branch/Sequence/Node کنترلی صریح بیان شود.
- چند ورودی اجرایی به یک مقصد، بدون Join/Merge Definition صریح، خطای Validation است.
- Input بدون مقدار باید یکی از این سیاست‌ها را داشته باشد: Default ثابت، Optional با مقدار None، Required و خطا، یا Variadic.
- ترتیب Pinها در Definition نسخه‌بندی می‌شود؛ تغییر ID یا معنای Pin بدون Migration مجاز نیست.

### 4.3 ارزیابی Pure و Impure

- Expressionهای Pure مانند جمع، مقایسه و ساخت List به‌صورت مقدار IR ارزیابی می‌شوند.
- عملیات Impure مانند Input، Print، Write File و Function دارای Side Effect باید Statement اجرایی باشند.
- Compiler مجاز نیست یک عملیات Impure را به دلیل چند مصرف‌کننده بودن Data Output چند بار اجرا کند.
- زمان و ترتیب اجرای Statementها فقط با Control Flow تعیین می‌شود.
- Cache/Memoization برای مقادیر پویا و متغیرها در MVP فعال نمی‌شود، مگر اینکه بعداً معنای آن دقیقاً تعریف شود.

### 4.4 Catalog اولیه Nodeها

| خانواده | Nodeهای MVP |
|---|---|
| Program | Program Entry، Function Entry، End |
| Flow | Sequence، Branch |
| Literal | None، Boolean، Integer، Float، String، Bytes |
| Variables | Set Variable، Get Variable |
| Operators | Arithmetic، Compare، Boolean، Unary |
| Collections | List، Tuple، Dictionary، Get Item، Set Item |
| Conversion | int، float، str، bool و چند تبدیل ضروری دیگر |
| Loop | For Each، For Range، While، Break، Continue |
| Functions | Function Definition، Function Call، Return |
| I/O | Input، Print |
| Imports | Import Module، Import Symbol |
| Exceptions | Try، Except، Finally، Raise |
| File I/O | Path، Read Text، Write Text |

هر Node باید Example و Test مستقل داشته باشد. نام‌های نمایشی قابل ترجمه‌اند، ولی IDهای داخلی ثابت و زبان‌مستقل می‌مانند.

### 4.5 موارد خارج از Catalog MVP

- Async/Await، Thread و Parallel Execution
- Class Definition و Inheritance
- Arbitrary Python Code/Eval Node
- Reflection آزاد و Dynamic Import ناشناخته
- اجرای مستقیم Shell Command از Node
- Nodeهای وابسته به PyTorch، Pandas، شبکه یا Providerهای AI

این موارد بعداً و با قرارداد امنیتی/وابستگی جدا بررسی می‌شوند. واردکردن Node دلخواه برای اجرای کد خام راه‌حل جایگزین Code Generation نیست.

---

## 5. معنای Python و قواعد Graph

### 5.1 Data Flow

اتصال Data مقدار را از Output به Input منتقل می‌کند. Annotation فقط Hint است. نوع واقعی مقدار در Python تعیین می‌شود؛ مثلاً اتصال String به ورودی‌ای که Annotation آن Integer است از نظر Graph مجاز است و ممکن است در زمان Run خطا یا Warning معنایی تولید شود، اما اتصال به خاطر اختلاف Annotation مسدود نمی‌شود.

Nodeهای Conversion تبدیل واقعی انجام می‌دهند؛ Node اتصال نباید مقدار را مخفیانه تبدیل کند.

### 5.2 Control Flow

- هر Graph اجرایی باید Entry Point روشن داشته باشد.
- ترتیب اجرا از Execution Edgeها می‌آید.
- Node معمولی با یک Exec Output پس از اتمام Statement به مقصد بعدی می‌رود.
- Branch دقیقاً مسیرهای True و False دارد؛ فقط یک مسیر در هر اجرای Branch فعال می‌شود.
- Sequence برای ترتیب صریح چند Statement مستقل استفاده می‌شود.
- موقعیت گرافیکی Node، ترتیب اجرا ایجاد نمی‌کند.
- شاخه‌های بدون اتصال باید طبق قرارداد Node به End/No-op ختم شوند یا Validation Warning/Error بگیرند؛ رفتار ضمنی و مبهم مجاز نیست.
- چرخه در گراف فقط وقتی مجاز است که بخشی از While/For/Loop Definition معتبر باشد؛ Cycle خام در Flow خطاست.

### 5.3 Loops

- For Each از Iterator پروتکل Python استفاده می‌کند.
- For Range معادل رفتار \`range(start, stop, step)\` است.
- While شرط را در هر دور مجدداً ارزیابی می‌کند.
- Break و Continue فقط در Scope حلقه مجازند.
- بدنه و خروج حلقه Pinهای مجزا دارند.
- تغییر متغیر Loop و Assignmentهای بدنه، Semantics معمول Python را حفظ می‌کند.
- Loop باید امکان خروج از طریق Break و Exception را داشته باشد.
- Loop Infinite به‌صورت Static همیشه قابل تشخیص نیست؛ Runtime Timeout/Stop لایهٔ ایمنی عملیاتی است و جایگزین Semantics زبان نیست.

### 5.4 Variables و Scope

- Scope ماژول و Function مجزا هستند.
- Variable در یک Function به‌صورت Local در نظر گرفته می‌شود، مگر اینکه Node صریحاً Global/Nonlocal آینده را پیاده کند.
- Set Variable یک Binding را در Scope جاری ایجاد/به‌روزرسانی می‌کند.
- Get Variable از Scope قابل مشاهده Python استفاده می‌کند.
- استفاده از Variable تعریف‌نشده باید Diagnostic بدهد؛ مواردی که فقط در یک شاخه مقدار می‌گیرند باید با تحلیل Definite Assignment بررسی شوند.
- MVP باید Undefined/Unbound قابل اثبات را Error و موارد وابسته به مسیر را حداقل Warning گزارش کند؛ رفتار Runtime Python همچنان حفظ می‌شود.
- Type Reassignment مجاز است؛ هیچ قفل نوعی روی Variable اعمال نمی‌شود.

### 5.5 Functions

MVP باید این قراردادها را در Definition و Call حفظ کند:

- Positional-only
- Positional-or-keyword
- Variadic positional (\`*args\`)
- Keyword-only
- Variadic keyword (\`**kwargs\`)
- Default values
- Return و عدم Return
- Annotationها به‌صورت Syntax/Metadata

Functionهای Top-level در MVP هستند. Nested Function، Decorator، Generator Function، Async Function و Class Method تا زمان داشتن طراحی و تست مشخص خارج از MVP هستند.

- Return فقط از داخل Function معتبر است.
- Recursion فقط پس از تعریف Symbol و تست جلوگیری از Resolution مبهم پشتیبانی می‌شود؛ در صورت پشتیبانی، رفتار آن باید معادل Python باشد.
- Call به Function ناشناخته یا Signature تغییرکرده باید Diagnostics داشته باشد.
- هیچ تابع پروژه برای شناسایی Symbol نباید در زمان Indexing اجرا شود.

### 5.6 Imports و Dependencies

- Import Node فقط Import صریح و قابل مشاهده تولید می‌کند.
- نصب خودکار Package در زمان Generate/Run انجام نمی‌شود.
- Interpreter انتخاب‌شده باید با Environment پروژه سازگار باشد.
- Import داخلی پروژه با مسیر نسبی/Package معتبر Resolve می‌شود.
- Dynamic Import آزاد در MVP پشتیبانی نمی‌شود.
- Dependency گمشده باید با پیام روشن گزارش شود؛ Generator نباید بی‌اجازه \`uv add\` یا نصب Package انجام دهد.

### 5.7 Exceptions

- Try دارای مسیرهای Body، Except و در صورت تعریف Finally است.
- Except می‌تواند نوع Exception مشخص داشته باشد؛ Catch-All باید صریح و قابل مشاهده باشد.
- Finally بدون توجه به Success/Failure طبق Python اجرا می‌شود.
- Raise یک Exception استاندارد یا Exception صریح‌شده می‌سازد.
- Exception مدیریت‌نشده از Worker عبور می‌کند و Traceback/Source Map آن نمایش داده می‌شود.
- تبدیل خطا به مسیر Error در آینده فقط با Node Contract صریح مجاز است؛ رفتار خام Try/Except نباید با Edgeهای مبهم جایگزین شود.

---

## 6. Semantic IR Specification

IR پل معنایی میان Graph و Python AST است. IR نباید صرفاً کپی Nodeها یا یک رشته Python باشد.

### 6.1 ساختار منطقی

ساختار پیشنهادی:

- \`ModuleIR\`
  - Imports
  - Module Statements
  - Function Definitions
  - Entry Point
  - Source Map
  - Diagnostics
  - IR Schema Version
  - Compiler/Node Registry Version

- \`FunctionIR\`
  - Stable Symbol ID
  - Signature
  - Local Scope
  - Basic Blocks
  - Entry Block
  - Return Contract
  - Source Provenance

- \`BasicBlockIR\`
  - Ordered Statements
  - Terminator: Jump، Branch، Return یا Raise
  - Predecessors/Successors
  - Source Node IDs

- \`ExpressionIR\`
  - Literal
  - Variable Reference
  - Unary/Binary/Boolean Operation
  - Collection Construction
  - Index/Attribute محدود و تعریف‌شده
  - Function Call Expression در صورت Pure بودن قرارداد

- \`StatementIR\`
  - Assign
  - Expression Statement
  - Print/Input
  - Loop
  - Try/Except/Finally
  - Import
  - Return
  - Raise

این ساختار مفهومی است. جزئیات Classها و Serialization پس از Spike فاز 4.1 قطعی می‌شود.

### 6.2 اصول IR

- IR مستقل از PySide6 و UI باشد.
- IR مستقل از ترتیب نمایش Nodeها باشد.
- هر IR Element حداقل Source Node ID و در صورت امکان Source Pin/Connection ID داشته باشد.
- ترتیب Statementها صریح و Deterministic باشد.
- Value Referenceها و Scopeها شناسه پایدار داشته باشند.
- IR قابل Serialize برای Debug/Golden Test باشد؛ ولی Graph JSON همچنان منبع حقیقت پروژه باقی بماند.
- IR Version و Compiler Version ثبت شوند.
- خطاهای Lowering به Diagnostic ساختاریافته تبدیل شوند.
- IR برای هر Graph نامعتبر ساخته نمی‌شود، مگر حالت Partial Preview صریحی وجود داشته باشد.

### 6.3 ساخت Basic Blockها

- CFG از Execution Edgeها و Node Definitionهای کنترلی ساخته می‌شود.
- Data Edgeها Expression Dependency را تعیین می‌کنند.
- Branch دو Successor مشخص دارد.
- Loop Header/Body/Exit به شکل ساختاریافته مدل می‌شود.
- Mergeهای چندمسیره باید صریح باشند.
- Cycle ناشی از Loopهای پشتیبانی‌شده به Loop IR تبدیل می‌شود؛ Cycle خام Error است.
- ترتیب Nodeهای مستقل نباید از مختصات Canvas استنتاج شود.

### 6.4 تصمیم درباره SSA

SSA در MVP اجباری نیست. Python دارای Binding پویا و Reassignment است و تبدیل زودهنگام به SSA پیچیدگی اضافه می‌کند. IR باید Variable Binding و Control Flow را صریح کند و در صورت نیاز، در آینده Pass تحلیل/بهینه‌سازی مستقل اضافه شود.

### 6.5 Compiler Passها

ترتیب اولیه:

1. Load Graph Snapshot
2. Schema/Node Definition Migration
3. Structural Validation
4. Symbol & Scope Resolution
5. Pin/Expression Resolution
6. Control Flow Graph Construction
7. Semantic Validation
8. Lower to IR
9. IR Validation
10. Python AST Generation
11. AST/Syntax Validation
12. Source Map Finalization
13. Code Formatting/Preview

هر Pass ورودی/خروجی نسخه‌دار و Diagnostics مستقل داشته باشد. Compiler نباید مستقیماً به Widget یا فایل دیسک وابسته باشد.

---

## 7. Python AST Code Generator

### 7.1 قرارداد تولید

- Generator فقط از IR معتبر Python AST می‌سازد.
- از ساخت رشته برای Statement/Expressionهای Python به‌عنوان مسیر اصلی استفاده نمی‌شود.
- Identifierها با قواعد Python اعتبارسنجی می‌شوند؛ نام نامعتبر باید خطا یا Name Mangling قطعی و ثبت‌شده داشته باشد.
- Importها، Functionها و Entry Point ترتیب مشخص دارند.
- خروجی UTF-8 با Newline پایدار تولید می‌شود.
- زمان، مسیر مطلق کاربر و Random ID نباید بی‌جهت در متن خروجی بیاید.
- خروجی با Python 3.12 Syntax و نسخه‌های پشتیبانی‌شده پروژه سازگار باشد.
- در صورت پشتیبانی نسخه‌های Python متعدد، Target Python Version بخشی از Generator Configuration باشد.

### 7.2 Determinism

برای یک Graph، Node Registry، Compiler Version و Configuration یکسان:

- AST ساختاری یکسان باشد.
- متن Python یکسان باشد.
- ترتیب Importها و Definitionها یکسان باشد.
- Source Map پایدار باشد، به‌جز اطلاعات محیطی که نباید در آن ذخیره شود.
- از UUID جدید در هر Generate برای Symbolهای تولیدی استفاده نشود؛ شناسه مشتق‌شده از Node/Graph ثابت یا ID ذخیره‌شده باشد.

### 7.3 Source Mapping

Source Map باید دست‌کم این اطلاعات را حفظ کند:

- Generated File ID
- Generated Start/End Line و Column
- IR Element ID
- Original Node ID
- Original Connection ID در موارد مربوط
- Function/Scope
- Compiler Version

خطای Runtime باید از Generated File + Line به Node ID برسد. Mapping باید برای چند Node که یک Statement تولید می‌کنند و برای یک Node که چند Statement تولید می‌کند رفتار مشخص داشته باشد.

### 7.4 Code Preview

Preview باید امکانات زیر را داشته باشد:

- Syntax Highlighting
- Generate/Regenerate
- Diagnostics فهرست‌شده با Severity
- Source Mapping و Jump to Node
- Diff با فایل موجود/نسخه قبلی
- Importهای اضافه‌شده/حذف‌شده
- Copy و Export
- نمایش Target File و Mode
- هشدار درباره Generated/Manual بودن فایل
- عدم اجرای کد در Preview

### 7.5 Formatting

- تولیدکننده ابتدا AST و کد Canonical می‌سازد.
- Formatter اختیاری و با تنظیم پروژه اجرا می‌شود؛ اگر Ruff در Environment موجود نباشد، Generate نباید بی‌دلیل Crash کند.
- Formatter نباید Source Map را نامعتبر کند. پس از Format باید Mapping با AST/Line Table نهایی بازسازی یا اعتبارسنجی شود.
- فرمت‌دهی روی فایل Code-first موجود فقط در محدوده‌ای مجاز است که قرارداد Save آن را اجازه می‌دهد.

---

## 8. Generated Code، Diff و حفظ کد دستی

### 8.1 Manifest

هر خروجی Generated باید یک Manifest در \`.shsb/\` داشته باشد که شامل این موارد است:

- Graph ID و Sidecar Path
- Output Relative Path
- Graph Content Hash
- Generated Content Hash
- Compiler/Generator Version
- Node Definition Versions
- Target Python Version
- Generation Timestamp برای Audit (نه برای متن قطعی کد)
- Source Map Path/Version
- Ownership Mode: Blueprint-first یا Hybrid
- Last Accepted Generated Hash

Manifest نباید Secret یا مقدار Environment حساس را نگه دارد.

### 8.2 Conflict Policy

- اگر فایل مقصد وجود ندارد، ایجاد آن مجاز است.
- اگر فایل Generated موجود است و Hash آن با آخرین Hash تأییدشده برابر است، Regenerate با Preview قابل تأیید است.
- اگر فایل دستی تغییر کرده باشد، سه‌راهی لازم است: View Diff، Save As New، یا Explicit Replace.
- Replace باید تأیید صریح و Backup داشته باشد.
- ادغام خودکار سه‌طرفه فقط بعد از داشتن قواعد AST-aware و تست کامل مجاز است؛ در MVP ادعای Merge هوشمند نداریم.
- اگر Code-first فایل اصلی تغییر کرده، Graph Sidecar نباید با Generate کل فایل را بازنویسی کند.

### 8.3 محدوده مدیریت‌شده Hybrid

- Markerهای فعلی Phase 3.1 حفظ می‌شوند.
- Generator فقط بلوک‌های شناخته‌شده را به‌روزرسانی می‌کند.
- متن خارج Marker باید دقیقاً حفظ شود.
- اگر Marker تکراری، ناقص یا دست‌کاری شده باشد، Operation متوقف می‌شود.
- قبل از Apply، Diff نمایش داده می‌شود.
- External Modification بین Preview و Save دوباره بررسی می‌شود.

---

## 9. Runtime و Execution Worker

### 9.1 معماری

- UI یک Run Request نسخه‌دار می‌سازد.
- Run Coordinator Validation و Resolve Environment را انجام می‌دهد.
- Worker Adapter یک Process Python جدا ایجاد می‌کند.
- UI از طریق Signal/Callback غیرمسدودکننده وضعیت را دریافت می‌کند.
- Worker مستقیماً به QObject، Graph Widget یا MainWindow دسترسی ندارد.
- اجرای یک Run با Run ID قابل ردیابی است.
- در MVP، سیاست پیش‌فرض یک Run فعال برای هر Workspace است؛ اجرای چند Job هم‌زمان نیاز به تصمیم و محدودیت منبع جدا دارد.

### 9.2 Run Configuration

حداقل تنظیمات:

- Python Interpreter Path
- Working Directory
- Entry Script
- Command-line Arguments
- Environment Variables
- Stdin/Input Policy
- Timeout
- Output Byte Limit
- Python Target/Environment Identity

تنظیمات غیرحساس می‌تواند در Project Config ذخیره شود. Secretها نباید به‌صورت Plain Text در فایل پروژه یا Git نوشته شوند؛ منبع Secret باید از Environment سیستم/مخزن امن کاربر بیاید.

### 9.3 Process Lifecycle

وضعیت‌های استاندارد:

- Idle
- Preparing
- Validating
- Starting
- Running
- Stopping
- Succeeded
- Failed
- Timed Out
- Cancelled

هر Run باید:

- Start Time و End Time داشته باشد.
- Exit Code و Exit Status ثبت کند.
- stdout و stderr را جداگانه Stream کند.
- Input استاندارد را در صورت فعال بودن به کاربر ارائه دهد.
- Timeout داشته باشد.
- Stop Graceful و سپس Kill اجباری داشته باشد.
- Processهای فرزند را طبق Platform Adapter پاک‌سازی کند.
- در خروج SH-SB هیچ Worker مدیریتشده‌ای را رها نکند.
- خروجی را در سقف پیکربندی‌شده محدود کند؛ پس از عبور از سقف، Truncate/Backpressure و پیام مشخص بدهد.

### 9.4 Cross-platform Process Adapter

- Lifecycle در یک Interface واحد تعریف می‌شود.
- جزئیات Windows و POSIX در Adapter مجزا می‌مانند.
- رفتار Stop/Terminate/Tree Cleanup در Windows و Linux تست می‌شود.
- از Shell Execution غیرضروری اجتناب می‌شود؛ Interpreter و Args جداگانه به Process داده می‌شوند.
- Path، Encoding، Signal و Environment روی هر دو سیستم‌عامل تست می‌شوند.

### 9.5 Security Boundary

Process جدا به معنی Sandbox نیست.

در Phase 4 MVP:
- اجرای کد فقط با اقدام صریح کاربر انجام می‌شود.
- فایل ناشناس/دریافت‌شده باید هشدار Trust داشته باشد.
- Interpreter و Working Directory قابل مشاهده باشند.
- Timeout و Output Limit فعال باشند.
- Environment به شکل کنترل‌شده ساخته شود و Secretها Persist نشوند.
- هیچ کد پروژه در زمان Indexing، Preview یا Generate اجرا نمی‌شود.
- مسیر Sandbox اختیاری مانند Container/OS-level isolation در این فاز پیاده‌سازی نمی‌شود، مگر ADR و Dependency/Platform review جداگانه داشته باشد.

نباید به کاربر گفته شود که Worker Process اجرای کد مخرب را ایمن می‌کند. Worker فقط از UI جداست؛ کد همچنان با مجوزهای کاربر سیستم اجرا می‌شود.

### 9.6 Console و Diagnostics

- stdout، stderr، Compiler Diagnostics و Runtime Events از نظر بصری متمایز باشند.
- هر Run دارای Session/Run ID جدا باشد.
- خروجی قدیمی با اجرای جدید اشتباه نشود.
- Log Size محدود و قابل پاک‌سازی باشد.
- Traceback خام قابل کپی باشد.
- انتخاب Error، Node مرتبط را در Canvas انتخاب کند.
- Error بدون Source Map هم باید فایل و خط Generated را نشان دهد؛ نباید به Node اشتباه متصل شود.

---

## 10. Diagnostics Contract

هر Diagnostic باید این ساختار منطقی را داشته باشد:

| فیلد | توضیح |
|---|---|
| \`code\` | شناسه پایدار Diagnostic |
| \`severity\` | Error، Warning یا Info |
| \`phase\` | Migration، Validation، Lowering، Generation یا Runtime |
| \`message\` | متن قابل نمایش |
| \`node_id\` | Node اصلی، اگر وجود دارد |
| \`pin_id\` | Pin مرتبط، در صورت وجود |
| \`connection_id\` | Edge مرتبط، در صورت وجود |
| \`file_path\` | فایل مرتبط، در صورت وجود |
| \`line/column\` | محل کد |
| \`related\` | محل‌های مرتبط |

پیام‌ها باید راه‌حل پیشنهادی داشته باشند، نه فقط «Invalid Graph».

### Severity

- Error: تولید یا اجرا باید متوقف شود.
- Warning: عملیات ممکن است ادامه یابد اما رفتار مشکوک/ریسکی به کاربر اعلام می‌شود.
- Info: اطلاعات غیرمسدودکننده.

نوع‌های داده در Phase 4 به‌صورت پیش‌فرض محدودکننده اتصال نیستند؛ Warning نوعی صرفاً بر پایه Annotation نباید Error سخت تولید کند.

---

## 11. Error Model و خطاهای قابل انتظار

| کد پیشنهادی | نمونه |
|---|---|
| \`GRAPH_NO_ENTRY\` | Entry Point تعریف نشده |
| \`GRAPH_MULTIPLE_ENTRY\` | Entry مبهم |
| \`GRAPH_RAW_CYCLE\` | چرخه غیرمجاز در Execution |
| \`GRAPH_UNCONNECTED_REQUIRED\` | Input الزامی متصل نیست |
| \`GRAPH_INVALID_CARDINALITY\` | تعداد اتصال نامعتبر |
| \`SYMBOL_UNDEFINED\` | Variable/Function پیدا نشد |
| \`SYMBOL_MAYBE_UNBOUND\` | Variable در همه مسیرها مقداردهی نشده |
| \`SCOPE_INVALID_RETURN\` | Return خارج از Function |
| \`FLOW_INVALID_BREAK\` | Break خارج از Loop |
| \`FLOW_INVALID_CONTINUE\` | Continue خارج از Loop |
| \`NODE_UNSUPPORTED_VERSION\` | Node Version پشتیبانی نمی‌شود |
| \`LOWERING_UNSUPPORTED_NODE\` | Node Lowering ندارد |
| \`CODEGEN_SYNTAX_INVALID\` | AST/کد تولیدی معتبر نیست |
| \`CODEGEN_TARGET_CONFLICT\` | فایل مقصد تغییر کرده |
| \`RUNTIME_INTERPRETER_MISSING\` | Python Interpreter پیدا نشد |
| \`RUNTIME_TIMEOUT\` | زمان اجرا تمام شد |
| \`RUNTIME_START_FAILED\` | Process ایجاد نشد |
| \`RUNTIME_EXIT_NONZERO\` | برنامه با Exit Code غیرصفر تمام شد |
| \`RUNTIME_OUTPUT_LIMIT\` | سقف خروجی پر شد |
| \`RUNTIME_CANCELLED\` | اجرا لغو شد |

شناسه‌ها در صورت تغییر باید Migration یا Compatibility Policy داشته باشند.

---

## 12. Public/Internal Package Boundaries

پیشنهاد ساختار منطقی (قابل تطبیق با ساختار فعلی):

\`\`\`text
src/shsb/
  core/
    graph.py
    node_definition.py
    node_registry.py
    diagnostics.py
    types.py
  compiler/
    pipeline.py
    validation/
    symbols/
    ir/
    lowering/
    python_ast/
    source_map.py
    preview.py
  runtime/
    contracts.py
    coordinator.py
    run_config.py
    process/
      base.py
      windows.py
      posix.py
    output.py
  desktop/
    ...
\`\`\`

مرزها:

- \`core\`: مدل مستقل از UI و Runtime.
- \`compiler\`: Graph/Node را به نتیجه Compile تبدیل می‌کند؛ Process اجرا نمی‌کند.
- \`runtime\`: خروجی Compile را اجرا می‌کند؛ Graph Widget را نمی‌شناسد.
- \`desktop\`: تعامل کاربر و نمایش Diagnostics/Preview/Console را هماهنگ می‌کند.
- Node Registry داخلی در Phase 4 عمومی و قابل بارگذاری از Plugin خارجی نیست.
- وارد کردن PySide6 در Core، IR و AST Generator ممنوع است.

این Package Layout هدف طراحی است؛ تغییر گسترده ساختار قبل از وجود تست‌های قرارداد ممنوع است.

---

## 13. Non-goals و Deferred Scope

این موارد در Done فاز چهار لازم نیستند:

- Debugger کامل با Breakpoint، Step Into/Over/Out و Variable Watch
- Async/Await و Parallel/Distributed Graph
- Class و Inheritance
- Arbitrary Python Code Node
- اجرای امن Sandbox برای کد غیرقابل اعتماد
- Plugin-provided Nodes
- Code Generation برای PySide6 UI Designer
- Code Formatter هوشمند سه‌طرفه برای هر Python فایل
- بهینه‌سازی Runtime یا JIT
- GPU/ML/DL/AI-specific Nodes

زیرساخت باید مانع افزودن آینده این موارد نشود، اما آن‌ها را پیش از پایداری MVP وارد Scope نمی‌کنیم.

---

## 14. Milestoneها و معیار پذیرش

### 4.1 — Contracts, Node Definitions & Semantic IR

خروجی:
- Node Definition Schema و Built-in Registry
- قواعد Cardinality و Default
- قرارداد Variable/Scope/Function/Flow
- IR Version 1
- Diagnostic Model
- Compiler Pipeline Interface

Acceptance:
- Graph مستقل از UI به IR تبدیل شود.
- ترتیب اجرا از Graph و Control Nodeها بیاید، نه Canvas Coordinates.
- Type Annotation مانع Data Connection نشود.
- Branch/Loop/Function و Scope به IR صحیح تبدیل شوند.
- Cycle خام، Pin Cardinality اشتباه و Return نامعتبر تشخیص داده شود.
- Golden Tests برای IR Serialization پایدار باشند.

### 4.2 — Core Node Semantics & Lowering

خروجی:
- Literal، Variables، Operators، Collections
- Branch، Sequence، For Each، For Range، While
- Break، Continue
- Function Definition/Call/Return
- Input/Print، Import، Try/Except/Finally/Raise
- File Path/Read/Write پایه

Acceptance:
- هر خانواده Node Test مستقل داشته باشد.
- Python Rebinding و Function Calling Convention حفظ شود.
- Short-circuit برای \`and\`/\`or\` حفظ شود.
- Loop و Exception در Nested Scope درست کار کنند.
- Node پشتیبانی‌نشده Diagnostic روشن بدهد.

### 4.3 — Python AST Generator, Preview & Source Ownership

خروجی:
- AST Builder
- Deterministic Source Generator
- Source Map
- Code Preview و Diff
- Blueprint-first Output Manifest
- Hybrid Managed-Region Apply

Acceptance:
- Graph یکسان و Compiler Version یکسان، خروجی Byte-for-byte یکسان بدهد.
- AST تولیدی Parse/Compile شود، بدون اجرای کد.
- Source Map برای هر Node تولیدکننده Statement موجود باشد.
- Generate فایل دستی را بدون تأیید تغییر ندهد.
- Conflict ناشی از External Modification تشخیص داده شود.
- بخش خارج Marker در Hybrid بدون تغییر حفظ شود.

### 4.4 — Runtime Worker, Run Configuration & Console

خروجی:
- Run Config
- Interpreter Resolver
- Process Adapter
- stdout/stderr/stdin
- Stop/Timeout/Exit Code
- Process Tree Cleanup
- Runtime Diagnostics

Acceptance:
- Run رابط کاربری را Block نکند.
- Input و Output در پروژه نمونه کار کنند.
- Timeout و Stop از نظر زمانی قابل اندازه‌گیری و قابل پیش‌بینی باشند.
- Process فرزند پس از Stop/Close باقی نماند.
- Output Limit و Encoding مدیریت شود.
- Windows و Linux رفتار یکسان قراردادی داشته باشند.

### 4.5 — End-to-End Integration & Release Gate

خروجی:
- پنج پروژه پذیرش
- تست‌های Cross-platform
- گزارش Performance/Limit
- مستندات کاربر و توسعه‌دهنده
- ADR/Backlog نهایی و Release Notes

Acceptance:
- پنج پروژه بدون ویرایش دستی Generated Code تولید و اجرا شوند.
- خروجی با Expected Output تطبیق کند.
- Runtime Error به Node مربوطه Mapping شود.
- CI Windows/Linux سبز باشد.
- عدم Data Loss در Generate/Regenerate/Cancel ثابت شود.
- تمام محدودیت‌های امنیتی و Non-goals در UI/Docs شفاف باشند.

---

## 15. برآورد و مدیریت ریسک

تخمین قبلی 5 تا 6 هفته برای این Scope کامل خوش‌بینانه است. برای MVP تعریف‌شده در این سند، برآورد برنامه‌ریزی اولیه **8 تا 12 هفته** پیشنهاد می‌شود؛ این عدد تعهد زمانی نیست و پس از Spike و پذیرش Milestone 4.1 باید بازبرآورد شود.

بیشترین ریسک‌ها:
1. ابهام در Execution/Data Semantics و Join/Loop.
2. تفاوت Source Ownership بین Blueprint-first و Hybrid.
3. Source Mapping پایدار بعد از Format.
4. اجرای Process و پاک‌سازی Child Process در Windows/Linux.
5. رشد ناخواسته Node Catalog پیش از تثبیت Compiler.

راهکار:
- Milestoneها مستقل و قابل Merge باشند.
- ابتدا قراردادها و Golden Tests، سپس UI Integration.
- هیچ Node جدید بدون Definition، Lowering و Test کامل نشود.
- تغییر IR/Node Schema با Migration و Versioning همراه باشد.
- Performance به‌صورت اندازه‌گیری‌شده گزارش شود؛ عدد بدون Fixture معیار نیست.

---

## 16. اسناد وابسته

- [ADR-015 — Compiler Pipeline & Semantic IR](ADR/ADR-015-compiler-pipeline-and-semantic-ir.md)
- [ADR-016 — Generated Code Ownership & Source Mapping](ADR/ADR-016-generated-code-ownership-and-source-mapping.md)
- [ADR-017 — Runtime Worker & Execution Security](ADR/ADR-017-runtime-worker-and-execution-security.md)
- [Backlog رسمی Phase 4](PHASE_4_BACKLOG.md)
- [راهنمای تست Phase 4](PHASE_4_TESTING_FA.md)
- [Master Architecture & Roadmap](SH-SB_Master_Architecture_and_Roadmap_FA.md)

---

## 17. Open Questions قبل از Implementation

موارد زیر باید در Review معماری تصمیم نهایی بگیرند:

1. حداقل Python Target: فقط 3.12 یا 3.12 به بعد؟
2. Entry Point گراف: Program Entry صریح، یا تعریف یک Function خاص مثل \`main\`؟
3. آیا Recursion در MVP فعال باشد؟
4. File I/O Nodeها در MVP شامل Read/Write متن باشند یا Binary هم پشتیبانی شود؟
5. آیا Environmentهای uv موجود را فقط Resolve کنیم یا ساخت/Sync Environment نیز در Phase 4 باشد؟
6. حداکثر Output Bytes و Default Timeout چه مقادیری باشند؟
7. محل پیش‌فرض فایل Generated برای پروژه‌های جدید دقیقاً کجا باشد؟
8. آیا Graphهای Phase 3.1 با Migration خودکار Node Definition ID/Version دریافت کنند؟

تا زمان پاسخ یا تصمیم ADR، مقادیر Default باید محافظه‌کارانه باشند و Implementation نباید رفتارهای فرضی را به قرارداد پایدار تبدیل کند.
