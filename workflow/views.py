from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.shortcuts import render,get_object_or_404,redirect
from .models import ResearchCase,Stage,Task,TaskRecord,Document,Message,ResearchyarRecord

def role(user):
    return getattr(getattr(user,'profile',None),'role', 'group' if user.is_staff else '')
def visible_cases(user):
    r=role(user)
    if r=='group' or user.is_superuser: return ResearchCase.objects.select_related('student').all()
    if r=='supervisor': return ResearchCase.objects.filter(student__profile__supervisor=user).select_related('student')
    return ResearchCase.objects.filter(student=user).select_related('student')
def allowed_case(user,case):
    if visible_cases(user).filter(pk=case.pk).exists(): return case
    raise PermissionDenied
@login_required
def dashboard(request):
    return render(request,'workflow/dashboard.html',{'cases':visible_cases(request.user),'role':role(request.user)})
@login_required
def case_detail(request,case_id):
    case=allowed_case(request.user,get_object_or_404(ResearchCase,pk=case_id))
    records={r.task_id:r for r in case.task_records.select_related('task')}
    stages=[(s,[(t,records.get(t.id)) for t in s.tasks.all()]) for s in Stage.objects.filter(is_active=True)]
    msgs=case.messages.select_related('sender')
    if role(request.user)!='group' and not request.user.is_superuser: msgs=msgs.filter(is_internal=False)
    return render(request,'workflow/case_detail.html',{'case':case,'stages':stages,'messages_list':msgs,'documents':case.documents.all(),'researchyar':case.researchyar_records.all(),'role':role(request.user)})
@login_required
def toggle_task(request,case_id,task_id):
    case=allowed_case(request.user,get_object_or_404(ResearchCase,pk=case_id)); task=get_object_or_404(Task,pk=task_id)
    if role(request.user) not in ('group',task.responsible_role) and not request.user.is_superuser: raise PermissionDenied
    if request.method=='POST':
        rec,_=TaskRecord.objects.get_or_create(case=case,task=task); rec.is_done=not rec.is_done; rec.completed_by=request.user; rec.save()
    return redirect('case_detail',case_id=case.id)
@login_required
def send_message(request,case_id):
    case=allowed_case(request.user,get_object_or_404(ResearchCase,pk=case_id))
    if request.method=='POST' and request.POST.get('body','').strip(): Message.objects.create(case=case,sender=request.user,body=request.POST['body'].strip(),is_internal=(role(request.user)=='group' and request.POST.get('internal')=='on'))
    return redirect('case_detail',case_id=case.id)
@login_required
def upload_document(request,case_id):
    case=allowed_case(request.user,get_object_or_404(ResearchCase,pk=case_id))
    if request.method=='POST' and request.FILES.get('file'): Document.objects.create(case=case,title=request.POST.get('title') or request.FILES['file'].name,file=request.FILES['file'],uploaded_by=request.user,description=request.POST.get('description',''))
    return redirect('case_detail',case_id=case.id)
@login_required
def update_researchyar(request,case_id):
    case=allowed_case(request.user,get_object_or_404(ResearchCase,pk=case_id))
    if role(request.user) not in ('group','supervisor') and not request.user.is_superuser: raise PermissionDenied
    if request.method=='POST': ResearchyarRecord.objects.create(case=case,action_title=request.POST.get('action_title','اقدام پژوهشیار'),status=request.POST.get('status','not_started'),tracking_code=request.POST.get('tracking_code',''),note=request.POST.get('note',''),updated_by=request.user)
    return redirect('case_detail',case_id=case.id)
