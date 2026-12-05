"""Regenerate the fictional, text-based demonstration PDF."""
from pathlib import Path
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer

ROOT = Path(__file__).resolve().parents[1]
styles = getSampleStyleSheet()
styles.add(ParagraphStyle('Name', fontName='Helvetica-Bold', fontSize=25, leading=30, textColor=colors.HexColor('#9A3412')))
styles.add(ParagraphStyle('Section', fontName='Helvetica-Bold', fontSize=13, leading=18, spaceBefore=16, spaceAfter=7))
styles['BodyText'].fontSize = 11
styles['BodyText'].leading = 17
out = ROOT / 'demo/fictional_resume.pdf'
out.parent.mkdir(exist_ok=True)
story = [Paragraph('Alex Morgan', styles['Name']), Paragraph('Python Backend Developer | Fictional demonstration resume', styles['BodyText']), Spacer(1, 18)]
sections = [
 ('Profile', 'Student developer learning Python backend development through small, complete applications. Interested in readable code, HTTP services, and dependable data processing.'),
 ('Technical skills', 'Python, Django, Flask, REST API design, SQL, PostgreSQL, Git, Docker, pytest, and authentication fundamentals.'),
 ('Project: Study Planner API', 'Built a Flask REST API for creating and updating study tasks. Stored records in PostgreSQL using SQL. Added input validation, clear HTTP status codes, and basic tests with pytest.'),
 ('Project: Personal Notes Service', 'Practiced Django views and authentication with a local notes application. Used Git for version control and Docker to package the development environment.'),
 ('Learning focus', 'Tracing requests from input to response, handling failures, explaining tradeoffs, and keeping the implementation understandable.'),
 ('About this sample', 'This candidate and their projects are fictional. This PDF contains embedded text and is provided solely for the SmartHire walkthrough. It contains no real contact information.')]
for title, body in sections:
 story.extend([Paragraph(title, styles['Section']), Paragraph(body, styles['BodyText'])])
SimpleDocTemplate(str(out), pagesize=(8.5*inch, 11*inch), rightMargin=54, leftMargin=54, topMargin=54, bottomMargin=54).build(story)
print(out)
