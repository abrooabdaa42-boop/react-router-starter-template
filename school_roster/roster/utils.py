import openpyxl
from openpyxl.styles import Font, Alignment
from django.http import HttpResponse
from django.template.loader import render_to_string
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import inch
import os
from sendgrid import SendGridAPIClient
from sendgrid.helpers.mail import Mail, Attachment, FileContent, FileName, FileType, Disposition
import base64


def export_roster_excel(class_obj, data):
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = f"Grade {class_obj.grade}{class_obj.section}"
    subjects = data['subjects']
    headers = ['Roll No', 'Student Name'] + subjects + ['Total', 'Average', 'Rank']

    for col_num, header in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col_num, value=header)
        cell.font = Font(bold=True)
        cell.alignment = Alignment(horizontal='center')

    for row_num, entry in enumerate(data['roster'], 2):
        ws.cell(row=row_num, column=1, value=entry['student'].roll_number)
        ws.cell(row=row_num, column=2, value=f"{entry['student'].first_name} {entry['student'].last_name}")
        for col_idx, subj in enumerate(subjects, 3):
            val = entry['scores'].get(subj, '')
            if val != '':
                val = float(val)
            ws.cell(row=row_num, column=col_idx, value=val)
        total_col = 3 + len(subjects)
        ws.cell(row=row_num, column=total_col, value=entry['total'])
        ws.cell(row=row_num, column=total_col+1, value=entry['average'])
        ws.cell(row=row_num, column=total_col+2, value=entry['rank'])

    for col_cells in ws.columns:
        max_len = 0
        col_letter = col_cells[0].column_letter
        for cell in col_cells:
            if cell.value:
                max_len = max(max_len, len(str(cell.value)))
        ws.column_dimensions[col_letter].width = max_len + 2

    response = HttpResponse(content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    response['Content-Disposition'] = f'attachment; filename=roster_{class_obj.grade}{class_obj.section}.xlsx'
    wb.save(response)
    return response


def export_roster_pdf(class_obj, data):
    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename=roster_{class_obj.grade}{class_obj.section}.pdf'

    subjects = data['subjects']
    roster = data['roster']
    num_subjects = len(subjects)

    # Page setup
    page_width = max(A4[0], (2.5 + num_subjects * 1.2) * inch)
    doc = SimpleDocTemplate(
        response,
        pagesize=landscape(A4) if num_subjects > 6 else A4,
        topMargin=0.5*inch,
        bottomMargin=0.5*inch
    )

    elements = []
    styles = getSampleStyleSheet()
    title_style = styles['Title']

    # Title
    title = f"Final Roster - Grade {class_obj.grade}-{class_obj.section} ({class_obj.academic_year})"
    elements.append(Paragraph(title, title_style))
    elements.append(Spacer(1, 0.3*inch))

    # Table headers
    headers = ['Roll No', 'Name'] + subjects + ['Total', 'Avg', 'Rank']
    table_data = [headers]

    for row in roster:
        row_data = [
            row['student'].roll_number,
            f"{row['student'].first_name} {row['student'].last_name}"
        ]
        for subj in subjects:
            val = row['scores'].get(subj, '-')
            row_data.append(str(val) if val != '-' else '-')
        row_data.append(str(row['total']))
        row_data.append(str(row['average']))
        row_data.append(str(row['rank']))
        table_data.append(row_data)

    # Create table
    col_widths = [0.8*inch, 1.8*inch] + [1.0*inch] * num_subjects + [0.8*inch, 0.8*inch, 0.6*inch]
    table = Table(table_data, colWidths=col_widths, repeatRows=1)

    # Style the table
    style = TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#343a40')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 10),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 8),
        ('BACKGROUND', (0, 1), (-1, -1), colors.HexColor('#f8f9fa')),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#dee2e6')),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f2f2f2')]),
    ])
    table.setStyle(style)

    elements.append(table)
    doc.build(elements)
    return response


def send_email_with_attachment(to_email, subject, body, file_content, filename):
    message = Mail(
        from_email=os.environ.get('DEFAULT_FROM_EMAIL'),
        to_emails=to_email,
        subject=subject,
        html_content=body
    )

    encoded_file = base64.b64encode(file_content).decode()
    attachment = Attachment(
        FileContent(encoded_file),
        FileName(filename),
        FileType('application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'),
        Disposition('attachment')
    )
    message.attachment = attachment

    try:
        sg = SendGridAPIClient(os.environ.get('SENDGRID_API_KEY'))
        response_sg = sg.send(message)
        return True, response_sg.status_code
    except Exception as e:
        return False, str(e)