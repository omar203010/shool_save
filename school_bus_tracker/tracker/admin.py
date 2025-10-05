from django.contrib import admin
from .models import School, UserProfile, Bus, Student, Trip, TripLog


@admin.register(School)
class SchoolAdmin(admin.ModelAdmin):
    list_display = ('name', 'phone', 'created_at')
    search_fields = ('name', 'address')


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'user_type', 'phone', 'school')
    list_filter = ('user_type', 'school')
    search_fields = ('user__username', 'user__email', 'phone')


@admin.register(Bus)
class BusAdmin(admin.ModelAdmin):
    list_display = ('bus_number', 'plate_number', 'driver', 'school', 'capacity', 'is_active')
    list_filter = ('school', 'is_active')
    search_fields = ('bus_number', 'plate_number')


@admin.register(Student)
class StudentAdmin(admin.ModelAdmin):
    list_display = ('name', 'grade', 'school', 'parent', 'bus')
    list_filter = ('grade', 'school', 'bus')
    search_fields = ('name', 'parent__username')


@admin.register(Trip)
class TripAdmin(admin.ModelAdmin):
    list_display = ('bus', 'date', 'trip_type', 'status', 'started_at', 'completed_at')
    list_filter = ('status', 'trip_type', 'date')
    search_fields = ('bus__bus_number',)


@admin.register(TripLog)
class TripLogAdmin(admin.ModelAdmin):
    list_display = ('trip', 'student', 'event_type', 'timestamp', 'latitude', 'longitude')
    list_filter = ('event_type', 'timestamp')
    search_fields = ('student__name', 'trip__bus__bus_number')
