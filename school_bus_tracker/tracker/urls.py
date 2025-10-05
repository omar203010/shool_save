from django.urls import path
from . import views

urlpatterns = [
    # المصادقة
    path('', views.home_view, name='home'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    
    # واجهات ولي الأمر
    path('parent/', views.parent_dashboard, name='parent_dashboard'),
    path('parent/student/<int:student_id>/', views.student_tracking, name='student_tracking'),
    
    # واجهات السائق
    path('driver/', views.driver_dashboard, name='driver_dashboard'),
    path('driver/start-trip/', views.start_trip, name='start_trip'),
    path('driver/end-trip/<int:trip_id>/', views.end_trip, name='end_trip'),
    path('driver/log-event/', views.log_student_event, name='log_student_event'),
    path('driver/update-location/', views.update_location, name='update_location'),
    
    # واجهات المدرسة
    path('school/', views.school_dashboard, name='school_dashboard'),
    
    # API
    path('api/bus-location/<int:bus_id>/', views.api_bus_location, name='api_bus_location'),
    path('api/student-status/<int:student_id>/', views.api_student_status, name='api_student_status'),
]
