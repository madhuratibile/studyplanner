from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from django.views.decorators.http import require_POST

from .models import Subject, StudyTask, Timetable, Note, UploadedPDF, QuizQuestion
from .forms import SubjectForm, StudyTaskForm, TimetableForm, NoteForm
from .quiz_generator import generate_questions


def register_view(request):
    if request.user.is_authenticated:
        return redirect('home')

    form = UserCreationForm(request.POST or None)

    if request.method == 'POST' and form.is_valid():
        user = form.save()
        login(request, user)
        return redirect('home')

    return render(request, 'planner/register.html', {'form': form})


def login_view(request):
    if request.user.is_authenticated:
        return redirect('home')

    form = AuthenticationForm(request, data=request.POST or None)

    if request.method == 'POST' and form.is_valid():
        login(request, form.get_user())
        return redirect('home')

    return render(request, 'planner/login.html', {'form': form})


@require_POST
@login_required
def logout_view(request):
    logout(request)
    return redirect('login')


@login_required
def home(request):
    user = request.user
    pdf_summary = request.session.pop('pdf_summary', '')

    subjects = Subject.objects.filter(user=user)
    tasks = StudyTask.objects.filter(user=user)
    timetable = Timetable.objects.filter(user=user)
    notes = Note.objects.filter(user=user)
    pdfs = UploadedPDF.objects.filter(user=user)

    subject_form = SubjectForm()
    task_form = StudyTaskForm(user=user)
    timetable_form = TimetableForm(user=user)
    note_form = NoteForm(user=user)
    from .forms import UploadedPDFForm
    pdf_form = UploadedPDFForm(user=user)

    if request.method == 'POST':

        if 'add_subject' in request.POST:
            subject_form = SubjectForm(request.POST)
            if subject_form.is_valid():
                obj = subject_form.save(commit=False)
                obj.user = user
                obj.save()
                return redirect('home')

        elif 'add_task' in request.POST:
            task_form = StudyTaskForm(request.POST, user=user)
            if task_form.is_valid():
                obj = task_form.save(commit=False)
                obj.user = user
                obj.save()
                return redirect('home')

        elif 'add_timetable' in request.POST:
            timetable_form = TimetableForm(request.POST, user=user)
            if timetable_form.is_valid():
                obj = timetable_form.save(commit=False)
                obj.user = user
                obj.save()
                return redirect('home')

        elif 'add_note' in request.POST:
            note_form = NoteForm(request.POST, user=user)
            if note_form.is_valid():
                obj = note_form.save(commit=False)
                obj.user = user
                obj.save()
                return redirect('home')

    completed_tasks = tasks.filter(is_completed=True).count()
    total_tasks = tasks.count()

    progress = (
        int(completed_tasks * 100 / total_tasks)
        if total_tasks else 0
    )

    return render(request, 'planner/home.html', {
        'subjects': subjects,
        'tasks': tasks,
        'timetable': timetable,
        'notes': notes,
        'pdfs': pdfs,
        'pdf_summary': pdf_summary,
        'subject_form': subject_form,
        'task_form': task_form,
        'pdf_form': pdf_form,
        'timetable_form': timetable_form,
        'note_form': note_form,
        'completed_tasks': completed_tasks,
        'total_tasks': total_tasks,
        'progress': progress,
    })


@login_required
@require_POST
def complete_task(request, task_id):
    task = get_object_or_404(
        StudyTask, id=task_id, user=request.user
    )
    task.is_completed = not task.is_completed
    task.save()
    return redirect('home')


@login_required
@require_POST
def delete_task(request, task_id):
    task = get_object_or_404(
        StudyTask, id=task_id, user=request.user
    )
    task.delete()
    return redirect('home')


@login_required
@require_POST
def delete_subject(request, subject_id):
    subject = get_object_or_404(
        Subject, id=subject_id, user=request.user
    )
    subject.delete()
    return redirect('home')


@login_required
@require_POST
def delete_note(request, note_id):
    note = get_object_or_404(
        Note, id=note_id, user=request.user
    )
    note.delete()
    return redirect('home')


@login_required
def upload_pdf(request):
    from .forms import UploadedPDFForm
    from pypdf import PdfReader

    pdf_form = UploadedPDFForm(request.POST or None, request.FILES or None, user=request.user)

    if request.method == 'POST' and pdf_form.is_valid():
        pdf = pdf_form.save(commit=False)
        pdf.user = request.user
        pdf.save()

        try:
            reader = PdfReader(pdf.pdf_file.path)
            extracted_text = "\n".join(
                page.extract_text() or "" for page in reader.pages
            )
            pdf_summary = " ".join(extracted_text.split()[:250])
        except Exception:
            pdf_summary = "PDF uploaded, but its text could not be extracted."

        request.session['pdf_summary'] = pdf_summary
        return redirect('home')

    return redirect('home')


@login_required
@require_POST
def delete_pdf(request, pdf_id):
    pdf = get_object_or_404(UploadedPDF, id=pdf_id, user=request.user)
    pdf.pdf_file.delete(save=False)
    pdf.delete()
    return redirect('home')


@login_required
def quiz_page(request):
    from pypdf import PdfReader

    pdf_id = request.GET.get("pdf_id") or request.POST.get("pdf_id")
    pdf = get_object_or_404(
        UploadedPDF, id=pdf_id, user=request.user
    ) if pdf_id else None

    pdfs = UploadedPDF.objects.filter(user=request.user)
    questions = QuizQuestion.objects.filter(pdf=pdf) if pdf else QuizQuestion.objects.none()
    score = None
    error = None

    if request.method == "POST" and pdf:
        if request.POST.get("action") == "generate":
            try:
                reader = PdfReader(pdf.pdf_file.path)
                extracted_text = "\\n".join(
                    page.extract_text() or "" for page in reader.pages
                )

                generated = generate_questions(extracted_text, pdf)

                if generated:
                    QuizQuestion.objects.filter(pdf=pdf).delete()

                    for item in generated:
                        QuizQuestion.objects.create(
                            pdf=pdf,
                            question=item["question"],
                            question_type=item["question_type"],
                            option_a=item["options"][0],
                            option_b=item["options"][1],
                            option_c=item["options"][2],
                            option_d=item["options"][3],
                            correct_option=item["correct_option"],
                        )

                    return redirect(f"/quiz/?pdf_id={pdf.id}")
                else:
                    error = "या PDF मधून प्रश्न तयार झाले नाहीत. दुसरी text-based PDF वापरून पाहा."

            except Exception:
                error = "PDF वाचताना अडचण आली."

        elif request.POST.get("action") == "submit":
            score = sum(
                1 for question in questions
                if request.POST.get(str(question.id)) == question.correct_option
            )

    return render(request, "planner/quiz.html", {
        "questions": questions,
        "score": score,
        "pdf": pdf,
        "pdfs": pdfs,
        "error": error,
    })
