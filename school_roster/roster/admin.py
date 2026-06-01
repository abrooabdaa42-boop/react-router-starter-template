from django.contrib import admin
from .models import *

admin.site.register(UserProfile)
admin.site.register(School)
admin.site.register(Class)
admin.site.register(Subject)
admin.site.register(TeacherAssignment)
admin.site.register(Student)
admin.site.register(Mark)