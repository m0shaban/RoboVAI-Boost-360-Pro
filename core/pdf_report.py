"""
PDF Report Generator - RoboVAI
Export AI diagnostics report as a professional PDF file.
"""
from fpdf import FPDF
from pathlib import Path
from datetime import datetime
import os


class RoboVAIPDF(FPDF):
    def header(self):
        self.set_font('Helvetica', 'B', 14)
        self.cell(0, 10, 'RoboVAI System Health Report', border=False, ln=True, align='C')
        self.set_font('Helvetica', '', 9)
        self.cell(0, 6, f'Generated: {datetime.now().strftime("%Y-%m-%d %H:%M")}', ln=True, align='C')
        self.ln(5)
        self.line(10, self.get_y(), self.w - 10, self.get_y())
        self.ln(5)

    def footer(self):
        self.set_y(-15)
        self.set_font('Helvetica', 'I', 8)
        self.cell(0, 10, f'RoboVAI.tech | @robovainova_bot | Page {self.page_no()}', align='C')


def export_pdf(info, score, findings, output_path=None):
    """Generate a PDF report from AI diagnostics data."""
    
    if output_path is None:
        docs = Path.home() / "Documents" / "RoboVAI_Reports"
        docs.mkdir(parents=True, exist_ok=True)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_path = docs / f"health_report_{timestamp}.pdf"
    
    pdf = RoboVAIPDF()
    pdf.set_auto_page_break(auto=True, margin=20)
    pdf.add_page()
    
    # --- Score Section ---
    pdf.set_font('Helvetica', 'B', 36)
    
    if score >= 90:
        grade = "EXCELLENT"
        r, g, b = 46, 204, 113
    elif score >= 70:
        grade = "GOOD"
        r, g, b = 243, 156, 18
    elif score >= 50:
        grade = "AVERAGE"
        r, g, b = 230, 126, 34
    else:
        grade = "POOR"
        r, g, b = 231, 76, 60
    
    pdf.set_text_color(r, g, b)
    pdf.cell(0, 20, f'{score}/100', ln=True, align='C')
    pdf.set_font('Helvetica', 'B', 16)
    pdf.cell(0, 10, grade, ln=True, align='C')
    pdf.set_text_color(0, 0, 0)
    pdf.ln(10)
    
    # --- System Info ---
    pdf.set_font('Helvetica', 'B', 14)
    pdf.set_fill_color(52, 73, 94)
    pdf.set_text_color(255, 255, 255)
    pdf.cell(0, 10, '  System Information', fill=True, ln=True)
    pdf.set_text_color(0, 0, 0)
    pdf.ln(3)
    
    pdf.set_font('Helvetica', '', 11)
    sys_items = [
        ('OS', f"{info.get('os', '')} {info.get('os_release', '')} ({info.get('architecture', '')})"),
        ('CPU', info.get('cpu_name', 'N/A')),
        ('Cores', f"{info.get('cpu_cores_physical', '?')} Physical / {info.get('cpu_cores_logical', '?')} Logical"),
        ('CPU Usage', f"{info.get('cpu_usage_percent', 0)}%"),
        ('RAM', f"{info.get('ram_percent', 0)}% used ({_fmt(info.get('ram_used', 0))} / {_fmt(info.get('ram_total', 0))})"),
        ('Uptime', f"{info.get('uptime_hours', 0):.0f} hours"),
        ('Processes', str(info.get('process_count', 0))),
    ]
    
    for label, value in sys_items:
        pdf.set_font('Helvetica', 'B', 10)
        pdf.cell(45, 7, f'  {label}:', border=0)
        pdf.set_font('Helvetica', '', 10)
        pdf.cell(0, 7, value, ln=True)
    
    pdf.ln(5)
    
    # --- Drives ---
    pdf.set_font('Helvetica', 'B', 14)
    pdf.set_fill_color(52, 73, 94)
    pdf.set_text_color(255, 255, 255)
    pdf.cell(0, 10, '  Disk Usage', fill=True, ln=True)
    pdf.set_text_color(0, 0, 0)
    pdf.ln(3)
    
    pdf.set_font('Helvetica', '', 10)
    for d in info.get('drives', []):
        pct = d['percent_used']
        pdf.set_font('Helvetica', 'B', 10)
        pdf.cell(20, 7, f"  {d['letter']}")
        
        # Draw bar
        bar_x = pdf.get_x()
        bar_y = pdf.get_y() + 1
        bar_w = 80
        bar_h = 5
        
        # Background
        pdf.set_fill_color(200, 200, 200)
        pdf.rect(bar_x, bar_y, bar_w, bar_h, 'F')
        
        # Fill
        if pct > 90:
            pdf.set_fill_color(231, 76, 60)
        elif pct > 75:
            pdf.set_fill_color(243, 156, 18)
        else:
            pdf.set_fill_color(46, 204, 113)
        pdf.rect(bar_x, bar_y, bar_w * (pct / 100), bar_h, 'F')
        
        pdf.set_x(bar_x + bar_w + 5)
        pdf.set_font('Helvetica', '', 10)
        pdf.cell(0, 7, f"{pct}% used | Free: {_fmt(d['free'])}", ln=True)
    
    pdf.ln(5)
    
    # --- Findings ---
    pdf.set_font('Helvetica', 'B', 14)
    pdf.set_fill_color(52, 73, 94)
    pdf.set_text_color(255, 255, 255)
    pdf.cell(0, 10, '  Diagnostics & Recommendations', fill=True, ln=True)
    pdf.set_text_color(0, 0, 0)
    pdf.ln(3)
    
    sev_colors = {
        'critical': (231, 76, 60),
        'warning': (243, 156, 18),
        'info': (52, 152, 219),
        'good': (46, 204, 113)
    }
    sev_labels = {
        'critical': 'CRITICAL',
        'warning': 'WARNING',
        'info': 'INFO',
        'good': 'OK'
    }
    
    for sev, title, detail, rec in findings:
        r, g, b = sev_colors.get(sev, (150, 150, 150))
        
        pdf.set_font('Helvetica', 'B', 10)
        pdf.set_text_color(r, g, b)
        pdf.cell(25, 6, f"  [{sev_labels.get(sev, '?')}]")
        pdf.set_text_color(0, 0, 0)
        pdf.cell(0, 6, title, ln=True)
        
        pdf.set_font('Helvetica', '', 9)
        pdf.set_text_color(100, 100, 100)
        pdf.cell(0, 5, f"      {detail}", ln=True)
        
        if rec:
            pdf.set_text_color(52, 73, 94)
            pdf.set_font('Helvetica', 'I', 9)
            pdf.cell(0, 5, f"      Tip: {rec}", ln=True)
        
        pdf.set_text_color(0, 0, 0)
        pdf.ln(2)
    
    # --- Save ---
    pdf.output(str(output_path))
    return str(output_path)


def _fmt(size_bytes):
    """Quick size formatter."""
    if size_bytes >= 1024**3: return f"{size_bytes / (1024**3):.1f} GB"
    if size_bytes >= 1024**2: return f"{size_bytes / (1024**2):.1f} MB"
    if size_bytes >= 1024: return f"{size_bytes / 1024:.1f} KB"
    return f"{size_bytes} B"
