"""
Utility functions for Enterprise Valuation Model
"""

import pytesseract
from pdf2image import convert_from_path
import pandas as pd
import re
from io import BytesIO
import platform
import os

# ============================================
# WINDOWS-SPECIFIC CONFIGURATION
# ============================================
POPPLER_PATH = None
TESSERACT_PATH = None

if platform.system() == "Windows":
    # Tesseract OCR path
    TESSERACT_PATH = r'C:\Program Files\Tesseract-OCR\tesseract.exe'
    pytesseract.pytesseract.tesseract_cmd = TESSERACT_PATH
    
    # Poppler path
    POPPLER_PATH = r'C:\Program Files\poppler-25.12.0\Library\bin'

# ============================================
# EXTRACTION FUNCTIONS
# ============================================

def extract_text_from_pdf(pdf_path):
    """Extract text from PDF using OCR"""
    try:
        # Pass poppler_path directly to convert_from_path
        if POPPLER_PATH and os.path.exists(POPPLER_PATH):
            pages = convert_from_path(pdf_path, dpi=300, poppler_path=POPPLER_PATH)
        else:
            # Try without specifying path (if poppler is in system PATH)
            pages = convert_from_path(pdf_path, dpi=300)
        
        text = ""
        for page in pages:
            text += pytesseract.image_to_string(page)
        return text
    except Exception as e:
        raise Exception(f"OCR Error: {str(e)}")

def parse_financials(text):
    """Parse financial metrics from extracted text"""
    patterns = {
        "Revenue": r"Revenue\s+([\d,]+)",
        "EBITDA": r"EBITDA\s+([\d,]+)",
        "Net Income": r"Net\s+Income\s+([\d,]+)",
        "Total Assets": r"Total\s+Assets\s+([\d,]+)",
        "Debt": r"Total\s+Debt\s+([\d,]+)",
        "Equity": r"Total\s+Equity\s+([\d,]+)"
    }
    
    data = {}
    for key, pattern in patterns.items():
        match = re.search(pattern, text, re.IGNORECASE)
        data[key] = float(match.group(1).replace(",", "")) if match else 0.0
    
    return data

def classify_industry(text):
    """Classify industry based on keywords"""
    text_lower = text.lower()
    
    if "interest income" in text_lower or "loan" in text_lower:
        return "Banking"
    elif "inventory" in text_lower or "manufacturing" in text_lower:
        return "Manufacturing"
    else:
        return "Corporate"

def valuation_strategy(industry):
    """Return appropriate valuation methods for industry"""
    if industry == "Banking":
        return ["DDM", "P/B"]
    else:
        return ["DCF", "EV/EBITDA"]

def build_assumptions():
    """Default valuation assumptions"""
    return {
        "Risk Free Rate": 0.12,
        "Market Risk Premium": 0.08,
        "Beta": 1.1,
        "Cost of Debt": 0.14,
        "Tax Rate": 0.29,
        "Terminal Growth": 0.03,
        "Revenue Growth": 0.06,
        "EBITDA Margin": 0.25
    }

def calculate_wacc(assumptions, debt, equity):
    """Calculate Weighted Average Cost of Capital"""
    if debt + equity == 0:
        debt, equity = 0.4, 0.6
    
    ke = assumptions["Risk Free Rate"] + assumptions["Beta"] * assumptions["Market Risk Premium"]
    kd = assumptions["Cost of Debt"]
    
    wd = debt / (debt + equity)
    we = equity / (debt + equity)
    
    wacc = we * ke + wd * kd * (1 - assumptions["Tax Rate"])
    return round(wacc, 4)

def confidence_score(financials):
    """Calculate confidence score based on data completeness"""
    score = 100
    for value in financials.values():
        if value == 0:
            score -= 10
    return max(score, 60)

def generate_excel(financials, industry, methods, assumptions, wacc, confidence):
    """Generate Excel file and return as BytesIO buffer"""
    buffer = BytesIO()
    
    with pd.ExcelWriter(buffer, engine='openpyxl') as writer:
        # Sheet 1: Historical Financials
        fin_df = pd.DataFrame(financials.items(), columns=["Metric", "Value"])
        fin_df.to_excel(writer, sheet_name="Historical_Financials", index=False)
        
        # Sheet 2: Assumptions
        assumptions_df = pd.DataFrame(assumptions.items(), columns=["Assumption", "Value"])
        assumptions_df.to_excel(writer, sheet_name="Assumptions", index=False)
        
        # Sheet 3: Forecast Template
        forecast_df = pd.DataFrame({
            "Year": ["Y1", "Y2", "Y3", "Y4", "Y5"],
            "Revenue": ["=Historical_Financials!B2*(1+Assumptions!B7)", "", "", "", ""],
            "EBITDA": ["=B2*Assumptions!B8", "", "", "", ""]
        })
        forecast_df.to_excel(writer, sheet_name="Forecast", index=False)
        
        # Sheet 4: Summary
        summary_df = pd.DataFrame({
            "Item": ["Industry", "Valuation Methods", "WACC", "Confidence Score"],
            "Value": [industry, ", ".join(methods), wacc, confidence]
        })
        summary_df.to_excel(writer, sheet_name="Summary", index=False)
    
    buffer.seek(0)
    return buffer
