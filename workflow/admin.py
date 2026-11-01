from django.contrib import admin
from .models import Profile,ResearchCase,Stage,Task,TaskRecord,Document,Message,ResearchyarRecord
admin.site.register(Profile)
@admin.register(ResearchCase)
class CaseAdmin(admin.ModelAdmin): list_display=('student','title','current_stage','status','updated_at'); search_fields=('student__username','student__first_name','student__last_name','title')
class TaskInline(admin.TabularInline): model=Task; extra=0
@admin.register(Stage)
class StageAdmin(admin.ModelAdmin): list_display=('order','title','is_active'); inlines=[TaskInline]
admin.site.register([Task,TaskRecord,Document,Message,ResearchyarRecord])
