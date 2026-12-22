# 2A DL Bot

بوت تلجرام بتبعتله لينك فيديو، يرجّعلك الفيديو نفسه أو الصوت MP3.
مبني على [python-telegram-bot](https://github.com/python-telegram-bot/python-telegram-bot) و[yt-dlp](https://github.com/yt-dlp/yt-dlp).

```
لينك ← أزرار الجودة ← تنزيل ← الملف على تلجرام
```

## المميزات

- يوتيوب، تيك توك، انستجرام، فيسبوك، ثريدز.
- **قفل**: شغال لرقم واحد بس (`OWNER_ID` في الإعدادات)، وأي حد تاني يترفض. لو الرقم مش متظبط، البوت مش بيقبل أي حد.
- اختيار الجودة: 1080p / 720p / 480p / 360p، أو صوت MP3.
- ترجمة الفيديو (عربي/إنجليزي/أي لغة متاحة، بما فيها الترجمة التلقائية) بتنزل كملف SRT.
- لو الفيديو فيه أكتر من مسار صوت، تختار لغة الصوت قبل التنزيل.
- كل اختيار مكتوب جنبه حجمه التقريبي، ولو الموقع مش بيقول الحجم البوت بيجيبه من الرابط نفسه، ولو معرفش يكتب «الحجم غير معروف»:

  ```
  🎬 1080p (≈ 48.2 MB)
  🎬 720p (≈ 22.7 MB)
  🎬 480p (≈ 9.1 MB)
  🎬 360p (≈ 4.3 MB)
  🎵 MP3 صوت (≈ 4.1 MB)
  ```

- الجودة اللي أكبر من حد تلجرام بيتحط جنبها ⚠️، والحجم النهائي بيظهر في رسالة الملف نفسه.
- لو الملف أكبر من حد تلجرام، البوت بينزل جودة أقل لوحده ويقولك نزل إيه.
- شريط تقدم بيتحدّث أثناء التنزيل، وزرار إلغاء.
- عربي بالكامل، وبيشتغل على ويندوز ولينكس ودوكر.
- التوكن مش في الكود: بيتقرأ من `config.env` أو متغير بيئة.

## المواقع المدعومة

| الموقع | الحالة | ملاحظة |
| --- | --- | --- |
| يوتيوب | مدعوم | من IP سيرفر بيطلب كوكيز (bot check). من نت البيت بيعمل عادي |
| تيك توك | مدعوم | من IP سيرفر ممكن يتحجب. من الموبايل بيعمل عادي |
| انستجرام | مدعوم | اشتغل من غير كوكيز في الاختبار |
| فيسبوك | مدعوم | اشتغل من غير كوكيز في الاختبار |
| ثريدز | مدعوم (جزئي) | مفيش extractor رسمي، فالبوت بيحوّل اللينك لصفحة الـembed ويسحب الفيديو منها. نزّل 9.9 ميجا من بوست حقيقي في الاختبار |

الحالة دي متأكدة منها بالاختبار الفعلي يوم ٢٢ ديسمبر ٢٠٢٦.

## حدود تلجرام (متأكد منها من توثيق Bot API نسخة 10.5)

| الطريقة | الحد |
| --- | --- |
| البوت يرفع ملف (multipart) | **50 ميجا** |
| البوت يبعت رابط والتلجرام ينزّل بنفسه | **20 ميجا** |
| local Bot API server | 2000 ميجا |
| البوت ينزّل ملف من تلجرام (`getFile`) | 20 ميجا |

البوت بيستخدم الرفع المباشر (٥٠ ميجا). لو شغّلت `local Bot API server` حط `MAX_UPLOAD_MB=2000` و`TELEGRAM_API_BASE` في الإعدادات.

## التشغيل على أندرويد (Termux)

ينفع البوت يشتغل ٢٤ ساعة على موبايل أندرويد قديم، من غير سيرفر ولا كارت.

**تنزيل Termux:** من [F-Droid](https://f-droid.org/packages/com.termux/) أو من [GitHub](https://github.com/termux/termux-app/releases). نسخة Google Play قديمة ومكسورة، متستخدمهاش.

**أمر واحد يعمل كل حاجة:**

```bash
pkg install -y git && git clone https://github.com/mohamed8omara/2a-tg-dl.git ~/2a-tg-dl && bash ~/2a-tg-dl/install-termux.sh
```

السكربت بيعمل: تحديث الحزم، تثبيت python و python-pip و ffmpeg و git و tmux، تنزيل الكود، تثبيت المكتبات، وتجهيز `config.env`. آمن لو شغّلته تاني، بيحدّث بدل ما يبوّظ.

**بعدها:**

```bash
bash ~/2a-tg-dl/set-token.sh     # الصق التوكن من BotFather
bash ~/2a-tg-dl/run-termux.sh    # شغّل البوت مرة، وابعتله /id عشان تعرف رقمك
bash ~/2a-tg-dl/set-owner.sh     # حط رقمك (OWNER_ID) — من غيره البوت بيقفل في وش الكل
bash ~/2a-tg-dl/run-termux.sh    # شغّله تاني، وخلاص
```

**تحديث البوت بعد أي نسخة جديدة** (وقّف البوت بـ Ctrl+C الأول):

```bash
cd ~/2a-tg-dl && git pull && bash run-termux.sh
```

لو ظهر تحذير إن `OWNER_ID` ناقص، شغّل `bash set-owner.sh` مرة واحدة وبعدين `bash run-termux.sh` تاني.

**عشان أندرويد ما يقفلوش:**
- السكربت بينده `termux-wake-lock` لوحده.
- من إعدادات الموبايل: التطبيقات ← Termux ← البطارية ← **غير مقيّد** (Unrestricted).
- على سامسونج: التطبيقات ← Termux ← **متوقفش التطبيق**، وشيله من «التطبيقات اللي بتنام».
- لو قفلت Termux نفسه البوت بيقف. عشان يفضل شغال: `pkg install tmux` ثم `tmux new -s bot` وبعدين شغّل البوت، وارجع بـ `tmux attach -t bot`.

**الحزم وليه:** `python` (3.14 على Termux، وفيه pip)، `python-pip` (Termux بيفصله عن python)، `ffmpeg` (دمج الفيديو مع الصوت وتحويل MP3)، `git` (الكود والتحديث)، `tmux` (اختياري للتشغيل في الخلفية). مفيش `imageio-ffmpeg` في نسخة أندرويد لأن ffmpeg بيتثبت من Termux، وده بيوفر حوالي ٣٠ ميجا.

## الحفظ على الموبايل (`SAVE_LOCAL`)

على الموبايل الملف كان بيمشي: سيرفر → موبايل → تلجرام → موبايل تاني. مع `SAVE_LOCAL=1` البوت بينزّل الفيديو في مجلد على الموبايل **ومش بيرفعه على تلجرام خالص**، ويرد عليك بالمسار والحجم.

```bash
bash ~/2a-tg-dl/set-save.sh        # يسألك: حفظ على الموبايل ولا رفع على تلجرام
bash ~/2a-tg-dl/set-save.sh on     # تفعيل
bash ~/2a-tg-dl/set-save.sh off    # رجوع للرفع على تلجرام
```

**المجلد الافتراضي: `/sdcard/Download/2A-DL`**

- هو نفس مجلد التنزيلات اللي بتشوفه في تطبيق Files وفي المعرض، فمش محتاج أي حاجة عشان توصله.
- مش جوه مجلد Termux الخاص، فمش بيتمسح لو حدّثت Termux أو مسحته.
- تقدر تغيّره من `config.env`: `SAVE_DIR=/sdcard/Movies/2A-DL` مثلًا.

**الصلاحية:** لازم مرة واحدة بس:

```bash
termux-setup-storage
```

هيسألك تسمح للتطبيق بالوصول للملفات، وافق. (بيانات Termux نفسها مش بتتأثر.) لو الأندرويد عندك ١١ أو أحدث ورفض، فعّل لـTermux صلاحية **All files access** من إعدادات الموبايل ← التطبيقات ← Termux ← الصلاحيات.

**إزاي نتأكد إنه شغال:**

```bash
bash ~/2a-tg-dl/check.sh
```

بيطبع سطر «الحفظ المحلي : مفعّل → /sdcard/Download/2A-DL ✓ قابل للكتابة»، أو بيقولك إن الكتابة مرفوضة. وبعدها ابعت أي لينك للبوت: لو رد بالمسار يبقى تمام، وتلاقي الملف في مدير الملفات.

**ملاحظات:**
- الفيديو بيتحفظ بأعلى جودة طلبتها، وحد الـ٥٠ ميجا بتاع تلجرام مش بيتطبق (مش بيرفع أصلًا).
- لو مفعّل ومفيش صلاحية، البوت مش بيضيّع الفيديو: بيقولك شغّل `termux-setup-storage` وتبعت اللينك تاني.

## ثريدز: الطريقة المجانية والخطة البديلة

ثريدز مفيش ليه extractor في yt-dlp، فالبوت بيحوّل اللينك لصفحة الـembed وياخد الفيديو منها. ده مجاني وشغال، بس بيحصل إن البوست بيرجّع صفحة تسجيل دخول، وساعتها البوت بيقول «مش لاقي الفيديو».

لو حبيت خطة بديلة تلقائية للحالة دي:

1. اعمل حساب على [apify.com](https://apify.com) (الخطة المجانية من غير كارت، فيها ٥ دولار استخدام كل شهر).
2. من الإعدادات: Integrations ← API token، انسخه.
3. في `config.env`: `APIFY_TOKEN=apify_api_...`

البوت بيستخدم الـActor `easyapi/threads-post-media-downloader` بس لما الطريقة المجانية تفشل، ولو عايز actor تاني حط اسمه في `APIFY_ACTOR`.

**التكلفة الحقيقية (من متجر Apify النهارده):** easyapi بـ٢٫٩٩ دولار لكل ١٠٠٠ نتيجة (٠٫٠٠٣ دولار للفيديو) + حوسبة حوالي ٠٫٠٠٢ دولار = **نصف سنت للفيديو**، ومش محتاج بروكسي سكني (بيرجّع لينك CDN مباشر). الـ٥ دولار المجانية في الشهر تغطي مئات الفيديوهات.

البديل `epctex/threads-video-downloader` أغلى فعليًا: ٥ دولار لكل ١٠٠٠ نتيجة **+ بروكسي سكني إجباري** من ٨ دولار/جيجا، يعني من سنت لعشر سنت للفيديو.

لو البوست فيه أكتر من فيديو، البوت بيبعت الأول ويقولك فيه كام فيديو تاني.

### Apify لثريدز بس

- Apify بيتنادى **في حالة واحدة**: لينك ثريدز، والطريقة المجانية فشلت. أي موقع تاني (يوتيوب، تيك توك، فيسبوك، انستجرام) مابيوصلوش أبدًا، حتى لو الطريقة العادية فشلت معاهم.
- ده متطبّق في مكانين مستقلين في الكود (طبقة Apify نفسها + مسار التنزيل)، وفيه اختبارات بتتأكد إن لينك مش ثريدز مع وجود `APIFY_TOKEN` = صفر استدعاءات.

### ضمان إن Apify ما تسحبش فلوس أبدًا

- الخطة المجانية في Apify **مفيش فيها «pay as you go»** (مكتوب في صفحة التسعير بتاعتهم)، يعني لما الـ٥ دولار تخلص التشغيل بيقف ومفيش سحب من أي كارت.
- البوت **ما بيبعتش أي استدعاء لـApify من غير توكن**. من غير `APIFY_TOKEN` السطر ده مش موجود أصلًا.
- **استدعاء واحد كحد أقصى** لكل محاولة تنزيل: لو الـActor رد إن البوست مفيهوش فيديو، البوت مش بيعيد المحاولة بشكل تاني.
- لو الـActor رجّع «usage limit» أو 402، البوت بيقول: «الطريقة المجانية مش نافعة للبوست ده، وحد Apify المجاني خلص كمان» وبيكمّل شغل عادي بالطرق المجانية.
- **عدّاد داخلي**: البوت بيعدّ استدعاءات Apify في ملف `data/apify_usage.json`، وبيقف لوحده عند `APIFY_MONTHLY_LIMIT` (الافتراضي ١٠٠ في الشهر) ويقول للمستخدم إن الحد خلص وهيرجع أول الشهر الجاي. العدّاد بيتصفّر لوحده مع تغيير الشهر. يعني حتى لو حساب Apify اتغيّر أو الـActor بقى أغلى، سقف الصرف من ناحية البوت ثابت.

## القفل: البوت لمحمد بس

اسم البوت على تلجرام مكشوف، فأي حد يعرفه يقدر يبعتله لينك ويخلّي موبايلك ينزّل. عشان كده البوت مقفول على رقم واحد، والرقم ده بيتحدد من `config.env`:

```
OWNER_ID=123456789
```

- **مفيش مالك = مفيش استخدام.** لو `OWNER_ID` فاضي، البوت بيرد على الكل بـ«البوت مش متظبط» ومش بينزّل حاجة لأي حد. مفيش حاجة تانية تقدر تخلّي حد مالك: مش أول واحد يبعت `/start`، ومش ملف قديم.
- أي حد تاني غير المالك: رسالة قصيرة «البوت ده مش متاح لحسابك» ومفيش أي تنزيل.
- `/id` شغال لأي حد حتى قبل ما تحط `OWNER_ID`، وهو اللي بيجيب رقمك: ابعت `/id` للبوت، وهو بيرد `OWNER_ID=<رقمك>` جاهزة للنسخ.
- المالك يقدر يسمح لناس: `/adduser 123456789` (الرقم من `/id` عند الشخص)، ويلغي بـ `/deluser`، أو من `config.env`: `ALLOWED_USERS=111,222`.
- لو عندك `data/owner.json` من نسخة قديمة (١.١ وأقل)، اللي متسجّل فيه **مش** بيبقى مالك خلاص؛ لازم `OWNER_ID`. الملف بيتستخدم بس لقائمة المسموح لهم (`/adduser`).

### إزاي أتأكد مين المالك من غير ما أمسح حاجة؟

من غير أي مسح، فيه تلات طرق كلها آمنة:

1. **`/id`** للبوت: بيرد على أي حد برقمه. اللي رقمه = `OWNER_ID` هو المالك.
2. **`python -m bot --check`** في Termux (أو من `run-termux.sh`): بيطبع سطر «المالك : 123456789 (من OWNER_ID)»، أو «✗ مفيش مالك محدد» لو الإعداد ناقص.
3. ابعت أي لينك: المالك بيتنزّل له، أي حد تاني بيترفض.

لو طلع إن فيه رقم غلط متسجّل من النسخة القديمة: مش مهم، لأنه بقى بيتجاهل. حط `OWNER_ID` الصح في `config.env` وأعد تشغيل البوت، وخلاص. مفيش أي داعي تمسح حاجة.

**ملاحظة مهمة عند التحديث:** من غير `OWNER_ID` البوت هيقفل في وشك انت كمان، وده المقصود. ابعت `/id` الأول، حط الرقم، وشغّله تاني.

## نسخة ويندوز جاهزة (من غير أي تثبيت)

نزّل `2A-DL-Bot-Windows.zip` من [صفحة الإصدارات](https://github.com/mohamed8omara/2a-tg-dl/releases/latest)، أو من اللينك المباشر:

```
https://github.com/mohamed8omara/2a-tg-dl/releases/latest/download/2A-DL-Bot-Windows.zip
```

١. فك الضغط (Extract All).
٢. دبل كليك على `START-HERE.bat` ← هيطلب منك تحط التوكن في `config.env`، احفظه وشغّله تاني.
٣. سيب الشباك مفتوح، والبوت هيشتغل.

الباكدج جواها بايثون 3.13 + المكتبات + yt-dlp + ffmpeg، فمش محتاج تسطّب أي حاجة. الحد الأدنى: ويندوز 10/11 (64 بت).

لبناء الباكدج من السورس:

```bash
python tools/build_windows_package.py --out dist/2A-DL-Bot-Windows.zip
```

## التشغيل على ويندوز (أسهل طريقة)

١. نزّل Python 3.10 أو أحدث من [python.org](https://www.python.org/downloads/) وسطّبه، وعلّم على **Add python.exe to PATH** في أول شاشة.

٢. اعمل بوت في تلجرام: افتح [@BotFather](https://t.me/BotFather)، ابعت `/newbot`، اختار اسم ويوزرنيم، وهو هيديك توكن شكله `123456789:AA...`.

٣. دبل كليك على `run.bat`.
   - أول مرة هيعمل بيئة بايثون وينزّل المكتبات (دقيقة تقريبًا).
   - هيفتحلك `config.env`: حط التوكن بعد `BOT_TOKEN=` واحفظ.
   - شغّل `run.bat` تاني، ولو كل حاجة تمام هتلاقي مكتوب `البوت شغّال: @yourbot`.

سيب نافذة الأوامر مفتوحة وهو شغّال. `Ctrl+C` بيوقفه.

## الإعدادات (`config.env`)

| المفتاح | الافتراضي | المعنى |
| --- | --- | --- |
| `BOT_TOKEN` | - | توكن البوت من BotFather (إجباري) |
| `MAX_UPLOAD_MB` | 50 | أقصى حجم للفيديو الواحد |
| `MAX_DURATION_MIN` | 120 | أقصى مدة بالدقايق |
| `MAX_CONCURRENT_DOWNLOADS` | 2 | كام تنزيل في نفس الوقت |
| `MAX_LINKS_PER_MESSAGE` | 3 | كام لينك في الرسالة الواحدة |
| `OWNER_ID` | فاضي | رقم تلجرام بتاع المالك. من غيره البوت مش بيشتغل مع أي حد (`/id` بيجيب الرقم) |
| `ALLOWED_USERS` | فاضي | أرقام إضافية مسموح لها غير المالك (`/id` بيجيب الرقم) |
| `APIFY_MONTHLY_LIMIT` | 100 | أقصى استدعاءات Apify في الشهر، وبعدها البوت بيقف لوحده |
| `APIFY_USAGE_FILE` | data/apify_usage.json | ملف عدّاد Apify |
| `SAVE_LOCAL` | 0 | 1 = يحفظ على الموبايل ومش يرفع على تلجرام |
| `SAVE_DIR` | /sdcard/Download/2A-DL | مجلد الحفظ على الموبايل |
| `OWNER_FILE` | data/owner.json | مكان ملف المالك |
| `COOKIES_FILE` | فاضي | ملف كوكيز لو موقع طلب تسجيل دخول |
| `DOWNLOAD_DIR` | downloads | مكان الملفات المؤقتة |
| `TELEGRAM_API_BASE` | فاضي | عنوان local Bot API server |
| `FFMPEG_PATH` | فاضي | لو عايز تحدد ffmpeg بنفسك |

## الكوكيز (لما يوتيوب أو تيك توك يرفضوا)

من IP سيرفر (استضافة سحابية) يوتيوب بيرد بـ`Sign in to confirm you're not a bot`. الحل:

١. سطّب إضافة المتصفح **Get cookies.txt LOCALLY**.
٢. افتح يوتيوب وانت مسجل دخول، صدّر الكوكيز لملف `cookies.txt` في فولدر البوت.
٣. في `config.env`: `COOKIES_FILE=cookies.txt`.

الملف ده زي كلمة السر، متبعتهوش لحد، وهو مستثنى من git.

## تشغيل ٢٤ ساعة

الأسعار والتفاصيل دي متأكدة منها يوم ٢٢ ديسمبر ٢٠٢٦ من صفحات الخدمات نفسها.

| الخيار | التكلفة | كارت؟ | ملاحظة |
| --- | --- | --- | --- |
| جهازك في البيت | مجاني | لا | أفضل IP ليوتيوب (من غير كوكيز)، بس الجهاز لازم يفضل شغال |
| موبايل أندرويد قديم + Termux | مجاني | لا | IP البيت برضه، وبيوفر كهرباء أقل |
| Oracle Cloud Always Free | مجاني دائم (+300 دولار لأول 30 يوم) | أيوه للتحقق | ARM Ampere لحد 12 جيجا رام، لكن IP داتا سنتر فمحتاج كوكيز ليوتيوب |
| Fly.io Free plan | أول 5 دولار استخدام شهريًا مغطاة | أيوه | أرخص ماكينة 2.19 دولار/شهر (256 ميجا رام) و3.69 دولار (512 ميجا)، يعني داخل الحد المجاني |

### خطوات على سيرفر لينكس (Oracle أو أي VPS)

```bash
sudo apt update && sudo apt install -y python3 python3-venv ffmpeg git
sudo git clone https://github.com/mohamed8omara/2a-tg-dl.git /opt/2a-tg-dl
sudo useradd -r -s /usr/sbin/nologin -d /opt/2a-tg-dl 2adl
sudo chown -R 2adl:2adl /opt/2a-tg-dl
sudo -u 2adl python3 -m venv /opt/2a-tg-dl/.venv
sudo -u 2adl /opt/2a-tg-dl/.venv/bin/pip install -r /opt/2a-tg-dl/requirements.txt
sudo -u 2adl cp /opt/2a-tg-dl/config.example.env /opt/2a-tg-dl/config.env
sudo nano /opt/2a-tg-dl/config.env          # حط التوكن
sudo cp /opt/2a-tg-dl/deploy/2a-tg-dl.service /etc/systemd/system/
sudo systemctl enable --now 2a-tg-dl
journalctl -u 2a-tg-dl -f                    # تتابع اللوج
```

والتحديث اليومي لـyt-dlp (السكربتات في `deploy/`):

```bash
sudo cp /opt/2a-tg-dl/deploy/2a-tg-dl-update.service /etc/systemd/system/
sudo cp /opt/2a-tg-dl/deploy/2a-tg-dl-update.timer /etc/systemd/system/
sudo systemctl enable --now 2a-tg-dl-update.timer
```

### دوكر

```bash
cp config.example.env config.env   # وحط التوكن
docker compose up -d --build
docker compose logs -f
```

## أوامر Termux كاملة (مرجع)

كل الأوامر دي بتتكتب في Termux، وبتفترض إن المشروع في `~/2a-tg-dl`.

| الأمر | بيعمل إيه |
| --- | --- |
| `bash ~/2a-tg-dl/run-termux.sh` | يشغّل البوت في الشباك ده (سيبه مفتوح) |
| `bash ~/2a-tg-dl/start-background.sh` | يشغّله في الخلفية جوه tmux، يفضل شغّال بعد ما تقفل Termux |
| `bash ~/2a-tg-dl/stop.sh` | يوقّف البوت اللي في الخلفية |
| `bash ~/2a-tg-dl/check.sh` | حالة البوت: الإعدادات، المالك الحالي، yt-dlp و ffmpeg، وحد Apify |
| `bash ~/2a-tg-dl/set-owner.sh` | تغيير رقم المالك (`OWNER_ID`) |
| `bash ~/2a-tg-dl/set-token.sh` | تغيير توكن البوت من BotFather |
| `bash ~/2a-tg-dl/set-apify.sh` | إضافة توكن Apify، أو شيله (سيبه فاضي وEnter) |
| `bash ~/2a-tg-dl/set-save.sh` | الحفظ على الموبايل بدل الرفع على تلجرام (on/off) |
| `bash ~/2a-tg-dl/update-ytdlp.sh` | تحديث yt-dlp لو موقع بقى مش بينزل |
| `cd ~/2a-tg-dl && git pull && bash run-termux.sh` | تحديث البوت لآخر نسخة وتشغيله |
| `tail -n 50 ~/2a-tg-dl/data/bot.log` | آخر ٥٠ سطر من اللوج |
| `tmux attach -t bot` | تشوف البوت شغّال لحظة بلحظة (تخرج بـ Ctrl+B وبعدين D) |
| `tmux ls` | قايمة جلسات tmux |

أوامر البوت نفسه (بتتبعت له في تلجرام، مش في Termux): `/start` و `/help` و `/id` و `/ping`، وللمالك بس `/adduser 123456789` و `/deluser 123456789`.

## أوامر مفيدة (للتطوير)

```bash
python -m bot                  # تشغيل البوت
python -m bot --check          # فحص الإعدادات و yt-dlp و ffmpeg من غير تشغيل
python -m bot --check --test-url "https://www.instagram.com/reel/xxxx/"   # تجربة لينك
python -m pytest -q            # الاختبارات
```

## بنية المشروع

```
bot/
  __main__.py    نقطة التشغيل و --check
  main.py        ربط الهاندلرز والأوامر
  handlers.py    استقبال اللينك، الأزرار، التنزيل، الإرسال
  downloader.py  غلاف yt-dlp + ترجمة الأخطاء للعربي
  platforms.py   التعرف على المواقع وتنظيف اللينك
  formats.py     سلّم الجودات وتقدير الأحجام
  keyboards.py   أزرار تلجرام
  config.py      قراءة config.env
  i18n.py        كل النصوص العربية
tests/           اختبارات pytest
deploy/          systemd service + timer
```

## تحديث yt-dlp

المواقع بتتغير كل شهور، وyt-dlp بيتحدّث باستمرار. حدّثه لو فيديو معيّن بقى مش بينزل:

```bash
bash ~/2a-tg-dl/update-ytdlp.sh    # Termux
.venv/bin/python -m pip install --upgrade yt-dlp     # لينكس
update-ytdlp.bat                                     # ويندوز
```

## ملاحظات

- البوت للاستخدام الشخصي وأرشفة المحتوى اللي ليك حق فيه. احترم حقوق النشر وشروط المواقع.
- التنزيل من مواقع فيها محتوى خاص أو مدفوع محتاج كوكيز حسابك، ومسؤوليتك.
- حالة الأزرار (اللينكات اللي مستنية اختيار) في الذاكرة، فلو أعدت تشغيل البوت ابعت اللينك تاني.

## English quick start

Telegram bot that downloads videos from YouTube, TikTok, Instagram and Facebook, and sends the file back (or MP3 audio). Threads is not supported: yt-dlp has no extractor for it.

```bash
python -m venv .venv && .venv/bin/pip install -r requirements.txt
cp config.example.env config.env    # add BOT_TOKEN
.venv/bin/python -m bot
```

On Windows just double click `run.bat`. Telegram upload limit is 50 MB per file through the normal Bot API, so the bot steps down the quality until the file fits. Datacenter IPs get a YouTube bot check, so a `cookies.txt` (or running it at home) is usually needed.

MIT licensed.
