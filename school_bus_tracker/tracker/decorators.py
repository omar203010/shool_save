from django.shortcuts import redirect
from django.contrib import messages
from functools import wraps


def user_type_required(user_types):
    """
    Decorator للتحقق من نوع المستخدم
    user_types: قائمة بأنواع المستخدمين المسموح لهم
    """
    def decorator(view_func):
        @wraps(view_func)
        def wrapper(request, *args, **kwargs):
            if not request.user.is_authenticated:
                return redirect('login')
            
            try:
                user_profile = request.user.profile
                if user_profile.user_type not in user_types:
                    messages.error(request, 'ليس لديك صلاحية للوصول إلى هذه الصفحة')
                    return redirect('home')
            except:
                messages.error(request, 'الرجاء إكمال ملفك الشخصي')
                return redirect('home')
            
            return view_func(request, *args, **kwargs)
        return wrapper
    return decorator
