# ocr/views.py
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from .models import StudentVerification
from .tasks import verify_student_card

@login_required
def upload_card(request):
    if request.method == 'POST':
        front = request.FILES.get('front_image')
        back = request.FILES.get('back_image')
        selfie = request.FILES.get('selfie_image')

        if not all([front, back, selfie]):
            messages.error(request, "يجب رفع جميع الصور الثلاثة.")
            return redirect('ocr:ocr')  # أو اسم الـ URL الصحيح عندك

        verification, created = StudentVerification.objects.get_or_create(
            user=request.user,
            defaults={
                'front_image': front,
                'back_image': back,
                'selfie_image': selfie,
            }
        )

        if not created:
            # لو السجل موجود بالفعل، نحدّث الصور بدل ما نكرر السجل
            verification.front_image = front
            verification.back_image = back
            verification.selfie_image = selfie
            verification.status = 'pending'
            verification.save()
            messages.info(request, "تم تحديث صور التحقق الخاصة بك بنجاح!")

        else:
            messages.success(request, "✅ تم رفع البطاقات بنجاح! سيتم التحقق منها خلال دقائق.")

        # إرسال المهمة للتحقق
        verify_student_card.delay(verification.id)

        return redirect('ocr:card_status', card_id=verification.id)

    return render(request, 'ocr/upload_card.html')


@login_required
def card_status(request, card_id):
    card = get_object_or_404(StudentVerification, id=card_id, user=request.user)
    return render(request, 'ocr/status.html', {'card': card})