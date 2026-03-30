"""
MedHelp Professional PDF Report Generator
Generates hospital-grade medical reports with AI analysis.
"""

import io
import logging
import os
from datetime import datetime
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch, mm
from reportlab.platypus import (
    Image,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
    KeepTogether
)

logger = logging.getLogger(__name__)

class MedicalReportGenerator:
    """
    Generates professional medical quality PDF reports.
    """
    
    def __init__(self):
        # Brand Colors
        self.color_primary = colors.HexColor('#1a365d')  # Navy Blue
        self.color_secondary = colors.HexColor('#2b6cb0') # Medium Blue
        self.color_accent = colors.HexColor('#e53e3e')    # Red (for alerts)
        self.color_text = colors.HexColor('#2d3748')      # Dark Gray
        self.color_light = colors.HexColor('#f7fafc')     # Light Gray (bg)

        self.styles = getSampleStyleSheet()
        self._setup_custom_styles()

    def _setup_custom_styles(self):
        """Define professional typography styles."""
        
        # Header (MedHelp)
        self.styles.add(ParagraphStyle(
            name='BrandHeader',
            fontName='Helvetica-Bold',
            fontSize=24,
            leading=30,
            textColor=colors.HexColor('#1a365d'),
            spaceAfter=2,
            alignment=TA_LEFT
        ))
        
        self.styles.add(ParagraphStyle(
            name='BrandSubHeader',
            fontName='Helvetica',
            fontSize=10,
            leading=14,
            textColor=colors.HexColor('#718096'),
            spaceAfter=20,
            alignment=TA_LEFT
        ))

        # Section Headings
        self.styles.add(ParagraphStyle(
            name='SectionTitle',
            fontName='Helvetica-Bold',
            fontSize=14,
            textColor=colors.HexColor('#2c5282'),
            spaceBefore=15,
            spaceAfter=10,
            borderPadding=5,
            borderWidth=0,
            allowWidows=0
        ))

        # Standard Body
        self.styles.add(ParagraphStyle(
            name='ReportBody',
            parent=self.styles['Normal'],
            fontName='Helvetica',
            fontSize=10,
            leading=14,
            textColor=self.color_text,
            alignment=TA_JUSTIFY,
            spaceAfter=8
        ))

        # Bullet Points
        self.styles.add(ParagraphStyle(
            name='ReportBullet',
            parent=self.styles['ReportBody'],
            leftIndent=15,
            bulletIndent=5,
            spaceAfter=4,
            bulletFontName='Helvetica',
            bulletFontSize=10
        ))

        # Alerts/Warnings
        self.styles.add(ParagraphStyle(
            name='ReportWarning',
            parent=self.styles['ReportBody'],
            textColor=colors.HexColor('#c53030'),
            fontName='Helvetica-Oblique'
        ))

        # Disclaimer Box
        self.styles.add(ParagraphStyle(
            name='DisclaimerText',
            fontName='Helvetica',
            fontSize=8,
            leading=10,
            textColor=colors.HexColor('#742a2a'),
            alignment=TA_JUSTIFY
        ))

        # Doctor Feedback
        self.styles.add(ParagraphStyle(
            name='DoctorFeedbackTitle',
            fontName='Helvetica-Bold',
            fontSize=14,
            textColor=colors.HexColor('#1a56db'),
            spaceBefore=15,
            spaceAfter=10,
        ))

        self.styles.add(ParagraphStyle(
            name='DoctorFeedbackBody',
            parent=self.styles['Normal'],
            fontName='Helvetica',
            fontSize=10,
            leading=14,
            textColor=self.color_text,
            alignment=TA_JUSTIFY,
            spaceAfter=8
        ))

        self.styles.add(ParagraphStyle(
            name='DoctorFeedbackMeta',
            fontName='Helvetica-Oblique',
            fontSize=9,
            leading=12,
            textColor=colors.HexColor('#4a5568'),
            spaceAfter=6
        ))

    def generate_pdf(self, report) -> io.BytesIO:
        """
        Generate the complete PDF report.
        """
        buffer = io.BytesIO()
        
        # Document Setup
        doc = SimpleDocTemplate(
            buffer,
            pagesize=letter,
            rightMargin=0.75*inch,
            leftMargin=0.75*inch,
            topMargin=0.75*inch,
            bottomMargin=0.75*inch,
            title=f"MedHelp Report {report.id}"
        )

        story = []

        # 1. Header Section
        story.extend(self._build_header())
        story.append(Spacer(1, 0.2*inch))
        
        # 2. Patient & Report Info
        story.extend(self._build_info_table(report))
        story.append(Spacer(1, 0.3*inch))

        # 3. Medical Image (X-Ray)
        if report.file:
            try:
                # Determine image path
                if hasattr(report.file, 'path'):
                    img_path = report.file.path
                else:
                    # Fallback for storage backends like S3 if direct access involves url
                    # For now assume local or accessible via open()
                    img_path = report.file
                
                # Only attempt to embed if it's an image
                file_ext = os.path.splitext(report.file.name)[1].lower()
                if file_ext in ['.jpg', '.jpeg', '.png', '.bmp']:
                     story.extend(self._build_image_section(img_path))
                     story.append(Spacer(1, 0.3*inch))
            except Exception as e:
                logger.error(f"Could not embed image in PDF: {e}")
                story.append(Paragraph("[Image could not be embedded]", self.styles['ReportBody']))
                story.append(Spacer(1, 0.2*inch))

        # 4. Analysis Content
        if hasattr(report, 'analysis') and report.analysis:
            story.extend(self._build_analysis_section(report.analysis))
        else:
            story.append(Paragraph("Analysis pending...", self.styles['ReportBody']))

        # 5. Doctor Feedback (top priority when present)
        feedbacks = report.doctor_feedbacks.select_related('doctor').all()
        if feedbacks.exists():
            story.append(Spacer(1, 0.3*inch))
            story.extend(self._build_doctor_feedback_section(feedbacks))

        # 6. Disclaimer (Footer-like but prominent)
        story.append(Spacer(1, 0.5*inch))
        story.extend(self._build_disclaimer())

        # Build
        doc.build(
            story,
            onFirstPage=self._footer_handler,
            onLaterPages=self._footer_handler
        )
        
        buffer.seek(0)
        return buffer

    def _format_text(self, text):
        """
        Convert basic markdown (bold) to ReportLab XML tags.
        ReportLab Paragraph supports <b>, <i>, <u, <font color>.
        """
        if not text:
            return ""
        
        # Replace **text** with <b>text</b>
        # We need a robust replacement. 
        # For simplicity, we can do a simple split/join or regex.
        # Let's use a simple even/odd split approach which is safer for multiple bolds in one line.
        parts = text.split('**')
        formatted = ""
        for i, part in enumerate(parts):
            if i % 2 == 1:
                # Odd text chunks are inside **, make them bold
                formatted += f"<b>{part}</b>"
            else:
                formatted += part
                
        # Also clean up any other markdown artifacts if needed, e.g. single * for bullets
        # But ReportLab handles bullets via Paragraph styles usually.
        return formatted

    def _build_header(self):
        """Build branded header."""
        # Combine Title and Subtitle in one cell to let Flowable handle spacing naturally
        left_column = [
            Paragraph("MedHelp", self.styles['BrandHeader']),
            # BrandHeader has spaceAfter=2, so we might want a bit more or just rely on next paragraph
            Paragraph("Advanced Medical Imaging Analysis", self.styles['BrandSubHeader'])
        ]
        
        right_column = [
            Paragraph("AI DIAGNOSTICS REPORT", ParagraphStyle(
                'RightHeader', 
                parent=self.styles['Normal'], 
                alignment=TA_RIGHT,
                textColor=colors.HexColor('#718096'),
                fontSize=10,
                leading=12,
                spaceBefore=18  # Increased slightly to align with the new 24pt/30leading text
            ))
        ]

        data = [
            [left_column, right_column]
        ]
        
        t = Table(data, colWidths=[4*inch, 2.5*inch])
        t.setStyle(TableStyle([
            ('VALIGN', (0,0), (-1,-1), 'TOP'),
            ('LINEBELOW', (0,0), (-1,0), 1, colors.HexColor('#e2e8f0')),
            ('BOTTOMPADDING', (0,0), (-1,0), 10),
        ]))
        return [t]

    def _build_info_table(self, report):
        """Patient and report metadata."""
        
        # Format date
        date_str = report.created_at.strftime("%B %d, %Y")
        
        # User info (if available in profile)
        patient_name = "Anonymous User"
        if report.user and hasattr(report.user, 'get_full_name'):
            full_name = report.user.get_full_name()
            if full_name:
                patient_name = full_name
        elif report.user and report.user.username:
             patient_name = report.user.username

        data = [
            [Paragraph("<b>PATIENT NAME</b>", self.styles['Normal']), Paragraph("<b>REPORT ID</b>", self.styles['Normal'])],
            [Paragraph(patient_name, self.styles['ReportBody']), Paragraph(str(report.id), self.styles['ReportBody'])],
            [Paragraph("<b>DATE OF ANALYSIS</b>", self.styles['Normal']), Paragraph("<b>FILE NAME</b>", self.styles['Normal'])],
            [Paragraph(date_str, self.styles['ReportBody']), Paragraph(report.original_filename or "Unknown", self.styles['ReportBody'])],
        ]

        t = Table(data, colWidths=[3.25*inch, 3.25*inch])
        t.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (1,0), colors.HexColor('#f7fafc')),
            ('BACKGROUND', (0,2), (1,2), colors.HexColor('#f7fafc')),
            ('TEXTCOLOR', (0,0), (-1,-1), self.color_text),
            ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#e2e8f0')),
            ('PADDING', (0,0), (-1,-1), 8),
            ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ]))
        return [t]

    def _build_image_section(self, image_path):
        """Embed the X-ray image with specific constraints."""
        try:
            # We constrain the image to fit within the page width (approx 6.5 inches)
            # and a reasonable height (e.g. 5 inches) so text fits
            img = Image(image_path)
            
            # Calculate aspect ratio
            # image.drawWidth/drawHeight are initially 0 or generic until drawn, 
            # OR we can pass width/height to constructor.
            # ReportLab Image reads the physical file to determine size.
            
            # Max dimensions
            max_w = 6.0 * inch
            max_h = 5.0 * inch
            
            img_w = img.imageWidth
            img_h = img.imageHeight
            
            ratio = min(max_w/img_w, max_h/img_h)
            
            img.drawWidth = img_w * ratio
            img.drawHeight = img_h * ratio
            
            return [
                Paragraph("<b>ANALYZED IMAGE</b>", self.styles['Normal']),
                Spacer(1, 5),
                img
            ]
        except Exception as e:
            logger.error(f"Image processing error: {e}")
            return []

    def _build_analysis_section(self, analysis):
        """Construct the analysis body."""
        elements = []
        
        # Summary
        elements.append(Paragraph("Clinical Summary", self.styles['SectionTitle']))
        elements.append(Paragraph(self._format_text(analysis.summary), self.styles['ReportBody']))
        
        # Findings
        if analysis.findings:
            elements.append(Spacer(1, 10))
            elements.append(Paragraph("Detailed Findings", self.styles['SectionTitle']))
            for finding in analysis.findings:
                text = finding.get('description', str(finding)) if isinstance(finding, dict) else str(finding)
                elements.append(Paragraph(f"• {self._format_text(text)}", self.styles['ReportBullet']))

        # Concerns (Highlighted)
        if analysis.concerns:
            elements.append(Spacer(1, 10))
            elements.append(Paragraph("Areas of Concern", self.styles['SectionTitle']))
            for concern in analysis.concerns:
                text = concern.get('description', str(concern)) if isinstance(concern, dict) else str(concern)
                elements.append(Paragraph(f"⚠ {self._format_text(text)}", self.styles['ReportWarning']))

        # Recommendations
        if analysis.recommendations:
            elements.append(Spacer(1, 10))
            elements.append(Paragraph("Recommendations", self.styles['SectionTitle']))
            for rec in analysis.recommendations:
                text = rec.get('description', str(rec)) if isinstance(rec, dict) else str(rec)
                elements.append(Paragraph(f"→ {self._format_text(text)}", self.styles['ReportBullet']))

        # Confidence (if available) - Assuming a field or just omitted if not
        # elements.append(Paragraph(f"Confidence Score: {analysis.confidence_score}", ...)) 

        return elements

    def _build_disclaimer(self):
        """Mandatory medical disclaimer box."""
        disclaimer_text = (
            "<b>IMPORTANT MEDICAL DISCLAIMER:</b> This report is generated by an artificial intelligence system "
            "and is strictly for informational and educational purposes. It is <b>NOT</b> a medical diagnosis, "
            "treatment plan, or professional medical opinion. The results provided may contain errors or inaccuracies. "
            "You should <b>ALWAYS</b> consult with a qualified healthcare provider (radiologist, pulmonologist, or primary care physician) "
            "for proper interpretation of medical images and for any medical decision-making. "
            "Do not disregard professional medical advice or delay seeking it because of something you have read in this report."
        )
        
        # Wrap in a table for the background color/border effect
        t = Table([[Paragraph(disclaimer_text, self.styles['DisclaimerText'])]], colWidths=[6.5*inch])
        t.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,-1), colors.HexColor('#fff5f5')),
            ('BOX', (0,0), (-1,-1), 0.5, colors.HexColor('#c53030')),
            ('PADDING', (0,0), (-1,-1), 10),
        ]))
        
        return [t]

    def _build_doctor_feedback_section(self, feedbacks):
        """Build the doctor feedback section for the PDF report."""
        elements = []

        elements.append(Paragraph("Physician Review & Feedback", self.styles['DoctorFeedbackTitle']))

        for fb in feedbacks:
            doctor_name = fb.doctor.get_full_name() or fb.doctor.email
            date_str = fb.updated_at.strftime("%B %d, %Y at %I:%M %p")

            # Doctor info row
            meta_text = f"Dr. {doctor_name} — {date_str}"
            elements.append(Paragraph(meta_text, self.styles['DoctorFeedbackMeta']))

            # Feedback content in a blue-bordered box
            feedback_para = Paragraph(
                self._format_text(fb.feedback_text),
                self.styles['DoctorFeedbackBody']
            )
            t = Table([[feedback_para]], colWidths=[6.5*inch])
            t.setStyle(TableStyle([
                ('BACKGROUND', (0,0), (-1,-1), colors.HexColor('#eff6ff')),
                ('BOX', (0,0), (-1,-1), 1, colors.HexColor('#3b82f6')),
                ('PADDING', (0,0), (-1,-1), 10),
            ]))
            elements.append(t)
            elements.append(Spacer(1, 10))

        return elements

    def _footer_handler(self, canvas, doc):
        """Draws the footer on every page."""
        canvas.saveState()
        
        # Line
        canvas.setStrokeColor(colors.HexColor('#e2e8f0'))
        canvas.setLineWidth(1)
        canvas.line(doc.leftMargin, doc.bottomMargin - 10, doc.width + doc.leftMargin, doc.bottomMargin - 10)
        
        # Text
        canvas.setFont('Helvetica', 8)
        canvas.setFillColor(colors.HexColor('#718096'))
        
        text = "Generated by MedHelp AI Diagnostics Platform"
        canvas.drawString(doc.leftMargin, doc.bottomMargin - 20, text)
        
        # Page Number
        page_num = f"Page {doc.page}"
        canvas.drawRightString(doc.width + doc.leftMargin, doc.bottomMargin - 20, page_num)
        
        canvas.restoreState()
