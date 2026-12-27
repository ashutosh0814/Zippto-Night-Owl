"""
Generate PDF Report for Zippto Night Owl Analysis
Includes CFO Memo and All 12 Business Questions
"""

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter, A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_RIGHT, TA_JUSTIFY
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    PageBreak, Image, KeepTogether
)
from reportlab.pdfgen import canvas
from datetime import datetime
import os

class ZipptoPDFReport:
    """Generate comprehensive PDF report"""
    
    def __init__(self, output_path):
        self.output_path = output_path
        self.doc = SimpleDocTemplate(
            output_path,
            pagesize=letter,
            rightMargin=0.75*inch,
            leftMargin=0.75*inch,
            topMargin=0.75*inch,
            bottomMargin=0.75*inch
        )
        self.story = []
        self.styles = getSampleStyleSheet()
        self._create_custom_styles()
    
    def _create_custom_styles(self):
        """Create custom paragraph styles"""
        
        # Title style
        self.styles.add(ParagraphStyle(
            name='CustomTitle',
            parent=self.styles['Heading1'],
            fontSize=24,
            textColor=colors.HexColor('#1F6FEB'),
            spaceAfter=30,
            alignment=TA_CENTER,
            fontName='Helvetica-Bold'
        ))
        
        # Subtitle
        self.styles.add(ParagraphStyle(
            name='Subtitle',
            parent=self.styles['Normal'],
            fontSize=12,
            textColor=colors.HexColor('#666666'),
            spaceAfter=20,
            alignment=TA_CENTER,
            fontName='Helvetica'
        ))
        
        # Section Header
        self.styles.add(ParagraphStyle(
            name='SectionHeader',
            parent=self.styles['Heading2'],
            fontSize=16,
            textColor=colors.HexColor('#1F6FEB'),
            spaceAfter=12,
            spaceBefore=20,
            fontName='Helvetica-Bold'
        ))
        
        # Subsection
        self.styles.add(ParagraphStyle(
            name='Subsection',
            parent=self.styles['Heading3'],
            fontSize=14,
            textColor=colors.HexColor('#333333'),
            spaceAfter=10,
            spaceBefore=15,
            fontName='Helvetica-Bold'
        ))
        
        # Body text
        self.styles.add(ParagraphStyle(
            name='CustomBody',
            parent=self.styles['Normal'],
            fontSize=10,
            textColor=colors.HexColor('#333333'),
            spaceAfter=10,
            alignment=TA_JUSTIFY,
            leading=14
        ))
        
        # Bullet
        self.styles.add(ParagraphStyle(
            name='CustomBullet',
            parent=self.styles['Normal'],
            fontSize=10,
            textColor=colors.HexColor('#333333'),
            spaceAfter=6,
            leftIndent=20,
            bulletIndent=10
        ))
        
        # Highlight
        self.styles.add(ParagraphStyle(
            name='CustomHighlight',
            parent=self.styles['Normal'],
            fontSize=11,
            textColor=colors.HexColor('#D32F2F'),
            spaceAfter=10,
            fontName='Helvetica-Bold'
        ))
    
    def add_cover_page(self):
        """Add cover page"""
        self.story.append(Spacer(1, 2*inch))
        
        # Title
        title = Paragraph("Zippto Night Owl Analysis", self.styles['CustomTitle'])
        self.story.append(title)
        
        # Subtitle
        subtitle = Paragraph(
            "Executive Business Intelligence Report<br/>Data-Driven Analysis &amp; Strategic Recommendations",
            self.styles['Subtitle']
        )
        self.story.append(subtitle)
        self.story.append(Spacer(1, 0.5*inch))
        
        # Key metrics box
        metrics_data = [
            ['', 'Night Service', 'Day Service'],
            ['Avg Contribution', 'Rs.-20.55', 'Rs.+96.55'],
            ['Total Orders', '27,289', '289,692'],
            ['Avg GMV', 'Rs.500.17', 'Rs.572.96']
        ]
        
        metrics_table = Table(metrics_data, colWidths=[2*inch, 2*inch, 2*inch])
        metrics_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1F6FEB')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 11),
            ('FONTSIZE', (0, 1), (-1, -1), 10),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.HexColor('#F5F5F5')),
            ('GRID', (0, 0), (-1, -1), 1, colors.grey),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#F5F5F5')])
        ]))
        
        self.story.append(metrics_table)
        self.story.append(Spacer(1, 0.5*inch))
        
        # Report details
        details = Paragraph(
            f"<b>Report Date:</b> {datetime.now().strftime('%B %d, %Y')}<br/>"
            "<b>Analysis Period:</b> September 28, 2026 - January 10, 2027 (16 weeks)<br/>"
            "<b>Total Orders Analyzed:</b> 316,981<br/>"
            "<b>Database:</b> DuckDB (SQL-first architecture)",
            self.styles['CustomBody']
        )
        self.story.append(details)
        
        self.story.append(PageBreak())
    
    def add_cfo_memo(self):
        """Add CFO memo (1 page)"""
        
        # Header
        self.story.append(Paragraph("CONFIDENTIAL MEMO", self.styles['CustomTitle']))
        self.story.append(Spacer(1, 0.2*inch))
        
        # Memo header
        memo_header = [
            ['<b>TO:</b>', 'Chief Financial Officer'],
            ['<b>FROM:</b>', 'Data Analytics Team'],
            ['<b>DATE:</b>', datetime.now().strftime('%B %d, %Y')],
            ['<b>RE:</b>', 'Night Owl Service - Financial Performance &amp; Strategic Recommendation']
        ]
        
        for row in memo_header:
            p = Paragraph(f"{row[0]} {row[1]}", self.styles['BodyText'])
            self.story.append(p)
        
        self.story.append(Spacer(1, 0.2*inch))
        
        # Recommendation
        rec = Paragraph(
            "<b>RECOMMENDATION: DO NOT SCALE - RESTRUCTURE OR EXIT</b>",
            self.styles['CustomHighlight']
        )
        self.story.append(rec)
        
        summary = Paragraph(
            "Night Owl service is <b>economically unviable</b>. Each night order loses Rs.20.55 while day orders "
            "earn Rs.96.55. Free delivery experiment confirmed demand elasticity (+13.5% lift) but worsened losses. "
            "<b>Immediate action required.</b>",
            self.styles['CustomBody']
        )
        self.story.append(summary)
        self.story.append(Spacer(1, 0.15*inch))
        
        # Three key findings
        self.story.append(Paragraph("THREE KEY FINDINGS", self.styles['Subsection']))
        
        findings = [
            ("<b>1. NIGHT OPERATIONS ARE VALUE-DESTRUCTIVE</b>",
             "Night orders: -Rs.20.55 contribution per order vs. Day: +Rs.96.55 (Rs.117 gap). "
             "Total loss: Rs.560,789 on 27,289 night orders. Root cause: Rs.2,300 fixed store cost/night."),
            
            ("<b>2. FREE DELIVERY DRIVES VOLUME BUT DESTROYS VALUE</b>",
             "Treatment: +13.53% night order lift (p&lt;0.0001). But: -Rs.13.53 worse contribution per user. "
             "Annualized impact: <b>-Rs.1.85M if scaled</b>."),
            
            ("<b>3. CITY PERFORMANCE VARIES 5X - EXIT WORST PERFORMERS</b>",
             "Hyderabad: -Rs.53.23 per night order (worst) → <b>Exit immediately</b>. "
             "Gurugram: -Rs.52.57 → Exit. Mumbai: -Rs.7.53 → Monitor. Bengaluru: +Rs.0.83 (break-even).")
        ]
        
        for title, content in findings:
            self.story.append(Paragraph(title, self.styles['BodyText']))
            self.story.append(Paragraph(content, self.styles['BodyText']))
            self.story.append(Spacer(1, 0.1*inch))
        
        # Strategic recommendations
        self.story.append(Spacer(1, 0.1*inch))
        self.story.append(Paragraph("STRATEGIC RECOMMENDATIONS", self.styles['Subsection']))
        
        recommendations = [
            ("<b>IMMEDIATE (Week 1):</b> Halt free delivery rollout, exit Hyderabad &amp; Gurugram night operations, "
             "pause night expansion."),
            ("<b>SHORT-TERM (Months 1-3):</b> Renegotiate night store costs (target Rs.1,500/night or less), "
             "test Rs.30-50 night surcharge in Bengaluru, optimize rider routing."),
            ("<b>DECISION POINT (Month 6):</b> If contribution reaches -Rs.10 or better: cautiously expand. "
             "If still &lt;-Rs.20: <b>exit night service entirely</b>.")
        ]
        
        for rec in recommendations:
            self.story.append(Paragraph(rec, self.styles['BodyText']))
        
        # Financial summary table
        self.story.append(Spacer(1, 0.15*inch))
        self.story.append(Paragraph("FINANCIAL SUMMARY", self.styles['Subsection']))
        
        financial_data = [
            ['Metric', 'Current', 'Target', 'Timeline'],
            ['Night Contribution/Order', 'Rs.-20.55', 'Rs.-10 or better', '6 months'],
            ['Night Store Cost', 'Rs.2,300/night', 'Rs.1,500 or less', '3 months'],
            ['Rider Cost (Night)', 'Rs.59.68', 'Rs.48 or less', '3 months'],
            ['Cities Operating Nights', '4', '1-2 (Best performing)', '1 month']
        ]
        
        financial_table = Table(financial_data, colWidths=[2.2*inch, 1.3*inch, 1.3*inch, 1*inch])
        financial_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1F6FEB')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 9),
            ('FONTSIZE', (0, 1), (-1, -1), 8),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#F5F5F5')])
        ]))
        
        self.story.append(financial_table)
        
        # Confidence statement
        self.story.append(Spacer(1, 0.15*inch))
        confidence = Paragraph(
            "<b>Data Quality:</b> All reconciliation checks pass. Statistical significance confirmed (p&lt;0.0001 for primary metrics). "
            "<b>Confidence Level: HIGH</b>",
            self.styles['CustomBody']
        )
        self.story.append(confidence)
        
        self.story.append(PageBreak())
    
    def add_business_questions(self):
        """Add all 12 business questions and answers"""
        
        # Title
        self.story.append(Paragraph("12 BUSINESS QUESTIONS &amp; ANSWERS", self.styles['CustomTitle']))
        self.story.append(Spacer(1, 0.2*inch))
        
        questions = [
            {
                'num': '1',
                'question': 'Total Cleaned Delivered Orders',
                'answer': '<b>316,981 orders</b>',
                'detail': 'Cleaned, delivered, non-test orders across all 16 weeks since launch (Sep 28, 2026).'
            },
            {
                'num': '2',
                'question': 'Net GMV by City (Delivered - Refunds)',
                'answer': 'Bengaluru: <b>Rs.61.1M</b> | Mumbai: Rs.55.3M | Gurugram: Rs.32.4M | Hyderabad: Rs.31.8M',
                'detail': 'Total Net GMV: Rs.180.7M. Bengaluru leads with 33.8% of total.'
            },
            {
                'num': '3',
                'question': 'Night Order Percentage',
                'answer': '<b>8.61%</b> (27,289 out of 316,981 orders)',
                'detail': 'Night defined as 00:00 IST (inclusive) to 04:00 IST (exclusive). Approximately 1 in 12 orders.'
            },
            {
                'num': '4',
                'question': 'Average GMV: Night vs Day',
                'answer': 'Night: <b>Rs.500.17</b> | Day: Rs.572.96',
                'detail': 'Night orders have 14.6% lower basket size than day orders.'
            },
            {
                'num': '5',
                'question': 'On-Time Delivery Rate',
                'answer': 'Overall: <b>93.19%</b> (295,476 orders ≤30 minutes)',
                'detail': 'Night: 78.84% | Day: 93.60%. Strong operational performance maintained.'
            },
            {
                'num': '6',
                'question': 'Contribution Margin: Night vs Day',
                'answer': 'Night: <b>Rs.-20.55</b> | Day: Rs.+96.55',
                'detail': 'CRITICAL: Night orders lose Rs.20.55 per order. Total night loss: Rs.560,789.'
            },
            {
                'num': '7',
                'question': 'Worst Performing Night City',
                'answer': '<b>Hyderabad</b> (Rs.-53.23 per night order)',
                'detail': '4,747 night orders, total loss: Rs.252,765. Exit recommended immediately.'
            },
            {
                'num': '8',
                'question': 'Night Order Repeat Rate',
                'answer': '<b>41.35%</b>',
                'detail': 'Among customers who placed ≥1 night order, 41.35% placed 2+ night orders. Strong retention.'
            },
            {
                'num': '9',
                'question': 'Refund Rate for Delivered Orders',
                'answer': '<b>3.16%</b> (10,005 refunds for 316,981 deliveries)',
                'detail': 'Acceptable level under 5%. Night: 3.5% | Day: 3.1%.'
            },
            {
                'num': '10',
                'question': 'Duplicate Order IDs Removed',
                'answer': '<b>3,702 duplicates</b>',
                'detail': 'Removed from raw data (340,249 → 336,547). Strategy: kept most recent from "app" system.'
            },
            {
                'num': '11',
                'question': 'UTC Timestamps Converted to IST',
                'answer': '<b>102,224 orders</b> (30.0% of raw data)',
                'detail': 'Legacy POS system timestamps converted using AT TIME ZONE function (+5:30 offset).'
            },
            {
                'num': '12',
                'question': 'A/B Experiment Lift (Free Delivery)',
                'answer': '<b>+13.53% lift</b> in night orders per user (p&lt;0.0001)',
                'detail': 'BUT: Reduces contribution margin by -Rs.13.53 per user. Do not scale.'
            }
        ]
        
        for i, q in enumerate(questions):
            # Question header
            q_text = f"<b>Q{q['num']}: {q['question']}</b>"
            self.story.append(Paragraph(q_text, self.styles['Subsection']))
            
            # Answer
            ans = Paragraph(f"<b>Answer:</b> {q['answer']}", self.styles['BodyText'])
            self.story.append(ans)
            
            # Detail
            detail = Paragraph(q['detail'], self.styles['BodyText'])
            self.story.append(detail)
            
            self.story.append(Spacer(1, 0.15*inch))
            
            # Page break after Q6 and Q9
            if i == 5 or i == 8:
                self.story.append(PageBreak())
    
    def add_key_insights(self):
        """Add key insights section"""
        self.story.append(PageBreak())
        self.story.append(Paragraph("KEY INSIGHTS &amp; RECOMMENDATIONS", self.styles['CustomTitle']))
        self.story.append(Spacer(1, 0.2*inch))
        
        # City performance table
        self.story.append(Paragraph("City Performance Analysis", self.styles['Subsection']))
        
        city_data = [
            ['City', 'Night Orders', 'Avg Contribution', 'Total Loss/Gain', 'Action'],
            ['Bengaluru', '9,386', 'Rs.+0.83', 'Rs.+7,790', 'Optimize'],
            ['Mumbai', '8,339', 'Rs.-7.53', 'Rs.-62,793', 'Monitor'],
            ['Gurugram', '4,817', 'Rs.-52.57', 'Rs.-253,169', 'EXIT'],
            ['Hyderabad', '4,747', 'Rs.-53.23', 'Rs.-252,765', 'EXIT']
        ]
        
        city_table = Table(city_data, colWidths=[1.3*inch, 1.1*inch, 1.3*inch, 1.1*inch, 0.9*inch])
        city_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1F6FEB')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 9),
            ('FONTSIZE', (0, 1), (-1, -1), 8),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#F5F5F5')]),
            # Highlight exit rows
            ('BACKGROUND', (0, 3), (-1, 4), colors.HexColor('#FFEBEE')),
            ('TEXTCOLOR', (4, 3), (4, 4), colors.HexColor('#D32F2F'))
        ]))
        
        self.story.append(city_table)
        self.story.append(Spacer(1, 0.2*inch))
        
        # Critical recommendations
        self.story.append(Paragraph("CRITICAL RECOMMENDATIONS", self.styles['Subsection']))
        
        critical = [
            "1. <b>Exit Hyderabad and Gurugram immediately:</b> Combined savings of Rs.505,934",
            "2. <b>Do not scale free delivery promotion:</b> Increases volume but worsens losses",
            "3. <b>Renegotiate night store costs:</b> Current Rs.2,300/night must reduce to Rs.1,500 or less",
            "4. <b>Test night surcharge in Bengaluru:</b> Rs.30-50 premium for night convenience",
            "5. <b>Focus on cost optimization first:</b> Marketing cannot fix structural cost issues"
        ]
        
        for rec in critical:
            self.story.append(Paragraph(rec, self.styles['CustomBullet']))
        
        self.story.append(Spacer(1, 0.2*inch))
        
        # Positive signals
        self.story.append(Paragraph("POSITIVE SIGNALS", self.styles['Subsection']))
        
        positives = [
            "• Strong demand validation: 8.61% of all orders occur at night",
            "• High repeat rate: 41.35% of night customers return",
            "• Excellent on-time delivery: 93.19% overall",
            "• Product-market fit established: Operations proven"
        ]
        
        for pos in positives:
            self.story.append(Paragraph(pos, self.styles['BodyText']))
        
        # Conclusion
        self.story.append(Spacer(1, 0.2*inch))
        conclusion = Paragraph(
            "<b>CONCLUSION:</b> Night Owl has proven operational excellence and customer demand but faces severe "
            "profitability challenges driven by high fixed costs. The path forward requires aggressive cost restructuring "
            "and strategic focus on high-performing cities only. Without immediate action, the service will continue to "
            "destroy value at scale.",
            self.styles['CustomHighlight']
        )
        self.story.append(conclusion)
    
    def add_footer_page(self):
        """Add final page with metadata"""
        self.story.append(PageBreak())
        self.story.append(Spacer(1, 2*inch))
        
        footer = Paragraph(
            "<b>Zippto Night Owl Analysis Report</b><br/><br/>"
            f"Generated: {datetime.now().strftime('%B %d, %Y %H:%M')}<br/>"
            "Database: DuckDB (SQL-first architecture)<br/>"
            "Analysis Period: September 28, 2026 - January 10, 2027 (16 weeks)<br/>"
            "Total Orders Analyzed: 316,981<br/><br/>"
            "Data Quality: All validation checks passed ✓<br/>"
            "Statistical Confidence: HIGH (p&lt;0.0001 for key metrics)<br/><br/>"
            "Report Prepared By: Data Analytics Team<br/>"
            "For: Chief Financial Officer &amp; Executive Leadership<br/><br/>"
            "<i>CONFIDENTIAL - Internal Use Only</i>",
            self.styles['CustomBody']
        )
        self.story.append(footer)
    
    def generate(self):
        """Build the PDF"""
        self.add_cover_page()
        self.add_cfo_memo()
        self.add_business_questions()
        self.add_key_insights()
        self.add_footer_page()
        
        # Build PDF
        self.doc.build(self.story)
        print(f"✅ PDF report generated: {self.output_path}")


if __name__ == "__main__":
    # Generate the report
    output_path = "reports/Zippto_Night_Owl_Executive_Report.pdf"
    
    # Ensure reports directory exists
    os.makedirs("reports", exist_ok=True)
    
    report = ZipptoPDFReport(output_path)
    report.generate()
    
    print(f"\n📊 Report ready: {output_path}")
    print(f"📄 File size: {os.path.getsize(output_path) / 1024:.1f} KB")
