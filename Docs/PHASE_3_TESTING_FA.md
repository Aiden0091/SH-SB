# راهنمای تست و اعتبارسنجی Phase 3 در SH-SB

این راهنما برای Branch مربوط به Phase 3 نوشته شده است. محدوده آزمون فقط Canvas و Graph Engine است؛ Code Generation و اجرای Graph در Phase 4 قرار دارند.

## 1. پیش‌نیازها

- Python 3.12 یا جدیدتر
- Git
- uv
- Windows 10/11 یا Linux دسکتاپ

در Linux ممکن است برای اجرای Qt به کتابخانه‌های سیستمی نیاز باشد. در Ubuntu runnerهای CI این بسته‌ها نصب می‌شوند:

```bash
sudo apt-get update
sudo apt-get install --no-install-recommends -y \
  libegl1 libgl1 libxkbcommon-x11-0 libdbus-1-3 libxcb-cursor0
```

## 2. دریافت Branch و نصب

```bash
git clone --branch feat/phase-3-unified-canvas https://github.com/Aiden0091/SH-SB.git
cd SH-SB
uv sync --group dev --locked
```

اگر Repository را قبلاً Clone کرده‌ای:

```bash
git fetch origin
git switch feat/phase-3-unified-canvas
git pull --ff-only
uv sync --group dev --locked
```

## 3. اعتبارسنجی ترمینالی

دستورات را از ریشه Repository اجرا کن.

### 3.1 بررسی Lockfile و نصب

```bash
uv lock --check
uv sync --group dev --locked
```

هر دو دستور باید با Exit Code صفر تمام شوند.

### 3.2 قالب‌بندی و Lint

```bash
uv run ruff format --check .
uv run ruff check .
```

برای اصلاح Format در Working Tree محلی:

```bash
uv run ruff format .
```

### 3.3 کل تست‌ها

Windows PowerShell:

```powershell
$env:QT_QPA_PLATFORM = "offscreen"
uv run pytest -ra
```

Linux / macOS shell:

```bash
QT_QPA_PLATFORM=offscreen uv run pytest -ra
```

### 3.4 تست‌های متمرکز Phase 3

```bash
uv run pytest tests/test_graph.py -q
uv run pytest tests/test_canvas.py -q
uv run pytest tests/test_desktop.py -q
```

برای گزارش JUnit:

```bash
uv run pytest --junitxml=artifacts/phase3-junit.xml
```

پوشه گزارش باید پیش از اجرا ساخته شود:

```bash
mkdir -p artifacts
```

در PowerShell:

```powershell
New-Item -ItemType Directory -Force artifacts | Out-Null
uv run pytest --junitxml=artifacts/phase3-junit.xml
```

### 3.5 آزمون Smoke و مقیاس Canvas

این اسکریپت یک Graph با حداقل ۳۰ Node و ۵۰ Connection می‌سازد، آن را Serialize و Deserialize می‌کند، Canvas واقعی Qt را از روی آن می‌سازد و تعداد آیتم‌های رسم‌شده و زمان ساخت را گزارش می‌کند.

```bash
uv run python scripts/phase3_smoke.py
```

روی Linux بدون نمایشگر:

```bash
QT_QPA_PLATFORM=offscreen uv run python scripts/phase3_smoke.py
```

زمان گزارش‌شده به سخت‌افزار و بار سیستم وابسته است. این عدد Benchmark همان دستگاه است، نه تضمین عملکرد روی تمام سخت‌افزارها.

### 3.6 اجرای CI محلی مشابه GitHub Actions

```bash
uv lock --check
uv sync --group dev --locked
uv run ruff format --check .
uv run ruff check .
uv run pytest --junitxml=artifacts/phase3-junit.xml
uv run python scripts/phase3_smoke.py
```

در Windows قبل از دستورات pytest و smoke:

```powershell
$env:QT_QPA_PLATFORM = "offscreen"
```

## 4. اجرای تعاملی برنامه

پس از نصب وابستگی‌ها، برنامه را از ریشه پروژه اجرا کن:

```bash
uv run shsb
```

یا:

```bash
uv run python -m shsb
```

برای اجرای واقعی دسکتاپ، دستور را در ترمینال عادی و در نشست گرافیکی اجرا کن؛ حالت offscreen فقط برای تست خودکار است و پنجره تعاملی قابل استفاده نشان نمی‌دهد.

## 5. سناریوی تست دستی Canvas

### 5.1 ساخت Node با Drag & Drop

