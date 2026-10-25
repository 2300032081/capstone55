#!/usr/bin/env python3
"""
Extract text from ROBO-28 plan documents (DOCX and PDF).

Extracts both paragraphs and tables from the Word document,
and all text from the PDF.

Outputs to:
- docs/00_requirements/source_plan_docx.txt
- docs/00_requirements/source_plan_pdf.txt
"""

import sys
from pathlib import Path
from docx import Document
from pypdf import PdfReader


def extract_docx(docx_path, output_path):
    """Extract text from DOCX including paragraphs and tables"""
    print(f"Extracting DOCX: {docx_path}")
    
    doc = Document(docx_path)
    
    with open(output_path, 'w', encoding='utf-8') as f:
        # Extract paragraphs
        for para in doc.paragraphs:
            text = para.text.strip()
            if text:
                f.write(text + '\n')
        
        # Extract tables
        for table_idx, table in enumerate(doc.tables):
            f.write(f'\n[TABLE {table_idx + 1}]\n')
            for row in table.rows:
                row_text = ' | '.join(cell.text.strip() for cell in row.cells)
                f.write(row_text + '\n')
            f.write('[END TABLE]\n\n')
    
    # Get character count
    with open(output_path, 'r', encoding='utf-8') as f:
        content = f.read()
        char_count = len(content)
    
    print(f"  → Extracted {char_count} characters")
    print(f"  → Saved to: {output_path}")
    
    return content, char_count


def extract_pdf(pdf_path, output_path):
    """Extract text from PDF"""
    print(f"Extracting PDF: {pdf_path}")
    
    reader = PdfReader(pdf_path)
    
    with open(output_path, 'w', encoding='utf-8') as f:
        for page_num, page in enumerate(reader.pages, 1):
            text = page.extract_text()
            f.write(f'[PAGE {page_num}]\n')
            f.write(text)
            f.write('\n\n')
    
    # Get character count
    with open(output_path, 'r', encoding='utf-8') as f:
        content = f.read()
        char_count = len(content)
    
    print(f"  → Extracted {char_count} characters from {len(reader.pages)} pages")
    print(f"  → Saved to: {output_path}")
    
    return content, char_count


def main():
    """Main extraction function"""
    print("=" * 60)
    print("ROBO-28 Plan Text Extraction")
    print("=" * 60)
    
    # Paths
    project_root = Path(__file__).parent.parent
    docx_path = project_root / "ROBO-28_Actual_Project_Plan.docx"
    pdf_path = project_root / "ROBO-28_Project_Plan.md.pdf"
    output_dir = project_root / "docs" / "00_requirements"
    
    docx_output = output_dir / "source_plan_docx.txt"
    pdf_output = output_dir / "source_plan_pdf.txt"
    
    # Extract DOCX
    print()
    docx_content, docx_chars = extract_docx(docx_path, docx_output)
    
    # Extract PDF
    print()
    pdf_content, pdf_chars = extract_pdf(pdf_path, pdf_output)
    
    # Summary
    print()
    print("=" * 60)
    print("Extraction Complete")
    print("=" * 60)
    print(f"DOCX: {docx_chars} characters")
    print(f"PDF:  {pdf_chars} characters")
    print()
    
    # Show first 40 lines of each
    print("=" * 60)
    print("First 40 lines of DOCX extraction:")
    print("=" * 60)
    docx_lines = docx_content.split('\n')
    for i, line in enumerate(docx_lines[:40], 1):
        print(f"{i:3d}: {line}")
    
    print()
    print("=" * 60)
    print("First 40 lines of PDF extraction:")
    print("=" * 60)
    pdf_lines = pdf_content.split('\n')
    for i, line in enumerate(pdf_lines[:40], 1):
        print(f"{i:3d}: {line}")
    
    return 0


if __name__ == "__main__":
    sys.exit(main())
