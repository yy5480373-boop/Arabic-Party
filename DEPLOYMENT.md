# النشر على استضافة

المتطلبات Python 3.12 أو أحدث، وخدمة Redis، وقرص دائم لقاعدة SQLite.

ثبّت المكتبات بالأمر
```sh
python -m pip install -r requirements.txt
```

اضبط REDIS_URL من لوحة الاستضافة، وDATABASE_PATH لمسار قاعدة البيانات على القرص الدائم.
تستخدم إعدادات partyconfig.hosting خدمة Redis وWhiteNoise لملفات الستاتيك.

إعدادات النشر العامة ما زالت تحتاج مراجعة مسؤول الاستضافة، بما فيها DEBUG وALLOWED_HOSTS
وإعدادات الموقع المطلوبة للإنتاج. ملف hosting.py يضيف مكونات الاستضافة إلى الإعدادات المحلية.
لا تشغّل الموقع للعامة قبل استكمال إعدادات الإنتاج.

بعد استكمالها، اضبط DJANGO_SETTINGS_MODULE على وحدة إعدادات الإنتاج المكتملة.
أمر البناء والتشغيل على Linux
```sh
python manage.py collectstatic --noinput && python manage.py migrate --noinput && daphne -b 0.0.0.0 -p "${PORT:-8000}" partyconfig.asgi:application
```

يجب أن تدعم الاستضافة WebSockets. إعداد InMemory المستخدم محليًا يعمل داخل عملية واحدة فقط.
إعداد hosting.py يستخدم Redis لتبادل أحداث الغرف بين العمليات.
مع SQLite استخدم نسخة تطبيق واحدة وقرصًا دائمًا.

ارفع ملفات Python ومجلدات partyconfig وgame وtemplates، بما فيها migrations وstatic،
وملف requirements.txt وmanage.py. ارفع ملفات قاعدة البيانات القائمة عبر آلية نقل البيانات
الخاصة بالاستضافة إذا أردت الاحتفاظ بالغرف والنتائج.

استبعد .venv و__pycache__ وملفات pyc و.git وملفات .env والنسخ الاحتياطية وملفات التشغيل المحلية.
ينشئ collectstatic مجلد staticfiles على الخادم.
