from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt
from django.db.models import Q
import json

from .models import School, UserProfile, Bus, Student, Trip, TripLog
from .decorators import user_type_required


def login_view(request):
    """صفحة تسجيل الدخول"""
    if request.user.is_authenticated:
        return redirect('home')
    
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        
        user = authenticate(request, username=username, password=password)
        
        if user is not None:
            login(request, user)
            return redirect('home')
        else:
            messages.error(request, 'اسم المستخدم أو كلمة المرور غير صحيحة')
    
    return render(request, 'login.html')


def logout_view(request):
    """تسجيل الخروج"""
    logout(request)
    return redirect('login')


@login_required
def home_view(request):
    """الصفحة الرئيسية - توجيه المستخدم حسب نوعه"""
    try:
        user_profile = request.user.profile
        
        if user_profile.user_type == 'parent':
            return redirect('parent_dashboard')
        elif user_profile.user_type == 'driver':
            return redirect('driver_dashboard')
        elif user_profile.user_type == 'school_admin':
            return redirect('school_dashboard')
        else:
            messages.error(request, 'نوع المستخدم غير معروف')
            return redirect('login')
    except UserProfile.DoesNotExist:
        messages.error(request, 'الرجاء التواصل مع الإدارة لإكمال ملفك الشخصي')
        logout(request)
        return redirect('login')


# ==================== واجهات ولي الأمر ====================

@login_required
@user_type_required(['parent'])
def parent_dashboard(request):
    """لوحة تحكم ولي الأمر"""
    children = Student.objects.filter(parent=request.user).select_related('bus', 'school')
    
    context = {
        'children': children,
    }
    
    return render(request, 'parent/dashboard.html', context)


@login_required
@user_type_required(['parent'])
def student_tracking(request, student_id):
    """صفحة تتبع الطالب"""
    student = get_object_or_404(Student, id=student_id, parent=request.user)
    
    # البحث عن آخر رحلة نشطة للباص
    active_trip = None
    if student.bus:
        active_trip = Trip.objects.filter(
            bus=student.bus,
            date=timezone.now().date(),
            status__in=['not_started', 'in_progress']
        ).first()
    
    context = {
        'student': student,
        'active_trip': active_trip,
    }
    
    return render(request, 'parent/tracking.html', context)


# ==================== واجهات السائق ====================

@login_required
@user_type_required(['driver'])
def driver_dashboard(request):
    """لوحة تحكم السائق"""
    try:
        bus = request.user.bus
    except:
        messages.error(request, 'لم يتم تعيين باص لك بعد')
        return render(request, 'driver/dashboard.html', {'bus': None})
    
    # البحث عن الرحلة النشطة اليوم
    today = timezone.now().date()
    active_trip = Trip.objects.filter(
        bus=bus,
        date=today,
        status__in=['not_started', 'in_progress']
    ).first()
    
    # الطلاب المسجلين في الباص
    students = Student.objects.filter(bus=bus).select_related('school')
    
    context = {
        'bus': bus,
        'active_trip': active_trip,
        'students': students,
        'students_count': students.count(),
    }
    
    return render(request, 'driver/dashboard.html', context)


@login_required
@user_type_required(['driver'])
def start_trip(request):
    """بدء رحلة جديدة"""
    if request.method == 'POST':
        try:
            bus = request.user.bus
            trip_type = request.POST.get('trip_type', 'morning')
            
            # التحقق من عدم وجود رحلة نشطة
            active_trip = Trip.objects.filter(
                bus=bus,
                date=timezone.now().date(),
                status__in=['not_started', 'in_progress']
            ).first()
            
            if active_trip:
                return JsonResponse({'success': False, 'message': 'يوجد رحلة نشطة بالفعل'})
            
            # إنشاء رحلة جديدة
            trip = Trip.objects.create(
                bus=bus,
                date=timezone.now().date(),
                trip_type=trip_type,
                status='in_progress',
                started_at=timezone.now()
            )
            
            # تسجيل بداية الرحلة
            latitude = request.POST.get('latitude', 0)
            longitude = request.POST.get('longitude', 0)
            
            TripLog.objects.create(
                trip=trip,
                event_type='trip_started',
                latitude=latitude,
                longitude=longitude,
                notes='بدأت الرحلة'
            )
            
            return JsonResponse({'success': True, 'trip_id': trip.id})
        except Exception as e:
            return JsonResponse({'success': False, 'message': str(e)})
    
    return JsonResponse({'success': False, 'message': 'طريقة غير صحيحة'})


@login_required
@user_type_required(['driver'])
def end_trip(request, trip_id):
    """إنهاء الرحلة"""
    if request.method == 'POST':
        try:
            trip = get_object_or_404(Trip, id=trip_id, bus=request.user.bus)
            
            if trip.status == 'completed':
                return JsonResponse({'success': False, 'message': 'الرحلة منتهية بالفعل'})
            
            trip.status = 'completed'
            trip.completed_at = timezone.now()
            trip.save()
            
            # تسجيل نهاية الرحلة
            latitude = request.POST.get('latitude', 0)
            longitude = request.POST.get('longitude', 0)
            
            TripLog.objects.create(
                trip=trip,
                event_type='trip_completed',
                latitude=latitude,
                longitude=longitude,
                notes='انتهت الرحلة'
            )
            
            return JsonResponse({'success': True})
        except Exception as e:
            return JsonResponse({'success': False, 'message': str(e)})
    
    return JsonResponse({'success': False, 'message': 'طريقة غير صحيحة'})


