# ocr/models.py
from django.db import models
from django.contrib.auth.models import User

class StudentVerification(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    front_image = models.ImageField(upload_to='cards/front/')
    back_image = models.ImageField(upload_to='cards/back/')
    selfie_image = models.ImageField(upload_to='cards/selfie/')

    status = models.CharField(
        max_length=20,
        choices=[
            ('pending', 'في الانتظار'),
            ('accepted', 'مقبول'),
            ('rejected', 'مرفوض'),
            ('manual_review', 'مراجعة يدوية')
        ],
        default='pending'
    )
    confidence_score = models.FloatField(default=0.0)
    extracted_data = models.JSONField(default=dict)
    verification_notes = models.TextField(blank=True)
    reviewed_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='reviews'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.user.username} - {self.status}"