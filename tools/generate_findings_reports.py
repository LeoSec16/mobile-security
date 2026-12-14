#!/usr/bin/env python3
"""
Generate PDF, Excel, CSV, and Markdown reports from a structured findings JSON file.

Intended for mobile-security assessments. The input JSON should be a list of objects
with keys: id, title, severity, category, mastg, impacted_paths (list), evidence,
recommendation.

Dependencies:
    pip install openpyxl fpdf2

Usage:
    python generate_findings_reports.py findings.json --out-dir ./reports
"""

import argparse
import csv
import json
import pathlib
from datetime import datetime, timezone

try:
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill, Alignment
except ImportError as e:
    raise SystemExit("openpyxl is required: pip install openpyxl") from e

try:
    from fpdf import FPDF
except ImportError as e:
    raise SystemExit("fpdf2 is required: pip install fpdf2") from e


SEVERITY_ORDER = {'Critical': 0, 'High': 1, 'Medium': 2, 'Low-Medium': 3, 'Low': 4, 'Info': 5, 'Good Practice': 6}
SEVERITY_COLORS = {
    'Critical': 'FF0000',
    'High': 'FFCCCC',
    'Medium': 'FFE699',
    'Low-Medium': 'FFFFCC',
    'Low': 'E2F0D9',
    'Info': 'D9E1F2',
    'Good Practice': 'D9E1F2',
}


def generate_markdown(findings, out_path, target_info=None):
    md = []
    md.append('# Mobile Security Assessment Findings Report')
    md.append('')
    if target_info:
        md.append(f'**Target:** {target_info}  ')
    md.append(f'**Generated:** {datetime.now(timezone.utc).isoformat()} UTC  ')
    md.append('')
    md.append('## Findings')
    md.append('')

    for item in sorted(findings, key=lambda x: (SEVERITY_ORDER.get(x.get('severity', 'Info'), 99), x.get('id', ''))):
        md.append(f"### {item.get('id', 'F?')}: {item.get('title', '')}")
        md.append(f"**Severity:** {item.get('severity', '')} | **Category:** {item.get('category', '')} | **MASTG:** {item.get('mastg', '')}")
        md.append('')
        md.append('**Impacted paths:**')
        for p in item.get('impacted_paths', []):
            md.append(f'- `{p}`')
        md.append('')
        md.append(f"**Evidence:** {item.get('evidence', '')}")
        md.append('')
        md.append(f"**Recommendation:** {item.get('recommendation', '')}")
        md.append('')

    out_path.write_text('\n'.join(md), encoding='utf-8')


