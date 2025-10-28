# ocr/tasks.py
import os
import re
from datetime import datetime
from celery import shared_task
from .models import StudentVerification
from .utils import send_verification_email

def extract_text_from_image(image_path):
    """استخراج النص من صورة باستخدام Google Vision API"""
    # ✅ إعدادات Google Vision داخل الدالة
    import os
    os.environ['GOOGLE_APPLICATION_CREDENTIALS'] = 'secrets/google_vision_key.json'
    from google.cloud import vision

    client = vision.ImageAnnotatorClient()

    try:
        with open(image_path, 'rb') as image_file:
            content = image_file.read()
        image = vision.Image(content=content)
        response = client.text_detection(image=image)
        texts = response.text_annotations
        if texts:
            return texts[0].description
        else:
            return ""
    except Exception as e:
        return f"[خطأ OCR: {str(e)}]"

def detect_faces_and_objects(image_path):
    """الكشف عن الوجه والبطاقة في صورة السيلفي"""
    # ✅ إعدادات Google Vision داخل الدالة
    import os
    os.environ['GOOGLE_APPLICATION_CREDENTIALS'] = 'secrets/google_vision_key.json'
    from google.cloud import vision

    client = vision.ImageAnnotatorClient()

    try:
        with open(image_path, 'rb') as image_file:
            content = image_file.read()
        image = vision.Image(content=content)

        # كشف الوجوه
        faces = client.face_detection(image=image).face_annotations
        face_count = len(faces)

        # كشف الكائنات
        objects = client.object_localization(image=image).localized_object_annotations
        has_card = any("card" in obj.name.lower() or "document" in obj.name.lower() for obj in objects)

        return {
            'face_count': face_count,
            'has_card': has_card,
            'objects': [obj.name for obj in objects]
        }
    except Exception as e:
        return {
            'face_count': 0,
            'has_card': False,
            'error': str(e)
        }

@shared_task
def verify_student_card(card_id):
    card = StudentVerification.objects.get(id=card_id)

    # --- 1. تحليل الوجه الأمامي ---
    front_text = extract_text_from_image(card.front_image.path)
    
    # --- 2. تحليل الظهر ---
    back_text = extract_text_from_image(card.back_image.path)
    
    # --- 3. تحليل السيلفي ---
    selfie_analysis = detect_faces_and_objects(card.selfie_image.path)

    # --- تخزين البيانات المستخرجة ---
    extracted = {
        'front_text': front_text,
        'back_text': back_text,
        'selfie_analysis': selfie_analysis
    }
    card.extracted_data = extracted

    # --- حساب درجة الثقة ---
    score = 0.0
    notes = []

    # الشرط 1: وجود كلمة "طالب" في الوجه
    if "طالب" in front_text:
        score += 25
    else:
        notes.append("لم يتم العثور على كلمة 'طالب' في الوجه الأمامي")

    # الشرط 2: وجود "بطاقة تحقيق شخصية" أو "البطاقة سارية حتى"
    if "بطاقة تحقيق شخصية" in front_text or "البطاقة سارية حتى" in front_text:
        score += 25
    else:
        notes.append("لا توجد إشارة إلى أن هذه بطاقة طالب")

    # الشرط 3: رقم البطاقة (HH1632046 أو 3.112.9.4.0.158)
    student_id_pattern = r'(HH\d{7}|\d+\.\d+\.\d+\.\d+\.\d+\.\d+)'
    if re.search(student_id_pattern, front_text):
        score += 20
    else:
        notes.append("رقم البطاقة غير صالح أو غير موجود")

    # الشرط 4: وجود شعار أو علامات رسمية في الظهر
    if any(word in back_text for word in ["جمهورية", "مصر", "العربية", "شعار"]):
        score += 15
    else:
        notes.append("لا توجد علامات رسمية واضحة في ظهر البطاقة")

    # الشرط 5: السيلفي يحتوي على وجه + بطاقة
    if selfie_analysis['face_count'] >= 1 and selfie_analysis['has_card']:
        score += 15
    else:
        reasons = []
        if selfie_analysis['face_count'] == 0:
            reasons.append("لا يوجد وجه في السيلفي")
        if not selfie_analysis['has_card']:
            reasons.append("لا توجد بطاقة في السيلفي")
        notes.append(" | ".join(reasons))

    card.confidence_score = score

    # --- اتخاذ القرار ---
    if score >= 85:
        card.status = 'accepted'
        card.verification_notes = "تم التحقق آليًا بنجاح"
    else:
        card.status = 'manual_review'
        card.verification_notes = "يتطلب مراجعة يدوية: " + " | ".join(notes)

    card.save()

    # --- إرسال إيميل ---
    send_verification_email(card.user.email, card.status, card.verification_notes)