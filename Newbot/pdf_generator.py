from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch, cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.enums import TA_CENTER, TA_LEFT
import io
from datetime import datetime
from config import Config

class PDFGenerator:
    def __init__(self):
        try:
            pdfmetrics.registerFont(TTFont('NotoSans', Config.PDF_FONT_PATH))
            pdfmetrics.registerFont(TTFont('NotoSans-Bold', Config.PDF_FONT_BOLD_PATH))
            self.font_name = 'NotoSans'
            self.font_bold = 'NotoSans-Bold'
        except:
            self.font_name = 'Helvetica'
            self.font_bold = 'Helvetica-Bold'
    
    def generate_report(self, user_data, quiz_data, answers_data, score_data):
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(
            buffer,
            pagesize=A4,
            rightMargin=0.5*inch,
            leftMargin=0.5*inch,
            topMargin=0.5*inch,
            bottomMargin=0.5*inch
        )
        
        styles = getSampleStyleSheet()
        
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontName=self.font_bold,
            fontSize=24,
            textColor=colors.HexColor('#1a237e'),
            alignment=TA_CENTER,
            spaceAfter=30
        )
        
        heading_style = ParagraphStyle(
            'CustomHeading',
            parent=styles['Heading2'],
            fontName=self.font_bold,
            fontSize=16,
            textColor=colors.HexColor('#0d47a1'),
            spaceAfter=12
        )
        
        normal_style = ParagraphStyle(
            'CustomNormal',
            parent=styles['Normal'],
            fontName=self.font_name,
            fontSize=11,
            leading=16
        )
        
        question_style = ParagraphStyle(
            'QuestionStyle',
            parent=styles['Normal'],
            fontName=self.font_bold,
            fontSize=12,
            leading=18,
            textColor=colors.HexColor('#1a1a1a'),
            spaceAfter=6
        )
        
        correct_style = ParagraphStyle(
            'CorrectStyle',
            parent=styles['Normal'],
            fontName=self.font_bold,
            fontSize=11,
            textColor=colors.HexColor('#2e7d32'),
            leading=15
        )
        
        wrong_style = ParagraphStyle(
            'WrongStyle',
            parent=styles['Normal'],
            fontName=self.font_bold,
            fontSize=11,
            textColor=colors.HexColor('#c62828'),
            leading=15
        )
        
        story = []
        
        # Header
        story.append(Paragraph("📊 क्विज रिपोर्ट", title_style))
        story.append(Spacer(1, 0.2*inch))
        
        # User Info
        user_info = [
            ['👤 नाम:', user_data.get('full_name', '')],
            ['📍 राज्य:', user_data.get('state', '')],
            ['🏙️ जिला:', user_data.get('district', '')],
            ['📚 विषय:', quiz_data.get('subject', '')],
            ['📝 कुल सवाल:', str(quiz_data.get('total_questions', ''))],
            ['📅 दिनांक:', datetime.now().strftime('%d/%m/%Y %H:%M')],
        ]
        
        user_table = Table(user_info, colWidths=[2*inch, 4*inch])
        user_table.setStyle(TableStyle([
            ('FONTNAME', (0, 0), (-1, -1), self.font_name),
            ('FONTSIZE', (0, 0), (-1, -1), 11),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#e0e0e0')),
            ('BACKGROUND', (0, 0), (0, -1), colors.HexColor('#f5f5f5')),
            ('PADDING', (0, 0), (-1, -1), 6),
        ]))
        story.append(user_table)
        story.append(Spacer(1, 0.3*inch))
        
        # Score Card
        score_data_table = [
            ['✅ सही', '❌ गलत', '⬜ छोड़े', '⭐ अंक', '🎯 प्रतिशत'],
            [
                str(score_data.get('correct', 0)),
                str(score_data.get('wrong', 0)),
                str(score_data.get('skipped', 0)),
                str(score_data.get('score', 0)),
                f"{score_data.get('percentage', 0)}%"
            ]
        ]
        
        score_table = Table(score_data_table, colWidths=[1.2*inch]*5)
        score_table.setStyle(TableStyle([
            ('FONTNAME', (0, 0), (-1, -1), self.font_bold),
            ('FONTSIZE', (0, 0), (-1, 0), 12),
            ('FONTSIZE', (0, 1), (-1, 1), 14),
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1a237e')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('BACKGROUND', (0, 1), (0, 1), colors.HexColor('#e8f5e9')),
            ('BACKGROUND', (1, 1), (1, 1), colors.HexColor('#ffebee')),
            ('BACKGROUND', (2, 1), (2, 1), colors.HexColor('#e3f2fd')),
            ('BACKGROUND', (3, 1), (3, 1), colors.HexColor('#fff3e0')),
            ('BACKGROUND', (4, 1), (4, 1), colors.HexColor('#e8f5e9')),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('PADDING', (0, 0), (-1, -1), 8),
            ('GRID', (0, 0), (-1, -1), 1, colors.black),
        ]))
        story.append(score_table)
        story.append(PageBreak())
        
        # Questions
        story.append(Paragraph("📝 सवाल और जवाब", title_style))
        story.append(Spacer(1, 0.2*inch))
        
        for idx, answer in enumerate(answers_data, 1):
            question_text = f"{idx}. {answer.get('question_text', '')}"
            story.append(Paragraph(question_text, question_style))
            
            options = [
                f"A. {answer.get('option_a', '')}",
                f"B. {answer.get('option_b', '')}",
                f"C. {answer.get('option_c', '')}",
                f"D. {answer.get('option_d', '')}"
            ]
            
            correct_idx = answer.get('correct_answer', 0)
            selected_idx = answer.get('selected_option', -1)
            
            for opt_idx, opt_text in enumerate(options):
                if opt_idx == correct_idx:
                    text = f"✅ {opt_text} ✓"
                    style = correct_style
                elif opt_idx == selected_idx and opt_idx != correct_idx:
                    text = f"❌ {opt_text} ✗"
                    style = wrong_style
                elif opt_idx == selected_idx and selected_idx == -1:
                    text = f"⬜ {opt_text}"
                    style = wrong_style
                else:
                    text = f"   {opt_text}"
                    style = normal_style
                
                story.append(Paragraph(text, style))
            
            if answer.get('explanation'):
                story.append(Paragraph(f"📖 {answer.get('explanation', '')}", normal_style))
            
            story.append(Spacer(1, 0.1*inch))
            if idx % 2 == 0 and idx != len(answers_data):
                story.append(Paragraph("─" * 80, normal_style))
                story.append(Spacer(1, 0.1*inch))
        
        doc.build(story)
        buffer.seek(0)
        return buffer.getvalue()