def generate_csv(findings, out_path):
    headers = ['ID', 'Title', 'Severity', 'Category', 'MASTG', 'Impacted Paths', 'Evidence', 'Recommendation']
    with out_path.open('w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(headers)
        for item in findings:
            writer.writerow([
                item.get('id', ''),
                item.get('title', ''),
                item.get('severity', ''),
                item.get('category', ''),
                item.get('mastg', ''),
                '; '.join(item.get('impacted_paths', [])),
                item.get('evidence', ''),
                item.get('recommendation', ''),
            ])


def generate_excel(findings, out_path):
    wb = Workbook()
    ws = wb.active
    ws.title = 'Findings'
    headers = ['ID', 'Title', 'Severity', 'Category', 'MASTG', 'Impacted Paths', 'Evidence', 'Recommendation']
    ws.append(headers)
    for h in ws[1]:
        h.font = Font(bold=True, color='FFFFFF')
        h.fill = PatternFill('solid', fgColor='366092')
        h.alignment = Alignment(horizontal='center', vertical='center', wrap_text=True)

    for item in sorted(findings, key=lambda x: (SEVERITY_ORDER.get(x.get('severity', 'Info'), 99), x.get('id', ''))):
        ws.append([
            item.get('id', ''),
            item.get('title', ''),
            item.get('severity', ''),
            item.get('category', ''),
            item.get('mastg', ''),
            '\n'.join(item.get('impacted_paths', [])),
            item.get('evidence', ''),
            item.get('recommendation', ''),
        ])

    for row in ws.iter_rows(min_row=2):
        sev = row[2].value
        color = SEVERITY_COLORS.get(sev, 'FFFFFF')
        for cell in row:
            cell.fill = PatternFill('solid', fgColor=color)
            cell.alignment = Alignment(vertical='top', wrap_text=True)

    ws.column_dimensions['A'].width = 8
    ws.column_dimensions['B'].width = 35
    ws.column_dimensions['C'].width = 12
    ws.column_dimensions['D'].width = 18
    ws.column_dimensions['E'].width = 22
    ws.column_dimensions['F'].width = 40
    ws.column_dimensions['G'].width = 60
    ws.column_dimensions['H'].width = 50
    wb.save(out_path)


def _sanitize_for_pdf(text: str) -> str:
    """Replace characters outside latin-1 with ASCII equivalents so fpdf2 can render them."""
    if not isinstance(text, str):
        text = str(text)
    # Common unicode punctuation to ascii
    replacements = {
        '\u2013': '-',   # en dash
        '\u2014': '-',   # em dash
        '\u2018': "'",  # left single quote
        '\u2019': "'",  # right single quote
        '\u201c': '"',  # left double quote
        '\u201d': '"',  # right double quote
        '\u2026': '...', # ellipsis
        '\u00a0': ' ',   # non-breaking space
        '\u00ad': '',    # soft hyphen
    }
    for src, dst in replacements.items():
        text = text.replace(src, dst)
    # Drop any remaining non-latin-1 characters
    return text.encode('latin-1', errors='replace').decode('latin-1')


def generate_pdf(findings, out_path, target_info=None):
    W = 190

    class PDF(FPDF):
        def header(self):
            self.set_font('Helvetica', 'B', 12)
            self.cell(0, 10, 'Mobile Security Assessment Findings Report', 0, new_x='LMARGIN', new_y='NEXT', align='C')
            self.ln(2)

        def footer(self):
            self.set_y(-15)
            self.set_font('Helvetica', 'I', 8)
            self.cell(0, 10, f'Page {self.page_no()}', 0, align='C')

    pdf = PDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()
    pdf.set_margins(10, 10, 10)
    pdf.set_font('Helvetica', '', 10)

    header_text = 'Static-only / OWASP MASTG-aligned'
    if target_info:
        header_text = f"Target: {target_info}\n{header_text}"
    pdf.multi_cell(W, 5, _sanitize_for_pdf(header_text))
    pdf.ln(5)

    for item in sorted(findings, key=lambda x: (SEVERITY_ORDER.get(x.get('severity', 'Info'), 99), x.get('id', ''))):
        pdf.set_font('Helvetica', 'B', 11)
        pdf.multi_cell(W, 6, _sanitize_for_pdf(f"{item.get('id', 'F?')}: {item.get('title', '')} [{item.get('severity', '')}]"))
        pdf.set_font('Helvetica', '', 9)
        pdf.multi_cell(W, 5, _sanitize_for_pdf(f"Category: {item.get('category', '')} | MASTG: {item.get('mastg', '')}"))
        pdf.set_font('Helvetica', 'B', 9)
        pdf.cell(W, 5, 'Impacted paths:', new_x='LMARGIN', new_y='NEXT')
        pdf.set_font('Helvetica', '', 9)
        for p in item.get('impacted_paths', []):
            pdf.multi_cell(W, 4, _sanitize_for_pdf(f'- {p}'))
        pdf.set_font('Helvetica', 'B', 9)
        pdf.cell(W, 5, 'Evidence:', new_x='LMARGIN', new_y='NEXT')
        pdf.set_font('Helvetica', '', 9)
        pdf.multi_cell(W, 4, _sanitize_for_pdf(item.get('evidence', '')))
        pdf.set_font('Helvetica', 'B', 9)
        pdf.cell(W, 5, 'Recommendation:', new_x='LMARGIN', new_y='NEXT')
        pdf.set_font('Helvetica', '', 9)
        pdf.multi_cell(W, 4, _sanitize_for_pdf(item.get('recommendation', '')))
        pdf.ln(3)

    pdf.output(out_path)


def main():
    parser = argparse.ArgumentParser(description='Generate mobile-security findings reports')
    parser.add_argument('findings', help='Path to findings JSON file')
    parser.add_argument('--out-dir', '-o', default='.', help='Output directory for reports')
    parser.add_argument('--target', '-t', default=None, help='Target description for report headers')
    parser.add_argument('--prefix', '-p', default='findings', help='Filename prefix for generated reports')
    args = parser.parse_args()

    findings_path = pathlib.Path(args.findings).resolve()
    out_dir = pathlib.Path(args.out_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    findings = json.loads(findings_path.read_text(encoding='utf-8'))

    generate_markdown(findings, out_dir / f'{args.prefix}_report.md', target_info=args.target)
    generate_csv(findings, out_dir / f'{args.prefix}.csv')
    generate_excel(findings, out_dir / f'{args.prefix}.xlsx')
    generate_pdf(findings, out_dir / f'{args.prefix}.pdf', target_info=args.target)

    print('Reports generated in', out_dir)
    for ext in ['_report.md', '.csv', '.xlsx', '.pdf']:
        f = out_dir / f'{args.prefix}{ext}'
        print(f' - {f.name} ({f.stat().st_size} bytes)')


if __name__ == '__main__':
    main()
