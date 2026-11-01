from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone

class Profile(models.Model):
    ROLE_CHOICES=[('student','دانشجو'),('supervisor','استاد راهنما'),('group','گروه')]
    user=models.OneToOneField(User,on_delete=models.CASCADE,related_name='profile')
    role=models.CharField(max_length=20,choices=ROLE_CHOICES)
    student_number=models.CharField(max_length=40,blank=True)
    supervisor=models.ForeignKey(User,null=True,blank=True,on_delete=models.SET_NULL,related_name='supervised_profiles')
    def __str__(self): return f'{self.user.get_full_name() or self.user.username} - {self.get_role_display()}'

class ResearchCase(models.Model):
    student=models.OneToOneField(User,on_delete=models.CASCADE,related_name='research_case')
    title=models.CharField(max_length=500,blank=True)
    current_stage=models.PositiveSmallIntegerField(default=1)
    status=models.CharField(max_length=30,default='active',choices=[('active','در جریان'),('paused','متوقف'),('completed','خاتمه‌یافته')])
    created_at=models.DateTimeField(auto_now_add=True)
    updated_at=models.DateTimeField(auto_now=True)
    def __str__(self): return self.student.get_full_name() or self.student.username

class Stage(models.Model):
    order=models.PositiveSmallIntegerField(unique=True)
    title=models.CharField(max_length=200)
    description=models.TextField(blank=True)
    is_active=models.BooleanField(default=True)
    def __str__(self): return f'{self.order}. {self.title}'
    class Meta: ordering=['order']

class Task(models.Model):
    stage=models.ForeignKey(Stage,on_delete=models.CASCADE,related_name='tasks')
    title=models.CharField(max_length=250)
    instructions=models.TextField(blank=True)
    responsible_role=models.CharField(max_length=20,choices=Profile.ROLE_CHOICES,default='student')
    required=models.BooleanField(default=True)
    order=models.PositiveSmallIntegerField(default=1)
    def __str__(self): return self.title
    class Meta: ordering=['stage__order','order']

class TaskRecord(models.Model):
    case=models.ForeignKey(ResearchCase,on_delete=models.CASCADE,related_name='task_records')
    task=models.ForeignKey(Task,on_delete=models.PROTECT)
    is_done=models.BooleanField(default=False)
    note=models.TextField(blank=True)
    completed_at=models.DateTimeField(null=True,blank=True)
    completed_by=models.ForeignKey(User,null=True,blank=True,on_delete=models.SET_NULL)
    class Meta: unique_together=[('case','task')]
    def save(self,*args,**kwargs):
        if self.is_done and not self.completed_at: self.completed_at=timezone.now()
        if not self.is_done: self.completed_at=None
        super().save(*args,**kwargs)

class Document(models.Model):
    case=models.ForeignKey(ResearchCase,on_delete=models.CASCADE,related_name='documents')
    title=models.CharField(max_length=250)
    file=models.FileField(upload_to='case_documents/%Y/%m/')
    uploaded_by=models.ForeignKey(User,on_delete=models.PROTECT)
    uploaded_at=models.DateTimeField(auto_now_add=True)
    stage=models.ForeignKey(Stage,null=True,blank=True,on_delete=models.SET_NULL)
    description=models.TextField(blank=True)
    def __str__(self): return self.title

class Message(models.Model):
    case=models.ForeignKey(ResearchCase,on_delete=models.CASCADE,related_name='messages')
    sender=models.ForeignKey(User,on_delete=models.PROTECT,related_name='sent_workflow_messages')
    body=models.TextField()
    created_at=models.DateTimeField(auto_now_add=True)
    is_internal=models.BooleanField(default=False)
    class Meta: ordering=['created_at']

class ResearchyarRecord(models.Model):
    case=models.ForeignKey(ResearchCase,on_delete=models.CASCADE,related_name='researchyar_records')
    action_title=models.CharField(max_length=250)
    status=models.CharField(max_length=30,choices=[('not_started','شروع نشده'),('submitted','ارسال شده'),('in_review','در حال بررسی'),('returned','عودت داده شده'),('approved','تأیید شده')],default='not_started')
    tracking_code=models.CharField(max_length=100,blank=True)
    note=models.TextField(blank=True)
    updated_by=models.ForeignKey(User,on_delete=models.PROTECT)
    updated_at=models.DateTimeField(auto_now=True)
