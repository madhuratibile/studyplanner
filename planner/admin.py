from django.contrib import admin
from .models import Subject, StudyTask, Timetable, Note, QuizQuestion

admin.site.register(Subject)
admin.site.register(StudyTask)
admin.site.register(Timetable)
admin.site.register(Note)
admin.site.register(QuizQuestion)