@login_required
@user_type_required(['driver'])
def log_student_event(request):
    """تسجيل صعود أو نزول طالب"""
    if request.method == 'POST':
        try:
            student_id = request.POST.get('student_id')
            event_type = request.POST.get('event_type')  # student_boarded or student_dropped
            trip_id = request.POST.get('trip_id')
            latitude = request.POST.get('latitude', 0)
            longitude = request.POST.get('longitude', 0)
            
            student = get_object_or_404(Student, id=student_id)
            trip = get_object_or_404(Trip, id=trip_id, bus=request.user.bus)
            
            TripLog.objects.create(
                trip=trip,
                student=student,
                event_type=event_type,
                latitude=latitude,
                longitude=longitude,
                notes=f"{'صعد' if event_type == 'student_boarded' else 'نزل'} الطالب {student.name}"
            )
            
            return JsonResponse({'success': True})
        except Exception as e:
            return JsonResponse({'success': False, 'message': str(e)})
    
    return JsonResponse({'success': False, 'message': 'طريقة غير صحيحة'})


@login_required
@user_type_required(['driver'])
def update_location(request):
    """تحديث موقع الباص"""
    if request.method == 'POST':
        try:
            latitude = request.POST.get('latitude')
            longitude = request.POST.get('longitude')
            
            # البحث عن الرحلة النشطة
            active_trip = Trip.objects.filter(
                bus=request.user.bus,
                date=timezone.now().date(),
                status='in_progress'
            ).first()
            
            if not active_trip:
                return JsonResponse({'success': False, 'message': 'لا توجد رحلة نشطة'})
            
            # تسجيل تحديث الموقع
            TripLog.objects.create(
                trip=active_trip,
                event_type='location_update',
                latitude=latitude,
                longitude=longitude
            )
            
            return JsonResponse({'success': True})
        except Exception as e:
            return JsonResponse({'success': False, 'message': str(e)})
    
    return JsonResponse({'success': False, 'message': 'طريقة غير صحيحة'})


# ==================== واجهات المدرسة ====================

@login_required
@user_type_required(['school_admin'])
def school_dashboard(request):
    """لوحة تحكم المدرسة"""
    try:
        school = request.user.profile.school
        
        # إحصائيات
        total_students = Student.objects.filter(school=school).count()
        total_buses = Bus.objects.filter(school=school, is_active=True).count()
        
        # الرحلات النشطة اليوم
        today = timezone.now().date()
        active_trips = Trip.objects.filter(
            bus__school=school,
            date=today,
            status='in_progress'
        ).select_related('bus')
        
        context = {
            'school': school,
            'total_students': total_students,
            'total_buses': total_buses,
            'active_trips': active_trips,
        }
        
        return render(request, 'school/dashboard.html', context)
    except:
        messages.error(request, 'لم يتم تعيين مدرسة لحسابك')
        return render(request, 'school/dashboard.html', {'school': None})


# ==================== API Endpoints ====================

@login_required
def api_bus_location(request, bus_id):
    """API: جلب آخر موقع للباص"""
    try:
        bus = get_object_or_404(Bus, id=bus_id)
        
        # البحث عن آخر رحلة نشطة
        active_trip = Trip.objects.filter(
            bus=bus,
            date=timezone.now().date(),
            status='in_progress'
        ).first()
        
        if not active_trip:
            return JsonResponse({
                'success': False,
                'message': 'لا توجد رحلة نشطة'
            })
        
        # جلب آخر موقع
        last_log = TripLog.objects.filter(trip=active_trip).order_by('-timestamp').first()
        
        if not last_log:
            return JsonResponse({
                'success': False,
                'message': 'لا يوجد موقع محدث'
            })
        
        return JsonResponse({
            'success': True,
            'latitude': last_log.latitude,
            'longitude': last_log.longitude,
            'timestamp': last_log.timestamp.isoformat(),
            'trip_status': active_trip.status
        })
    except Exception as e:
        return JsonResponse({'success': False, 'message': str(e)})


@login_required
def api_student_status(request, student_id):
    """API: جلب حالة الطالب"""
    try:
        student = get_object_or_404(Student, id=student_id)
        
        # التحقق من الصلاحيات
        if request.user.profile.user_type == 'parent' and student.parent != request.user:
            return JsonResponse({'success': False, 'message': 'غير مصرح'})
        
        # البحث عن آخر رحلة نشطة
        if not student.bus:
            return JsonResponse({
                'success': True,
                'status': 'no_bus',
                'message': 'لم يتم تعيين باص للطالب'
            })
        
        active_trip = Trip.objects.filter(
            bus=student.bus,
            date=timezone.now().date(),
            status__in=['not_started', 'in_progress']
        ).first()
        
        if not active_trip:
            return JsonResponse({
                'success': True,
                'status': 'at_home',
                'message': 'الطالب في المنزل'
            })
        
        # البحث عن آخر حدث للطالب
        last_event = TripLog.objects.filter(
            trip=active_trip,
            student=student
        ).order_by('-timestamp').first()
        
        if not last_event:
            status = 'at_home'
            message = 'الطالب في المنزل'
        elif last_event.event_type == 'student_boarded':
            status = 'on_bus'
            message = 'الطالب في الباص'
        elif last_event.event_type == 'student_dropped':
            if active_trip.trip_type == 'morning':
                status = 'at_school'
                message = 'الطالب في المدرسة'
            else:
                status = 'at_home'
                message = 'الطالب في المنزل'
        else:
            status = 'unknown'
            message = 'حالة غير معروفة'
        
        return JsonResponse({
            'success': True,
            'status': status,
            'message': message,
            'last_update': last_event.timestamp.isoformat() if last_event else None
        })
    except Exception as e:
        return JsonResponse({'success': False, 'message': str(e)})