1. برنامه را باز کن.
2. پنل **Node Palette** را در سمت چپ پیدا کن.
3. یکی از Generic، Integer، Float، Text یا Boolean Nodeها را بگیر.
4. آن را روی نقطه‌ای از Canvas رها کن.
5. مطمئن شو Node در همان محل ساخته شده است.
6. دو Node با نوع‌های متفاوت مثل Integer و Text بساز.

### 5.2 اتصال Pinها

1. روی Pin خروجی Node اول کلیک کن.
2. روی Pin ورودی Node دوم کلیک کن.
3. باید اتصال رسم شود.
4. اتصال Integer به Text باید رد شود و پیام خطا نشان داده شود.
5. اتصال Text به Text یا Integer به Integer باید موفق باشد.
6. Undo و Redo را امتحان کن.

### 5.3 انتخاب و جابه‌جایی

1. روی یک Node کلیک کن تا انتخاب شود.
2. با نگه‌داشتن دکمه چپ ماوس، چند Node را با کادر انتخاب کن.
3. یکی از Nodeها را Drag کن.
4. خطوط اتصال باید پس از حرکت در جای درست باقی بمانند.
5. Ctrl+Z و Ctrl+Y باید حرکت را Undo و Redo کنند.

### 5.4 Pan و Zoom

- چرخ ماوس به بالا/پایین: Zoom
- نگه‌داشتن دکمه میانی و حرکت ماوس: Pan
- پس از جابه‌جایی Canvas بررسی کن که انتخاب Nodeها و اتصال‌ها همچنان قابل انجام باشند.

### 5.5 Group و Delete

1. حداقل دو Node را انتخاب کن.
2. Ctrl+G را بزن.
3. عملیات Group باید در مدل ثبت شود.
4. Ctrl+Z و Ctrl+Y را آزمایش کن.
5. یک Node عضو Group را انتخاب کن و Delete بزن.
6. مدل باید معتبر باقی بماند؛ گروهی که کمتر از دو عضو دارد باید حذف و عضویت باقیمانده پاک شود.

### 5.6 ذخیره و بازکردن

1. از منوی File گزینه Save Graph را انتخاب کن.
2. فایل JSON را ذخیره کن.
3. Workspace جدید بساز یا برنامه را ببند و دوباره اجرا کن.
4. با Open Graph فایل را باز کن.
5. Nodeها، مکان‌ها، Pinها، اتصالات و گروه‌ها را بررسی کن.
6. فایل JSON باید دارای `schema_version: 1` باشد.

## 6. معیار Pass دستی

- [ ] Node از Palette روی Canvas با Drag & Drop ساخته شود.
- [ ] Node در مختصات رهاسازی ظاهر شود.
- [ ] Pinهای ورودی و خروجی به‌درستی نمایش داده شوند.
- [ ] اتصال معتبر ساخته و اتصال نامعتبر رد شود.
- [ ] Multi-select، Drag، Group و Delete کار کنند.
- [ ] Pan و Zoom کار کنند.
- [ ] Undo/Redo برای تغییرهای اصلی درست باشد.
- [ ] Save/Open اطلاعات Graph را حفظ کنند.
- [ ] Graph آزمایشی ۳۰ Node و ۵۰ Connection بدون خطای مدل یا رسم باز شود.

## 7. خطاهای رایج

### Qt platform plugin یا libEGL در Linux

کتابخانه‌های سیستمی Qt را مطابق بخش پیش‌نیاز نصب کن. برای تست Headless مقدار `QT_QPA_PLATFORM=offscreen` را تنظیم کن.

### اجرای uv sync با خطای Lockfile

از تغییر دستی `uv.lock` اجتناب کن. ابتدا `uv lock --check` را اجرا کن؛ اگر `pyproject.toml` عمداً تغییر کرده، سپس `uv lock` و در پایان `uv sync --group dev --locked` را اجرا کن.

### تست UI روی سیستم Headless

قبل از pytest مقدار `QT_QPA_PLATFORM=offscreen` را تنظیم کن. این متغیر را برای اجرای تعاملی دسکتاپ تنظیم نکن.

### Canvas خالی

بررسی کن Branch درست فعال باشد و دستور `uv sync --group dev --locked` با موفقیت تمام شده باشد. سپس برنامه را از ریشه Repository اجرا کن.

## 8. مرز محدوده Phase 3

موارد زیر در معیار پذیرش Phase 3 نیستند و در فازهای بعدی انجام می‌شوند:

- Python Code Generation و اجرای Graph: Phase 4
- Visual UI Designer و Properties Inspector مربوط به Componentها: Phase 5
- Plugin SDK و Plugin Runtime: Phase 6
- Plugin Manager و Registry: Phase 7
