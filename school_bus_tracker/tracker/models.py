from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone


class School(models.Model):
    """نموذج المدرسة"""
    name = models.CharField(max_length=200, verbose_name="اسم المدرسة")
    address = models.TextField(verbose_name="العنوان")
    phone = models.CharField(max_length=20, verbose_name="رقم الهاتف")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="تاريخ الإنشاء")

    class Meta:
        verbose_name = "مدرسة"
        verbose_name_plural = "المدارس"

    def __str__(self):
        return self.name


class UserProfile(models.Model):
    """ملف تعريف المستخدم الموسع"""
    USER_TYPES = (
        ('parent', 'ولي أمر'),
        ('driver', 'سائق'),
        ('school_admin', 'إدارة مدرسة'),
    )
    
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    user_type = models.CharField(max_length=20, choices=USER_TYPES, verbose_name="نوع المستخدم")
    phone = models.CharField(max_length=20, blank=True, verbose_name="رقم الهاتف")
    school = models.ForeignKey(School, on_delete=models.SET_NULL, null=True, blank=True, verbose_name="المدرسة")

    class Meta:
        verbose_name = "ملف المستخدم"
        verbose_name_plural = "ملفات المستخدمين"

    def __str__(self):
        return f"{self.user.username} - {self.get_user_type_display()}"


class Bus(models.Model):
    """نموذج الباص"""
    bus_number = models.CharField(max_length=50, verbose_name="رقم الباص")
    plate_number = models.CharField(max_length=50, unique=True, verbose_name="رقم اللوحة")
    capacity = models.IntegerField(default=30, verbose_name="السعة")
    driver = models.OneToOneField(User, on_delete=models.SET_NULL, null=True, blank=True, 
                                   related_name='bus', verbose_name="السائق")
    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name='buses', verbose_name="المدرسة")
    is_active = models.BooleanField(default=True, verbose_name="نشط")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="تاريخ الإنشاء")

    class Meta:
        verbose_name = "باص"
        verbose_name_plural = "الباصات"

    def __str__(self):
        return f"{self.bus_number} - {self.plate_number}"


class Student(models.Model):
    """نموذج الطالب"""
    GRADE_CHOICES = (
        ('1', 'الصف الأول'),
        ('2', 'الصف الثاني'),
        ('3', 'الصف الثالث'),
        ('4', 'الصف الرابع'),
        ('5', 'الصف الخامس'),
        ('6', 'الصف السادس'),
        ('7', 'الصف السابع'),
        ('8', 'الصف الثامن'),
        ('9', 'الصف التاسع'),
        ('10', 'الصف العاشر'),
        ('11', 'الصف الحادي عشر'),
        ('12', 'الصف الثاني عشر'),
    )
    
    name = models.CharField(max_length=200, verbose_name="اسم الطالب")
    grade = models.CharField(max_length=2, choices=GRADE_CHOICES, verbose_name="الصف")
    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name='students', verbose_name="المدرسة")
    parent = models.ForeignKey(User, on_delete=models.CASCADE, related_name='children', verbose_name="ولي الأمر")
    bus = models.ForeignKey(Bus, on_delete=models.SET_NULL, null=True, blank=True, 
                           related_name='students', verbose_name="الباص")
    home_latitude = models.FloatField(null=True, blank=True, verbose_name="خط العرض للمنزل")
    home_longitude = models.FloatField(null=True, blank=True, verbose_name="خط الطول للمنزل")
    home_address = models.TextField(blank=True, verbose_name="عنوان المنزل")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="تاريخ الإنشاء")

    class Meta:
        verbose_name = "طالب"
        verbose_name_plural = "الطلاب"

    def __str__(self):
        return f"{self.name} - {self.get_grade_display()}"


class Trip(models.Model):
    """نموذج الرحلة"""
    TRIP_TYPES = (
        ('morning', 'صباحية'),
        ('afternoon', 'مسائية'),
    )
    
    TRIP_STATUS = (
        ('not_started', 'لم تبدأ'),
        ('in_progress', 'جارية'),
        ('completed', 'مكتملة'),
    )
    
    bus = models.ForeignKey(Bus, on_delete=models.CASCADE, related_name='trips', verbose_name="الباص")
    date = models.DateField(default=timezone.now, verbose_name="التاريخ")
    trip_type = models.CharField(max_length=10, choices=TRIP_TYPES, verbose_name="نوع الرحلة")
    status = models.CharField(max_length=20, choices=TRIP_STATUS, default='not_started', verbose_name="الحالة")
    started_at = models.DateTimeField(null=True, blank=True, verbose_name="وقت البدء")
    completed_at = models.DateTimeField(null=True, blank=True, verbose_name="وقت الانتهاء")

    class Meta:
        verbose_name = "رحلة"
        verbose_name_plural = "الرحلات"
        ordering = ['-date', '-started_at']

    def __str__(self):
        return f"{self.bus.bus_number} - {self.get_trip_type_display()} - {self.date}"


class TripLog(models.Model):
    """سجل أحداث الرحلة"""
    EVENT_TYPES = (
        ('trip_started', 'بدأت الرحلة'),
        ('student_boarded', 'صعد الطالب'),
        ('student_dropped', 'نزل الطالب'),
        ('location_update', 'تحديث الموقع'),
        ('trip_completed', 'انتهت الرحلة'),
    )
    
    trip = models.ForeignKey(Trip, on_delete=models.CASCADE, related_name='logs', verbose_name="الرحلة")
    student = models.ForeignKey(Student, on_delete=models.SET_NULL, null=True, blank=True, 
                               related_name='trip_logs', verbose_name="الطالب")
    event_type = models.CharField(max_length=20, choices=EVENT_TYPES, verbose_name="نوع الحدث")
    latitude = models.FloatField(verbose_name="خط العرض")
    longitude = models.FloatField(verbose_name="خط الطول")
    timestamp = models.DateTimeField(auto_now_add=True, verbose_name="الوقت")
    notes = models.TextField(blank=True, verbose_name="ملاحظات")

    class Meta:
        verbose_name = "سجل رحلة"
        verbose_name_plural = "سجلات الرحلات"
        ordering = ['-timestamp']

    def __str__(self):
        return f"{self.get_event_type_display()} - {self.timestamp}"
