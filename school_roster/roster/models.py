from django.db import models
from django.contrib.auth.models import User
from django.core.validators import MinValueValidator, MaxValueValidator
from django.core.exceptions import ValidationError

class UserProfile(models.Model):
    ROLE_CHOICES = (
        ('teacher', 'Teacher'),
        ('school_admin', 'School Admin'),
    )
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    role = models.CharField(max_length=20, choices=ROLE_CHOICES)

    def __str__(self):
        return f"{self.user.username} ({self.role})"

class School(models.Model):
    name = models.CharField(max_length=200)
    code = models.CharField(max_length=20, unique=True)
    woreda = models.CharField(max_length=100)
    zone = models.CharField(max_length=100)

    def __str__(self):
        return self.name

class Class(models.Model):
    grade = models.IntegerField()
    section = models.CharField(max_length=5)
    academic_year = models.CharField(max_length=9)
    school = models.ForeignKey(School, on_delete=models.CASCADE)

    class Meta:
        verbose_name_plural = "Classes"

    def __str__(self):
        return f"Grade {self.grade}-{self.section} ({self.academic_year})"

class Subject(models.Model):
    name = models.CharField(max_length=100)
    code = models.CharField(max_length=10, unique=True)

    def __str__(self):
        return self.name

class TeacherAssignment(models.Model):
    teacher = models.ForeignKey(UserProfile, on_delete=models.CASCADE, limit_choices_to={'role': 'teacher'})
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE)
    class_assigned = models.ForeignKey(Class, on_delete=models.CASCADE)

    class Meta:
        unique_together = ('teacher', 'subject', 'class_assigned')

    def __str__(self):
        return f"{self.teacher.user.username} - {self.subject.name} - {self.class_assigned}"

class Student(models.Model):
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    roll_number = models.CharField(max_length=20)
    class_enrolled = models.ForeignKey(Class, on_delete=models.CASCADE)

    def __str__(self):
        return f"{self.roll_number} - {self.first_name} {self.last_name}"

class Mark(models.Model):
    student = models.ForeignKey(Student, on_delete=models.CASCADE)
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE)
    class_assigned = models.ForeignKey(Class, on_delete=models.CASCADE)
    teacher = models.ForeignKey(UserProfile, on_delete=models.SET_NULL, null=True)
    score = models.DecimalField(
        max_digits=5, decimal_places=2,
        validators=[MinValueValidator(0), MaxValueValidator(100)]
    )
    academic_year = models.CharField(max_length=9)

    class Meta:
        unique_together = ('student', 'subject', 'academic_year')

    def clean(self):
        if self.teacher and not TeacherAssignment.objects.filter(
            teacher=self.teacher,
            subject=self.subject,
            class_assigned=self.class_assigned
        ).exists():
            raise ValidationError("You are not assigned to this subject in this class.")

    def __str__(self):
        return f"{self.student} - {self.subject}: {self.score}"