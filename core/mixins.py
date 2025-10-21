from django.contrib import messages
from django.shortcuts import redirect
from django.contrib.auth.mixins import UserPassesTestMixin

# Success / Error Messages Mixin
class SuccessMessageMixin:
    success_message = ""
    error_message = ""

    def form_valid(self, form):
        try:
            response = super().form_valid(form)
            if self.success_message:
                messages.success(self.request, self.success_message)
            return response
        except Exception as e:
            messages.error(self.request, self.error_message or str(e))
            return super().form_invalid(form)

    def delete(self, request, *args, **kwargs):
        try:
            response = super().delete(request, *args, **kwargs)
            if self.success_message:
                messages.success(request, self.success_message)
            return response
        except Exception as e:
            messages.error(request, self.error_message or str(e))
            return redirect(self.success_url)
        

class StaffRequiredMixin(UserPassesTestMixin):
    """
    Mixin للتحقق من أن المستخدم موظف (is_staff = True)
    """
    def test_func(self):
        # التأكد من أن المستخدم مسجل دخوله وأنه موظف
        return self.request.user.is_authenticated and self.request.user.is_staff

    def handle_no_permission(self):
        # إذا لم يسجل المستخدم دخوله
        if not self.request.user.is_authenticated:
            messages.warning(self.request, "You must log in first to access this page.")
            return redirect("login")
        
        # إذا كان المستخدم ليس موظفاً
        messages.error(self.request, "You must be a staff member to access this page.")
        return redirect("home")  # يمكن تغييره لأي صفحة تريد


class AdminRequiredMixin(UserPassesTestMixin):
    """
    Mixin للتحقق من أن المستخدم مشرف (is_superuser = True)
    """
    def test_func(self):
        # التأكد من أن المستخدم مسجل دخوله وأنه مشرف
        return self.request.user.is_authenticated and self.request.user.is_superuser

    def handle_no_permission(self):
        # إذا لم يسجل المستخدم دخوله
        if not self.request.user.is_authenticated:
            messages.warning(self.request, "You must log in first to access this page.")
            return redirect("login")
        
        # إذا كان المستخدم ليس مشرفاً
        messages.error(self.request, "You must be an admin to access this page.")
        return redirect("home")  # يمكن تغييره لأي صفحة تريد
