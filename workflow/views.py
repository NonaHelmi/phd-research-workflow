import os

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.http import FileResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_POST

from .models import (
    Document,
    Message,
    Profile,
    ResearchCase,
    ResearchyarRecord,
    Stage,
    Task,
    TaskRecord,
)

MAX_DOCUMENT_SIZE = 20 * 1024 * 1024
ALLOWED_DOCUMENT_EXTENSIONS = {
    ".pdf", ".doc", ".docx", ".xls", ".xlsx", ".ppt", ".pptx",
    ".jpg", ".jpeg", ".png",
}


def role(user):
    # A staff account without an explicit group profile must not inherit
    # group-wide access merely because is_staff=True.
    try:
        return user.profile.role
    except Profile.DoesNotExist:
        return ""


def visible_cases(user):
    user_role = role(user)
    if user.is_superuser or user_role == "group":
        return ResearchCase.objects.select_related("student").all()
    if user_role == "supervisor":
        return ResearchCase.objects.filter(
            student__profile__supervisor=user
        ).select_related("student")
    if user_role == "student":
        return ResearchCase.objects.filter(student=user).select_related("student")
    return ResearchCase.objects.none()


def allowed_case(user, case):
    if visible_cases(user).filter(pk=case.pk).exists():
        return case
    raise PermissionDenied


@login_required
def dashboard(request):
    return render(
        request,
        "workflow/dashboard.html",
        {"cases": visible_cases(request.user), "role": role(request.user)},
    )


@login_required
def case_detail(request, case_id):
    case = allowed_case(request.user, get_object_or_404(ResearchCase, pk=case_id))
    records = {
        record.task_id: record
        for record in case.task_records.select_related("task")
    }
    stages = [
        (stage, [(task, records.get(task.id)) for task in stage.tasks.all()])
        for stage in Stage.objects.filter(is_active=True)
    ]

    messages_qs = case.messages.select_related("sender")
    if role(request.user) != "group" and not request.user.is_superuser:
        messages_qs = messages_qs.filter(is_internal=False)

    return render(
        request,
        "workflow/case_detail.html",
        {
            "case": case,
            "stages": stages,
            "messages_list": messages_qs,
            "documents": case.documents.select_related("uploaded_by").all(),
            "researchyar": case.researchyar_records.all(),
            "role": role(request.user),
        },
    )


@login_required
@require_POST
def toggle_task(request, case_id, task_id):
    case = allowed_case(request.user, get_object_or_404(ResearchCase, pk=case_id))
    task = get_object_or_404(Task, pk=task_id)
    user_role = role(request.user)
    if user_role not in ("group", task.responsible_role) and not request.user.is_superuser:
        raise PermissionDenied

    record, _ = TaskRecord.objects.get_or_create(case=case, task=task)
    record.is_done = not record.is_done
    record.completed_by = request.user
    record.save()
    return redirect("case_detail", case_id=case.id)


@login_required
@require_POST
def send_message(request, case_id):
    case = allowed_case(request.user, get_object_or_404(ResearchCase, pk=case_id))
    body = request.POST.get("body", "").strip()
    if not body:
        messages.error(request, "متن پیام نمی‌تواند خالی باشد.")
    elif len(body) > 10000:
        messages.error(request, "حداکثر طول پیام ۱۰ هزار نویسه است.")
    else:
        is_internal = role(request.user) == "group" and request.POST.get("internal") == "on"
        Message.objects.create(
            case=case,
            sender=request.user,
            body=body,
            is_internal=is_internal,
        )
        messages.success(request, "پیام ثبت شد.")
    return redirect("case_detail", case_id=case.id)


@login_required
@require_POST
def upload_document(request, case_id):
    case = allowed_case(request.user, get_object_or_404(ResearchCase, pk=case_id))
    uploaded_file = request.FILES.get("file")
    if not uploaded_file:
        messages.error(request, "فایلی برای بارگذاری انتخاب نشده است.")
        return redirect("case_detail", case_id=case.id)

    extension = os.path.splitext(uploaded_file.name)[1].lower()
    if extension not in ALLOWED_DOCUMENT_EXTENSIONS:
        messages.error(
            request,
            "نوع فایل مجاز نیست. فقط PDF، فایل‌های Office، تصویر JPG و PNG پذیرفته می‌شوند.",
        )
        return redirect("case_detail", case_id=case.id)

    if uploaded_file.size > MAX_DOCUMENT_SIZE:
        messages.error(request, "حجم فایل نباید بیشتر از ۲۰ مگابایت باشد.")
        return redirect("case_detail", case_id=case.id)

    title = (request.POST.get("title") or uploaded_file.name).strip()
    if not title or len(title) > 250:
        messages.error(request, "عنوان مدرک باید بین ۱ تا ۲۵۰ نویسه باشد.")
        return redirect("case_detail", case_id=case.id)

    Document.objects.create(
        case=case,
        title=title,
        file=uploaded_file,
        uploaded_by=request.user,
        description=request.POST.get("description", "").strip(),
    )
    messages.success(request, "مدرک با موفقیت بارگذاری شد.")
    return redirect("case_detail", case_id=case.id)


@login_required
@never_cache
def download_document(request, case_id, document_id):
    case = allowed_case(request.user, get_object_or_404(ResearchCase, pk=case_id))
    document = get_object_or_404(Document, pk=document_id, case=case)
    filename = os.path.basename(document.file.name)
    return FileResponse(
        document.file.open("rb"),
        as_attachment=True,
        filename=filename,
        content_type="application/octet-stream",
    )


@login_required
@require_POST
def update_researchyar(request, case_id):
    case = allowed_case(request.user, get_object_or_404(ResearchCase, pk=case_id))
    if role(request.user) not in ("group", "supervisor") and not request.user.is_superuser:
        raise PermissionDenied

    action_title = request.POST.get("action_title", "").strip()
    status = request.POST.get("status", "not_started")
    tracking_code = request.POST.get("tracking_code", "").strip()
    valid_statuses = {
        value for value, _label
        in ResearchyarRecord._meta.get_field("status").choices
    }

    if not action_title or len(action_title) > 250:
        messages.error(request, "عنوان اقدام باید بین ۱ تا ۲۵۰ نویسه باشد.")
    elif status not in valid_statuses:
        messages.error(request, "وضعیت انتخاب‌شده معتبر نیست.")
    elif len(tracking_code) > 100:
        messages.error(request, "کد رهگیری نمی‌تواند بیشتر از ۱۰۰ نویسه باشد.")
    else:
        ResearchyarRecord.objects.create(
            case=case,
            action_title=action_title,
            status=status,
            tracking_code=tracking_code,
            note=request.POST.get("note", "").strip(),
            updated_by=request.user,
        )
        messages.success(request, "وضعیت ثبت شد. این ثبت به‌معنای تأیید رسمی پژوهشیار نیست.")
    return redirect("case_detail", case_id=case.id)


def health_check(request):
    from django.http import HttpResponse

    return HttpResponse("ok", content_type="text/plain")
