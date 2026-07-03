import io
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle

def generate_emergency_pdf(data: dict) -> bytes:
    """
    Generates a PDF bytes object containing the emergency briefing details.
    """
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter, rightMargin=54, leftMargin=54, topMargin=54, bottomMargin=54)
    story = []
    
    styles = getSampleStyleSheet()
    
    # Custom styles
    title_style = ParagraphStyle(
        'DocTitle',
        parent=styles['Heading1'],
        fontSize=22,
        leading=26,
        textColor=colors.HexColor('#c9302c'), # Bold emergency red
        spaceAfter=15
    )
    
    section_heading = ParagraphStyle(
        'SectionHeading',
        parent=styles['Heading2'],
        fontSize=12,
        leading=16,
        textColor=colors.HexColor('#111111'),
        spaceBefore=10,
        spaceAfter=5,
        keepWithNext=True
    )
    
    body_style = ParagraphStyle(
        'Body',
        parent=styles['Normal'],
        fontSize=9,
        leading=13,
        textColor=colors.HexColor('#222222'),
        spaceAfter=4
    )
    
    meta_style = ParagraphStyle(
        'Meta',
        parent=styles['Normal'],
        fontSize=9,
        leading=13,
        textColor=colors.HexColor('#444444')
    )

    bullet_style = ParagraphStyle(
        'Bullet',
        parent=styles['Normal'],
        fontSize=9,
        leading=13,
        textColor=colors.HexColor('#222222'),
        leftIndent=15,
        firstLineIndent=-10,
        spaceAfter=3
    )

    # Document Header
    story.append(Paragraph("🛡️ GuardianAI Emergency Coordinator Briefing", title_style))
    story.append(Spacer(1, 5))
    
    # Meta Info Table
    meta_data = [
        [Paragraph(f"<b>Location:</b> {str(data.get('location', 'Unknown')).title()}", meta_style), 
         Paragraph(f"<b>Disaster Type:</b> {str(data.get('disaster_type', 'General')).title()}", meta_style)],
        [Paragraph(f"<b>Severity Score:</b> {str(data.get('severity', 'Moderate'))}", meta_style),
         Paragraph(f"<b>Language:</b> {str(data.get('language', 'English'))}", meta_style)]
    ]
    t_meta = Table(meta_data, colWidths=[250, 250])
    t_meta.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), colors.HexColor('#f9f9f9')),
        ('PADDING', (0,0), (-1,-1), 6),
        ('ALIGN', (0,0), (-1,-1), 'LEFT'),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('BOTTOMPADDING', (0,0), (-1,-1), 4),
        ('LINEBELOW', (0,0), (-1,-1), 1, colors.HexColor('#eeeeee'))
    ]))
    story.append(t_meta)
    story.append(Spacer(1, 10))
    
    # 1. Main Briefing
    story.append(Paragraph("Emergency Briefing", section_heading))
    briefing_text = str(data.get('briefing', 'No briefing details available.')).replace('\n', '<br/>')
    story.append(Paragraph(briefing_text, body_style))
    story.append(Spacer(1, 8))
    
    # 2. Weather
    if data.get('weather'):
        w = data['weather']
        story.append(Paragraph("Weather Conditions", section_heading))
        w_text = f"Condition: {w.get('condition', 'N/A')} | Temperature: {w.get('temp_c', 'N/A')}°C | Wind Speed: {w.get('wind_kph', 'N/A')} km/h"
        if w.get('alerts'):
            w_text += f"<br/><b>Alerts:</b> {', '.join(w.get('alerts'))}"
        story.append(Paragraph(w_text, body_style))
        story.append(Spacer(1, 8))
        
    # 3. Action Timeline
    if data.get('timeline'):
        story.append(Paragraph("Safety Timeline", section_heading))
        t = data['timeline']
        for period, actions in t.items():
            if not actions:
                continue
            period_label = period.replace('_', ' ').upper()
            story.append(Paragraph(f"<b>{period_label}:</b>", body_style))
            for act in actions:
                story.append(Paragraph(f"• {act}", bullet_style))
        story.append(Spacer(1, 8))
        
    # 4. Preparedness Checklist
    if data.get('checklist'):
        story.append(Paragraph("Personalized Preparedness Checklist", section_heading))
        for item in data['checklist']:
            story.append(Paragraph(f"[  ] {item}", bullet_style))
        story.append(Spacer(1, 8))
        
    # 5. Shelters & Hospitals
    if data.get('shelters') or data.get('hospitals'):
        story.append(Paragraph("Local Resources & Shelters", section_heading))
        res_text = ""
        if data.get('shelters'):
            res_text += "<b>Shelters:</b><br/>"
            for sh in data['shelters'][:3]:
                cap = sh.get('capacity_left', 'unknown')
                res_text += f"• {sh.get('name')} - {sh.get('address')} (Capacity left: {cap})<br/>"
        if data.get('hospitals'):
            res_text += "<br/><b>Hospitals:</b><br/>"
            for ho in data['hospitals'][:3]:
                res_text += f"• {ho.get('name')} (Distance: {ho.get('distance_km')} km, ER: {ho.get('er_status')})<br/>"
        story.append(Paragraph(res_text, body_style))
        story.append(Spacer(1, 8))
        
    # Disclaimer Guardrail
    story.append(Spacer(1, 12))
    disclaimer_style = ParagraphStyle(
        'Disclaimer',
        parent=styles['Normal'],
        fontSize=7,
        leading=10,
        textColor=colors.HexColor('#777777'),
        alignment=1 # Center aligned
    )
    story.append(Paragraph("<i>Disclaimer: GuardianAI is an AI emergency coordinator and does not replace official channels. In an emergency, dial local emergency services directly.</i>", disclaimer_style))

    doc.build(story)
    buffer.seek(0)
    return buffer.getvalue()
