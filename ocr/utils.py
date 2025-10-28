# ocr/utils.py
from django.core.mail import send_mail
from django.conf import settings

def send_verification_email(email, status, notes=""):
    subject = "نتيجة التحقق من بطاقتك - منصة الطلاب"
    if status == 'accepted':
        message = "✅ تم قبول بطاقتك بنجاح! يمكنك الآن استخدام المنصة."
    elif status == 'rejected':
        message = f"❌ لم يتم قبول بطاقتك. الأسباب:\n{notes}\n\nيرجى إعادة رفع صورة واضحة."
    else:  # manual_review
        message = (
            f"⏳ نحن نقوم بمراجعة بطاقتك يدويًا. ستصل إليك النتيجة خلال 24 ساعة.\n"
            f"الأسباب: {notes}"
        )

    send_mail(
        subject=subject,
        message=message,
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[email],
        fail_silently=False,
    )