import streamlit as st


def apply_theme():
  st.markdown(
      """
        <style>
            .stApp {
                background-color: #FCF7F8 !important;
                color: #2B2124 !important;
            }
            [data-testid="stSidebar"] {
                background-color: #F6EAED !important;
            }
            [data-testid="stSidebar"] * {
                color: #2B2124 !important;
            }
            .stMarkdown, .stText, p, span, label, div[data-testid="stMetricLabel"] {
                color: #2B2124 !important;
            }
            div[data-testid="stMetricValue"] {
                color: #6E2E3E !important;
                font-weight: 700 !important;
            }
            .rc-hero-card {
                background: linear-gradient(135deg, #6E2E3E 0%, #9A485C 100%);
                color: #FFFFFF !important;
                padding: 24px 28px;
                border-radius: 16px;
                margin-bottom: 20px;
            }
            .rc-hero-card * {
                color: #FFFFFF !important;
            }
            .rc-hero-title {
                font-size: 28px;
                font-weight: 700;
                margin: 0 0 6px 0;
            }
            .rc-hero-sub {
                font-size: 15px;
                opacity: 0.95;
                margin: 0;
            }
            .rc-kpi-card {
                background-color: #FFFFFF;
                border: 1px solid #EAD5DA;
                border-radius: 14px;
                padding: 16px 18px;
                box-shadow: 0 2px 8px rgba(110, 46, 62, 0.05);
            }
            .rc-kpi-label {
                font-size: 13px;
                color: #5C474E !important;
                margin-bottom: 6px;
            }
            .rc-kpi-value {
                font-size: 26px;
                font-weight: 700;
                color: #6E2E3E !important;
            }
            .stButton > button[kind="primary"] {
                background-color: #6E2E3E !important;
                border-color: #6E2E3E !important;
                color: #FFFFFF !important;
            }
            .stButton > button[kind="primary"] * {
                color: #FFFFFF !important;
            }
            .stButton > button[kind="primary"]:hover {
                background-color: #54212E !important;
                border-color: #54212E !important;
            }
        </style>
        """,
      unsafe_allow_html=True,
  )


def render_header():
  st.markdown(
      """
        <div class="rc-hero-card">
            <div class="rc-hero-title">🌹 ROSA CERVIX AI</div>
            <div class="rc-hero-sub">Sistema de Apoyo al Análisis de Citología Cervical</div>
        </div>
        """,
      unsafe_allow_html=True,
  )