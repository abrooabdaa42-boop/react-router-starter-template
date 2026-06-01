from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages
from django.http import HttpResponse, HttpResponseForbidden
from django.conf import settings
from .models import *
from .utils import export_roster_excel, export_roster_pdf, send_email_with_attachment
import os


def teacher_required(view):
    return user_passes_test(lambda u: hasattr(u, 'userprofile') and u.userprofile.role == 'teacher')(view)


def admin_required(view):
    return user_passes_test(lambda u: u.is_superuser or (hasattr(u, 'userprofile') and u.userprofile.role == 'school_admin'))(view)


# --- Teacher Views ---
@login_required
@teacher_required
def teacher_dashboard(request):
    assignments = TeacherAssignment.objects.filter(teacher=request.user.userprofile)
    return render(request, 'teacher/dashboard.html', {'assignments': assignments})


@login_required
@teacher_required
def enter_marks(request, assignment_id):
    assignment = get_object_or_404(TeacherAssignment, id=assignment_id, teacher=request.user.userprofile)
    class_obj = assignment.class_assigned
    subject = assignment.subject
    academic_year = class_obj.academic_year
    students = Student.objects.filter(class_enrolled=class_obj).order_by('roll_number')

    if request.method == 'POST':
        saved = 0
        for student in students:
            score_str = request.POST.get(f'score_{student.id}')
            if score_str is not None and score_str.strip() != '':
                try:
                    score = float(score_str)
                    if 0 <= score <= 100:
                        Mark.objects.update_or_create(
                            student=student,
                            subject=subject,
                            academic_year=academic_year,
                            defaults={
                                'score': score,
                                'class_assigned': class_obj,
                                'teacher': request.user.userprofile
                            }
                        )
                        saved += 1
                    else:
                        messages.error(request, f"Score for {student} must be 0-100.")
                except ValueError:
                    messages.error(request, f"Invalid score for {student}.")
        if saved == len(students):
            messages.success(request, "All marks saved successfully!")
        return redirect('enter_marks', assignment_id=assignment.id)

    marks_dict = {}
    existing_marks = Mark.objects.filter(
        student__in=students,
        subject=subject,
        academic_year=academic_year
    )
    for m in existing_marks:
        marks_dict[m.student_id] = m.score

    student_data = []
    for student in students:
        student_data.append({
            'student': student,
            'score': marks_dict.get(student.id, '')
        })

    return render(request, 'teacher/enter_marks.html', {
        'assignment': assignment,
        'class': class_obj,
        'subject': subject,
        'student_data': student_data,
    })


# --- Admin Views ---
@login_required
@admin_required
def admin_dashboard(request):
    classes = Class.objects.all()
    return render(request, 'admin_dashboard/select_class.html', {'classes': classes})


@login_required
@admin_required
def view_roster(request, class_id):
    class_obj = get_object_or_404(Class, id=class_id)
    data = generate_roster_data(class_obj)
    return render(request, 'admin_dashboard/roster_view.html', {'class': class_obj, 'data': data})


def generate_roster_data(class_obj):
    students = Student.objects.filter(class_enrolled=class_obj).order_by('roll_number')
    subjects = Subject.objects.filter(teacherassignment__class_assigned=class_obj).distinct()
    roster = []
    for student in students:
        marks = Mark.objects.filter(student=student, class_assigned=class_obj, academic_year=class_obj.academic_year).select_related('subject')
        scores = {m.subject.name: m.score for m in marks}
        total = sum(scores.values())
        count = len(scores)
        avg = total / count if count else 0
        roster.append({
            'student': student,
            'scores': scores,
            'total': round(total, 2),
            'average': round(avg, 2),
        })
    sorted_roster = sorted(roster, key=lambda x: x['total'], reverse=True)
    for idx, row in enumerate(sorted_roster, start=1):
        row['rank'] = idx
    return {'subjects': [s.name for s in subjects], 'roster': sorted_roster}


@login_required
@admin_required
def download_excel(request, class_id):
    class_obj = get_object_or_404(Class, id=class_id)
    data = generate_roster_data(class_obj)
    return export_roster_excel(class_obj, data)


@login_required
@admin_required
def download_pdf(request, class_id):
    class_obj = get_object_or_404(Class, id=class_id)
    data = generate_roster_data(class_obj)
    return export_roster_pdf(class_obj, data)


@login_required
@admin_required
def send_to_office(request, class_id, office_type):
    class_obj = get_object_or_404(Class, id=class_id)
    data = generate_roster_data(class_obj)
    excel_response = export_roster_excel(class_obj, data)
    file_content = excel_response.content
    filename = f"Roster_Grade{class_obj.grade}{class_obj.section}_{class_obj.academic_year}.xlsx"

    if office_type == 'woreda':
        recipient = os.environ.get('WOREDA_EMAIL')
        subject_line = f"Final Roster - {class_obj} - Woreda"
    elif office_type == 'zonal':
        recipient = os.environ.get('ZONAL_EMAIL')
        subject_line = f"Final Roster - {class_obj} - Zonal"
    else:
        return HttpResponseForbidden()

    if not recipient:
        messages.error(request, f"No recipient email configured for {office_type} office.")
        return redirect('view_roster', class_id=class_id)

    success, result = send_email_with_attachment(
        to_email=recipient,
        subject=subject_line,
        body=f"Please find attached the final roster for {class_obj}.",
        file_content=file_content,
        filename=filename
    )

    if success:
        messages.success(request, f"Roster sent successfully to {office_type} office.")
    else:
        messages.error(request, f"Failed to send email: {result}")

    return redirect('view_roster', class_id=class_id)