"""All user-facing Arabic text in one place."""

from __future__ import annotations

from .formats import human_size

START = (
    "أهلاً {name} 👋\n\n"
    "ابعتلي لينك فيديو من يوتيوب أو تيك توك أو انستجرام أو فيسبوك، "
    "وأنا أنزّله وأبعتهولك فيديو أو صوت.\n\n"
    "بعد اللينك هتلاقي أزرار: اختار الجودة أو الصوت، وأنا أتولى الباقي.\n\n"
    "/help فيه التفاصيل."
)

HELP = (
    "إزاي تستخدم البوت:\n"
    "١. ابعت لينك (أو لحد ٣ لينكات في رسالة واحدة).\n"
    "٢. اختار من الأزرار: جودة الفيديو أو الصوت MP3.\n"
    "٣. استنى التنزيل، والملف هيوصلك على طول.\n\n"
    "المواقع المدعومة: يوتيوب، تيك توك، انستجرام، فيسبوك، ثريدز.\n"
    "لو الفيديو فيه ترجمات أو أكتر من لغة صوت، هتلاقي أزرار ليها.\n"
    "حد الحجم على تلجرام: {max_mb} ميجا للفيديو الواحد. "
    "لو الملف أكبر، البوت بينزّل جودة أقل لوحده ويقولك.\n"
    "أقصى مدة: {max_min} دقيقة.\n\n"
    "ملاحظة: فيديوهات خاصة أو اللي بتطلب تسجيل دخول مش بتنزل من غير كوكيز. "
    "لو الموقع رفض، هتلاقي رسالة بتقولك السبب."
)

NO_LINK = (
    "مفيش لينك في الرسالة. ابعتليني لينك فيديو من يوتيوب أو تيك توك "
    "أو انستجرام أو فيسبوك."
)

OWNER_CLAIMED = (
    "🔒 تم. أنت المالك الوحيد للبوت ده دلوقتي.\n"
    "أي حد تاني يبعتله هيتقفل في وشه، حتى لو عنده اسم البوت.\n\n"
    "رقمك: {user_id}\n"
    "لو حبيت تسمح لحد تاني: /adduser <رقمه>"
)

OWNER_ONLY = "الأمر ده للمالك بس."

APIFY_LIMIT = (
    "الطريقة المجانية مش نافعة للبوست ده، وحد Apify المجاني خلص كمان.\n"
    "البوت هيفضل شغال عادي بالطرق المجانية، والخطة بتتجدد أول الشهر الجاي."
)

MORE_VIDEOS = "ℹ️ فيه {count} فيديو تاني في البوست ده، ده أول واحد."

PICK_SUBTITLE = "اختار لغة الترجمة:"

PICK_AUDIO = "الفيديو ده فيه أكتر من مسار صوت. اختار:"

OTHER_SITE = "اللينك ده مش من المواقع المدعومة: يوتيوب، تيك توك، انستجرام، فيسبوك، ثريدز."

TOO_MANY_LINKS = "ابعت {max} لينكات كتير في رسالة واحدة. هعمل أول {max} بس."

CHECKING = "بستخرج بيانات الفيديو…"

READY = "🎬 <b>{title}</b>\n{duration}اختر الصيغة:"

DOWNLOADING = "⏳ بنزّل: <b>{title}</b>\n{percent}٪{speed}"

PROCESSING = "⚙️ بنجهّز الملف…"

SENDING = "📤 بنرفع على تلجرام…"

DONE_VIDEO = "اتفضل 🎬"
DONE_AUDIO = "اتفضل 🎵"

CANCELED = "اتلغى."
NOTHING_TO_CANCEL = "مفيش حاجة شغّالة تلغيها."

QUEUE_BUSY = "فيه تنزيل شغّال عندك. استنى يخلص وبعدين ابعت التاني."

TOO_LONG = "الفيديو مدته {minutes} دقيقة، وأقصى مدة مسموحة {max_min} دقيقة."

TOO_BIG = (
    "الملف بعد التنزيل {size}، وده أكبر من حد تلجرام ({max_mb} ميجا).\n"
    "جرّب جودة أقل أو الصوت."
)

TOO_BIG_AUDIO = (
    "حتى الصوت حجمه {size} وأكبر من الحد ({max_mb} ميجا). "
    "الملف طويل جدًا على تلجرام."
)

DOWNGRADED = "الملف كان أكبر من {max_mb} ميجا، فنزّلت جودة {height}p بدل منها."

NOT_ALLOWED = "البوت ده مش متاح لحسابك."

NOT_A_MEDIA = "مش قادر ألاقي فيديو في اللينك ده."

ERROR_GENERIC = "حصلت مشكلة وأنا بنزّل:\n{reason}"

ERROR_COOKIES = (
    "الموقع طلب تسجيل دخول (bot check). ده بيحصل مع يوتيوب وتيك توك "
    "لما البوت يشتغل من سيرفر.\n"
    "الحل: ملف cookies.txt من المتصفح، أو تشغيل البوت من نت البيت."
)

ERROR_PRIVATE = "الفيديو خاص أو محتاج تسجيل دخول، فمش هينزل من غير كوكيز."
ERROR_UNAVAILABLE = "الفيديو مش موجود أو اتحذف."
ERROR_GEO = "الفيديو محجوب في البلد اللي السيرفر شغّال منها."
ERROR_LIVE = "البث المباشر مش مدعوم."
ERROR_FORMAT = "الجودة اللي اخترتها مش متاحة للفيديو ده. جرّب جودة تانية."
ERROR_UNSUPPORTED = "الموقع ده مش مدعوم."
ERROR_NO_AUDIO = "الفيديو ده مفيش فيه صوت أصلًا، فمش ممكن أطلع منه MP3."
ERROR_EMPTY_MEDIA = (
    "مش لاقي الفيديو. ممكن يكون خاص أو محذوف أو اللينك مش كامل."
)
ERROR_SITE_BLOCKED = (
    "الموقع رد بشكل غير متوقع، وغالبًا بيحجب السيرفر اللي البوت شغّال عليه.\n"
    "جرّب تاني، أو شغّل البوت من نت البيت، أو ضيف ملف cookies."
)


def duration_line(seconds: int | None) -> str:
    if not seconds:
        return ""
    minutes, secs = divmod(int(seconds), 60)
    hours, minutes = divmod(minutes, 60)
    if hours:
        text = f"{hours}:{minutes:02d}:{secs:02d}"
    else:
        text = f"{minutes}:{secs:02d}"
    return f"⏱ {text}\n"


def progress_line(downloaded: int, total: int | None, speed: float | None) -> str:
    percent = int(downloaded * 100 / total) if total else 0
    speed_text = ""
    if speed:
        speed_text = f" · {human_size(speed)}/ث"
    if total:
        speed_text += f" · {human_size(downloaded)} / {human_size(total)}"
    return f"{percent}٪{speed_text}"
