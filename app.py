"""
Enterprise Valuation Model - Streamlit App
Automated financial analysis and valuation from PDF statements
"""

import streamlit as st
import pandas as pd
import pytesseract
from pdf2image import convert_from_path
import re
import tempfile
import os
from io import BytesIO
from utils import (
    extract_text_from_pdf,
    parse_financials,
    classify_industry,
    valuation_strategy,
    build_assumptions,
    calculate_wacc,
    confidence_score,
    generate_excel
)

# Page Configuration
st.set_page_config(
    page_title="Enterprise Valuation Model",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        color: #1f77b4;
        text-align: center;
        margin-bottom: 2rem;
    }
    .metric-card {
        background-color: #f0f2f6;
        padding: 1rem;
        border-radius: 0.5rem;
        border-left: 4px solid #1f77b4;
        margin: 0.5rem 0;
    }
    .stDownloadButton button {
        background-color: #1f77b4;
        color: white;
        font-weight: bold;
    }
</style>
""", unsafe_allow_html=True)

def main():
    # Header
    st.markdown('<h1 class="main-header">📊 Enterprise Valuation Model</h1>', unsafe_allow_html=True)
    
    st.markdown("""
    Upload a financial statement PDF to automatically extract financials, 
    classify industry, calculate WACC, and generate a comprehensive Excel valuation model.
    """)
    
    # Sidebar
    with st.sidebar:
        st.header("⚙️ Configuration")
        
        # Manual Override Options
        st.subheader("Assumptions Override")
        override = st.checkbox("Override Default Assumptions")
        
        custom_assumptions = {}
        if override:
            custom_assumptions = {
                "Risk Free Rate": st.slider("Risk Free Rate", 0.0, 0.20, 0.12, 0.01),
                "Market Risk Premium": st.slider("Market Risk Premium", 0.0, 0.15, 0.08, 0.01),
                "Beta": st.slider("Beta", 0.5, 2.0, 1.1, 0.1),
                "Cost of Debt": st.slider("Cost of Debt", 0.0, 0.25, 0.14, 0.01),
                "Tax Rate": st.slider("Tax Rate", 0.0, 0.50, 0.29, 0.01),
                "Terminal Growth": st.slider("Terminal Growth", 0.0, 0.10, 0.03, 0.01),
                "Revenue Growth": st.slider("Revenue Growth", 0.0, 0.20, 0.06, 0.01),
                "EBITDA Margin": st.slider("EBITDA Margin", 0.0, 0.50, 0.25, 0.01)
            }
        
        st.markdown("---")
        st.markdown("### 📋 About")
        st.info("""
        This tool uses OCR to extract financial data from PDFs 
        and generates industry-specific valuation models with:
        - Automatic industry classification
        - WACC calculation
        - 5-year forecasts
        - Multiple valuation methods
        """)
    
    # Main Content
    tab1, tab2, tab3 = st.tabs(["📤 Upload & Process", "📊 Results", "ℹ️ Help"])
    
    with tab1:
        # File Upload
        uploaded_file = st.file_uploader(
            "Upload Financial Statement PDF",
            type=['pdf'],
            help="Upload a PDF containing financial statements (Balance Sheet, Income Statement, etc.)"
        )
        
        if uploaded_file:
            # Progress tracking
            progress_bar = st.progress(0)
            status_text = st.empty()
            
            try:
                # Save uploaded file temporarily
                with tempfile.NamedTemporaryFile(delete=False, suffix='.pdf') as tmp_file:
                    tmp_file.write(uploaded_file.read())
                    tmp_path = tmp_file.name
                
                # Step 1: OCR
                status_text.text("📄 Performing OCR on PDF...")
                progress_bar.progress(20)
                text = extract_text_from_pdf(tmp_path)
                
                st.session_state['extracted_text'] = text
                
                # Step 2: Parse Financials
                status_text.text("📊 Parsing financial data...")
                progress_bar.progress(40)
                financials = parse_financials(text)
                
                st.session_state['financials'] = financials
                
                # Step 3: Industry Classification
                status_text.text("🏭 Classifying industry...")
                progress_bar.progress(60)
                industry = classify_industry(text)
                
                st.session_state['industry'] = industry
                
                # Step 4: Valuation Logic
                status_text.text("📈 Calculating valuation metrics...")
                progress_bar.progress(80)
                methods = valuation_strategy(industry)
                
                # Use custom assumptions if provided
                assumptions = custom_assumptions if override else build_assumptions()
                
                wacc = calculate_wacc(assumptions, financials["Debt"], financials["Equity"])
                confidence = confidence_score(financials)
                
                st.session_state['methods'] = methods
                st.session_state['assumptions'] = assumptions
                st.session_state['wacc'] = wacc
                st.session_state['confidence'] = confidence
                
                # Step 5: Generate Excel
                status_text.text("📁 Generating Excel model...")
                progress_bar.progress(100)
                
                excel_buffer = generate_excel(financials, industry, methods, assumptions, wacc, confidence)
                st.session_state['excel_file'] = excel_buffer
                
                status_text.text("✅ Processing complete!")
                st.success("✅ Financial statement processed successfully!")
                
                # Cleanup
                os.unlink(tmp_path)
                
            except Exception as e:
                st.error(f"❌ Error processing PDF: {str(e)}")
                st.exception(e)
    
    with tab2:
        if 'financials' in st.session_state:
            st.header("📊 Valuation Results")
            
            # Metrics Row
            col1, col2, col3, col4 = st.columns(4)
            
            with col1:
                st.metric("Industry", st.session_state['industry'])
            
            with col2:
                st.metric("WACC", f"{st.session_state['wacc']:.2%}")
            
            with col3:
                st.metric("Confidence Score", f"{st.session_state['confidence']}%")
            
            with col4:
                st.metric("Valuation Methods", len(st.session_state['methods']))
            
            st.markdown("---")
            
            # Financial Summary
            col1, col2 = st.columns(2)
            
            with col1:
                st.subheader("💰 Historical Financials")
                fin_df = pd.DataFrame(
                    st.session_state['financials'].items(),
                    columns=['Metric', 'Value']
                )
                fin_df['Value'] = fin_df['Value'].apply(lambda x: f"${x:,.0f}")
                st.dataframe(fin_df, use_container_width=True, hide_index=True)
            
            with col2:
                st.subheader("⚙️ Valuation Assumptions")
                assumptions_df = pd.DataFrame(
                    st.session_state['assumptions'].items(),
                    columns=['Assumption', 'Value']
                )
                assumptions_df['Value'] = assumptions_df['Value'].apply(
                    lambda x: f"{x:.2%}" if x < 1 else f"{x:.2f}"
                )
                st.dataframe(assumptions_df, use_container_width=True, hide_index=True)
            
            st.markdown("---")
            
            # Valuation Methods
            st.subheader("📈 Recommended Valuation Methods")
            methods_str = ", ".join(st.session_state['methods'])
            st.info(f"**{methods_str}**")
            
            # Download Button
            st.markdown("---")
            st.subheader("⬇️ Download Valuation Model")
            
            st.download_button(
                label="📥 Download Excel Model",
                data=st.session_state['excel_file'],
                file_name="Enterprise_Valuation_Model.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            )
            
            # OCR Text Preview
            with st.expander("📝 View Extracted Text (OCR Output)"):
                st.text_area(
                    "Extracted Text",
                    st.session_state['extracted_text'],
                    height=300
                )
        
        else:
            st.info("👆 Please upload a PDF in the 'Upload & Process' tab first.")
    
    with tab3:
        st.header("ℹ️ How to Use")
        
        st.markdown("""
        ### 📖 Step-by-Step Guide
        
        1. **Upload PDF**: Go to the "Upload & Process" tab and upload a financial statement PDF
        2. **Wait for Processing**: The app will automatically:
           - Extract text using OCR
           - Parse financial metrics (Revenue, EBITDA, Assets, Debt, etc.)
           - Classify the industry (Banking, Manufacturing, Corporate)
           - Calculate WACC and confidence score
        3. **Review Results**: Check the "Results" tab for:
           - Key financial metrics
           - Valuation assumptions
           - Recommended valuation methods
        4. **Download Excel**: Get a comprehensive Excel model with:
           - Historical financials
           - Assumptions sheet
           - 5-year forecast template
           - Summary dashboard
        
        ### 📊 Supported Industries
        
        - **Banking**: Uses DDM and P/B ratio methods
        - **Manufacturing**: Uses DCF and EV/EBITDA methods
        - **Corporate**: Uses DCF and EV/EBITDA methods
        
        ### ⚙️ Customization
        
        Use the sidebar to override default assumptions such as:
        - Risk-free rate
        - Market risk premium
        - Beta
        - Cost of debt
        - Tax rate
        - Growth rates
        
        ### 🔍 What Gets Extracted
        
        The OCR engine looks for:
        - Revenue
        - EBITDA
        - Net Income
        - Total Assets
        - Total Debt
        - Total Equity
        
        ### ⚠️ Important Notes
        
        - Ensure your PDF has clear, readable text
        - Financial metrics should be clearly labeled
        - Confidence score indicates data completeness (lower = missing data)
        """)

if __name__ == "__main__":
    main()
