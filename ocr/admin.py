# ocr/admin.py
from django.contrib import admin
from django.utils.html import format_html
from django.urls import reverse
from django.http import HttpResponseRedirect
from .models import StudentVerification

@admin.register(StudentVerification)
class StudentVerificationAdmin(admin.ModelAdmin):
    list_display = [
        'user_info',
        'status_badge',
        'confidence_score_display',
        'created_at',
        'reviewed_by_user',
        'view_images_link'
    ]
    list_filter = ['status', 'created_at', 'reviewed_by']
    search_fields = ['user__username', 'user__email', 'extracted_data']
    readonly_fields = [
        'user',
        'confidence_score',
        'extracted_data',
        'created_at',
        'updated_at',
        'image_previews'
    ]
    actions = ['accept_selected', 'reject_selected']

    fieldsets = (
        ('المستخدم', {
            'fields': ('user',)
        }),
        ('الصور', {
            'fields': ('image_previews',)
        }),
        ('الحالة', {
            'fields': ('status', 'confidence_score', 'verification_notes', 'reviewed_by')
        }),
        ('البيانات المستخرجة (OCR)', {
            'fields': ('extracted_data',),
            'classes': ('collapse',)
        }),
        ('التواريخ', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

    # --- عرض معلومات المستخدم ---
    def user_info(self, obj):
        return f"{obj.user.get_full_name() or obj.user.username} ({obj.user.email})"
    user_info.short_description = "المستخدم"
    user_info.admin_order_field = 'user__username'

    # --- عرض الحالة بلون ---
    def status_badge(self, obj):
        colors = {
            'accepted': 'success',
            'rejected': 'danger',
            'manual_review': 'warning',
            'pending': 'secondary'
        }
        color = colors.get(obj.status, 'secondary')
        return format_html(
            '<span class="badge bg-{}">{}</span>',
            color,
            obj.get_status_display()
        )
    status_badge.short_description = "الحالة"
    status_badge.allow_tags = True

    # --- عرض درجة الثقة ---
    def confidence_score_display(self, obj):
        return f"{obj.confidence_score:.1f}%"
    confidence_score_display.short_description = "درجة الثقة"

    # --- من قام بالمراجعة ---
    def reviewed_by_user(self, obj):
        return obj.reviewed_by.username if obj.reviewed_by else "—"
    reviewed_by_user.short_description = "تمت المراجعة بواسطة"

    # --- روابط لعرض الصور ---
    def view_images_link(self, obj):
        url = reverse('ocr:card_status', args=[obj.id])
        return format_html('<a class="button" href="{}" target="_blank">عرض الصور</a>', url)
    view_images_link.short_description = "عرض"

    # --- معاينة الصور في صفحة التفاصيل ---
    def image_previews(self, obj):
        images = []
        for field_name, label in [
            ('front_image', 'الوجه الأمامي'),
            ('back_image', 'الظهر'),
            ('selfie_image', 'السيلفي')
        ]:
            img = getattr(obj, field_name)
            if img:
                images.append(f'''
                <div style="display:inline-block; margin:10px; text-align:center;">
                    <img src="{img.url}" style="width:200px; height:auto; border:1px solid #ddd; border-radius:4px;">
                    <br><small>{label}</small>
                </div>
                ''')
        return format_html(''.join(images)) if images else "لا توجد صور"
    image_previews.short_description = "معاينة الصور"

    # --- إجراءات جماعية: قبول / رفض ---
    def accept_selected(self, request, queryset):
        updated = 0
        for obj in queryset:
            if obj.status != 'accepted':
                obj.status = 'accepted'
                obj.verification_notes = "تم القبول يدويًا من قبل المشرف"
                obj.reviewed_by = request.user
                obj.save()
                updated += 1
        self.message_user(request, f"تم قبول {updated} طلب(طلبات) بنجاح.")
    accept_selected.short_description = "✅ قبول المحدد يدويًا"

    def reject_selected(self, request, queryset):
        updated = 0
        for obj in queryset:
            if obj.status != 'rejected':
                obj.status = 'rejected'
                obj.verification_notes = "تم الرفض يدويًا من قبل المشرف"
                obj.reviewed_by = request.user
                obj.save()
                updated += 1
        self.message_user(request, f"تم رفض {updated} طلب(طلبات) بنجاح.")
    reject_selected.short_description = "❌ رفض المحدد يدويًا"

    # --- إضافة أزرار في صفحة التفاصيل ---
    def response_change(self, request, obj):
        if "_accept" in request.POST:
            obj.status = 'accepted'
            obj.verification_notes = "تم القبول يدويًا من قبل المشرف"
            obj.reviewed_by = request.user
            obj.save()
            self.message_user(request, "تم قبول الطلب بنجاح.")
            return HttpResponseRedirect(".")
        if "_reject" in request.POST:
            obj.status = 'rejected'
            obj.verification_notes = "تم الرفض يدويًا من قبل المشرف"
            obj.reviewed_by = request.user
            obj.save()
            self.message_user(request, "تم رفض الطلب بنجاح.")
            return HttpResponseRedirect(".")
        return super().response_change(request, obj)

    def render_change_form(self, request, context, add=False, change=False, form_url='', obj=None):
        if obj and obj.status == 'manual_review':
            context['show_save_and_accept'] = True
            context['show_save_and_reject'] = True
        return super().render_change_form(request, context, add, change, form_url, obj)