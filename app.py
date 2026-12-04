"""
FPL Mini-League Ultra-Elegant Analytics Dashboard
Streamlit Web Application featuring a modern Premier League glassmorphism aesthetic,
custom vector SVG icons, interactive Plotly visualizations, squad pitch view, and local snapshot persistence.
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from io import BytesIO
import base64
import html
import json
import os
import re
import sqlite3

from fpl_api import FPLApiClient
from fpl_analytics import FPLMiniLeagueAnalyzer
from exporter import FPLExporter

def get_image_base64(path):
    if os.path.exists(path):
        with open(path, "rb") as f:
            return base64.b64encode(f.read()).decode("utf-8")
    return ""

TROPHY_IMG_B64 = get_image_base64("assets/pl_trophy.jpg")

try:
    from google import genai
    GEMINI_AVAILABLE = True
except ImportError:
    GEMINI_AVAILABLE = False

# Page Configuration
st.set_page_config(
    page_title="FPL Masterclass | Premier League Intelligence",
    page_icon="🦁",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ----------------- LUXURY VECTOR SVG ICONS -----------------
SVG_ICONS = {
    # Premium Glowing Lion Crest Emblem
    "fpl_crest": """<svg width="44" height="44" viewBox="0 0 48 48" fill="none" xmlns="http://www.w3.org/2000/svg">
        <defs>
            <linearGradient id="crestGrad" x1="0%" y1="0%" x2="100%" y2="100%">
                <stop offset="0%" stop-color="#37003c"/>
                <stop offset="50%" stop-color="#1f0024"/>
                <stop offset="100%" stop-color="#0a000d"/>
            </linearGradient>
            <linearGradient id="neonGrad" x1="0%" y1="0%" x2="100%" y2="100%">
                <stop offset="0%" stop-color="#00FF87"/>
                <stop offset="100%" stop-color="#02EFFF"/>
            </linearGradient>
            <linearGradient id="goldGrad" x1="0%" y1="0%" x2="100%" y2="100%">
                <stop offset="0%" stop-color="#FFE27A"/>
                <stop offset="100%" stop-color="#D4A017"/>
            </linearGradient>
            <filter id="glow" x="-20%" y="-20%" width="140%" height="140%">
                <feDropShadow dx="0" dy="0" stdDeviation="3" flood-color="#00FF87" flood-opacity="0.4"/>
            </filter>
        </defs>
        <path d="M24 2 L42 10 V23 C42 34.5 34.5 42 24 46 C13.5 42 6 34.5 6 23 V10 Z" fill="url(#crestGrad)" stroke="url(#neonGrad)" stroke-width="2" filter="url(#glow)"/>
        <!-- Crown Top -->
        <path d="M16 16 L19 22 L24 14 L29 22 L32 16 L31 25 H17 Z" fill="url(#goldGrad)"/>
        <!-- Lion Head Stylized Silhouette -->
        <circle cx="24" cy="27" r="4.5" fill="#FFFFFF"/>
        <path d="M20 30 C20 27.5 28 27.5 28 30 C28 34 20 34 20 30 Z" fill="url(#neonGrad)"/>
        <circle cx="22.5" cy="26.5" r="0.8" fill="#140020"/>
        <circle cx="25.5" cy="26.5" r="0.8" fill="#140020"/>
        <path d="M23 28.5 L24 29.5 L25 28.5" stroke="#140020" stroke-width="0.8" stroke-linecap="round"/>
    </svg>""",

    "trophy": """<svg width="22" height="22" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
        <path d="M6 9H4.5C3.12 9 2 7.88 2 6.5C2 5.12 3.12 4 4.5 4H6" stroke="#FFE27A" stroke-width="2" stroke-linecap="round"/>
        <path d="M18 9H19.5C20.88 9 22 7.88 22 6.5C22 5.12 20.88 4 19.5 4H18" stroke="#FFE27A" stroke-width="2" stroke-linecap="round"/>
        <path d="M4 22H20" stroke="#FFE27A" stroke-width="2" stroke-linecap="round"/>
        <path d="M10 14.66V17C10 17.55 9.55 18 9 18H7.5" stroke="#FFE27A" stroke-width="2" stroke-linecap="round"/>
        <path d="M14 14.66V17C14 17.55 14.45 18 15 18H16.5" stroke="#FFE27A" stroke-width="2" stroke-linecap="round"/>
        <path d="M18 2H6V9C6 12.31 8.69 15 12 15C15.31 15 18 12.31 18 9V2Z" fill="rgba(255,226,122,0.15)" stroke="#FFE27A" stroke-width="2" stroke-linejoin="round"/>
        <polygon points="12,5 13,7.5 15.5,7.5 13.5,9 14.2,11.5 12,10 9.8,11.5 10.5,9 8.5,7.5 11,7.5" fill="#FFE27A"/>
    </svg>""",

    "calendar": """<svg width="20" height="20" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
        <rect x="3" y="4" width="18" height="18" rx="3" fill="rgba(2,239,255,0.08)" stroke="#02EFFF" stroke-width="2"/>
        <path d="M16 2V6" stroke="#00FF87" stroke-width="2" stroke-linecap="round"/>
        <path d="M8 2V6" stroke="#00FF87" stroke-width="2" stroke-linecap="round"/>
        <path d="M3 10H21" stroke="#02EFFF" stroke-width="1.8"/>
        <circle cx="8" cy="14" r="1.2" fill="#00FF87"/>
        <circle cx="12" cy="14" r="1.2" fill="#00FF87"/>
        <circle cx="16" cy="14" r="1.2" fill="#00FF87"/>
        <circle cx="8" cy="18" r="1.2" fill="#02EFFF"/>
        <circle cx="12" cy="18" r="1.2" fill="#02EFFF"/>
        <circle cx="16" cy="18" r="1.2" fill="#02EFFF"/>
    </svg>""",

    "users": """<svg width="20" height="20" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
        <path d="M16 21V19C16 16.79 14.21 15 12 15H6C3.79 15 2 16.79 2 19V21" stroke="#00FF87" stroke-width="2" stroke-linecap="round"/>
        <circle cx="9" cy="7" r="4" fill="rgba(0,255,135,0.15)" stroke="#00FF87" stroke-width="2"/>
        <path d="M22 21V19C21.99 17.18 20.73 15.61 19 15.13" stroke="#02EFFF" stroke-width="2" stroke-linecap="round"/>
        <path d="M16 3.13C17.74 3.61 19 5.18 19 7C19 8.82 17.74 10.39 16 10.87" stroke="#02EFFF" stroke-width="2" stroke-linecap="round"/>
    </svg>""",

    "lightning": """<svg width="18" height="18" viewBox="0 0 24 24" fill="#00FF87" xmlns="http://www.w3.org/2000/svg">
        <path d="M13 2L3 14H12L11 22L21 10H12L13 2Z" stroke="#00FF87" stroke-width="2" stroke-linejoin="round"/>
    </svg>""",

    "flame": """<svg width="22" height="22" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
        <path d="M8.5 14.5A2.5 2.5 0 0 0 11 12C11 10.62 10.5 10 10 9C8.93 6.86 9.78 4.95 12 3C12.5 5.5 14 7.9 16 9.5C18 11.1 19 13 19 15A7 7 0 1 1 5 15C5 13.85 5.43 12.71 6 12A2.5 2.5 0 0 0 8.5 14.5Z" fill="rgba(0,255,135,0.18)" stroke="#00FF87" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
    </svg>""",

    "chart": """<svg width="22" height="22" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
        <line x1="18" y1="20" x2="18" y2="10" stroke="#02EFFF" stroke-width="2.5" stroke-linecap="round"/>
        <line x1="12" y1="20" x2="12" y2="4" stroke="#00FF87" stroke-width="2.5" stroke-linecap="round"/>
        <line x1="6" y1="20" x2="6" y2="14" stroke="#FFE27A" stroke-width="2.5" stroke-linecap="round"/>
        <path d="M2 20H22" stroke="rgba(255,255,255,0.3)" stroke-width="2" stroke-linecap="round"/>
        <path d="M4 11L10 6L14 9L20 3" stroke="#02EFFF" stroke-width="1.8" stroke-dasharray="2 2"/>
    </svg>""",

    "crown": """<svg width="22" height="22" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
        <path d="M2 4L5 16H19L22 4L16 11L12 4L8 11L2 4Z" fill="rgba(233,0,82,0.2)" stroke="#E90052" stroke-width="2" stroke-linejoin="round"/>
        <rect x="4" y="18" width="16" height="3" rx="1.5" fill="#E90052"/>
        <circle cx="12" cy="3" r="1.5" fill="#FFE27A"/>
        <circle cx="2" cy="3" r="1.5" fill="#FFE27A"/>
        <circle cx="22" cy="3" r="1.5" fill="#FFE27A"/>
    </svg>""",

    "shield": """<svg width="18" height="18" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
        <path d="M12 22C12 22 20 18 20 12V5L12 2L4 5V12C4 18 12 22 12 22Z" fill="rgba(0,255,135,0.1)" stroke="#00FF87" stroke-width="2" stroke-linejoin="round"/>
    </svg>""",

    "search": """<svg width="18" height="18" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
        <circle cx="11" cy="11" r="7" stroke="#00FF87" stroke-width="2"/>
        <path d="M20 20L16 16" stroke="#00FF87" stroke-width="2.5" stroke-linecap="round"/>
    </svg>""",

    "info": """<svg width="18" height="18" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
        <circle cx="12" cy="12" r="10" stroke="#02EFFF" stroke-width="2"/>
        <path d="M12 16V12" stroke="#02EFFF" stroke-width="2" stroke-linecap="round"/>
        <circle cx="12" cy="8" r="1" fill="#02EFFF"/>
    </svg>""",

    "jersey_gk": """<svg width="24" height="24" viewBox="0 0 24 24" fill="#ECC94B"><path d="M6 2L2 8L6 10V22H18V10L22 8L18 2H14C14 3.1 13.1 4 12 4C10.9 4 10 3.1 10 2H6Z"/></svg>""",
    "jersey_def": """<svg width="24" height="24" viewBox="0 0 24 24" fill="#4299E1"><path d="M6 2L2 8L6 10V22H18V10L22 8L18 2H14C14 3.1 13.1 4 12 4C10.9 4 10 3.1 10 2H6Z"/></svg>""",
    "jersey_mid": """<svg width="24" height="24" viewBox="0 0 24 24" fill="#48BB78"><path d="M6 2L2 8L6 10V22H18V10L22 8L18 2H14C14 3.1 13.1 4 12 4C10.9 4 10 3.1 10 2H6Z"/></svg>""",
    "jersey_fwd": """<svg width="24" height="24" viewBox="0 0 24 24" fill="#F56565"><path d="M6 2L2 8L6 10V22H18V10L22 8L18 2H14C14 3.1 13.1 4 12 4C10.9 4 10 3.1 10 2H6Z"/></svg>"""
}

# ----------------- LUXURY STYLING & CSS -----------------
st.markdown("""
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&family=Space+Grotesk:wght@600;700;800&family=Patrick+Hand&display=swap" rel="stylesheet">

<style>
    :root {
        --pl-purple: #37003c;
        --pl-purple-dark: #120017;
        --pl-green: #00ff87;
        --pl-cyan: #02efff;
        --pl-pink: #e90052;
        --gold: #ffd700;
        --bg-dark: #07090e;
        --card-bg: rgba(255, 255, 255, 0.032);
        --card-border: rgba(255, 255, 255, 0.08);
        --text-muted: #8c9ba5;
    }

    html, body, [class*="css"], .stMarkdown, .stText {
        font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, sans-serif;
    }

    /* Overall Dark Stadium Atmosphere */
    [data-testid="stAppViewContainer"] > .main {
        background:
            radial-gradient(ellipse 800px 450px at 10% -5%, rgba(0, 255, 135, 0.09) 0%, transparent 60%),
            radial-gradient(ellipse 800px 450px at 90% -5%, rgba(2, 239, 255, 0.07) 0%, transparent 60%),
            radial-gradient(circle at 50% 100%, #0d121c 0%, var(--bg-dark) 60%);
    }

    /* Ultra-Refined Sidebar */
    section[data-testid="stSidebar"] {
        background: linear-gradient(180deg, #0d1118 0%, #080a0f 100%);
        border-right: 1px solid var(--card-border);
    }
    section[data-testid="stSidebar"] .stMarkdown, section[data-testid="stSidebar"] label {
        color: #d1d8e0 !important;
        font-weight: 600;
    }

    /* Sidebar Brand Card - Sharp Angular Cut */
    .sidebar-brand-card {
        background: linear-gradient(135deg, rgba(55, 0, 60, 0.7) 0%, rgba(20, 0, 25, 0.85) 100%);
        border: 1px solid rgba(0, 255, 135, 0.35);
        clip-path: polygon(0 0, 100% 0, 100% calc(100% - 16px), calc(100% - 16px) 100%, 0 100%);
        padding: 18px;
        margin-bottom: 20px;
        box-shadow: 0 8px 24px rgba(0, 0, 0, 0.4);
        display: flex;
        align-items: center;
        gap: 14px;
        position: relative;
    }
    .brand-title {
        font-family: 'Space Grotesk', sans-serif;
        font-size: 1.3rem;
        font-weight: 800;
        letter-spacing: -0.3px;
        background: linear-gradient(90deg, #FFFFFF 0%, #00FF87 70%, #02EFFF 100%);
        -webkit-background-clip: text;
        background-clip: text;
        -webkit-text-fill-color: transparent;
        line-height: 1.2;
    }
    .brand-sub {
        font-size: 0.72rem;
        text-transform: uppercase;
        letter-spacing: 0.8px;
        color: rgba(255, 255, 255, 0.65);
        margin-top: 2px;
        font-weight: 600;
    }

    /* Custom Input Section Card */
    .sidebar-section-header {
        display: flex;
        align-items: center;
        gap: 8px;
        font-family: 'Space Grotesk', sans-serif;
        font-size: 0.88rem;
        font-weight: 700;
        color: #F0F4F8;
        margin-bottom: 6px;
        margin-top: 14px;
    }

    /* Action Button - Sharp Angular Chamfered Cut */
    div.stButton > button[kind="primary"], div.stDownloadButton > button {
        background: linear-gradient(135deg, #00FF87 0%, #02EFFF 100%) !important;
        color: #0b0f17 !important;
        font-family: 'Space Grotesk', sans-serif !important;
        font-weight: 800 !important;
        font-size: 0.94rem !important;
        letter-spacing: 0.5px !important;
        border: none !important;
        border-radius: 0px !important;
        clip-path: polygon(10px 0, 100% 0, calc(100% - 10px) 100%, 0 100%) !important;
        padding: 12px 24px !important;
        box-shadow: 0 4px 20px rgba(0, 255, 135, 0.35) !important;
        transition: all 0.2s ease !important;
        width: 100% !important;
    }
    div.stButton > button[kind="primary"]:hover, div.stDownloadButton > button:hover {
        transform: translateY(-2px) !important;
        box-shadow: 0 8px 28px rgba(0, 255, 135, 0.55) !important;
        background: linear-gradient(135deg, #02EFFF 0%, #00FF87 100%) !important;
    }

    /* Top-Right 3-Dots Kebab Popover Button */
    div[data-testid="stPopover"] > button {
        background: rgba(255, 255, 255, 0.04) !important;
        -webkit-backdrop-filter: blur(12px) !important;
        backdrop-filter: blur(12px) !important;
        border: 1px solid rgba(0, 255, 135, 0.35) !important;
        border-radius: 14px !important;
        color: #00FF87 !important;
        font-size: 1.6rem !important;
        font-weight: 900 !important;
        padding: 14px 18px !important;
        line-height: 1 !important;
        transition: all 0.2s ease !important;
        box-shadow: 0 4px 18px rgba(0, 0, 0, 0.3) !important;
    }
    div[data-testid="stPopover"] > button:hover {
        background: rgba(55, 0, 60, 0.6) !important;
        border-color: #00FF87 !important;
        box-shadow: 0 0 20px rgba(0, 255, 135, 0.4) !important;
        transform: scale(1.05) !important;
    }
    div[data-testid="stPopoverBody"] {
        background: #0f141d !important;
        border: 1px solid rgba(0, 255, 135, 0.25) !important;
        border-radius: 16px !important;
        box-shadow: 0 16px 40px rgba(0, 0, 0, 0.6) !important;
        padding: 18px !important;
    }

    /* Top Hero Banner - Sharp Faceted Cut Corners */
    .hero-banner {
        background: linear-gradient(135deg, #160022 0%, #2e0034 45%, #12001a 100%);
        border: 1px solid rgba(0, 255, 135, 0.35);
        border-bottom: 3px solid rgba(255, 215, 0, 0.7);
        border-radius: 0px;
        clip-path: polygon(0 0, calc(100% - 22px) 0, 100% 22px, 100% 100%, 22px 100%, 0 calc(100% - 22px));
        padding: 26px 32px;
        margin-bottom: 25px;
        box-shadow: 0 14px 40px rgba(0, 0, 0, 0.45);
        position: relative;
        overflow: hidden;
    }
    .hero-banner::before {
        content: "";
        position: absolute;
        top: -60%;
        right: -10%;
        width: 420px;
        height: 420px;
        background: radial-gradient(circle, rgba(0, 255, 135, 0.16) 0%, rgba(2, 239, 255, 0.06) 50%, transparent 75%);
        border-radius: 50%;
        pointer-events: none;
    }
    .hero-header-row {
        display: flex;
        align-items: center;
        gap: 18px;
        position: relative;
        z-index: 1;
    }
    .hero-title {
        font-family: 'Space Grotesk', sans-serif;
        font-size: 2.35rem;
        font-weight: 800;
        background: linear-gradient(90deg, #FFFFFF 0%, #00FF87 60%, #02EFFF 100%);
        -webkit-background-clip: text;
        background-clip: text;
        -webkit-text-fill-color: transparent;
        margin: 0;
        letter-spacing: -0.5px;
        line-height: 1.15;
    }
    .hero-subtitle {
        color: rgba(255, 255, 255, 0.85);
        font-size: 1.02rem;
        margin-top: 5px;
        font-weight: 500;
    }
    .hero-badge-container {
        display: flex;
        flex-wrap: wrap;
        gap: 10px;
        margin-top: 16px;
        position: relative;
        z-index: 1;
    }
    .hero-badge {
        background: rgba(255, 255, 255, 0.06);
        -webkit-backdrop-filter: blur(12px);
        backdrop-filter: blur(12px);
        border: 1px solid rgba(255, 255, 255, 0.16);
        clip-path: polygon(8px 0, 100% 0, calc(100% - 8px) 100%, 0 100%);
        color: #FFFFFF;
        padding: 6px 16px;
        font-size: 0.84rem;
        font-weight: 700;
        display: inline-flex;
        align-items: center;
        gap: 7px;
    }
    .hero-badge-accent {
        background: linear-gradient(90deg, #00FF87 0%, #02EFFF 100%);
        color: #0b0f17 !important;
        font-weight: 800;
        border: none;
    }

    /* KPI Stat Cards - Strict Equal Height & Sharp Chamfered Corners */
    [data-testid="column"] > div:has(.kpi-card) {
        height: 100%;
    }
    .kpi-card {
        background: var(--card-bg);
        -webkit-backdrop-filter: blur(14px);
        backdrop-filter: blur(14px);
        clip-path: polygon(0 0, calc(100% - 14px) 0, 100% 14px, 100% 100%, 0 100%);
        padding: 18px 20px;
        border: 1px solid var(--card-border);
        box-shadow: 0 6px 24px rgba(0, 0, 0, 0.25);
        transition: transform 0.2s ease, box-shadow 0.2s ease;
        position: relative;
        height: 165px;
        box-sizing: border-box;
        display: flex;
        flex-direction: column;
        justify-content: space-between;
    }
    .kpi-card:hover {
        transform: translateY(-3px);
        box-shadow: 0 10px 32px rgba(0, 0, 0, 0.4);
        border-color: rgba(0, 255, 135, 0.4);
    }
    .kpi-header {
        display: flex;
        align-items: center;
        justify-content: space-between;
        margin-bottom: 4px;
        height: 22px;
    }
    .kpi-label {
        font-size: 0.74rem;
        text-transform: uppercase;
        letter-spacing: 1px;
        color: var(--text-muted);
        font-weight: 700;
    }
    .kpi-value {
        font-family: 'Space Grotesk', sans-serif;
        font-size: 1.45rem;
        font-weight: 800;
        color: #FFFFFF;
        margin: 0;
        line-height: 1.2;
        min-height: 52px;
        display: flex;
        align-items: center;
        word-break: break-word;
    }
    .kpi-subtext {
        font-size: 0.82rem;
        color: #A0AEC0;
        margin-top: auto;
        padding-top: 4px;
        font-weight: 500;
        white-space: nowrap;
        overflow: hidden;
        text-overflow: ellipsis;
    }
    .kpi-accent-purple { border-left: 4px solid #00FF87; }
    .kpi-accent-green  { border-left: 4px solid #02EFFF; }
    .kpi-accent-pink   { border-left: 4px solid #E90052; }
    .kpi-accent-cyan   { border-left: 4px solid #FFE27A; }

    /* Popover Styling for Shared Captains */
    div[data-testid="stPopover"] button {
        background: rgba(2, 239, 255, 0.08) !important;
        border: 1px solid rgba(2, 239, 255, 0.3) !important;
        color: #02EFFF !important;
        font-family: 'Space Grotesk', sans-serif !important;
        font-weight: 700 !important;
        border-radius: 4px !important;
        font-size: 0.8rem !important;
        margin-top: 4px !important;
        transition: all 0.2s ease !important;
    }
    div[data-testid="stPopover"] button:hover {
        background: rgba(2, 239, 255, 0.2) !important;
        border-color: #02EFFF !important;
        color: #FFFFFF !important;
    }

    /* Modern Sharp Segmented Tabs Bar - Large Header-Sized Font (Matching Titles) */
    /* Streamlit's tab markup: div[data-testid="stTabs"] > ... > [role="tablist"] >
       div[data-testid="stTab"][role="tab"] (data-selected="true" when active).
       No <button> / data-baseweb here — that's the old (pre-1.5x) markup. */
    div[data-testid="stTabs"] [role="tablist"] {
        gap: 6px !important;
        background: rgba(14, 20, 32, 0.92) !important;
        -webkit-backdrop-filter: blur(16px) !important;
        backdrop-filter: blur(16px) !important;
        padding: 6px !important;
        border-radius: 14px !important;
        border: 1px solid rgba(255, 255, 255, 0.16) !important;
        box-shadow: 0 8px 32px rgba(0, 0, 0, 0.45) !important;
        margin-bottom: 28px !important;
        flex-wrap: nowrap !important;
    }
    div[data-testid="stTabs"] div[data-testid="stTab"] {
        padding: 8px 10px !important;
        border-radius: 999px !important;
        font-family: 'Space Grotesk', sans-serif !important;
        font-weight: 800 !important;
        font-size: 0.82rem !important;
        line-height: 1.3 !important;
        color: #F0F4F8 !important;
        border: 1px solid rgba(255, 255, 255, 0.16) !important;
        background: rgba(255, 255, 255, 0.05) !important;
        transition: all 0.2s cubic-bezier(0.4, 0, 0.2, 1) !important;
        cursor: pointer !important;
        white-space: nowrap !important;
        flex: 0 1 auto !important;
        min-width: 0 !important;
    }
    div[data-testid="stTabs"] div[data-testid="stTab"] * {
        font-size: 0.82rem !important;
        font-weight: 800 !important;
        font-family: 'Space Grotesk', sans-serif !important;
        line-height: 1.3 !important;
        color: inherit !important;
        white-space: nowrap !important;
    }
    div[data-testid="stTabs"] div[data-testid="stTab"]:hover {
        color: #00FF87 !important;
        background: rgba(0, 255, 135, 0.12) !important;
        border-color: rgba(0, 255, 135, 0.5) !important;
        transform: translateY(-2px);
    }
    div[data-testid="stTabs"] div[data-testid="stTab"][data-selected="true"] {
        background: linear-gradient(135deg, #37003C 0%, #580061 100%) !important;
        color: #00FF87 !important;
        border: 2px solid #00FF87 !important;
        box-shadow: 0 0 24px rgba(0, 255, 135, 0.4), 0 4px 16px rgba(0, 0, 0, 0.5) !important;
        transform: translateY(-1px);
    }
    div[data-testid="stTabs"] div[data-testid="stTab"][data-selected="true"] * {
        color: #00FF87 !important;
        font-weight: 900 !important;
    }
    /* Hide Streamlit's default active-tab underline & bottom border that overlap rounded pills */
    div[data-testid="stTabs"] [data-baseweb="tab-highlight"],
    div[data-testid="stTabs"] [data-baseweb="tab-border"],
    div[data-testid="stTabs"] [data-testid="stTabHighlight"],
    div[data-testid="stTabs"] [data-testid="stTabBorder"],
    div[data-testid="stTabs"] [role="tablist"] > div:not([role="tab"]):not(:has([role="tab"])),
    div[data-testid="stTabs"] [role="tablist"] + div[data-baseweb="tab-border"] {
        display: none !important;
        height: 0 !important;
        background: transparent !important;
        border: none !important;
        box-shadow: none !important;
    }
    div[data-testid="stTabs"] div[data-testid="stTab"]::before,
    div[data-testid="stTabs"] div[data-testid="stTab"]::after {
        display: none !important;
        content: none !important;
    }

    /* =========================================================================
       PREMIER LEAGUE STADIUM TACTICAL PITCH & SQUAD VISUALIZER
       ========================================================================= */
    .tactical-pitch-container {
        width: 100%;
        margin: 14px 0 20px;
        border-radius: 14px;
        overflow: hidden;
        border: 1px solid rgba(0, 255, 135, 0.25);
        box-shadow: 0 16px 40px rgba(0, 0, 0, 0.65), 0 0 20px rgba(0, 255, 135, 0.08);
        background: #0a140f;
    }

    /* Top tactical bar */
    .pitch-tactical-bar {
        display: flex;
        justify-content: space-between;
        align-items: center;
        padding: 10px 18px;
        background: linear-gradient(90deg, rgba(15, 23, 42, 0.95), rgba(6, 78, 59, 0.7));
        border-bottom: 1px solid rgba(0, 255, 135, 0.2);
        font-family: 'Space Grotesk', sans-serif;
    }
    .pitch-formation-tag {
        display: flex;
        align-items: center;
        gap: 8px;
        font-size: 0.85rem;
        font-weight: 700;
        color: #F8FAFC;
        letter-spacing: 0.5px;
    }
    .pulse-indicator {
        width: 8px;
        height: 8px;
        background: #00FF87;
        border-radius: 50%;
        box-shadow: 0 0 8px #00FF87;
        display: inline-block;
        animation: pulseLive 2s infinite ease-in-out;
    }
    @keyframes pulseLive {
        0%, 100% { opacity: 1; transform: scale(1); }
        50% { opacity: 0.4; transform: scale(0.85); }
    }
    .pitch-stat-tag {
        font-size: 0.85rem;
        font-weight: 700;
        color: #E2E8F0;
        font-family: 'Space Grotesk', sans-serif;
    }

    /* Realistic Stadium Grass Pitch */
    .stadium-grass {
        position: relative;
        padding: 24px 12px 28px;
        background:
            radial-gradient(ellipse at 50% 30%, rgba(255, 255, 255, 0.06) 0%, transparent 60%),
            radial-gradient(ellipse at 50% 50%, transparent 40%, rgba(0, 0, 0, 0.6) 100%),
            repeating-linear-gradient(90deg, #134e2c 0px, #134e2c 48px, #0f3f23 48px, #0f3f23 96px);
        overflow: hidden;
    }

    /* Pitch outer white boundary */
    .stadium-grass::before {
        content: "";
        position: absolute;
        inset: 12px;
        border: 2px solid rgba(255, 255, 255, 0.35);
        border-radius: 8px;
        pointer-events: none;
    }

    /* Halfway line & center circle */
    .pitch-halfway {
        position: absolute;
        top: 50%;
        left: 12px;
        right: 12px;
        height: 2px;
        background: rgba(255, 255, 255, 0.3);
        transform: translateY(-50%);
        pointer-events: none;
        display: flex;
        align-items: center;
        justify-content: center;
    }
    .pitch-circle {
        width: 104px;
        height: 104px;
        border: 2px solid rgba(255, 255, 255, 0.3);
        border-radius: 50%;
        display: flex;
        align-items: center;
        justify-content: center;
    }
    .pitch-dot {
        width: 6px;
        height: 6px;
        background: rgba(255, 255, 255, 0.6);
        border-radius: 50%;
    }

    /* Penalty boxes (top & bottom) */
    .pitch-penalty-box-top {
        position: absolute;
        top: 12px;
        left: 50%;
        transform: translateX(-50%);
        width: 220px;
        height: 68px;
        border: 2px solid rgba(255, 255, 255, 0.3);
        border-top: none;
        border-radius: 0 0 6px 6px;
        pointer-events: none;
    }
    .pitch-goal-arc-top {
        position: absolute;
        bottom: -22px;
        left: 50%;
        transform: translateX(-50%);
        width: 70px;
        height: 22px;
        border: 2px solid rgba(255, 255, 255, 0.25);
        border-top: none;
        border-radius: 0 0 35px 35px;
    }
    .pitch-penalty-box-bottom {
        position: absolute;
        bottom: 12px;
        left: 50%;
        transform: translateX(-50%);
        width: 220px;
        height: 68px;
        border: 2px solid rgba(255, 255, 255, 0.3);
        border-bottom: none;
        border-radius: 6px 6px 0 0;
        pointer-events: none;
    }
    .pitch-goal-arc-bottom {
        position: absolute;
        top: -22px;
        left: 50%;
        transform: translateX(-50%);
        width: 70px;
        height: 22px;
        border: 2px solid rgba(255, 255, 255, 0.25);
        border-bottom: none;
        border-radius: 35px 35px 0 0;
    }

    /* Pitch Squad Rows */
    .pitch-squad-row {
        position: relative;
        z-index: 2;
        display: flex;
        justify-content: space-around;
        align-items: center;
        margin-bottom: 20px;
    }
    .pitch-squad-row:last-child {
        margin-bottom: 4px;
    }

    /* Tactical Player Card */
    .tactical-card {
        position: relative;
        background: rgba(15, 23, 42, 0.88);
        border: 1px solid rgba(255, 255, 255, 0.16);
        border-radius: 10px;
        padding: 8px 6px 7px;
        text-align: center;
        min-width: 90px;
        max-width: 106px;
        box-shadow: 0 4px 16px rgba(0, 0, 0, 0.45);
        backdrop-filter: blur(10px);
        transition: transform 0.18s ease, box-shadow 0.18s ease, border-color 0.18s ease;
        cursor: default;
    }
    .tactical-card:hover {
        transform: translateY(-4px) scale(1.05);
        border-color: rgba(0, 255, 135, 0.55);
        box-shadow: 0 8px 24px rgba(0, 0, 0, 0.6), 0 0 14px rgba(0, 255, 135, 0.2);
    }
    .tactical-card.card-captain {
        border: 2px solid #FFD700;
        box-shadow: 0 0 18px rgba(255, 215, 0, 0.4), 0 4px 14px rgba(0,0,0,0.5);
    }
    .tactical-card.card-vc {
        border: 1.5px solid #E2E8F0;
        box-shadow: 0 0 12px rgba(226, 232, 240, 0.25);
    }
    .tactical-card.card-bench {
        opacity: 0.92;
        background: rgba(15, 23, 42, 0.78);
    }

    /* Captain & VC Badges */
    .badge-cap, .badge-vc, .badge-bench {
        position: absolute;
        top: -7px;
        right: -5px;
        width: 22px;
        height: 22px;
        border-radius: 50%;
        font-family: 'Space Grotesk', sans-serif;
        font-weight: 800;
        font-size: 0.72rem;
        display: flex;
        align-items: center;
        justify-content: center;
        z-index: 5;
    }
    .badge-cap {
        background: linear-gradient(135deg, #FFE27A, #F59E0B);
        color: #0F172A;
        border: 1.5px solid #FFFFFF;
        box-shadow: 0 0 10px rgba(245, 158, 11, 0.7);
    }
    .badge-vc {
        background: linear-gradient(135deg, #F1F5F9, #94A3B8);
        color: #0F172A;
        border: 1.5px solid #FFFFFF;
        box-shadow: 0 0 8px rgba(148, 163, 184, 0.5);
    }
    .badge-bench {
        background: rgba(30, 41, 59, 0.9);
        color: #94A3B8;
        border: 1px solid rgba(255, 255, 255, 0.2);
        font-size: 0.65rem;
        width: auto;
        padding: 0 6px;
        border-radius: 6px;
        height: 18px;
    }

    /* Kit icon */
    .kit-icon {
        display: flex;
        align-items: center;
        justify-content: center;
        margin: 2px auto 4px;
        height: 34px;
    }
    .kit-icon svg {
        filter: drop-shadow(0 2px 4px rgba(0, 0, 0, 0.5));
    }

    /* Player text styling */
    .player-webname {
        font-family: 'Space Grotesk', sans-serif;
        font-weight: 700;
        font-size: 0.86rem;
        color: #FFFFFF;
        white-space: nowrap;
        overflow: hidden;
        text-overflow: ellipsis;
        letter-spacing: 0.2px;
        line-height: 1.2;
    }
    .player-meta {
        font-family: 'Plus Jakarta Sans', sans-serif;
        font-size: 0.70rem;
        color: #94A3B8;
        font-weight: 600;
        margin: 2px 0 5px;
    }

    /* Dynamic Points Pill */
    .player-pts-pill {
        display: inline-block;
        padding: 2px 8px;
        border-radius: 999px;
        font-family: 'Space Grotesk', sans-serif;
        font-size: 0.74rem;
        font-weight: 700;
        white-space: nowrap;
        line-height: 1.2;
    }
    .pts-pill-fire {
        background: linear-gradient(135deg, rgba(245, 158, 11, 0.25), rgba(239, 68, 68, 0.25));
        border: 1px solid #F59E0B;
        color: #FDE047;
        box-shadow: 0 0 10px rgba(245, 158, 11, 0.4);
    }
    .pts-pill-good {
        background: rgba(0, 255, 135, 0.16);
        border: 1px solid rgba(0, 255, 135, 0.55);
        color: #00FF87;
    }
    .pts-pill-normal {
        background: rgba(255, 255, 255, 0.08);
        border: 1px solid rgba(255, 255, 255, 0.18);
        color: #E2E8F0;
    }
    .pts-pill-cold {
        background: rgba(239, 68, 68, 0.12);
        border: 1px solid rgba(239, 68, 68, 0.35);
        color: #F87171;
    }

    /* Dugout / Substitutes Bench */
    .bench-dugout-container {
        background: linear-gradient(180deg, rgba(15, 23, 42, 0.95), rgba(10, 15, 28, 0.98));
        border-top: 1px solid rgba(255, 255, 255, 0.15);
        padding: 14px 16px 16px;
    }
    .dugout-header {
        display: flex;
        justify-content: space-between;
        align-items: center;
        font-family: 'Space Grotesk', sans-serif;
        font-size: 0.8rem;
        margin-bottom: 12px;
        padding-bottom: 6px;
        border-bottom: 1px dashed rgba(255, 255, 255, 0.12);
    }
    .dugout-title {
        color: #94A3B8;
        font-weight: 700;
        letter-spacing: 0.5px;
    }
    .dugout-pts {
        color: #CBD5E1;
        font-weight: 600;
    }
    .dugout-pts b {
        color: #FFE27A;
    }
    .dugout-row {
        display: flex;
        justify-content: space-around;
        align-items: center;
        gap: 10px;
        flex-wrap: wrap;
    }

    /* Rank Badges - Sharp Hexagon Shield */
    .rank-badge {
        display: inline-flex;
        align-items: center;
        justify-content: center;
        width: 28px;
        height: 28px;
        clip-path: polygon(50% 0%, 100% 25%, 100% 75%, 50% 100%, 0% 75%, 0% 25%);
        font-family: 'Space Grotesk', sans-serif;
        font-weight: 800;
        font-size: 0.82rem;
        background: rgba(255, 255, 255, 0.08);
        color: #eef2f6;
    }
    .rank-badge.gold {
        background: linear-gradient(135deg, #ffe27a, #d4a017);
        color: #241a00;
        border: none;
        box-shadow: 0 0 12px rgba(255, 215, 0, 0.5);
    }
    .rank-badge.silver {
        background: linear-gradient(135deg, #f1f1f4, #a7abb3);
        color: #1a1a1a;
        border: none;
        box-shadow: 0 0 10px rgba(200, 200, 210, 0.4);
    }
    .rank-badge.bronze {
        background: linear-gradient(135deg, #e0a469, #9c5a26);
        color: #2a1200;
        border: none;
        box-shadow: 0 0 10px rgba(205, 127, 50, 0.4);
    }

    .move-chip {
        display: inline-flex;
        align-items: center;
        gap: 3px;
        font-size: 0.74rem;
        font-weight: 700;
        padding: 3px 8px;
        border-radius: 999px;
    }
    .move-chip.up { color: #00FF87; background: rgba(0, 255, 135, 0.12); }
    .move-chip.down { color: #ff6b85; background: rgba(255, 107, 133, 0.12); }
    .move-chip.flat { color: var(--text-muted); background: rgba(255, 255, 255, 0.05); }

    .std-team { font-weight: 700; color: #F5F7FA; }
    .std-manager { font-size: 0.75rem; color: var(--text-muted); margin-top: 1px; }
    .std-points { font-family: 'Space Grotesk', sans-serif; font-weight: 700; color: #00FF87; }
    .std-total { font-family: 'Space Grotesk', sans-serif; font-weight: 700; color: #F5F7FA; }
    .std-chip-tag {
        font-size: 0.68rem;
        font-weight: 700;
        padding: 2px 9px;
        border-radius: 999px;
        background: rgba(2, 239, 255, 0.12);
        color: #02EFFF;
        border: 1px solid rgba(2, 239, 255, 0.3);
        white-space: nowrap;
        display: inline-block;
        max-width: 100%;
        overflow: hidden;
        text-overflow: ellipsis;
        vertical-align: middle;
    }
    .std-muted { color: var(--text-muted); }
    .std-hit { color: #ff8a8a; font-weight: 600; }
    .std-col-head {
        font-size: 0.7rem;
        text-transform: uppercase;
        letter-spacing: 0.7px;
        color: var(--text-muted);
        font-weight: 700;
        white-space: nowrap;
    }
    /* Streamlit columns don't shrink below their content's intrinsic width by
       default (flexbox min-width:auto), which lets one wide cell push every
       column after it out of its ratio-assigned space. Forcing min-width:0
       lets nowrap+ellipsis on the inner divs actually clip as intended. */
    div[data-testid="column"] {
        min-width: 0 !important;
    }
    .std-chip-tag { white-space: nowrap; }

    /* Standings tables: force one horizontal row per manager and let the
       whole table scroll sideways on narrow screens, instead of letting
       Streamlit stack each column into its own full-width block (which was
       colliding/overlapping text at the min-width:0 above). */
    div[class*="st-key-std_scroll_liga"], div[class*="st-key-std_scroll_iuran"] {
        overflow-x: auto;
        padding-bottom: 6px;
    }
    div[class*="st-key-std_scroll_liga"] div[data-testid="stHorizontalBlock"],
    div[class*="st-key-std_scroll_iuran"] div[data-testid="stHorizontalBlock"] {
        flex-wrap: nowrap !important;
        min-width: 1180px;
    }
    div[class*="st-key-std_scroll_liga"] div[data-testid="column"],
    div[class*="st-key-std_scroll_iuran"] div[data-testid="column"] {
        min-width: 0 !important;
        flex-shrink: 0 !important;
    }

    div[class*="st-key-mgrrow_"], div[class*="st-key-paidmgr_"] {
        border-radius: 8px;
        transition: background 0.12s ease;
    }
    div[class*="st-key-mgrrow_"]:hover, div[class*="st-key-paidmgr_"]:hover { background: rgba(255, 255, 255, 0.035); }
    div[class*="st-key-mgrrow_"] button, div[class*="st-key-paidmgr_"] button {
        padding: 6px 10px !important;
    }
    div[class*="st-key-mgrrow_"] button p, div[class*="st-key-paidmgr_"] button p,
    div[class*="st-key-capname_"] button p, div[class*="st-key-capowner_"] button p {
        white-space: nowrap !important;
        overflow: hidden !important;
        text-overflow: ellipsis !important;
        font-size: 0.85rem !important;
    }
    div[class*="st-key-capname_"]:hover, div[class*="st-key-capowner_"]:hover { background: rgba(255, 255, 255, 0.035); border-radius: 8px; }
    div[class*="st-key-capname_"] button { text-align: left !important; justify-content: flex-start !important; }

    /* Premier League Trophy Photo — Clean Full Width (No Frame) */
    .trophy-clean-wrap {
        width: 100%;
        margin: 12px 0 16px;
        display: flex;
        justify-content: center;
    }
    .trophy-clean-img {
        width: 100%;
        max-width: 100%;
        height: auto;
        border-radius: 6px;
        display: block;
        box-shadow: 0 6px 22px rgba(0, 0, 0, 0.45);
        transition: transform 0.2s ease;
    }
    .trophy-clean-img:hover {
        transform: scale(1.02);
    }
</style>
""", unsafe_allow_html=True)

# ----------------- LOCAL SNAPSHOT STORAGE (SQLITE) -----------------
DB_PATH = "fpl_data.db"

def init_db():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS league_snapshots (
            league_id INTEGER,
            gameweek INTEGER,
            league_name TEXT,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
            data_json TEXT,
            PRIMARY KEY (league_id, gameweek)
        )
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS paid_league_settings (
            league_id INTEGER PRIMARY KEY,
            fee_per_person INTEGER,
            paid_entry_ids TEXT,
            prize_p1 INTEGER,
            prize_p2 INTEGER,
            prize_p3 INTEGER
        )
    """)
    conn.commit()
    conn.close()

def get_paid_league_settings(league_id: int):
    try:
        init_db()
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute("SELECT fee_per_person, paid_entry_ids, prize_p1, prize_p2, prize_p3 FROM paid_league_settings WHERE league_id = ?", (league_id,))
        row = cursor.fetchone()
        conn.close()
        if row:
            fee, ids_json, p1, p2, p3 = row
            return {
                "fee": fee if fee is not None else 50000,
                "paid_entry_ids": json.loads(ids_json) if ids_json else [],
                "p1": p1 or 50,
                "p2": p2 or 30,
                "p3": p3 or 20
            }
    except Exception:
        pass
    return {"fee": 50000, "paid_entry_ids": [], "p1": 50, "p2": 30, "p3": 20}

def save_paid_league_settings(league_id: int, fee: int, paid_entry_ids: list, p1: int = 50, p2: int = 30, p3: int = 20):
    try:
        init_db()
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute("""
            INSERT OR REPLACE INTO paid_league_settings (league_id, fee_per_person, paid_entry_ids, prize_p1, prize_p2, prize_p3)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (league_id, fee, json.dumps(paid_entry_ids), p1, p2, p3))
        conn.commit()
        conn.close()
    except Exception:
        pass

def save_snapshot_to_db(league_id: int, gameweek: int, league_name: str, data: dict):
    try:
        init_db()
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        clean_data = {
            "league_info": data.get("league_info"),
            "gameweek": data.get("gameweek"),
            "total_managers": data.get("total_managers"),
            "raw_standings": data.get("raw_standings", [])
        }
        json_str = json.dumps(clean_data, default=str)
        cursor.execute("""
            INSERT OR REPLACE INTO league_snapshots (league_id, gameweek, league_name, data_json)
            VALUES (?, ?, ?, ?)
        """, (league_id, gameweek, league_name, json_str))
        conn.commit()
        conn.close()
    except Exception:
        pass

init_db()

@st.cache_resource
def get_api_client():
    return FPLApiClient()

@st.cache_data(ttl=60, show_spinner=False)
def load_league_data(league_id: int, gameweek: int, max_entries: int):
    api = get_api_client()
    analyzer = FPLMiniLeagueAnalyzer(api)
    data = analyzer.fetch_full_league_data(league_id=league_id, gameweek=gameweek, max_entries=max_entries)
    save_snapshot_to_db(league_id, gameweek, data.get("league_info", {}).get("name", ""), data)
    return data

# ----------------- SHARED SQUAD PITCH RENDERER -----------------
SVG_KITS = {
    "GKP": """<svg width="34" height="34" viewBox="0 0 32 32" fill="none" xmlns="http://www.w3.org/2000/svg">
  <path d="M8 5L2.5 11L6.5 14L8 12V27H24V12L25.5 14L29.5 11L24 5H19C19 6.5 17.5 8 16 8C14.5 8 13 6.5 13 5H8Z" fill="#F59E0B" stroke="#D97706" stroke-width="1.2"/>
  <path d="M13 5C13 6.5 14.5 8 16 8C17.5 8 19 6.5 19 5" stroke="#FEF3C7" stroke-width="1.5" fill="none"/>
  <rect x="11" y="16" width="10" height="2.5" rx="1" fill="#FEF3C7" opacity="0.75"/>
  <circle cx="20" cy="12" r="1.5" fill="#FEF3C7"/>
</svg>""",
    "DEF": """<svg width="34" height="34" viewBox="0 0 32 32" fill="none" xmlns="http://www.w3.org/2000/svg">
  <path d="M8 5L2.5 11L6.5 14L8 12V27H24V12L25.5 14L29.5 11L24 5H19C19 6.5 17.5 8 16 8C14.5 8 13 6.5 13 5H8Z" fill="#2563EB" stroke="#1D4ED8" stroke-width="1.2"/>
  <path d="M13 5C13 6.5 14.5 8 16 8C17.5 8 19 6.5 19 5" stroke="#BFDBFE" stroke-width="1.5" fill="none"/>
  <rect x="11" y="16" width="10" height="2.5" rx="1" fill="#BFDBFE" opacity="0.75"/>
  <circle cx="20" cy="12" r="1.5" fill="#BFDBFE"/>
</svg>""",
    "MID": """<svg width="34" height="34" viewBox="0 0 32 32" fill="none" xmlns="http://www.w3.org/2000/svg">
  <path d="M8 5L2.5 11L6.5 14L8 12V27H24V12L25.5 14L29.5 11L24 5H19C19 6.5 17.5 8 16 8C14.5 8 13 6.5 13 5H8Z" fill="#059669" stroke="#047857" stroke-width="1.2"/>
  <path d="M13 5C13 6.5 14.5 8 16 8C17.5 8 19 6.5 19 5" stroke="#A7F3D0" stroke-width="1.5" fill="none"/>
  <rect x="11" y="16" width="10" height="2.5" rx="1" fill="#A7F3D0" opacity="0.75"/>
  <circle cx="20" cy="12" r="1.5" fill="#A7F3D0"/>
</svg>""",
    "FWD": """<svg width="34" height="34" viewBox="0 0 32 32" fill="none" xmlns="http://www.w3.org/2000/svg">
  <path d="M8 5L2.5 11L6.5 14L8 12V27H24V12L25.5 14L29.5 11L24 5H19C19 6.5 17.5 8 16 8C14.5 8 13 6.5 13 5H8Z" fill="#DC2626" stroke="#B91C1C" stroke-width="1.2"/>
  <path d="M13 5C13 6.5 14.5 8 16 8C17.5 8 19 6.5 19 5" stroke="#FECACA" stroke-width="1.5" fill="none"/>
  <rect x="11" y="16" width="10" height="2.5" rx="1" fill="#FECACA" opacity="0.75"/>
  <circle cx="20" cy="12" r="1.5" fill="#FECACA"/>
</svg>"""
}

def render_pitch_html(squad_items):
    if not squad_items:
        return '<div style="color: #94A3B8; text-align: center; padding: 20px;">Data susunan pemain belum tersedia.</div>'

    starters = [p for p in squad_items if p.get("is_starting")]
    bench = [p for p in squad_items if not p.get("is_starting")]

    gks = [p for p in starters if p["position"] == "GKP"]
    defs = [p for p in starters if p["position"] == "DEF"]
    mids = [p for p in starters if p["position"] == "MID"]
    fwds = [p for p in starters if p["position"] == "FWD"]

    formation = f"{len(defs)}-{len(mids)}-{len(fwds)}"
    starters_pts = sum(p.get("event_points_total", p.get("event_points", 0)) for p in starters)
    bench_pts = sum(p.get("event_points", 0) for p in bench)

    def make_card(p, bench_slot=None):
        pos = p.get("position", "MID")
        jersey = SVG_KITS.get(pos, SVG_KITS["MID"])
        is_cap = p.get("is_captain", False)
        is_vc = p.get("is_vice_captain", False)
        mult = p.get("multiplier", 1) or 1
        raw_pts = p.get("event_points", 0)
        pts_total = p.get("event_points_total", raw_pts * mult)

        cap_badge = ""
        card_class = ""
        if is_cap:
            cap_badge = '<div class="badge-cap">C</div>'
            card_class = " card-captain"
        elif is_vc:
            cap_badge = '<div class="badge-vc">V</div>'
            card_class = " card-vc"
        elif bench_slot is not None:
            cap_badge = f'<div class="badge-bench">{bench_slot}</div>'
            card_class = " card-bench"

        mult_tag = f' <span style="font-size: 0.62rem; opacity: 0.85;">(×{mult})</span>' if mult > 1 else ''

        if pts_total >= 10:
            pts_badge_class = "pts-pill-fire"
            pts_icon = "🔥 "
        elif pts_total >= 6:
            pts_badge_class = "pts-pill-good"
            pts_icon = ""
        elif pts_total >= 1:
            pts_badge_class = "pts-pill-normal"
            pts_icon = ""
        else:
            pts_badge_class = "pts-pill-cold"
            pts_icon = ""

        web_name = html.escape(str(p.get("web_name", "-")))
        team_short = html.escape(str(p.get("team_short", "---")))
        cost_val = p.get("now_cost", 0.0)

        return (
            f'<div class="tactical-card{card_class}">'
            f'{cap_badge}'
            f'<div class="kit-icon">{jersey}</div>'
            f'<div class="player-webname" title="{web_name}">{web_name}</div>'
            f'<div class="player-meta">{team_short} · £{cost_val:.1f}m</div>'
            f'<div class="player-pts-pill {pts_badge_class}">{pts_icon}{pts_total} pts{mult_tag}</div>'
            f'</div>'
        )

    cards_gk = "".join(make_card(p) for p in gks)
    cards_def = "".join(make_card(p) for p in defs)
    cards_mid = "".join(make_card(p) for p in mids)
    cards_fwd = "".join(make_card(p) for p in fwds)
    cards_bench = "".join(make_card(p, bench_slot=f'Sub {idx}' if idx > 0 else 'GK') for idx, p in enumerate(bench))

    out = (
        f'<div class="tactical-pitch-container">'
        f'<div class="pitch-tactical-bar">'
        f'<div class="pitch-formation-tag">'
        f'<span class="pulse-indicator"></span>'
        f'<span>⚔️ FORMASI: <b>{formation}</b></span>'
        f'</div>'
        f'<div class="pitch-stat-tag">'
        f'<span>⭐ STARTING XI: <b style="color: #00FF87;">{starters_pts} PTS</b></span>'
        f'</div>'
        f'</div>'
        f'<div class="stadium-grass">'
        f'<div class="pitch-penalty-box-top"><div class="pitch-goal-arc-top"></div></div>'
        f'<div class="pitch-halfway"><div class="pitch-circle"><div class="pitch-dot"></div></div></div>'
        f'<div class="pitch-penalty-box-bottom"><div class="pitch-goal-arc-bottom"></div></div>'
        f'<div class="pitch-squad-row row-gk">{cards_gk}</div>'
        f'<div class="pitch-squad-row row-def">{cards_def}</div>'
        f'<div class="pitch-squad-row row-mid">{cards_mid}</div>'
        f'<div class="pitch-squad-row row-fwd">{cards_fwd}</div>'
        f'</div>'
        f'<div class="bench-dugout-container">'
        f'<div class="dugout-header">'
        f'<span class="dugout-title">🪑 BANGKU CADANGAN (BENCH)</span>'
        f'<span class="dugout-pts">POIN TERSIMPAN: <b>{bench_pts} PTS</b></span>'
        f'</div>'
        f'<div class="dugout-row">{cards_bench}</div>'
        f'</div>'
        f'</div>'
    )
    return "".join(line.strip() for line in out.splitlines())


_MD_SPECIAL = re.compile(r'([!"#$%&\'()*+,\-./:;<=>?@\[\\\]^_`{|}~])')
def _md_escape(text):
    return _MD_SPECIAL.sub(r'\\\1', str(text))

_CHIP_SHORT_LABEL = {
    "WILDCARD": "WC", "FREEHIT": "FH", "BBOOST": "BB", "3XC": "3XC",
}
def _chip_short(chip_val):
    return _CHIP_SHORT_LABEL.get(str(chip_val).upper(), str(chip_val)[:4])

# ----------------- FUNNY GW RECAP (GEMINI) -----------------
def _get_gemini_api_key():
    try:
        key = st.secrets.get("GEMINI_API_KEY")
        if key:
            return key
    except Exception:
        pass
    return os.environ.get("GEMINI_API_KEY")

def _build_gw_summary(standings_df, captaincy_df, selected_gw, league_name, data=None):
    """Pulls a cross-section from every league-wide tab (standings, transfers,
    captaincy/EO, chips, season trend) EXCEPT Klasemen Iuran — that's just a
    filtered view of the same standings, not new information — so the single
    AI recap panel can speak to what happened across the whole app, not just
    the raw table it sits above."""
    df = standings_df.sort_values(by="GW Points", ascending=False)
    top = df.iloc[0]
    bottom = df.iloc[-1]
    avg_pts = df["GW Points"].mean()

    def _mover(asc):
        try:
            moves = df["Move"].astype(str)
            nums = moves.str.extract(r'([+-]?\d+)')[0].astype(float)
            idx = nums.idxmin() if asc else nums.idxmax()
            if pd.isna(nums.loc[idx]) or nums.loc[idx] == 0:
                return None
            return df.loc[idx]
        except Exception:
            return None

    riser = _mover(asc=False)
    faller = _mover(asc=True)

    top_cap = captaincy_df.iloc[0] if captaincy_df is not None and not captaincy_df.empty else None
    chips_used = df[df["Active Chip"].astype(str) != "-"]

    lines = [
        f"=== KLASEMEN LIGA (GW{selected_gw}) ===",
        f"Liga: {league_name}, Gameweek {selected_gw}",
        f"Total peserta: {len(df)} manajer",
        f"Rata-rata poin GW ini: {avg_pts:.1f}",
        f"Top skor GW: {top['Team Name']} ({top['Manager']}) dengan {top['GW Points']} poin",
        f"Skor terjeblok GW ini: {bottom['Team Name']} ({bottom['Manager']}) cuma {bottom['GW Points']} poin",
    ]
    if riser is not None:
        lines.append(f"Naik rank paling kencang: {riser['Team Name']} ({riser['Move']})")
    if faller is not None:
        lines.append(f"Turun rank paling parah: {faller['Team Name']} ({faller['Move']})")
    if top_cap is not None:
        lines.append(f"Kapten paling populer: {top_cap['Captain']}, dipilih {top_cap['% of League']}% manajer")
    if not chips_used.empty:
        chip_bits = [f"{r['Team Name']} pakai {r['Active Chip']}" for _, r in chips_used.iterrows()]
        lines.append("Chip dipakai GW ini: " + "; ".join(chip_bits))
    else:
        lines.append("Tidak ada yang pakai chip GW ini.")

    if data:
        # --- Bursa Transfer ---
        transfers_df = data.get("transfers_df", pd.DataFrame())
        top_in_df = data.get("top_transfers_in_df", pd.DataFrame())
        top_out_df = data.get("top_transfers_out_df", pd.DataFrame())
        if not transfers_df.empty:
            lines.append(f"\n=== BURSA TRANSFER (GW{selected_gw}) ===")
            lines.append(f"Total transfer di liga: {len(transfers_df)}")
            best_tx = transfers_df.iloc[0]
            worst_tx = transfers_df.iloc[-1]
            lines.append(f"Transfer paling untung: {best_tx['Team Name']} lepas {best_tx['Player Out']} ambil {best_tx['Player In']}, net +{best_tx['Net Gain']} poin")
            if worst_tx['Net Gain'] < 0:
                lines.append(f"Transfer paling buntung: {worst_tx['Team Name']} lepas {worst_tx['Player Out']} ambil {worst_tx['Player In']}, net {worst_tx['Net Gain']} poin")
            if not top_in_df.empty:
                r = top_in_df.iloc[0]
                lines.append(f"Pemain paling laris dibeli: {r['Player']} ({r['Transfers IN']}x dibeli)")
            if not top_out_df.empty:
                r = top_out_df.iloc[0]
                lines.append(f"Pemain paling banyak dibuang: {r['Player']} ({r['Transfers OUT']}x dilepas)")

        # --- Kapten & EO ---
        ownership_df = data.get("ownership_df", pd.DataFrame())
        if not ownership_df.empty:
            lines.append(f"\n=== KAPTEN & OWNERSHIP (GW{selected_gw}) ===")
            top_owned = ownership_df.sort_values(by="Effective Own % (EO)", ascending=False).iloc[0]
            lines.append(f"Pemain paling banyak dimiliki (effective ownership): {top_owned['Player']} ({top_owned['Effective Own % (EO)']}% EO)")
            diffs = ownership_df[(ownership_df["League Own %"] < 15) & (ownership_df["Total Pts"] >= ownership_df["Total Pts"].median())]
            if not diffs.empty:
                d = diffs.sort_values(by="Total Pts", ascending=False).iloc[0]
                lines.append(f"Differential pick yang lumayan cuan musim ini: {d['Player']} (cuma dimiliki {d['League Own %']}% liga, tapi udah {d['Total Pts']} poin musim ini)")

        # --- Pelacak Chip (season-wide tally) ---
        chips_df = data.get("chips_df", pd.DataFrame())
        if not chips_df.empty and "Total Chips Used" in chips_df.columns:
            lines.append(f"\n=== CHIP MUSIM INI ===")
            total_chips_used = int(chips_df["Total Chips Used"].sum())
            zero_chip = int((chips_df["Total Chips Used"] == 0).sum())
            lines.append(f"Total chip terpakai sepanjang musim di liga ini: {total_chips_used}")
            lines.append(f"Manajer yang belum pernah pakai chip sama sekali: {zero_chip} orang")

        # --- Tren & Performa (season trend) ---
        history_df = data.get("history_df", pd.DataFrame())
        if not history_df.empty and history_df["gameweek"].nunique() > 1:
            first_gw = history_df["gameweek"].min()
            last_gw = history_df["gameweek"].max()
            first_ranks = history_df[history_df["gameweek"] == first_gw].set_index("entry_id")["overall_rank"]
            last_ranks = history_df[history_df["gameweek"] == last_gw].set_index("entry_id")["overall_rank"]
            common = first_ranks.index.intersection(last_ranks.index)
            if len(common) > 0:
                delta = (first_ranks.loc[common] - last_ranks.loc[common]).sort_values(ascending=False)
                if not delta.empty and delta.iloc[0] > 0:
                    best_id = delta.index[0]
                    name = history_df[history_df["entry_id"] == best_id]["team_name"].iloc[0]
                    lines.append(f"\n=== TREN MUSIM (GW{first_gw}-GW{last_gw}) ===")
                    lines.append(f"Overall rank paling melejit sepanjang musim: {name} (naik {int(delta.iloc[0]):,} peringkat dunia)")
                if not delta.empty and delta.iloc[-1] < 0:
                    worst_id = delta.index[-1]
                    name = history_df[history_df["entry_id"] == worst_id]["team_name"].iloc[0]
                    lines.append(f"Overall rank paling anjlok sepanjang musim: {name} (turun {int(-delta.iloc[-1]):,} peringkat dunia)")

    return "\n".join(lines)

@st.cache_data(ttl=3600, show_spinner=False)
def generate_gw_recap(_summary_text, league_id, selected_gw, api_key):
    return generate_ai_analysis("liga", _summary_text, league_id, selected_gw, api_key)

@st.cache_data(ttl=3600, show_spinner=False)
def generate_ai_analysis(cache_ns, _summary_text, league_id, selected_gw, api_key):
    client = genai.Client(api_key=api_key)
    prompt = f"""Kamu adalah analis sekaligus komentator Fantasy Premier League yang jenaka dan tajam — gaya bahasa santai ala nongkrong warung kopi / grup WhatsApp Indonesia, suka nyeletuk dan roasting yang lucu tapi tetap ramah (bukan menghina). Tapi kamu BUKAN cuma tukang bercanda — analisamu harus berbobot: sebut angka-angka konkret dari data, bandingkan performa antar manajer/pemain, dan kasih insight yang beneran nyambung dengan datanya, bukan basa-basi generik.

Berikut data yang perlu kamu analisa:
{_summary_text}

Tulis analisa dalam Bahasa Indonesia, sekitar 200-280 kata, gaya lucu tapi mendalam — padukan insight analitis (angka, tren, perbandingan spesifik yang disebut namanya) dengan humor. Boleh pakai emoji secukupnya. Jangan pakai heading atau bullet point, tulis sebagai narasi mengalir 3-4 paragraf pendek."""
    response = client.models.generate_content(model="gemini-3.6-flash", contents=prompt)
    return response.text.strip()

# ----------------- MANAGER DETAIL CARD (DIALOG) -----------------
@st.dialog("📋 Detail Manajer", width="large")
def show_manager_dialog(row, chips_df):
    rank_val = int(row.get("Rank", 1))
    med_class = {1: "gold", 2: "silver", 3: "bronze"}.get(rank_val, "")
    team_name = html.escape(str(row.get("Team Name", "-")))
    mgr_name = html.escape(str(row.get("Manager", "-")))
    entry_id = str(row.get("entry_id", "-"))

    gw_pts = row.get("GW Points", 0)
    total_pts = row.get("Total Points", 0)
    overall_rank = row.get("Overall Rank", "-")
    ov_rank_disp = f"#{overall_rank:,}" if isinstance(overall_rank, (int, float)) else str(overall_rank)
    team_val = row.get("Team Value (£m)", row.get("Team Value (m)", 0)) or 0
    bank_val = row.get("Bank (£m)", row.get("Bank (m)", 0)) or 0

    bench_pts = row.get("Bench Points", 0) or 0
    tx_count = row.get("Transfers", 0) or 0
    hits_val = row.get("Transfer Cost", 0) or 0

    captain_str = html.escape(str(row.get("Captain", "-")))
    vc_str = html.escape(str(row.get("Vice Captain", "-")))
    active_chip = str(row.get("Active Chip", "-")).strip()

    # Header Card
    st.markdown(f"""
    <div style="display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: 12px; padding: 14px 18px; background: rgba(255,255,255,0.025); border: 1px solid rgba(255,255,255,0.08); border-radius: 12px; margin-bottom: 16px;">
        <div style="display: flex; align-items: center; gap: 14px;">
            <span class="rank-badge {med_class}" style="width: 44px; height: 44px; font-size: 1.25rem;">{rank_val}</span>
            <div>
                <div style="font-family: 'Space Grotesk', sans-serif; font-weight: 800; font-size: 1.45rem; color: #FFFFFF; line-height: 1.2;">{team_name}</div>
                <div style="color: #94A3B8; font-size: 0.9rem; margin-top: 2px;">👤 {mgr_name}</div>
            </div>
        </div>
        <div style="text-align: right; font-size: 0.82rem; color: #94A3B8;">
            <div>🆔 Team ID: <span style="font-family: monospace; color: #02EFFF; font-weight: 700;">{entry_id}</span></div>
            <div style="margin-top: 4px;"><a href="https://fantasy.premierleague.com/entry/{entry_id}/history" target="_blank" style="color: #00FF87; text-decoration: none; font-weight: 700;">Buka Profil FPL Resmi ↗</a></div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    # 4 Primary KPI Cards
    k1, k2, k3, k4 = st.columns(4)
    gw_subtext = f"Nett {gw_pts - hits_val} pts (hit -{hits_val})" if hits_val else "Poin pekan ini (sesuai FPL)"
    with k1:
        st.markdown(f"""
        <div class="kpi-card kpi-accent-green" style="padding: 12px 14px;">
            <div class="kpi-header"><span class="kpi-label">Poin GW Ini</span>{SVG_ICONS['lightning']}</div>
            <div class="kpi-value" style="font-size: 1.55rem; color: #00FF87;">{gw_pts} <span style="font-size: 0.85rem; color: #8c9ba5;">pts</span></div>
            <div class="kpi-subtext">{gw_subtext}</div>
        </div>
        """, unsafe_allow_html=True)

    with k2:
        st.markdown(f"""
        <div class="kpi-card kpi-accent-cyan" style="padding: 12px 14px;">
            <div class="kpi-header"><span class="kpi-label">Total Poin</span>{SVG_ICONS['trophy']}</div>
            <div class="kpi-value" style="font-size: 1.55rem; color: #02EFFF;">{total_pts} <span style="font-size: 0.85rem; color: #8c9ba5;">pts</span></div>
            <div class="kpi-subtext">Rank <b>#{rank_val}</b> di Liga</div>
        </div>
        """, unsafe_allow_html=True)

    with k3:
        st.markdown(f"""
        <div class="kpi-card kpi-accent-purple" style="padding: 12px 14px;">
            <div class="kpi-header"><span class="kpi-label">Rank Dunia</span>{SVG_ICONS['chart']}</div>
            <div class="kpi-value" style="font-size: 1.35rem; color: #E2E8F0;">{ov_rank_disp}</div>
            <div class="kpi-subtext">Overall Rank Global FPL</div>
        </div>
        """, unsafe_allow_html=True)

    with k4:
        st.markdown(f"""
        <div class="kpi-card kpi-accent-pink" style="padding: 12px 14px;">
            <div class="kpi-header"><span class="kpi-label">Nilai Skuad</span><span style="color:#ff6b85;font-weight:800;font-size:0.8rem;">£m</span></div>
            <div class="kpi-value" style="font-size: 1.35rem; color: #F5F7FA;">£{team_val:.1f}m</div>
            <div class="kpi-subtext">Sisa Bank: <b>£{bank_val:.1f}m</b></div>
        </div>
        """, unsafe_allow_html=True)

    # Secondary Tactical Metrics Row
    m1, m2, m3 = st.columns(3)
    with m1:
        st.markdown(f"""
        <div style="background: rgba(255,255,255,0.03); border: 1px solid rgba(255,255,255,0.07); border-radius: 8px; padding: 8px 12px; display: flex; justify-content: space-between; align-items: center;">
            <span style="font-size: 0.82rem; color: #94A3B8;">🪑 Poin Cadangan (Bench)</span>
            <span style="font-weight: 800; color: {'#FFE27A' if bench_pts >= 8 else '#FFFFFF'}; font-family: Space Grotesk, sans-serif;">{bench_pts} pts</span>
        </div>
        """, unsafe_allow_html=True)

    with m2:
        st.markdown(f"""
        <div style="background: rgba(255,255,255,0.03); border: 1px solid rgba(255,255,255,0.07); border-radius: 8px; padding: 8px 12px; display: flex; justify-content: space-between; align-items: center;">
            <span style="font-size: 0.82rem; color: #94A3B8;">🔁 Transfer GW Ini</span>
            <span style="font-weight: 800; color: #FFFFFF; font-family: Space Grotesk, sans-serif;">{tx_count} transfer</span>
        </div>
        """, unsafe_allow_html=True)

    with m3:
        hit_html = f'<span style="color: #ff6b85; font-weight: 800;">-{hits_val} pts</span>' if hits_val > 0 else '<span style="color: #00FF87; font-weight: 700;">0 pts (Free)</span>'
        st.markdown(f"""
        <div style="background: rgba(255,255,255,0.03); border: 1px solid rgba(255,255,255,0.07); border-radius: 8px; padding: 8px 12px; display: flex; justify-content: space-between; align-items: center;">
            <span style="font-size: 0.82rem; color: #94A3B8;">💥 Biaya Transfer (Hits)</span>
            <span style="font-family: Space Grotesk, sans-serif;">{hit_html}</span>
        </div>
        """, unsafe_allow_html=True)

    # Captaincy & Chip Banner
    chip_banner = ""
    if active_chip and active_chip != "-":
        chip_banner = f'<span class="std-chip-tag" style="margin-left: 10px;">🃏 CHIP AKTIF: {html.escape(active_chip.upper())}</span>'

    st.markdown(f"""
    <div style="background: linear-gradient(90deg, rgba(255, 215, 0, 0.08), rgba(2, 239, 255, 0.05)); border: 1px solid rgba(255, 215, 0, 0.25); border-radius: 8px; padding: 10px 14px; margin: 12px 0 16px; display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 8px;">
        <div style="font-size: 0.88rem;">
            👑 <span style="color: #FFE27A; font-weight: 700;">Kapten:</span> <b>{captain_str}</b>
            &nbsp;&nbsp;|&nbsp;&nbsp;
            🅥 <span style="color: #E2E8F0; font-weight: 700;">Wakil Kapten:</span> <b>{vc_str}</b>
        </div>
        <div>{chip_banner}</div>
    </div>
    """, unsafe_allow_html=True)

    # Transfer activity section
    gw_transfers = row.get("gw_transfers", [])
    if gw_transfers:
        st.markdown("<div style='font-family: Space Grotesk, sans-serif; font-size: 0.95rem; font-weight: 700; color: #FFFFFF; margin-bottom: 8px;'>🔁 Aktivitas Transfer Pekan Ini</div>", unsafe_allow_html=True)
        for t in gw_transfers:
            pts_in = t.get('in_points', 0)
            pts_out = t.get('out_points', 0)
            net_pts = t.get('net_points', 0)
            if net_pts > 0:
                net_badge = f'<span style="color: #00FF87; font-weight: 800; font-family: Space Grotesk, sans-serif;">+{net_pts} pts ✨ (Untung)</span>'
            elif net_pts < 0:
                net_badge = f'<span style="color: #ff6b85; font-weight: 800; font-family: Space Grotesk, sans-serif;">{net_pts} pts 📉 (Rugi)</span>'
            else:
                net_badge = f'<span style="color: var(--text-muted); font-weight: 700; font-family: Space Grotesk, sans-serif;">0 pts (Netral)</span>'

            st.markdown(f"""
            <div style="background: rgba(255,255,255,0.025); border: 1px solid rgba(255,255,255,0.07); border-radius: 8px; padding: 9px 14px; margin-bottom: 8px; display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 8px;">
                <div style="font-size: 0.86rem;">
                    <span style="color: #ff6b85; font-weight: 700;">🔴 KELUAR:</span> {html.escape(t['out_name'])} <span class="std-muted">({t['out_team']} · £{t['out_cost']:.1f}m · <b style="color: #F5F7FA;">{pts_out} pts</b>)</span>
                    <span style="color: #64748B; margin: 0 6px;">➔</span>
                    <span style="color: #00FF87; font-weight: 700;">🟢 MASUK:</span> {html.escape(t['in_name'])} <span class="std-muted">({t['in_team']} · £{t['in_cost']:.1f}m · <b style="color: #F5F7FA;">{pts_in} pts</b>)</span>
                </div>
                <div>{net_badge}</div>
            </div>
            """, unsafe_allow_html=True)

    # Squad Pitch Section
    st.markdown("<div style='font-family: Space Grotesk, sans-serif; font-size: 1.05rem; font-weight: 800; color: #FFFFFF; margin: 18px 0 6px;'>🏟️ Susunan Formasi & Poin Pemain</div>", unsafe_allow_html=True)
    squad = row.get("squad", [])
    if squad:
        st.markdown(render_pitch_html(squad), unsafe_allow_html=True)
    else:
        st.info("Susunan pemain belum tersedia untuk gameweek ini.")

# ----------------- CAPTAIN OWNERS CARD (DIALOG) -----------------
@st.dialog("👑 Pemilih Kapten Ini", width="large")
def show_captain_owners_dialog(captain_name, standings_df):
    pickers = standings_df[standings_df["Captain"] == captain_name].sort_values(by="Total Points", ascending=False)
    st.markdown(f"""
    <div style="font-family: 'Space Grotesk', sans-serif; font-weight: 800; font-size: 1.15rem; color: #F5F7FA; margin-bottom: 4px;">
        {html.escape(str(captain_name))}
    </div>
    <div style="color: var(--text-muted); font-size: 0.88rem; margin-bottom: 14px;">
        Dipilih sebagai kapten oleh {len(pickers)} manajer
    </div>
    """, unsafe_allow_html=True)

    for _, prow in pickers.iterrows():
        r_val = int(prow["Rank"])
        med_cls = {1: "gold", 2: "silver", 3: "bronze"}.get(r_val, "")
        cols = st.columns([0.5, 3, 2.4, 1, 1])
        cols[0].markdown(f'<span class="rank-badge {med_cls}" style="width: 26px; height: 26px; font-size: 0.72rem;">{r_val}</span>', unsafe_allow_html=True)
        cols[1].markdown(f'<div style="padding: 6px 0; font-weight: 700; color: #F5F7FA;">🛡️ {html.escape(str(prow["Team Name"]))}</div>', unsafe_allow_html=True)
        cols[2].markdown(f'<div class="std-muted" style="padding: 6px 0; font-style: italic;">{html.escape(str(prow["Manager"]))}</div>', unsafe_allow_html=True)
        cols[3].markdown(f'<div class="std-points" style="padding: 6px 0;">{prow["GW Points"]}</div>', unsafe_allow_html=True)
        cols[4].markdown(f'<div class="std-total" style="padding: 6px 0;">{prow["Total Points"]}</div>', unsafe_allow_html=True)

# ----------------- PLAYER TRANSFERS DETAIL (DIALOG) -----------------
@st.dialog("🛒 Detail Transaksi Pemain di Liga", width="large")
def show_player_transfers_dialog(player_name, action_type, transfers_df):
    if action_type == "IN":
        match_df = transfers_df[transfers_df["Player In"] == player_name]
        st.markdown(f"#### 🟢 Manajer yang Membeli **{html.escape(player_name)}** ({len(match_df)} Manajer)")
    else:
        match_df = transfers_df[transfers_df["Player Out"] == player_name]
        st.markdown(f"#### 🔴 Manajer yang Menjual **{html.escape(player_name)}** ({len(match_df)} Manajer)")

    if not match_df.empty:
        hd1, hd2, hd3, hd4, hd5 = st.columns([2.5, 2.5, 1.2, 1.2, 1.5])
        hd1.markdown('<div class="std-col-head">Manajer & Tim</div>', unsafe_allow_html=True)
        hd2.markdown('<div class="std-col-head">Ditukar dengan</div>', unsafe_allow_html=True)
        hd3.markdown('<div class="std-col-head">Harga</div>', unsafe_allow_html=True)
        hd4.markdown('<div class="std-col-head">Hits</div>', unsafe_allow_html=True)
        hd5.markdown('<div class="std-col-head">Dampak Poin (Net)</div>', unsafe_allow_html=True)

        for _, r in match_df.iterrows():
            cd1, cd2, cd3, cd4, cd5 = st.columns([2.5, 2.5, 1.2, 1.2, 1.5])
            cd1.markdown(f'<div style="padding: 6px 0;"><b>{html.escape(r["Team Name"])}</b><br><span class="std-muted" style="font-size:0.78rem;">{html.escape(r["Manager"])}</span></div>', unsafe_allow_html=True)
            
            if action_type == "IN":
                cd2.markdown(f'<div style="padding: 6px 0;"><span style="color:#ff6b85;">🔴 {html.escape(r["Player Out"])}</span></div>', unsafe_allow_html=True)
                cd3.markdown(f'<div style="padding: 6px 0;">£{r["In Price"]:.1f}m</div>', unsafe_allow_html=True)
            else:
                cd2.markdown(f'<div style="padding: 6px 0;"><span style="color:#00FF87;">🟢 {html.escape(r["Player In"])}</span></div>', unsafe_allow_html=True)
                cd3.markdown(f'<div style="padding: 6px 0;">£{r["Out Price"]:.1f}m</div>', unsafe_allow_html=True)

            hit_val = r["Transfer Cost"]
            if hit_val > 0:
                cd4.markdown(f'<div class="std-hit" style="padding: 6px 0;">-{hit_val} pts</div>', unsafe_allow_html=True)
            else:
                cd4.markdown('<div class="std-muted" style="padding: 6px 0;">Free</div>', unsafe_allow_html=True)

            net_val = r["Net Gain"]
            if net_val > 0:
                cd5.markdown(f'<div style="padding: 6px 0; color:#00FF87; font-weight:800;">+{net_val} pts</div>', unsafe_allow_html=True)
            elif net_val < 0:
                cd5.markdown(f'<div style="padding: 6px 0; color:#ff6b85; font-weight:800;">{net_val} pts</div>', unsafe_allow_html=True)
            else:
                cd5.markdown('<div class="std-muted" style="padding: 6px 0;">0 pts</div>', unsafe_allow_html=True)
    else:
        st.info("Tidak ada data transaksi untuk pemain ini.")

# ----------------- SIDEBAR CONTROLS -----------------
st.sidebar.markdown(f"""
<div class="sidebar-brand-card">
    {SVG_ICONS['fpl_crest']}
    <div>
        <div class="brand-title">FPL MASTERCLASS</div>
        <div class="brand-sub">PREMIER LEAGUE INTELLIGENCE</div>
    </div>
</div>
""", unsafe_allow_html=True)

api = get_api_client()
current_gw = api.get_current_gameweek()

# Custom Vector Section: League ID
st.sidebar.markdown(f"""
<div class="sidebar-section-header">
    {SVG_ICONS['trophy']}
    <span>League ID FPL</span>
</div>
""", unsafe_allow_html=True)

league_id_input = st.sidebar.number_input(
    "League ID FPL",
    min_value=1,
    value=1004418,
    step=1,
    label_visibility="collapsed",
    help="ID angka yang ada di URL klasemen Mini-League Anda (contoh: fantasy.premierleague.com/leagues/1004418/standings/c)"
)

# Custom Vector Section: Gameweek
st.sidebar.markdown(f"""
<div class="sidebar-section-header">
    {SVG_ICONS['calendar']}
    <span>Pilih Gameweek (GW)</span>
</div>
""", unsafe_allow_html=True)

selected_gw = st.sidebar.slider(
    "Pilih Gameweek (GW)",
    min_value=1,
    max_value=38,
    value=current_gw,
    label_visibility="collapsed",
    help="Gameweek yang ingin dianalisis."
)

# Custom Vector Section: Max Managers
st.sidebar.markdown(f"""
<div class="sidebar-section-header">
    {SVG_ICONS['users']}
    <span>Maksimal Manajer</span>
</div>
""", unsafe_allow_html=True)

max_managers = st.sidebar.selectbox(
    "Maksimal Manajer",
    options=[25, 50, 100, 250, 500],
    index=1,
    label_visibility="collapsed",
    help="Batasi untuk mempercepat loading jika liga beranggotakan banyak manajer."
)

st.sidebar.markdown("<div style='margin-bottom: 12px;'></div>", unsafe_allow_html=True)
fetch_btn = st.sidebar.button("⚡ TARIK & ANALISIS DATA", type="primary", use_container_width=True)

st.sidebar.markdown("---")
if TROPHY_IMG_B64:
    st.sidebar.markdown(f"""
    <div class="trophy-clean-wrap">
        <img src="data:image/jpeg;base64,{TROPHY_IMG_B64}" class="trophy-clean-img" alt="Premier League Trophy" />
    </div>
    """, unsafe_allow_html=True)

# ----------------- MAIN APP EXECUTION -----------------
if fetch_btn:
    load_league_data.clear()

with st.spinner(f"✨ Menghubungi FPL API untuk League #{league_id_input} (GW{selected_gw})..."):
    try:
        data = load_league_data(league_id=league_id_input, gameweek=selected_gw, max_entries=max_managers)
    except Exception as e:
        st.error(f"⚠️ Gagal mengambil data liga: {e}. Pastikan League ID benar dan koneksi internet aktif.")
        st.stop()

if fetch_btn:
    st.toast("✅ Data berhasil ditarik ulang dari FPL API.", icon="⚡")

league_info = data.get("league_info", {})
league_name = league_info.get("name", f"League #{league_id_input}")
total_managers = data.get("total_managers", 0)

# ----------------- PREPARE EXPORT BUFFERS -----------------
standings_df = data.get("standings_df", pd.DataFrame())
ownership_df = data.get("ownership_df", pd.DataFrame())
captaincy_df = data.get("captaincy_df", pd.DataFrame())
chips_df = data.get("chips_df", pd.DataFrame())
history_df = data.get("history_df", pd.DataFrame())

excel_buffer = BytesIO()
with pd.ExcelWriter(excel_buffer, engine="openpyxl") as writer:
    standings_clean = standings_df.drop(columns=[c for c in ["entry_id", "squad"] if c in standings_df.columns])
    standings_clean.to_excel(writer, sheet_name="Standings", index=False)
    if not ownership_df.empty:
        ownership_df.to_excel(writer, sheet_name="Ownership_EO", index=False)
    if not captaincy_df.empty:
        captaincy_df.to_excel(writer, sheet_name="Captains", index=False)
    weekly_winners_df = data.get("weekly_winners_df", pd.DataFrame())
    if not weekly_winners_df.empty:
        weekly_clean = weekly_winners_df.drop(columns=[c for c in ["_gw_num"] if c in weekly_winners_df.columns])
        weekly_clean.to_excel(writer, sheet_name="Weekly_Winners", index=False)
    if not chips_df.empty:
        chips_df.to_excel(writer, sheet_name="Chip_Tracker", index=False)
    if not history_df.empty:
        history_df.to_excel(writer, sheet_name="GW_History", index=False)
    transfers_export_df = data.get("transfers_df", pd.DataFrame())
    if not transfers_export_df.empty:
        transfers_export_df.drop(columns=[c for c in ["entry_id"] if c in transfers_export_df.columns]).to_excel(writer, sheet_name="Transfers_GW", index=False)

excel_data_bytes = excel_buffer.getvalue()
csv_data_bytes = standings_df.drop(columns=[c for c in ["entry_id", "squad"] if c in standings_df.columns]).to_csv(index=False).encode('utf-8')

# ----------------- SIDEBAR EXPORT SECTION -----------------
st.sidebar.markdown("---")
st.sidebar.markdown(f"""
<div class="sidebar-section-header">
    <svg width="20" height="20" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
        <path d="M21 15V19C21 20.1 20.1 21 19 21H5C3.9 21 3 20.1 3 19V15" stroke="#00FF87" stroke-width="2" stroke-linecap="round"/>
        <path d="M7 10L12 15L17 10" stroke="#00FF87" stroke-width="2" stroke-linecap="round"/>
        <path d="M12 15V3" stroke="#00FF87" stroke-width="2" stroke-linecap="round"/>
    </svg>
    <span>Ekspor Laporan</span>
</div>
""", unsafe_allow_html=True)

st.sidebar.download_button(
    label="📊 Download Excel (.xlsx)",
    data=excel_data_bytes,
    file_name=f"FPL_Report_{league_id_input}_GW{selected_gw}.xlsx",
    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    use_container_width=True
)

st.sidebar.download_button(
    label="📄 Download CSV",
    data=csv_data_bytes,
    file_name=f"FPL_Standings_{league_id_input}_GW{selected_gw}.csv",
    mime="text/csv",
    use_container_width=True
)

# ----------------- FITUR LIGA IURAN (FLAG) -----------------
SHOW_PAID_LEAGUE = False  # Set True jika ingin mengaktifkan kembali fitur Liga Iuran

if SHOW_PAID_LEAGUE:
    paid_settings = get_paid_league_settings(league_id_input)
    all_mgr_dict = {int(row["entry_id"]): f"{row['Team Name']} ({row['Manager']})" for _, row in standings_df.iterrows()} if not standings_df.empty else {}

    st.sidebar.markdown("---")
    with st.sidebar.expander("💰 Pengaturan Liga Iuran", expanded=False):
        st.caption("Pilih manajer yang ikut iuran & atur nominal:")
        
        saved_ids = [int(eid) for eid in paid_settings.get("paid_entry_ids", []) if int(eid) in all_mgr_dict]
        
        selected_paid_ids = st.multiselect(
            "Peserta yang Ikut Iuran:",
            options=list(all_mgr_dict.keys()),
            default=saved_ids,
            format_func=lambda eid: all_mgr_dict.get(eid, f"ID {eid}"),
            key=f"paid_mgr_select_{league_id_input}",
            help="Pilih manajer yang sudah membayar iuran"
        )
        
        fee_val = st.number_input(
            "Biaya Iuran per Orang (Rp):",
            min_value=0,
            value=int(paid_settings.get("fee", 50000)),
            step=10000,
            key=f"fee_val_{league_id_input}"
        )
        
        if st.button("💾 SIMPAN PESERTA IURAN", use_container_width=True, type="secondary"):
            save_paid_league_settings(league_id_input, fee_val, selected_paid_ids, paid_settings.get("p1", 50), paid_settings.get("p2", 30), paid_settings.get("p3", 20))
            st.toast(f"✅ Tersimpan! {len(selected_paid_ids)} peserta terdaftar di Liga Iuran.", icon="💰")
            st.rerun()

# ----------------- HERO BANNER -----------------
st.markdown(f"""
<div class="hero-banner">
    <div class="hero-header-row">
        {SVG_ICONS['fpl_crest']}
        <div>
            <h1 class="hero-title">{league_name}</h1>
            <div class="hero-subtitle">Premier League transparency & Live Analytics</div>
        </div>
    </div>
    <div class="hero-badge-container">
        <span class="hero-badge hero-badge-accent">{SVG_ICONS['shield']} League #{league_id_input}</span>
        <span class="hero-badge">{SVG_ICONS['users']} {total_managers} Manajer</span>
        <span class="hero-badge">{SVG_ICONS['calendar']} Gameweek {selected_gw}</span>
        <span class="hero-badge" style="border-color: rgba(0,255,135,0.4); color: #00FF87;">● Live API Sync</span>
    </div>
</div>
""", unsafe_allow_html=True)

# ----------------- TOP METRIC CARDS -----------------
# ----------------- QUICK TRANSFER FORMATTER (OPSI B) -----------------
def format_quick_transfers(row):
    txs = row.get("gw_transfers", [])
    count = len(txs)
    if count == 0:
        return '<div class="std-muted" style="padding: 6px 0;">0</div>'
    hits = row.get("Transfer Cost", 0) or 0
    if hits > 0:
        return f'<div style="padding: 6px 0;"><span style="font-size: 0.78rem; font-weight: 700; color: #ff6b85; background: rgba(255,107,133,0.14); padding: 3px 8px; border-radius: 4px; border: 1px solid rgba(255,107,133,0.3); white-space: nowrap;">{count} Tx (-{hits})</span></div>'
    else:
        return f'<div style="padding: 6px 0;"><span style="font-size: 0.78rem; font-weight: 700; color: #00FF87; background: rgba(0,255,135,0.12); padding: 3px 8px; border-radius: 4px; border: 1px solid rgba(0,255,135,0.3); white-space: nowrap;">{count} Tx</span></div>'

# ----------------- TOP METRIC CARDS -----------------
standings_df = data.get("standings_df", pd.DataFrame())
if not standings_df.empty:
    leader = standings_df.iloc[0]
    top_gw_scorer = standings_df.sort_values(by="GW Points", ascending=False).iloc[0]
    avg_gw_pts = standings_df["GW Points"].mean()

    # Calculate Top Captain Scorer(s)
    cap_scores_list = []
    for _, r in standings_df.iterrows():
        squad = r.get("squad", [])
        cap_player = next((p for p in squad if p.get("is_captain")), None)
        if cap_player:
            cap_base = cap_player.get("event_points", 0)
            cap_mult = cap_player.get("multiplier", 2)
            cap_pts = cap_player.get("event_points_total", cap_base * cap_mult)
            cap_scores_list.append({
                "manager": r["Manager"],
                "team": r["Team Name"],
                "entry_id": r["entry_id"],
                "player": f"{cap_player['web_name']} ({cap_player['team_short']})",
                "base_pts": cap_base,
                "multiplier": cap_mult,
                "total_pts": cap_pts
            })
        else:
            cap_scores_list.append({
                "manager": r["Manager"],
                "team": r["Team Name"],
                "entry_id": r["entry_id"],
                "player": r.get("Captain", "-"),
                "base_pts": 0,
                "multiplier": 2,
                "total_pts": 0
            })

    cap_scores_df = pd.DataFrame(cap_scores_list)
    if not cap_scores_df.empty:
        max_cap_pts = cap_scores_df["total_pts"].max()
        top_cap_managers = cap_scores_df[cap_scores_df["total_pts"] == max_cap_pts].to_dict('records')
    else:
        max_cap_pts = 0
        top_cap_managers = []

    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.markdown(f"""
        <div class="kpi-card kpi-accent-purple">
            <div class="kpi-header">
                <span class="kpi-label">Leaderboard #1</span>
                {SVG_ICONS['trophy']}
            </div>
            <div class="kpi-value">{leader['Team Name']}</div>
            <div class="kpi-subtext"><b>{leader['Total Points']}</b> pts • {leader['Manager']}</div>
        </div>
        """, unsafe_allow_html=True)
    with col2:
        st.markdown(f"""
        <div class="kpi-card kpi-accent-green">
            <div class="kpi-header">
                <span class="kpi-label">Top Scorer GW{selected_gw}</span>
                {SVG_ICONS['flame']}
            </div>
            <div class="kpi-value">{top_gw_scorer['Team Name']}</div>
            <div class="kpi-subtext"><b>{top_gw_scorer['GW Points']}</b> poin di GW ini</div>
        </div>
        """, unsafe_allow_html=True)
    with col3:
        if len(top_cap_managers) == 1:
            winner = top_cap_managers[0]
            st.markdown(f"""
            <div class="kpi-card kpi-accent-cyan">
                <div class="kpi-header">
                    <span class="kpi-label">Top Kapten GW{selected_gw}</span>
                    {SVG_ICONS['crown']}
                </div>
                <div class="kpi-value">{winner['team']}</div>
                <div class="kpi-subtext"><b>{winner['total_pts']} pts</b> • {winner['player']}</div>
            </div>
            """, unsafe_allow_html=True)
        elif len(top_cap_managers) > 1:
            unique_cap_players = list(dict.fromkeys(m['player'] for m in top_cap_managers))
            players_str = ", ".join(unique_cap_players[:2])
            if len(unique_cap_players) > 2:
                players_str += f" +{len(unique_cap_players)-2}"

            st.markdown(f"""
            <div class="kpi-card kpi-accent-cyan">
                <div class="kpi-header">
                    <span class="kpi-label">Top Kapten GW{selected_gw}</span>
                    {SVG_ICONS['crown']}
                </div>
                <div class="kpi-value">{len(top_cap_managers)} Manajer</div>
                <div class="kpi-subtext"><b>{max_cap_pts} pts</b> • {players_str}</div>
            </div>
            """, unsafe_allow_html=True)
            
            with st.popover(f"👥 Lihat {len(top_cap_managers)} Manajer", use_container_width=True):
                st.markdown(f"##### 👑 Top Kapten GW{selected_gw} ({max_cap_pts} pts)")
                st.caption(f"Daftar {len(top_cap_managers)} manajer yang meraih poin kapten tertinggi pekan ini:")
                for idx, m in enumerate(top_cap_managers, 1):
                    mult_str = f"{m['base_pts']} pts × {m['multiplier']}" if m['base_pts'] > 0 else f"{m['total_pts']} pts"
                    st.markdown(f"""
                    <div style="background: rgba(255,255,255,0.03); border: 1px solid rgba(2, 239, 255, 0.2); border-radius: 6px; padding: 8px 12px; margin-bottom: 6px; display: flex; justify-content: space-between; align-items: center;">
                        <div>
                            <b style="color: #F5F7FA;">#{idx} {html.escape(m['team'])}</b> <span class="std-muted">({html.escape(m['manager'])})</span><br>
                            <span style="font-size: 0.8rem; color: #02EFFF;">👑 {html.escape(m['player'])}</span>
                        </div>
                        <div style="text-align: right;">
                            <b style="color: #00FF87; font-size: 1.05rem; font-family: Space Grotesk, sans-serif;">{m['total_pts']} pts</b><br>
                            <span style="font-size: 0.72rem; color: #8c9ba5;">({mult_str})</span>
                        </div>
                    </div>
                    """, unsafe_allow_html=True)
        else:
            st.markdown(f"""
            <div class="kpi-card kpi-accent-cyan">
                <div class="kpi-header">
                    <span class="kpi-label">Top Kapten GW{selected_gw}</span>
                    {SVG_ICONS['crown']}
                </div>
                <div class="kpi-value">-</div>
                <div class="kpi-subtext">Belum ada data kapten</div>
            </div>
            """, unsafe_allow_html=True)
    with col4:
        st.markdown(f"""
        <div class="kpi-card kpi-accent-pink">
            <div class="kpi-header">
                <span class="kpi-label">Rata-Rata Liga</span>
                {SVG_ICONS['chart']}
            </div>
            <div class="kpi-value">{avg_gw_pts:.1f} <span style="font-size: 1rem; color: #8c9ba5;">pts</span></div>
            <div class="kpi-subtext">Rata-rata seluruh {total_managers} manajer</div>
        </div>
        """, unsafe_allow_html=True)

st.markdown("<div style='margin-bottom: 10px;'></div>", unsafe_allow_html=True)

# ----------------- FUNNY GW RECAP PANEL -----------------
if not standings_df.empty:
    with st.container(border=True):
        rc1, rc2 = st.columns([4.2, 2.2])
        with rc1:
            st.markdown(f"##### 🎙️ Rekap Gameweek {selected_gw}")
            st.caption("Analisa terstruktur gameweek ini versi pundit kenamaan")
        with rc2:
            st.markdown('<style>div[class*="st-key-btn_gw_recap"] button p { white-space: nowrap; }</style>', unsafe_allow_html=True)
            gen_clicked = st.button("✨ Simak Analisa", key="btn_gw_recap", use_container_width=True)

        gemini_key = _get_gemini_api_key()
        if not GEMINI_AVAILABLE:
            st.info("Fitur ini butuh paket `google-generativeai` (sudah ditambahkan ke requirements.txt — tinggal redeploy/restart).")
        elif not gemini_key:
            st.info("Belum ada `GEMINI_API_KEY`. Ambil API key gratis di [aistudio.google.com](https://aistudio.google.com/apikey), lalu tambahkan sebagai secret bernama `GEMINI_API_KEY`.")
        elif gen_clicked:
            summary_text = _build_gw_summary(standings_df, data.get("captaincy_df", pd.DataFrame()), selected_gw, league_name, data=data)
            with st.spinner("🤖 AI lagi mikirin bahan bercandaan..."):
                try:
                    recap_text = generate_gw_recap(summary_text, league_id_input, selected_gw, gemini_key)
                    st.session_state[f"gw_recap_{league_id_input}_{selected_gw}"] = recap_text
                except Exception as e:
                    st.error(f"⚠️ Gagal generate rekap: {e}")

        cached_recap = st.session_state.get(f"gw_recap_{league_id_input}_{selected_gw}")
        if cached_recap:
            st.markdown(f"""
            <div style="background: rgba(0,255,135,0.06); border: 1px solid rgba(0,255,135,0.25); border-radius: 12px; padding: 16px 18px; margin-top: 10px; line-height: 1.6; color: #E8ECEF; font-size: 0.94rem;">
                {html.escape(cached_recap).replace(chr(10), "<br><br>")}
            </div>
            """, unsafe_allow_html=True)

st.markdown("<div style='margin-bottom: 16px;'></div>", unsafe_allow_html=True)

# ----------------- ELEGANT TABS -----------------
tab_labels = [
    "Klasemen Liga", 
    "Bursa Transfer", 
    "Tren & Performa", 
    "Pemenang Mingguan",
    "Kapten & EO", 
    "Pelacak Chip", 
    "Nilai Skuad",
    "Head-to-Head"
]
if SHOW_PAID_LEAGUE:
    tab_labels.insert(1, "Klasemen Iuran")

created_tabs = st.tabs(tab_labels)
if SHOW_PAID_LEAGUE:
    tab1, tab_paid, tab_transfers, tab2, tab_winners, tab3, tab4, tab_value, tab5 = created_tabs
else:
    tab1, tab_transfers, tab2, tab_winners, tab3, tab4, tab_value, tab5 = created_tabs
    tab_paid = None

# ================= TAB 1: STANDINGS =================
with tab1:
    st.markdown("### 🏆 Klasemen Mini-League (Semua Peserta)")
    
    col_search, col_spacer = st.columns([2, 1])
    with col_search:
        search_query = st.text_input("🔍 Cari Manajer atau Nama Tim:", "", placeholder="Ketik nama tim / manajer...")
    
    display_df = standings_df.copy()
    if search_query:
        display_df = display_df[
            display_df["Team Name"].str.contains(search_query, case=False, na=False) |
            display_df["Manager"].str.contains(search_query, case=False, na=False)
        ]

    if not display_df.empty:
      with st.container(key="std_scroll_liga"):
        # Table Header
        h_rank, h_move, h_team, h_mgr, h_gw, h_tot, h_or, h_cap, h_tx, h_chip, h_hits, h_val = st.columns(
            [0.6, 0.9, 2.2, 2.0, 0.9, 0.9, 1.1, 1.8, 1.2, 0.9, 0.7, 1.0]
        )
        h_rank.markdown('<div class="std-col-head">Rank</div>', unsafe_allow_html=True)
        h_move.markdown('<div class="std-col-head">Move</div>', unsafe_allow_html=True)
        h_team.markdown('<div class="std-col-head">Tim (Klik detail)</div>', unsafe_allow_html=True)
        h_mgr.markdown('<div class="std-col-head">Manajer</div>', unsafe_allow_html=True)
        h_gw.markdown('<div class="std-col-head">GW Pts</div>', unsafe_allow_html=True)
        h_tot.markdown('<div class="std-col-head">Total</div>', unsafe_allow_html=True)
        h_or.markdown('<div class="std-col-head">Overall</div>', unsafe_allow_html=True)
        h_cap.markdown('<div class="std-col-head">Kapten</div>', unsafe_allow_html=True)
        h_tx.markdown('<div class="std-col-head">Transfer</div>', unsafe_allow_html=True)
        h_chip.markdown('<div class="std-col-head">Chip</div>', unsafe_allow_html=True)
        h_hits.markdown('<div class="std-col-head">Hits</div>', unsafe_allow_html=True)
        h_val.markdown('<div class="std-col-head">Nilai</div>', unsafe_allow_html=True)

        chips_data = data.get("chips_df")

        for _, row in display_df.iterrows():
            r_val = int(row["Rank"])
            med_cls = {1: "gold", 2: "silver", 3: "bronze"}.get(r_val, "")

            mv_str = str(row["Move"])
            if "▲" in mv_str or "+" in mv_str:
                mv_html = f'<span class="move-chip up">{html.escape(mv_str)}</span>'
            elif "▼" in mv_str or "-" in mv_str:
                mv_html = f'<span class="move-chip down">{html.escape(mv_str)}</span>'
            else:
                mv_html = f'<span class="move-chip flat">{html.escape(mv_str)}</span>'

            c_rank, c_move, c_team, c_mgr, c_gw, c_tot, c_or, c_cap, c_tx, c_chip, c_hits, c_val = st.columns(
                [0.6, 0.9, 2.2, 2.0, 0.9, 0.9, 1.1, 1.8, 1.2, 0.9, 0.7, 1.0]
            )

            c_rank.markdown(f'<div style="padding: 6px 0;"><span class="rank-badge {med_cls}">{r_val}</span></div>', unsafe_allow_html=True)
            c_move.markdown(f'<div style="padding: 6px 0;">{mv_html}</div>', unsafe_allow_html=True)

            btn_label = f"**{_md_escape(row['Team Name'])}**"
            if c_team.button(btn_label, key=f"mgrrow_{row['entry_id']}", help="Klik untuk membuka susunan squad & detail"):
                show_manager_dialog(row, chips_data)
            c_mgr.markdown(f'<div class="std-muted" style="padding: 10px 0; font-style: italic; white-space: nowrap; overflow: hidden; text-overflow: ellipsis;">{html.escape(str(row["Manager"]))}</div>', unsafe_allow_html=True)

            c_gw.markdown(f'<div class="std-points" style="padding: 6px 0;">{row["GW Points"]}</div>', unsafe_allow_html=True)
            c_tot.markdown(f'<div class="std-total" style="padding: 6px 0;">{row["Total Points"]}</div>', unsafe_allow_html=True)

            or_val = row.get("Overall Rank", "-")
            or_fmt = f"{or_val:,}" if isinstance(or_val, (int, float)) else str(or_val)
            c_or.markdown(f'<div class="std-muted" style="padding: 6px 0; font-size: 0.8rem;">{or_fmt}</div>', unsafe_allow_html=True)

            c_cap.markdown(f'<div style="padding: 6px 0; font-size: 0.82rem; color: #E2E8F0; white-space: nowrap; overflow: hidden; text-overflow: ellipsis;">{html.escape(str(row["Captain"]))}</div>', unsafe_allow_html=True)

            # Quick Transfer Column
            c_tx.markdown(f'<div style="padding: 8px 0;">{format_quick_transfers(row)}</div>', unsafe_allow_html=True)

            chip_val = str(row["Active Chip"])
            if chip_val and chip_val != "-":
                c_chip.markdown(f'<div style="padding: 6px 0;"><span class="std-chip-tag" title="{html.escape(chip_val)}">{html.escape(_chip_short(chip_val))}</span></div>', unsafe_allow_html=True)
            else:
                c_chip.markdown('<div class="std-muted" style="padding: 6px 0;">-</div>', unsafe_allow_html=True)

            hits_val = row.get("Transfer Cost", 0) or 0
            if hits_val:
                c_hits.markdown(f'<div class="std-hit" style="padding: 6px 0;">-{hits_val}</div>', unsafe_allow_html=True)
            else:
                c_hits.markdown('<div class="std-muted" style="padding: 6px 0;">0</div>', unsafe_allow_html=True)

            c_val.markdown(f'<div class="std-muted" style="padding: 6px 0; font-size: 0.82rem; white-space: nowrap;">£{row.get("Team Value (£m)", 0):.1f}m</div>', unsafe_allow_html=True)
    else:
        st.info("Belum ada data klasemen untuk ditampilkan.")

# ================= TAB PAID: KLASEMEN IURAN =================
if SHOW_PAID_LEAGUE and tab_paid is not None:
    with tab_paid:
        st.markdown("### 💰 Klasemen Khusus Liga Iuran")
    
        paid_ids_set = set(paid_settings.get("paid_entry_ids", []))
        paid_df = standings_df[standings_df["entry_id"].isin(paid_ids_set)].copy() if not standings_df.empty else pd.DataFrame()
    
        if paid_df.empty:
            st.info("💡 **Belum ada peserta yang dipilih untuk Liga Iuran.**\n\nSilakan buka menu **'💰 Pengaturan Liga Iuran'** di sidebar sebelah kiri untuk mencentang manajer yang sudah membayar iuran.")
        else:
            # Calculate Paid Rank
            paid_df = paid_df.sort_values(by=["Total Points", "GW Points"], ascending=[False, False]).reset_index(drop=True)
            paid_df["Paid_Rank"] = range(1, len(paid_df) + 1)
        
            # Prize Pool Stats
            fee_amount = int(paid_settings.get("fee", 50000))
            total_pool = len(paid_df) * fee_amount
            p1_cut = int(total_pool * paid_settings.get("p1", 50) / 100)
            p2_cut = int(total_pool * paid_settings.get("p2", 30) / 100)
            p3_cut = int(total_pool * paid_settings.get("p3", 20) / 100)
        
            pk1, pk2, pk3, pk4 = st.columns(4)
            with pk1:
                st.markdown(f"""
                <div class="kpi-card kpi-accent-purple">
                    <div class="kpi-header">
                        <span class="kpi-label">Total Prize Pool</span>
                        {SVG_ICONS['trophy']}
                    </div>
                    <div class="kpi-value" style="font-size: 1.45rem;">Rp {total_pool:,.0f}</div>
                    <div class="kpi-subtext">{len(paid_df)} Peserta • Rp {fee_amount:,.0f}/org</div>
                </div>
                """, unsafe_allow_html=True)
            with pk2:
                st.markdown(f"""
                <div class="kpi-card kpi-accent-green">
                    <div class="kpi-header">
                        <span class="kpi-label">Juara 1 ({paid_settings.get('p1', 50)}%)</span>
                        <span class="rank-badge gold" style="width: 22px; height: 22px; font-size: 0.75rem;">1</span>
                    </div>
                    <div class="kpi-value" style="font-size: 1.45rem; color: #00FF87;">Rp {p1_cut:,.0f}</div>
                    <div class="kpi-subtext">Estimasi Hadiah Peringkat 1</div>
                </div>
                """, unsafe_allow_html=True)
            with pk3:
                st.markdown(f"""
                <div class="kpi-card kpi-accent-cyan">
                    <div class="kpi-header">
                        <span class="kpi-label">Juara 2 ({paid_settings.get('p2', 30)}%)</span>
                        <span class="rank-badge silver" style="width: 22px; height: 22px; font-size: 0.75rem;">2</span>
                    </div>
                    <div class="kpi-value" style="font-size: 1.45rem; color: #02EFFF;">Rp {p2_cut:,.0f}</div>
                    <div class="kpi-subtext">Estimasi Hadiah Peringkat 2</div>
                </div>
                """, unsafe_allow_html=True)
            with pk4:
                st.markdown(f"""
                <div class="kpi-card kpi-accent-pink">
                    <div class="kpi-header">
                        <span class="kpi-label">Juara 3 ({paid_settings.get('p3', 20)}%)</span>
                        <span class="rank-badge bronze" style="width: 22px; height: 22px; font-size: 0.75rem;">3</span>
                    </div>
                    <div class="kpi-value" style="font-size: 1.45rem; color: #E90052;">Rp {p3_cut:,.0f}</div>
                    <div class="kpi-subtext">Estimasi Hadiah Peringkat 3</div>
                </div>
                """, unsafe_allow_html=True)
        
            st.markdown("<div style='margin-bottom: 18px;'></div>", unsafe_allow_html=True)
        
            # Search Filter for Paid Standings
            col_ps, col_pdl = st.columns([2, 1])
            with col_ps:
                paid_search = st.text_input("🔍 Cari Peserta Iuran:", "", placeholder="Ketik nama tim / manajer...", key="paid_search_input")
        
            display_paid_df = paid_df.copy()
            if paid_search:
                display_paid_df = display_paid_df[
                    display_paid_df["Team Name"].str.contains(paid_search, case=False, na=False) |
                    display_paid_df["Manager"].str.contains(paid_search, case=False, na=False)
                ]
        
            with col_pdl:
                paid_excel_buf = BytesIO()
                with pd.ExcelWriter(paid_excel_buf, engine="openpyxl") as writer:
                    clean_paid = paid_df.drop(columns=[c for c in ["squad"] if c in paid_df.columns])
                    clean_paid.to_excel(writer, sheet_name="Paid_Standings", index=False)
                st.markdown("<div style='margin-top: 28px;'></div>", unsafe_allow_html=True)
                st.download_button(
                    label="📊 Export Excel Iuran",
                    data=paid_excel_buf.getvalue(),
                    file_name=f"FPL_Paid_League_{league_id_input}_GW{selected_gw}.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    key="dl_paid_excel",
                    use_container_width=True
                )
        
            with st.container(key="std_scroll_iuran"):
                # Table Header
                h_prank, h_porg, h_pteam, h_pmgr, h_pgw, h_ptot, h_por, h_pcap, h_ptx, h_pchip, h_phits, h_pval = st.columns(
                    [0.9, 0.8, 2.2, 2.0, 0.9, 0.9, 1.1, 1.8, 1.2, 0.9, 0.7, 1.0]
                )
                h_prank.markdown('<div class="std-col-head">Rank Iuran</div>', unsafe_allow_html=True)
                h_porg.markdown('<div class="std-col-head">Rank Asli</div>', unsafe_allow_html=True)
                h_pteam.markdown('<div class="std-col-head">Tim (Klik detail)</div>', unsafe_allow_html=True)
                h_pmgr.markdown('<div class="std-col-head">Manajer</div>', unsafe_allow_html=True)
                h_pgw.markdown('<div class="std-col-head">GW Pts</div>', unsafe_allow_html=True)
                h_ptot.markdown('<div class="std-col-head">Total</div>', unsafe_allow_html=True)
                h_por.markdown('<div class="std-col-head">Overall</div>', unsafe_allow_html=True)
                h_pcap.markdown('<div class="std-col-head">Kapten</div>', unsafe_allow_html=True)
                h_ptx.markdown('<div class="std-col-head">Transfer</div>', unsafe_allow_html=True)
                h_pchip.markdown('<div class="std-col-head">Chip</div>', unsafe_allow_html=True)
                h_phits.markdown('<div class="std-col-head">Hits</div>', unsafe_allow_html=True)
                h_pval.markdown('<div class="std-col-head">Nilai</div>', unsafe_allow_html=True)

                chips_data = data.get("chips_df")

                for _, row in display_paid_df.iterrows():
                    pr_val = int(row["Paid_Rank"])
                    med_cls = {1: "gold", 2: "silver", 3: "bronze"}.get(pr_val, "")

                    c_prank, c_porg, c_pteam, c_pmgr, c_pgw, c_ptot, c_por, c_pcap, c_ptx, c_pchip, c_phits, c_pval = st.columns(
                        [0.9, 0.8, 2.2, 2.0, 0.9, 0.9, 1.1, 1.8, 1.2, 0.9, 0.7, 1.0]
                    )

                    c_prank.markdown(f'<div style="padding: 6px 0;"><span class="rank-badge {med_cls}">{pr_val}</span></div>', unsafe_allow_html=True)
                    c_porg.markdown(f'<div class="std-muted" style="padding: 6px 0; font-size: 0.82rem;">#{row["Rank"]}</div>', unsafe_allow_html=True)

                    btn_label = f"**{_md_escape(row['Team Name'])}**"
                    if c_pteam.button(btn_label, key=f"paidmgr_{row['entry_id']}", help="Klik untuk membuka susunan squad & detail"):
                        show_manager_dialog(row, chips_data)
                    c_pmgr.markdown(f'<div class="std-muted" style="padding: 10px 0; font-style: italic; white-space: nowrap; overflow: hidden; text-overflow: ellipsis;">{html.escape(str(row["Manager"]))}</div>', unsafe_allow_html=True)

                    c_pgw.markdown(f'<div class="std-points" style="padding: 6px 0;">{row["GW Points"]}</div>', unsafe_allow_html=True)
                    c_ptot.markdown(f'<div class="std-total" style="padding: 6px 0;">{row["Total Points"]}</div>', unsafe_allow_html=True)

                    or_val = row.get("Overall Rank", "-")
                    or_fmt = f"{or_val:,}" if isinstance(or_val, (int, float)) else str(or_val)
                    c_por.markdown(f'<div class="std-muted" style="padding: 6px 0; font-size: 0.8rem;">{or_fmt}</div>', unsafe_allow_html=True)

                    c_pcap.markdown(f'<div style="padding: 6px 0; font-size: 0.82rem; color: #E2E8F0; white-space: nowrap; overflow: hidden; text-overflow: ellipsis;">{html.escape(str(row["Captain"]))}</div>', unsafe_allow_html=True)

                    # Quick Transfer Column
                    c_ptx.markdown(f'<div style="padding: 8px 0;">{format_quick_transfers(row)}</div>', unsafe_allow_html=True)

                    chip_val = str(row["Active Chip"])
                    if chip_val and chip_val != "-":
                        c_pchip.markdown(f'<div style="padding: 6px 0;"><span class="std-chip-tag" title="{html.escape(chip_val)}">{html.escape(_chip_short(chip_val))}</span></div>', unsafe_allow_html=True)
                    else:
                        c_pchip.markdown('<div class="std-muted" style="padding: 6px 0;">-</div>', unsafe_allow_html=True)

                    hits_val = row.get("Transfer Cost", 0) or 0
                    if hits_val:
                        c_phits.markdown(f'<div class="std-hit" style="padding: 6px 0;">-{hits_val}</div>', unsafe_allow_html=True)
                    else:
                        c_phits.markdown('<div class="std-muted" style="padding: 6px 0;">0</div>', unsafe_allow_html=True)

                    c_pval.markdown(f'<div class="std-muted" style="padding: 6px 0; font-size: 0.82rem; white-space: nowrap;">£{row.get("Team Value (£m)", 0):.1f}m</div>', unsafe_allow_html=True)

# ================= TAB: BURSA TRANSFER =================
with tab_transfers:
    st.markdown(f"### 🔁 Bursa Transfer Liga (Gameweek {selected_gw})")
    st.caption("Pantau pergerakan jual-beli pemain seluruh manajer, radar pemain terlaris, dan analisis untung-rugi transfer di Gameweek ini.")

    transfers_df = data.get("transfers_df", pd.DataFrame())
    top_in_df = data.get("top_transfers_in_df", pd.DataFrame())
    top_out_df = data.get("top_transfers_out_df", pd.DataFrame())

    if transfers_df.empty:
        st.info(f"💡 Tidak ada transfer pemain yang tercatat pada Gameweek {selected_gw} (atau belum ada data transfer untuk pekan ini).")
    else:
        # Transfer Market Summary Stats
        total_tx = len(transfers_df)
        total_hits_cost = standings_df["Transfer Cost"].sum() if not standings_df.empty else 0
        
        top_in_player = top_in_df.iloc[0]["Player"] if not top_in_df.empty else "-"
        top_in_count = top_in_df.iloc[0]["Transfers IN"] if not top_in_df.empty else 0
        
        top_out_player = top_out_df.iloc[0]["Player"] if not top_out_df.empty else "-"
        top_out_count = top_out_df.iloc[0]["Transfers OUT"] if not top_out_df.empty else 0

        best_tx = transfers_df.iloc[0] if not transfers_df.empty else None

        # 4 KPI Cards
        tk1, tk2, tk3, tk4 = st.columns(4)
        with tk1:
            st.markdown(f"""
            <div class="kpi-card kpi-accent-green">
                <div class="kpi-header">
                    <span class="kpi-label">Paling Laris (Top IN)</span>
                    <span style="color: #00FF87; font-weight: 800; font-size: 0.8rem;">🟢 IN</span>
                </div>
                <div class="kpi-value" style="font-size: 1.3rem;">{top_in_player}</div>
                <div class="kpi-subtext">Dibeli oleh <b>{top_in_count}</b> manajer liga</div>
            </div>
            """, unsafe_allow_html=True)
        with tk2:
            st.markdown(f"""
            <div class="kpi-card kpi-accent-pink">
                <div class="kpi-header">
                    <span class="kpi-label">Paling Dibuang (Top OUT)</span>
                    <span style="color: #ff6b85; font-weight: 800; font-size: 0.8rem;">🔴 OUT</span>
                </div>
                <div class="kpi-value" style="font-size: 1.3rem;">{top_out_player}</div>
                <div class="kpi-subtext">Dijual oleh <b>{top_out_count}</b> manajer liga</div>
            </div>
            """, unsafe_allow_html=True)
        with tk3:
            st.markdown(f"""
            <div class="kpi-card kpi-accent-cyan">
                <div class="kpi-header">
                    <span class="kpi-label">Best Transfer GW{selected_gw}</span>
                    <span style="color: #02EFFF; font-weight: 800; font-size: 0.8rem;">✨ TOP</span>
                </div>
                <div class="kpi-value" style="font-size: 1.25rem;">{best_tx['Player In'] if best_tx is not None else '-'}</div>
                <div class="kpi-subtext">{best_tx['Manager'] if best_tx is not None else '-'} (<b>+{best_tx['Net Gain']} pts</b>)</div>
            </div>
            """, unsafe_allow_html=True)
        with tk4:
            st.markdown(f"""
            <div class="kpi-card kpi-accent-purple">
                <div class="kpi-header">
                    <span class="kpi-label">Total Aktivitas Liga</span>
                    {SVG_ICONS['lightning']}
                </div>
                <div class="kpi-value" style="font-size: 1.3rem;">{total_tx} <span style="font-size: 0.9rem; color: #8c9ba5;">transfer</span></div>
                <div class="kpi-subtext">Total Hits Liga: <b>-{total_hits_cost} pts</b></div>
            </div>
            """, unsafe_allow_html=True)

        st.markdown("<div style='margin-bottom: 22px;'></div>", unsafe_allow_html=True)

        # Orientation & Filter Toggle Row
        col_c_head, col_c_tog = st.columns([3, 1.4])
        with col_c_head:
            st.markdown("##### 🛒 Top Aktivitas Transfer Pemain di Liga")
        with col_c_tog:
            tx_orient = st.radio(
                "Orientasi Chart:",
                ["Horizontal", "Vertikal"],
                horizontal=True,
                label_visibility="collapsed",
                key="tx_chart_orient_radio"
            )

        is_vertical = (tx_orient == "Vertikal")

        # Charts Row: Top IN vs Top OUT
        col_c1, col_c2 = st.columns(2)
        with col_c1:
            st.markdown("###### 🟢 Pemain Paling Banyak Dibeli (Top Transfers IN)")
            if not top_in_df.empty:
                plot_in_df = top_in_df.head(8)
                max_in = int(plot_in_df["Transfers IN"].max()) if not plot_in_df.empty else 1

                if is_vertical:
                    fig_in = px.bar(
                        plot_in_df,
                        x="Player",
                        y="Transfers IN",
                        text="Transfers IN",
                        color="Transfers IN",
                        color_continuous_scale=[[0, "#00A859"], [0.5, "#00D870"], [1, "#00FF87"]],
                        template="plotly_dark"
                    )
                    fig_in.update_traces(
                        textposition="outside",
                        texttemplate="<b>%{text}</b>",
                        textangle=0,
                        textfont=dict(size=13, color="#FFFFFF", family="Space Grotesk"),
                        cliponaxis=False
                    )
                    fig_in.update_layout(
                        showlegend=False,
                        coloraxis_showscale=False,
                        paper_bgcolor="rgba(0,0,0,0)",
                        plot_bgcolor="rgba(0,0,0,0)",
                        margin=dict(l=10, r=10, t=25, b=10),
                        height=350,
                        xaxis_title="",
                        yaxis_title="Jumlah Manajer Membeli",
                        xaxis=dict(tickangle=-35, tickfont=dict(size=11, color="#E2E8F0")),
                        yaxis=dict(showgrid=True, gridcolor="rgba(255,255,255,0.06)", dtick=1, range=[0, max_in + 0.5])
                    )
                else:
                    fig_in = px.bar(
                        plot_in_df,
                        x="Transfers IN",
                        y="Player",
                        orientation="h",
                        text="Transfers IN",
                        color="Transfers IN",
                        color_continuous_scale=[[0, "#00A859"], [0.5, "#00D870"], [1, "#00FF87"]],
                        template="plotly_dark"
                    )
                    fig_in.update_traces(
                        textposition="outside",
                        texttemplate="<b>%{text}</b>",
                        textangle=0,
                        textfont=dict(size=13, color="#FFFFFF", family="Space Grotesk"),
                        cliponaxis=False
                    )
                    fig_in.update_layout(
                        showlegend=False,
                        coloraxis_showscale=False,
                        paper_bgcolor="rgba(0,0,0,0)",
                        plot_bgcolor="rgba(0,0,0,0)",
                        margin=dict(l=10, r=30, t=15, b=10),
                        height=max(260, len(plot_in_df) * 38),
                        xaxis_title="Jumlah Manajer Membeli",
                        yaxis_title="",
                        yaxis=dict(autorange="reversed", tickfont=dict(size=12, color="#E2E8F0")),
                        xaxis=dict(showgrid=True, gridcolor="rgba(255,255,255,0.06)", dtick=1, range=[0, max_in + 0.65])
                    )
                st.plotly_chart(fig_in, use_container_width=True)

                st.markdown("<span style='font-size:0.82rem; color:#8c9ba5;'>💡 Klik nama pemain di bawah untuk melihat siapa saja manajer yang membeli:</span>", unsafe_allow_html=True)
                p_cols = st.columns(2)
                for idx, (_, prow) in enumerate(plot_in_df.iterrows()):
                    col_idx = idx % 2
                    if p_cols[col_idx].button(f"🟢 {prow['Player']} ({prow['Transfers IN']})", key=f"btn_in_{idx}_{prow['Player']}", use_container_width=True):
                        show_player_transfers_dialog(prow['Player'], "IN", transfers_df)
        
        with col_c2:
            st.markdown("###### 🔴 Pemain Paling Banyak Dijual (Top Transfers OUT)")
            if not top_out_df.empty:
                plot_out_df = top_out_df.head(8)
                max_out = int(plot_out_df["Transfers OUT"].max()) if not plot_out_df.empty else 1

                if is_vertical:
                    fig_out = px.bar(
                        plot_out_df,
                        x="Player",
                        y="Transfers OUT",
                        text="Transfers OUT",
                        color="Transfers OUT",
                        color_continuous_scale=[[0, "#E11D48"], [0.5, "#F43F5E"], [1, "#FF6B85"]],
                        template="plotly_dark"
                    )
                    fig_out.update_traces(
                        textposition="outside",
                        texttemplate="<b>%{text}</b>",
                        textangle=0,
                        textfont=dict(size=13, color="#FFFFFF", family="Space Grotesk"),
                        cliponaxis=False
                    )
                    fig_out.update_layout(
                        showlegend=False,
                        coloraxis_showscale=False,
                        paper_bgcolor="rgba(0,0,0,0)",
                        plot_bgcolor="rgba(0,0,0,0)",
                        margin=dict(l=10, r=10, t=25, b=10),
                        height=350,
                        xaxis_title="",
                        yaxis_title="Jumlah Manajer Menjual",
                        xaxis=dict(tickangle=-35, tickfont=dict(size=11, color="#E2E8F0")),
                        yaxis=dict(showgrid=True, gridcolor="rgba(255,255,255,0.06)", dtick=1, range=[0, max_out + 0.5])
                    )
                else:
                    fig_out = px.bar(
                        plot_out_df,
                        x="Transfers OUT",
                        y="Player",
                        orientation="h",
                        text="Transfers OUT",
                        color="Transfers OUT",
                        color_continuous_scale=[[0, "#E11D48"], [0.5, "#F43F5E"], [1, "#FF6B85"]],
                        template="plotly_dark"
                    )
                    fig_out.update_traces(
                        textposition="outside",
                        texttemplate="<b>%{text}</b>",
                        textangle=0,
                        textfont=dict(size=13, color="#FFFFFF", family="Space Grotesk"),
                        cliponaxis=False
                    )
                    fig_out.update_layout(
                        showlegend=False,
                        coloraxis_showscale=False,
                        paper_bgcolor="rgba(0,0,0,0)",
                        plot_bgcolor="rgba(0,0,0,0)",
                        margin=dict(l=10, r=30, t=15, b=10),
                        height=max(260, len(plot_out_df) * 38),
                        xaxis_title="Jumlah Manajer Menjual",
                        yaxis_title="",
                        yaxis=dict(autorange="reversed", tickfont=dict(size=12, color="#E2E8F0")),
                        xaxis=dict(showgrid=True, gridcolor="rgba(255,255,255,0.06)", dtick=1, range=[0, max_out + 0.65])
                    )
                st.plotly_chart(fig_out, use_container_width=True)

                st.markdown("<span style='font-size:0.82rem; color:#8c9ba5;'>💡 Klik nama pemain di bawah untuk melihat siapa saja manajer yang menjual:</span>", unsafe_allow_html=True)
                p_cols_out = st.columns(2)
                for idx, (_, prow) in enumerate(plot_out_df.iterrows()):
                    col_idx = idx % 2
                    if p_cols_out[col_idx].button(f"🔴 {prow['Player']} ({prow['Transfers OUT']})", key=f"btn_out_{idx}_{prow['Player']}", use_container_width=True):
                        show_player_transfers_dialog(prow['Player'], "OUT", transfers_df)

        st.markdown("---")
        st.markdown("##### 📋 Tabel Rekap Transfer Seluruh Manajer")

        col_ts, col_tdl = st.columns([2, 1])
        with col_ts:
            tx_search = st.text_input("🔍 Cari Transfer (Manajer / Pemain):", "", placeholder="Ketik nama manajer / pemain...", key="tx_search_input")
        
        display_tx_df = transfers_df.copy()
        if tx_search:
            display_tx_df = display_tx_df[
                display_tx_df["Manager"].str.contains(tx_search, case=False, na=False) |
                display_tx_df["Team Name"].str.contains(tx_search, case=False, na=False) |
                display_tx_df["Player In"].str.contains(tx_search, case=False, na=False) |
                display_tx_df["Player Out"].str.contains(tx_search, case=False, na=False)
            ]

        with col_tdl:
            tx_excel_buf = BytesIO()
            with pd.ExcelWriter(tx_excel_buf, engine="openpyxl") as writer:
                display_tx_df.to_excel(writer, sheet_name="Transfers_GW", index=False)
            st.markdown("<div style='margin-top: 28px;'></div>", unsafe_allow_html=True)
            st.download_button(
                label="📊 Export Excel Transfer",
                data=tx_excel_buf.getvalue(),
                file_name=f"FPL_Transfers_{league_id_input}_GW{selected_gw}.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                key="dl_tx_excel",
                use_container_width=True
            )

        if not display_tx_df.empty:
            # Custom sharp styled table for transfers
            h_tmgr, h_tin, h_tout, h_thit, h_tgain = st.columns([2.5, 2.5, 2.5, 1.0, 1.5])
            h_tmgr.markdown('<div class="std-col-head">Manajer & Tim</div>', unsafe_allow_html=True)
            h_tin.markdown('<div class="std-col-head">🟢 Pemain Masuk (IN)</div>', unsafe_allow_html=True)
            h_tout.markdown('<div class="std-col-head">🔴 Pemain Keluar (OUT)</div>', unsafe_allow_html=True)
            h_thit.markdown('<div class="std-col-head">Hits</div>', unsafe_allow_html=True)
            h_tgain.markdown('<div class="std-col-head">Dampak Poin (Net)</div>', unsafe_allow_html=True)

            chips_data = data.get("chips_df")

            # Group consecutive rows by manager so their name/team only
            # renders once, with every transfer they made listed beneath it.
            for entry_id, tx_group in display_tx_df.groupby("entry_id", sort=False):
              is_first_tx = True
              for _, tx in tx_group.iterrows():
                c_tmgr, c_tin, c_tout, c_thit, c_tgain = st.columns([2.5, 2.5, 2.5, 1.0, 1.5])

                if is_first_tx:
                    btn_lbl = f"**{_md_escape(tx['Team Name'])}**\n\n_{_md_escape(tx['Manager'])}_"
                    mgr_row = standings_df[standings_df["entry_id"] == tx["entry_id"]].iloc[0] if not standings_df.empty and (standings_df["entry_id"] == tx["entry_id"]).any() else None
                    if c_tmgr.button(btn_lbl, key=f"txmgr_{tx['entry_id']}_{tx['Player In'][:4]}_{tx['Player Out'][:4]}", help="Buka detail manajer"):
                        if mgr_row is not None:
                            show_manager_dialog(mgr_row, chips_data)
                    is_first_tx = False
                else:
                    c_tmgr.markdown('<div style="padding: 14px 0; text-align: center; color: var(--text-faint); font-size: 1.1rem;">↳</div>', unsafe_allow_html=True)

                # Player IN
                c_tin.markdown(f"""
                <div style="padding: 6px 0;">
                    <b style="color: #00FF87;">🟢 {html.escape(tx['Player In'])}</b><br>
                    <span style="font-size: 0.76rem; color: #8c9ba5;">£{tx['In Price']:.1f}m · <b style="color: #F5F7FA;">{tx['In Pts']} pts</b> di GW ini</span>
                </div>
                """, unsafe_allow_html=True)

                # Player OUT
                c_tout.markdown(f"""
                <div style="padding: 6px 0;">
                    <b style="color: #ff6b85;">🔴 {html.escape(tx['Player Out'])}</b><br>
                    <span style="font-size: 0.76rem; color: #8c9ba5;">£{tx['Out Price']:.1f}m · <b style="color: #F5F7FA;">{tx['Out Pts']} pts</b> di GW ini</span>
                </div>
                """, unsafe_allow_html=True)

                # Hits
                hit_val = tx['Transfer Cost']
                if hit_val > 0:
                    c_thit.markdown(f'<div class="std-hit" style="padding: 10px 0;">-{hit_val} pts</div>', unsafe_allow_html=True)
                else:
                    c_thit.markdown('<div class="std-muted" style="padding: 10px 0;">Free</div>', unsafe_allow_html=True)

                # Net Gain
                net_g = tx['Net Gain']
                if net_g > 0:
                    gain_html = f'<span style="color: #00FF87; font-weight: 800; font-family: Space Grotesk, sans-serif; font-size: 1.05rem;">+{net_g} pts</span> <span style="font-size: 0.72rem; color: #00FF87;">(Untung)</span>'
                elif net_g < 0:
                    gain_html = f'<span style="color: #ff6b85; font-weight: 800; font-family: Space Grotesk, sans-serif; font-size: 1.05rem;">{net_g} pts</span> <span style="font-size: 0.72rem; color: #ff6b85;">(Rugi)</span>'
                else:
                    gain_html = f'<span style="color: var(--text-muted); font-weight: 700; font-family: Space Grotesk, sans-serif;">0 pts</span>'

                c_tgain.markdown(f'<div style="padding: 10px 0;">{gain_html}</div>', unsafe_allow_html=True)

# ================= TAB 2: TRENDS & CHARTS =================
with tab2:
    st.markdown("### 📈 Grafik Perjalanan & Performa Musim")
    history_df = data.get("history_df", pd.DataFrame())

    if history_df.empty:
        st.info("Data riwayat gameweek akan muncul setelah gameweek berjalan dan ada pertandingan yang selesai.")
    else:
        # Pre-compute season rankings & metrics
        hist_enhanced = history_df.copy()
        hist_enhanced["league_rank"] = hist_enhanced.groupby("gameweek")["total_points"].rank(ascending=False, method="min").astype(int)
        leader_pts_per_gw = hist_enhanced.groupby("gameweek")["total_points"].transform("max")
        hist_enhanced["gap_to_leader"] = hist_enhanced["total_points"] - leader_pts_per_gw

        league_avg_per_gw = hist_enhanced.groupby("gameweek").agg(
            avg_total_points=("total_points", "mean"),
            avg_gw_points=("gw_points", "mean")
        ).reset_index()

        # ----------------- 4 KPI SEASON HIGHLIGHT CARDS -----------------
        leader_team = standings_df.iloc[0]["Team Name"] if not standings_df.empty else "-"
        leader_pts = standings_df.iloc[0]["Total Points"] if not standings_df.empty and "Total Points" in standings_df.columns else 0
        gap_p2 = (standings_df.iloc[0]["Total Points"] - standings_df.iloc[1]["Total Points"]) if len(standings_df) > 1 else 0

        first_gw = hist_enhanced["gameweek"].min()
        last_gw = hist_enhanced["gameweek"].max()
        first_ranks = hist_enhanced[hist_enhanced["gameweek"] == first_gw].set_index("entry_id")["league_rank"]
        last_ranks = hist_enhanced[hist_enhanced["gameweek"] == last_gw].set_index("entry_id")["league_rank"]
        common_ids = first_ranks.index.intersection(last_ranks.index)

        best_climber_name = "-"
        best_climber_delta = 0
        if len(common_ids) > 0:
            rank_deltas = (first_ranks.loc[common_ids] - last_ranks.loc[common_ids]).sort_values(ascending=False)
            if not rank_deltas.empty and rank_deltas.iloc[0] > 0:
                best_climber_id = rank_deltas.index[0]
                best_climber_delta = int(rank_deltas.iloc[0])
                best_climber_name = hist_enhanced[hist_enhanced["entry_id"] == best_climber_id]["team_name"].iloc[0]
            else:
                best_climber_name = standings_df.iloc[0]["Team Name"] if not standings_df.empty else "-"
                best_climber_delta = 0

        best_gw_row = hist_enhanced.loc[hist_enhanced["gw_points"].idxmax()] if not hist_enhanced.empty else None
        current_league_avg = standings_df["Total Points"].mean() if not standings_df.empty and "Total Points" in standings_df.columns else 0

        sk1, sk2, sk3, sk4 = st.columns(4)
        with sk1:
            st.markdown(f"""
            <div class="kpi-card kpi-accent-purple">
                <div class="kpi-header">
                    <span class="kpi-label">Leader Klasemen</span>
                    {SVG_ICONS['trophy']}
                </div>
                <div class="kpi-value" style="font-size: 1.25rem;">{leader_team}</div>
                <div class="kpi-subtext">Total: <b>{leader_pts} pts</b> (unggul +{gap_p2} pts dari P2)</div>
            </div>
            """, unsafe_allow_html=True)

        with sk2:
            st.markdown(f"""
            <div class="kpi-card kpi-accent-green">
                <div class="kpi-header">
                    <span class="kpi-label">Rocket of the Season</span>
                    <span style="color: #00FF87; font-weight: 800; font-size: 0.8rem;">🚀 NAIK</span>
                </div>
                <div class="kpi-value" style="font-size: 1.25rem;">{best_climber_name}</div>
                <div class="kpi-subtext">Melesat <b>+{best_climber_delta} posisi</b> sejak GW{first_gw}</div>
            </div>
            """, unsafe_allow_html=True)

        with sk3:
            st.markdown(f"""
            <div class="kpi-card kpi-accent-cyan">
                <div class="kpi-header">
                    <span class="kpi-label">Rekor Skor 1 GW</span>
                    {SVG_ICONS['flame']}
                </div>
                <div class="kpi-value" style="font-size: 1.25rem;">{best_gw_row['gw_points'] if best_gw_row is not None else '-'} pts</div>
                <div class="kpi-subtext">{best_gw_row['team_name'] if best_gw_row is not None else '-'} (GW{best_gw_row['gameweek'] if best_gw_row is not None else '-'})</div>
            </div>
            """, unsafe_allow_html=True)

        with sk4:
            st.markdown(f"""
            <div class="kpi-card kpi-accent-pink">
                <div class="kpi-header">
                    <span class="kpi-label">Rata-Rata Total Liga</span>
                    {SVG_ICONS['chart']}
                </div>
                <div class="kpi-value" style="font-size: 1.25rem;">{current_league_avg:.1f} <span style="font-size: 0.9rem; color: #8c9ba5;">pts</span></div>
                <div class="kpi-subtext">Benchmark rata-rata seluruh manajer</div>
            </div>
            """, unsafe_allow_html=True)

        st.markdown("<div style='margin-bottom: 22px;'></div>", unsafe_allow_html=True)

        # ----------------- CONTROLS -----------------
        all_teams_in_order = standings_df["Team Name"].tolist() if not standings_df.empty else []
        leader_team_name = all_teams_in_order[0] if all_teams_in_order else ""
        team_rank_map = {name: idx + 1 for idx, name in enumerate(all_teams_in_order)}

        # Mini Podium Summary Strip
        if not standings_df.empty and len(standings_df) >= 3:
            p1 = standings_df.iloc[0]
            p2 = standings_df.iloc[1]
            p3 = standings_df.iloc[2]
            gap2 = p1["Total Points"] - p2["Total Points"]
            gap3 = p1["Total Points"] - p3["Total Points"]
            st.markdown(f"""
            <div style="display:flex; flex-wrap:wrap; gap:10px; margin-bottom:14px;">
                <div style="flex:1; min-width:170px; background:linear-gradient(135deg, rgba(255,184,0,0.14), rgba(255,184,0,0.03)); border:1px solid rgba(255,184,0,0.45); border-radius:8px; padding:9px 12px;">
                    <div style="font-size:10px; text-transform:uppercase; letter-spacing:0.5px; color:#FFB800; font-weight:700;">🥇 Pemuncak (#1)</div>
                    <div style="font-size:14px; font-weight:800; color:#FFFFFF; white-space:nowrap; overflow:hidden; text-overflow:ellipsis;">{html.escape(p1['Team Name'])}</div>
                    <div style="font-size:12px; color:#FCD34D; font-weight:700;">{p1['Total Points']} pts <span style="color:#94A3B8; font-weight:400; font-size:11px;">(+{gap2} dari P2)</span></div>
                </div>
                <div style="flex:1; min-width:170px; background:linear-gradient(135deg, rgba(0,242,254,0.12), rgba(0,242,254,0.02)); border:1px solid rgba(0,242,254,0.35); border-radius:8px; padding:9px 12px;">
                    <div style="font-size:10px; text-transform:uppercase; letter-spacing:0.5px; color:#00F2FE; font-weight:700;">🥈 Posisi #2</div>
                    <div style="font-size:14px; font-weight:800; color:#FFFFFF; white-space:nowrap; overflow:hidden; text-overflow:ellipsis;">{html.escape(p2['Team Name'])}</div>
                    <div style="font-size:12px; color:#67E8F9; font-weight:700;">{p2['Total Points']} pts <span style="color:#F43F5E; font-weight:500; font-size:11px;">(-{gap2} pts)</span></div>
                </div>
                <div style="flex:1; min-width:170px; background:linear-gradient(135deg, rgba(16,185,129,0.12), rgba(16,185,129,0.02)); border:1px solid rgba(16,185,129,0.35); border-radius:8px; padding:9px 12px;">
                    <div style="font-size:10px; text-transform:uppercase; letter-spacing:0.5px; color:#10B981; font-weight:700;">🥉 Posisi #3</div>
                    <div style="font-size:14px; font-weight:800; color:#FFFFFF; white-space:nowrap; overflow:hidden; text-overflow:ellipsis;">{html.escape(p3['Team Name'])}</div>
                    <div style="font-size:12px; color:#6EE7B7; font-weight:700;">{p3['Total Points']} pts <span style="color:#F43F5E; font-weight:500; font-size:11px;">(-{gap3} pts)</span></div>
                </div>
                <div style="flex:1; min-width:170px; background:linear-gradient(135deg, rgba(56,189,248,0.10), rgba(56,189,248,0.02)); border:1px dashed rgba(56,189,248,0.4); border-radius:8px; padding:9px 12px;">
                    <div style="font-size:10px; text-transform:uppercase; letter-spacing:0.5px; color:#38BDF8; font-weight:700;">⚡ Rata-Rata Liga</div>
                    <div style="font-size:14px; font-weight:800; color:#FFFFFF;">Benchmark Divisi</div>
                    <div style="font-size:12px; color:#BAE6FD; font-weight:700;">{current_league_avg:.1f} pts</div>
                </div>
            </div>
            """, unsafe_allow_html=True)

        col_ctrl1, col_ctrl2, col_ctrl3 = st.columns([1.5, 1.0, 1.3])
        with col_ctrl1:
            chart_type = st.selectbox(
                "Pilih Tampilan Grafik:", 
                [
                    "🏆 Perebutan Peringkat Liga (Rank Race)",
                    "📈 Akumulasi Total Poin (+ Benchmark Liga)",
                    "🎯 Selisih Poin vs Pemuncak (Gap to Leader)",
                    "⚡ Skor Poin Per Gameweek",
                    "🌍 Pergerakan Overall Rank Dunia"
                ],
                index=1
            )

        with col_ctrl2:
            team_selection_mode = st.radio(
                "Mode Filter Tim:",
                ["Top Manajer", "Pilih Tim Manual"],
                horizontal=True
            )

        with col_ctrl3:
            highlight_team = st.selectbox(
                "🎯 Sorot Tim Tertentu (Focus Mode):",
                ["🌟 Tampilkan Semua Berwarna"] + all_teams_in_order,
                index=0,
                help="Pilih satu tim untuk disorot jelas & berpendar neon hijau. Tim lainnya akan dibuat redup agar grafik tidak berantakan (anti-spaghetti)."
            )

        col_sub1, col_sub2, col_sub3 = st.columns([1.6, 1.1, 1.1])
        with col_sub1:
            if team_selection_mode == "Top Manajer":
                top_mgrs_count = st.slider(
                    "Jumlah Manajer Teratas yang Ditampilkan:", 
                    min_value=3, 
                    max_value=min(25, total_managers), 
                    value=min(10, total_managers),
                    help="Geser untuk mengatur berapa banyak tim teratas yang ingin dibandingkan."
                )
                selected_teams = standings_df.head(top_mgrs_count)["Team Name"].tolist()
            else:
                default_picks = all_teams_in_order[:min(5, len(all_teams_in_order))]
                selected_teams = st.multiselect(
                    "Pilih Tim yang Ingin Dibandingkan (Head-to-Head):",
                    options=all_teams_in_order,
                    default=default_picks
                )
                if not selected_teams:
                    selected_teams = default_picks

        with col_sub2:
            show_direct_labels = st.toggle(
                "🏷️ Label di Ujung Garis",
                value=True,
                help="Tampilkan nama tim dan poin langsung di ujung kanan grafik sehingga tidak perlu mencari di legenda bawah."
            )

        with col_sub3:
            show_league_avg = st.toggle(
                "⚡ Garis Rata-Rata Liga",
                value=True,
                help="Tampilkan garis putus-putus acuan benchmark rata-rata liga."
            )

        # Ensure highlighted team is included in plot
        if highlight_team != "🌟 Tampilkan Semua Berwarna" and highlight_team not in selected_teams:
            selected_teams.append(highlight_team)

        # Tiered visual hierarchy palette (Gold #1, Cyan #2, Emerald #3, followed by distinctive cyber accents)
        TIERED_PALETTE = [
            "#FFB800", "#00F2FE", "#10B981", "#8B5CF6", "#F43F5E",
            "#FB923C", "#38BDF8", "#D946EF", "#A3E635", "#C084FC",
            "#FBBF24", "#2DD4BF", "#F472B6", "#60A5FA", "#E879F9",
            "#34D399", "#A78BFA", "#F87171", "#4ADE80", "#38BDF8"
        ]

        # Construct Plotly Figure with go.Figure
        fig = go.Figure()

        endpoint_labels = []

        for idx, t in enumerate(selected_teams):
            t_sub = hist_enhanced[hist_enhanced["team_name"] == t].sort_values("gameweek")
            if t_sub.empty:
                continue

            is_hl = (t == highlight_team)
            is_ldr = (t == leader_team_name)
            current_rank = team_rank_map.get(t, idx + 1)

            if highlight_team != "🌟 Tampilkan Semua Berwarna":
                if is_hl:
                    color = "#00FF87"
                    width = 4.2
                    marker_sz = 9
                    opacity = 1.0
                elif is_ldr:
                    color = "#FFD700"
                    width = 2.8
                    marker_sz = 6
                    opacity = 0.85
                else:
                    color = TIERED_PALETTE[idx % len(TIERED_PALETTE)]
                    width = 1.3
                    marker_sz = 3.5
                    opacity = 0.18
            else:
                color = TIERED_PALETTE[idx % len(TIERED_PALETTE)]
                if is_ldr:
                    width = 3.6
                    marker_sz = 8
                    opacity = 1.0
                elif current_rank == 2:
                    width = 3.0
                    marker_sz = 7
                    opacity = 0.95
                elif current_rank == 3:
                    width = 2.8
                    marker_sz = 7
                    opacity = 0.92
                else:
                    width = 2.2
                    marker_sz = 5.5
                    opacity = 0.80

            if chart_type.startswith("🏆"):
                y_col = "league_rank"
                unit = ""
                ht = f"<b>#{current_rank} {html.escape(t)}</b><br>Gameweek %{{x}}<br>Peringkat Liga: <b>#%{{y}}</b><extra></extra>"
            elif chart_type.startswith("📈"):
                y_col = "total_points"
                unit = "pts"
                ht = f"<b>#{current_rank} {html.escape(t)}</b><br>Gameweek %{{x}}<br>Total Poin: <b>%{{y}} pts</b><extra></extra>"
            elif chart_type.startswith("🎯"):
                y_col = "gap_to_leader"
                unit = "pts"
                ht = f"<b>#{current_rank} {html.escape(t)}</b><br>Gameweek %{{x}}<br>Selisih vs #1: <b>%{{y}} pts</b><extra></extra>"
            elif chart_type.startswith("⚡"):
                y_col = "gw_points"
                unit = "pts"
                ht = f"<b>#{current_rank} {html.escape(t)}</b><br>Gameweek %{{x}}<br>Skor GW: <b>%{{y}} pts</b><extra></extra>"
            else:
                y_col = "overall_rank"
                unit = ""
                ht = f"<b>#{current_rank} {html.escape(t)}</b><br>Gameweek %{{x}}<br>Overall Rank: <b>#%{{y:,}}</b><extra></extra>"

            fill_kwargs = {}
            if is_ldr and chart_type.startswith("📈") and highlight_team == "🌟 Tampilkan Semua Berwarna":
                fill_kwargs = dict(fill="tozeroy", fillcolor="rgba(255, 184, 0, 0.04)")

            fig.add_trace(go.Scatter(
                x=t_sub["gameweek"],
                y=t_sub[y_col],
                name=f"#{current_rank} {t}",
                mode="lines+markers",
                line=dict(color=color, width=width, shape="spline", smoothing=0.65),
                marker=dict(
                    size=marker_sz,
                    color=color,
                    line=dict(width=1.2, color="#0F172A")
                ),
                opacity=opacity,
                hovertemplate=ht,
                showlegend=(not show_direct_labels) or (highlight_team != "🌟 Tampilkan Semua Berwarna"),
                **fill_kwargs
            ))

            last_row = t_sub.iloc[-1]
            endpoint_labels.append({
                "team": t,
                "x": int(last_row["gameweek"]),
                "y": float(last_row[y_col]),
                "rank": current_rank,
                "color": color,
                "is_hl": is_hl,
                "is_ldr": is_ldr
            })

        # Benchmarks
        if show_league_avg and not league_avg_per_gw.empty:
            if chart_type.startswith("📈"):
                avg_y = league_avg_per_gw["avg_total_points"].round(1)
                fig.add_trace(go.Scatter(
                    x=league_avg_per_gw["gameweek"],
                    y=avg_y,
                    name="⚡ Rata-Rata Liga",
                    mode="lines",
                    line=dict(color="#38BDF8", width=2.2, dash="dash"),
                    hovertemplate="<b>⚡ Rata-Rata Liga</b><br>Gameweek %{x}<br>Rata-rata: <b>%{y} pts</b><extra></extra>",
                    showlegend=True
                ))
                if show_direct_labels and len(avg_y) > 0:
                    last_avg_x = int(league_avg_per_gw["gameweek"].iloc[-1])
                    last_avg_y = float(avg_y.iloc[-1])
                    fig.add_annotation(
                        x=last_avg_x + 0.1,
                        y=last_avg_y,
                        text=f"<b>⚡ Avg Liga</b> <span style='color:#38BDF8; font-weight:700;'>{last_avg_y:.0f} pts</span>",
                        showarrow=False,
                        xanchor="left",
                        yanchor="middle",
                        font=dict(size=9.5, color="#94A3B8", family="Space Grotesk, sans-serif"),
                        bgcolor="rgba(15, 23, 42, 0.78)",
                        bordercolor="rgba(56, 189, 248, 0.45)",
                        borderwidth=1,
                        borderpad=2.5
                    )
            elif chart_type.startswith("⚡"):
                avg_gw = league_avg_per_gw["avg_gw_points"].round(1)
                fig.add_trace(go.Scatter(
                    x=league_avg_per_gw["gameweek"],
                    y=avg_gw,
                    name="⚡ Rata-Rata Liga",
                    mode="lines",
                    line=dict(color="#38BDF8", width=2.2, dash="dash"),
                    hovertemplate="<b>⚡ Rata-Rata Liga</b><br>Gameweek %{x}<br>Rata-rata: <b>%{y} pts</b><extra></extra>",
                    showlegend=True
                ))
        elif chart_type.startswith("🎯"):
            fig.add_hline(y=0, line_dash="dash", line_color="#FFD700", line_width=1.5, annotation_text="👑 Posisi #1 (Leader)", annotation_position="top left", annotation_font_color="#FFD700")

        # Direct End-of-Line Badges with Anti-Collision
        if show_direct_labels and endpoint_labels:
            is_rank_metric = (chart_type.startswith("🏆") or chart_type.startswith("🌍"))
            endpoint_labels.sort(key=lambda item: item["y"], reverse=(not is_rank_metric))

            y_vals = [item["y"] for item in endpoint_labels]
            y_span = (max(y_vals) - min(y_vals)) if len(y_vals) > 1 and max(y_vals) != min(y_vals) else 20.0
            min_gap = max(0.5 if is_rank_metric else 6.0, y_span * (0.045 if not is_rank_metric else 0.04))

            adj_y = list(y_vals)
            for _ in range(8):
                for i in range(len(adj_y) - 1):
                    if is_rank_metric:
                        gap = adj_y[i+1] - adj_y[i]
                        if gap < min_gap:
                            shift = (min_gap - gap) / 2.0
                            adj_y[i] -= shift
                            adj_y[i+1] += shift
                    else:
                        gap = adj_y[i] - adj_y[i+1]
                        if gap < min_gap:
                            shift = (min_gap - gap) / 2.0
                            adj_y[i] += shift
                            adj_y[i+1] -= shift

            for idx_e, item in enumerate(endpoint_labels):
                t_name = item["team"]
                orig_y = item["y"]
                target_y = adj_y[idx_e]
                t_color = item["color"]
                r_num = item["rank"]

                if r_num == 1:
                    badge = "🥇"
                elif r_num == 2:
                    badge = "🥈"
                elif r_num == 3:
                    badge = "🥉"
                else:
                    badge = f"{r_num}."

                if is_rank_metric:
                    disp_val = f"#{int(round(orig_y))}"
                elif chart_type.startswith("🎯"):
                    disp_val = f"{int(round(orig_y))} pts" if orig_y == 0 else f"{int(round(orig_y))} pts"
                else:
                    disp_val = f"{int(round(orig_y))} pts"

                short_t = t_name if len(t_name) <= 15 else t_name[:13] + "…"

                fig.add_annotation(
                    x=item["x"] + 0.1,
                    y=target_y,
                    text=f"<b>{badge} {html.escape(short_t)}</b> <span style='color:{t_color}; font-weight:800;'>{disp_val}</span>",
                    showarrow=False,
                    xanchor="left",
                    yanchor="middle",
                    font=dict(size=10.5, color="#F8FAFC", family="Space Grotesk, sans-serif"),
                    bgcolor="rgba(15, 23, 42, 0.85)",
                    bordercolor=t_color,
                    borderwidth=1.2,
                    borderpad=3.2
                )

        # Focus mode annotations (if focus is active and direct labels are off)
        if not show_direct_labels and highlight_team != "🌟 Tampilkan Semua Berwarna":
            hl_sub = hist_enhanced[hist_enhanced["team_name"] == highlight_team].sort_values("gameweek")
            if not hl_sub.empty:
                last_p = hl_sub.iloc[-1]
                last_x = last_p["gameweek"]
                last_y = last_p[y_col]
                val_disp = f"#{last_y}" if "rank" in y_col else f"{last_y} pts"
                fig.add_annotation(
                    x=last_x,
                    y=last_y,
                    text=f" 🎯 <b>{highlight_team}</b> ({val_disp})",
                    showarrow=True,
                    arrowhead=2,
                    arrowsize=1,
                    arrowwidth=2,
                    arrowcolor="#00FF87",
                    ax=45,
                    ay=-22,
                    font=dict(size=11, color="#FFFFFF", family="Space Grotesk"),
                    bgcolor="rgba(0, 255, 135, 0.25)",
                    bordercolor="#00FF87",
                    borderwidth=1.5,
                    borderpad=4
                )

        max_gw_val = int(hist_enhanced["gameweek"].max()) if not hist_enhanced.empty else 8
        min_gw_val = int(hist_enhanced["gameweek"].min()) if not hist_enhanced.empty else 1
        x_range = [min_gw_val - 0.15, max_gw_val + (1.95 if show_direct_labels else 0.35)]

        # Plotly Layout
        fig.update_layout(
            template="plotly_dark",
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            hovermode="x unified" if len(selected_teams) <= 5 else "closest",
            legend=dict(
                orientation="h",
                y=-0.16,
                x=0.5,
                xanchor="center",
                font=dict(size=10.5, color="#CBD5E1")
            ),
            margin=dict(l=15, r=20 if not show_direct_labels else 25, t=25, b=35),
            height=510,
            font=dict(family="Space Grotesk, sans-serif", color="#D1D8E0"),
            xaxis=dict(
                dtick=1,
                tick0=1,
                range=x_range,
                tickmode="linear",
                tickprefix="GW ",
                title="",
                showgrid=True,
                gridcolor="rgba(255,255,255,0.05)"
            ),
            yaxis=dict(
                showgrid=True,
                gridcolor="rgba(255,255,255,0.05)",
                title=""
            )
        )

        if chart_type.startswith("🏆") or chart_type.startswith("🌍"):
            fig.update_yaxes(autorange="reversed")
            if chart_type.startswith("🏆"):
                fig.update_yaxes(dtick=1)

        st.plotly_chart(fig, use_container_width=True)

        # Helpful contextual caption tip
        if chart_type.startswith("🏆"):
            st.caption("💡 **Tips Bump Chart:** Menampilkan perebutan peringkat klasemen liga dari pekan ke pekan. Peringkat 1 (#1) berada di posisi paling atas. Terlihat jelas siapa yang konsisten di puncak dan siapa yang sedang merangkak naik.")
        elif chart_type.startswith("📈"):
            st.caption("💡 **Tips Akumulasi:** Garis putus-putus biru langit adalah **Benchmark Rata-Rata Liga**. Tim yang grafiknya berada di atas garis ini berarti tampil di atas standar rata-rata liga.")
        elif chart_type.startswith("🎯"):
            st.caption("💡 **Tips Gap to Leader:** Garis emas di angka 0 adalah posisi Pemuncak Klasemen (#1). Angka negatif menunjukkan berapa selisih poin yang harus Anda pangkas untuk merebut posisi puncak.")
        elif chart_type.startswith("⚡"):
            st.caption("💡 **Tips Poin Mingguan:** Mengamati konsistensi fluktuasi skor per gameweek dibanding rata-rata poin mingguan liga.")
        else:
            st.caption("💡 **Tips Overall Rank Dunia:** Posisi peringkat Anda di antara 11+ juta manajer FPL sedunia. Semakin ke atas grafiknya, semakin tinggi peringkat dunia Anda.")

# ================= TAB WINNERS: REKAP PEMENANG MINGGUAN =================
with tab_winners:
    st.markdown("### 🏆 Rekap Pemenang Mingguan (Weekly Top Scorers)")
    st.caption("Daftar manajer peraih skor poin tertinggi di setiap Gameweek dari GW1 sampai pekan terkini.")

    weekly_winners_df = data.get("weekly_winners_df", pd.DataFrame())
    if not weekly_winners_df.empty:
        # Quick Hall of Fame KPIs
        win_counts = {}
        for winners_str in weekly_winners_df["Top Scorer (Tim & Manajer)"]:
            for w_name in str(winners_str).split(" & "):
                w_clean = w_name.strip()
                if w_clean:
                    win_counts[w_clean] = win_counts.get(w_clean, 0) + 1
        top_champ_name, top_champ_cnt = max(win_counts.items(), key=lambda x: x[1]) if win_counts else ("-", 0)
        best_wk_row = weekly_winners_df.loc[weekly_winners_df["Skor Tertinggi"].idxmax()]
        avg_win_score = weekly_winners_df["Skor Tertinggi"].mean()

        wk1, wk2, wk3 = st.columns(3)
        with wk1:
            st.markdown(f"""
            <div class="kpi-card kpi-accent-purple">
                <div class="kpi-header"><span class="kpi-label">Juara Mingguan Terbanyak</span>{SVG_ICONS['crown']}</div>
                <div class="kpi-value" style="color: #00FF87;">{top_champ_cnt}x</div>
                <div class="kpi-subtext"><b>{html.escape(top_champ_name)}</b></div>
            </div>
            """, unsafe_allow_html=True)
        with wk2:
            st.markdown(f"""
            <div class="kpi-card kpi-accent-green">
                <div class="kpi-header"><span class="kpi-label">Rekor Skor GW Tertinggi</span>{SVG_ICONS['flame']}</div>
                <div class="kpi-value" style="color: #02EFFF;">{int(best_wk_row['Skor Tertinggi'])} pts</div>
                <div class="kpi-subtext"><b>{html.escape(str(best_wk_row['Gameweek']))}</b> — {html.escape(str(best_wk_row['Top Scorer (Tim & Manajer)']))}</div>
            </div>
            """, unsafe_allow_html=True)
        with wk3:
            st.markdown(f"""
            <div class="kpi-card kpi-accent-cyan">
                <div class="kpi-header"><span class="kpi-label">Rata-Rata Skor Juara</span>{SVG_ICONS['trophy']}</div>
                <div class="kpi-value" style="color: #FFE27A;">{avg_win_score:.1f} pts</div>
                <div class="kpi-subtext">Dari total <b>{len(weekly_winners_df)}</b> gameweek</div>
            </div>
            """, unsafe_allow_html=True)

        st.markdown("<div style='margin-top: 16px;'></div>", unsafe_allow_html=True)

        col_ws, col_wdl = st.columns([2, 1])
        with col_ws:
            w_search = st.text_input("🔍 Cari Manajer / Tim Pemenang:", "", placeholder="Ketik nama manajer / tim...", key="winner_search_input")

        display_win_df = weekly_winners_df.copy()
        if w_search:
            display_win_df = display_win_df[
                display_win_df["Top Scorer (Tim & Manajer)"].str.contains(w_search, case=False, na=False)
            ]

        with col_wdl:
            win_excel_buf = BytesIO()
            with pd.ExcelWriter(win_excel_buf, engine="openpyxl") as writer:
                clean_win = display_win_df.drop(columns=[c for c in ["_gw_num"] if c in display_win_df.columns])
                clean_win.to_excel(writer, sheet_name="Weekly_Winners", index=False)
            st.markdown("<div style='margin-top: 28px;'></div>", unsafe_allow_html=True)
            st.download_button(
                label="📊 Download Excel Pemenang (.xlsx)",
                data=win_excel_buf.getvalue(),
                file_name=f"FPL_Weekly_Winners_{league_id_input}.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                key="dl_weekly_winners_excel",
                use_container_width=True
            )

        # Display table
        view_win_cols = [
            "Gameweek",
            "Top Scorer (Tim & Manajer)",
            "Skor Tertinggi",
            "Rata-Rata Liga",
            "Selisih vs Rata-Rata",
            "Status"
        ]
        final_win_df = display_win_df[[c for c in view_win_cols if c in display_win_df.columns]].reset_index(drop=True)

        st.dataframe(
            final_win_df,
            use_container_width=True,
            hide_index=True,
            height=min(760, 42 + len(final_win_df) * 35)
        )
    else:
        st.info("Belum ada data riwayat pemenang mingguan yang tersedia.")

# ================= TAB 3: CAPTAIN & EO =================
with tab3:
    st.markdown(f"### 👑 Captaincy & Effective Ownership (EO) — GW{selected_gw}")

    col_cap, col_pie = st.columns([1, 1])
    captaincy_df = data.get("captaincy_df", pd.DataFrame())
    
    with col_cap:
        st.markdown("#### 🎯 Distribusi Pilihan Kapten")
        if not captaincy_df.empty:
            st.caption("👆 Klik nama kapten untuk lihat siapa saja yang memilihnya.")
            hc1, hc2, hc3 = st.columns([2.4, 1.3, 1])
            hc1.markdown('<div class="std-col-head">Captain</div>', unsafe_allow_html=True)
            hc2.markdown('<div class="std-col-head">Jumlah Manajer</div>', unsafe_allow_html=True)
            hc3.markdown('<div class="std-col-head">% di Liga</div>', unsafe_allow_html=True)
            for _, crow in captaincy_df.iterrows():
                cc1, cc2, cc3 = st.columns([2.4, 1.3, 1])
                cap_label = f"👑 {_md_escape(crow['Captain'])}"
                if cc1.button(cap_label, key=f"capname_{crow['Captain']}", use_container_width=True):
                    show_captain_owners_dialog(crow["Captain"], standings_df)
                cc2.markdown(f'<div style="padding: 10px 0;">{int(crow["Count"])} manajer</div>', unsafe_allow_html=True)
                cc3.markdown(f'<div class="std-points" style="padding: 10px 0;">{crow["% of League"]:.1f}%</div>', unsafe_allow_html=True)
    with col_pie:
        if not captaincy_df.empty:
            def _darken_hex(hex_color, factor=0.72):
                hex_color = hex_color.lstrip('#')
                r, g, b = int(hex_color[0:2], 16), int(hex_color[2:4], 16), int(hex_color[4:6], 16)
                return f"rgb({int(r*factor)},{int(g*factor)},{int(b*factor)})"

            palette = ["#00FF87", "#02EFFF", "#FFE27A", "#E90052", "#9F7AEA", "#FF8C42", "#4ECDC4", "#F783C4"]
            n_slices = len(captaincy_df)
            colors = [palette[i % len(palette)] for i in range(n_slices)]
            shadow_colors = [_darken_hex(c) for c in colors]
            names = captaincy_df["Captain"]
            values = captaincy_df["Count"]

            fig_cap = go.Figure()
            # bottom layer: softly darkened rim, barely offset — a gentle sense of
            # depth rather than a hard mechanical slab
            fig_cap.add_trace(go.Pie(
                labels=names, values=values, hole=0.58,
                sort=False, direction="clockwise", rotation=0,
                marker=dict(colors=shadow_colors, line=dict(color="rgba(0,0,0,0.15)", width=0.5)),
                domain=dict(x=[0, 1], y=[0, 0.96]),
                textinfo="none", hoverinfo="skip", showlegend=False
            ))
            # top layer: bright donut surface, thin soft outline, no slice separation
            fig_cap.add_trace(go.Pie(
                labels=names, values=values, hole=0.58,
                sort=False, direction="clockwise", rotation=0,
                marker=dict(colors=colors, line=dict(color="rgba(10,14,20,0.35)", width=1)),
                domain=dict(x=[0, 1], y=[0.025, 0.985]),
                textinfo="percent",
                textfont=dict(size=12, color="#0a0e14", family="Plus Jakarta Sans", weight=500),
                hovertemplate="<b>%{label}</b><br>%{value} manajer (%{percent})<extra></extra>"
            ))
            fig_cap.update_layout(
                template="plotly_dark",
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
                margin=dict(l=10, r=10, t=20, b=10),
                legend=dict(orientation="h", y=-0.1),
                font=dict(family="Plus Jakarta Sans", color="#D1D8E0")
            )
            st.plotly_chart(fig_cap, use_container_width=True)

    st.markdown("---")
    st.markdown("### 📊 Kepemilikan Pemain (League Ownership & Effective Ownership)")
    st.caption("💡 **Effective Ownership (EO)** = % Manajer yang memainkan pemain sebagai Starter + Kapten (+2x) + Triple Captain (+3x).")

    ownership_df = data.get("ownership_df", pd.DataFrame())
    if not ownership_df.empty:
        col_pos, col_min_own = st.columns([1, 1])
        with col_pos:
            pos_filter = st.multiselect("Filter Posisi Pemain:", ["GKP", "DEF", "MID", "FWD"], default=["GKP", "DEF", "MID", "FWD"])
        with col_min_own:
            min_eo = st.slider("Minimal Effective Ownership (EO %):", 0, 100, 0)

        filtered_own = ownership_df[
            (ownership_df["Pos"].isin(pos_filter)) &
            (ownership_df["Effective Own % (EO)"] >= min_eo)
        ]

        top_eo = filtered_own.head(15)
        if not top_eo.empty:
            fig_eo = px.bar(
                top_eo, 
                x="Player", 
                y="Effective Own % (EO)", 
                color="Pos",
                color_discrete_map={"GKP": "#ECC94B", "DEF": "#4299E1", "MID": "#48BB78", "FWD": "#F56565"},
                text="Effective Own % (EO)",
                title="Top 15 Pemain dengan Effective Ownership (EO) Tertinggi di Liga",
                labels={"Effective Own % (EO)": "EO %", "Player": "Pemain"}
            )
            fig_eo.update_traces(texttemplate='%{text:.1f}%', textposition='outside')
            fig_eo.update_layout(
                template="plotly_dark",
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
                margin=dict(l=20, r=20, t=40, b=40),
                font=dict(family="Plus Jakarta Sans", color="#D1D8E0")
            )
            st.plotly_chart(fig_eo, use_container_width=True)

        st.dataframe(
            filtered_own,
            use_container_width=True,
            hide_index=True,
            column_config={
                "Cost (£m)": st.column_config.NumberColumn("Harga", format="£%.1fm"),
                "League Own %": st.column_config.NumberColumn("League Own %", format="%.1f%%"),
                "Effective Own % (EO)": st.column_config.NumberColumn("EO %", format="%.1f%%"),
                "FPL Overall Own %": st.column_config.NumberColumn("FPL Global Own %", format="%.1f%%")
            }
        )

# ================= TAB 4: CHIPS TRACKER =================
with tab4:
    st.markdown("### 🃏 Pelacak Chip Mini-League")
    st.caption("Pantau penggunaan chip strategis (Wildcard, Free Hit, Triple Captain, Bench Boost) oleh seluruh manajer liga.")

    chips_df = data.get("chips_df", pd.DataFrame())
    if not chips_df.empty:
        col_c1, col_c2, col_c3, col_c4 = st.columns(4)
        with col_c1:
            used_wc = (chips_df["Wildcard 1"] != "-").sum() + (chips_df["Wildcard 2"] != "-").sum()
            st.metric("Wildcard Terpakai", f"{used_wc}x", f"{used_wc/total_managers*100:.0f}% liga")
        with col_c2:
            used_fh = (chips_df["Free Hit"] != "-").sum()
            st.metric("Free Hit Terpakai", f"{used_fh}x", f"{used_fh/total_managers*100:.0f}% liga")
        with col_c3:
            used_tc = (chips_df["Triple Captain"] != "-").sum()
            st.metric("Triple Captain Terpakai", f"{used_tc}x", f"{used_tc/total_managers*100:.0f}% liga")
        with col_c4:
            used_bb = (chips_df["Bench Boost"] != "-").sum()
            st.metric("Bench Boost Terpakai", f"{used_bb}x", f"{used_bb/total_managers*100:.0f}% liga")

        st.markdown("<div style='margin-top: 15px;'></div>", unsafe_allow_html=True)
        st.dataframe(chips_df, use_container_width=True, hide_index=True)

# ================= TAB VALUE: NILAI SKUAD & FINANSIAL =================
with tab_value:
    st.markdown(f"### 💰 Nilai Skuad & Finansial Liga — GW{selected_gw}")
    st.caption("Peringkat nilai aset tiap manajer (Nilai Skuad + Bank/ITB) dibandingkan modal awal £100.0m, perubahan dari GW lalu, serta efisiensi poin per £1m.")

    if not standings_df.empty:
        # Lookup previous GW team_value from history_df for delta calculation
        prev_val_map = {}
        hist_val_df = data.get("history_df", pd.DataFrame())
        if not hist_val_df.empty and selected_gw > 1:
            prev_gw_rows = hist_val_df[hist_val_df["gameweek"] == selected_gw - 1]
            for _, pr in prev_gw_rows.iterrows():
                prev_val_map[pr["entry_id"]] = float(pr.get("team_value", 0.0) or 0.0)

        val_rows = []
        for _, r in standings_df.iterrows():
            eid = r["entry_id"]
            total_asset = round(float(r.get("Team Value (£m)", 0.0) or 0.0), 1)
            bank_itb = round(float(r.get("Bank (£m)", 0.0) or 0.0), 1)
            squad_val = round(total_asset - bank_itb, 1)
            profit_100 = round(total_asset - 100.0, 1)
            prev_asset = prev_val_map.get(eid)
            delta_gw = round(total_asset - prev_asset, 1) if prev_asset is not None else 0.0
            tot_pts = int(r.get("Total Points", 0) or 0)
            pts_per_m = round(tot_pts / total_asset, 2) if total_asset > 0 else 0.0

            val_rows.append({
                "Rank Liga": int(r.get("Rank", 0)),
                "Nama Tim": r["Team Name"],
                "Manajer": r["Manager"],
                "Total Aset (£m)": total_asset,
                "Nilai Skuad (£m)": squad_val,
                "Bank / ITB (£m)": bank_itb,
                "Profit vs £100m": profit_100,
                "Δ vs GW Lalu": delta_gw,
                "Total Poin": tot_pts,
                "Poin / £1m": pts_per_m,
            })

        val_df = pd.DataFrame(val_rows).sort_values(
            by=["Total Aset (£m)", "Total Poin"], ascending=[False, False]
        ).reset_index(drop=True)
        val_df.insert(0, "Rank Nilai", range(1, len(val_df) + 1))

        # 4 KPI Cards
        richest = val_df.iloc[0]
        avg_asset = val_df["Total Aset (£m)"].mean()
        avg_profit = avg_asset - 100.0
        top_bank = val_df.sort_values(by="Bank / ITB (£m)", ascending=False).iloc[0]
        top_riser = val_df.sort_values(by=["Δ vs GW Lalu", "Total Aset (£m)"], ascending=[False, False]).iloc[0]

        vk1, vk2, vk3, vk4 = st.columns(4)
        with vk1:
            p_sign = "+" if richest["Profit vs £100m"] >= 0 else ""
            st.markdown(f"""
            <div class="kpi-card kpi-accent-purple">
                <div class="kpi-header"><span class="kpi-label">Sultan Liga (Tertinggi)</span>{SVG_ICONS['crown']}</div>
                <div class="kpi-value" style="color: #00FF87;">£{richest['Total Aset (£m)']:.1f}m</div>
                <div class="kpi-subtext"><b>{html.escape(str(richest['Nama Tim']))}</b> ({p_sign}£{richest['Profit vs £100m']:.1f}m)</div>
            </div>
            """, unsafe_allow_html=True)
        with vk2:
            ap_sign = "+" if avg_profit >= 0 else ""
            st.markdown(f"""
            <div class="kpi-card kpi-accent-green">
                <div class="kpi-header"><span class="kpi-label">Rata-Rata Aset Liga</span>{SVG_ICONS['chart']}</div>
                <div class="kpi-value" style="color: #02EFFF;">£{avg_asset:.1f}m</div>
                <div class="kpi-subtext">Rata-rata {ap_sign}£{avg_profit:.1f}m vs modal awal</div>
            </div>
            """, unsafe_allow_html=True)
        with vk3:
            st.markdown(f"""
            <div class="kpi-card kpi-accent-cyan">
                <div class="kpi-header"><span class="kpi-label">Bank / ITB Terbesar</span>{SVG_ICONS['trophy']}</div>
                <div class="kpi-value" style="color: #FFE27A;">£{top_bank['Bank / ITB (£m)']:.1f}m</div>
                <div class="kpi-subtext"><b>{html.escape(str(top_bank['Nama Tim']))}</b> (sisa dana)</div>
            </div>
            """, unsafe_allow_html=True)
        with vk4:
            r_delta = top_riser["Δ vs GW Lalu"]
            r_sign = "+" if r_delta >= 0 else ""
            st.markdown(f"""
            <div class="kpi-card kpi-accent-pink">
                <div class="kpi-header"><span class="kpi-label">Kenaikan Tertinggi GW</span>{SVG_ICONS['flame']}</div>
                <div class="kpi-value" style="color: #FF2882;">{r_sign}£{r_delta:.1f}m</div>
                <div class="kpi-subtext"><b>{html.escape(str(top_riser['Nama Tim']))}</b> vs GW{max(1, selected_gw - 1)}</div>
            </div>
            """, unsafe_allow_html=True)

        st.markdown("<div style='margin-top: 18px;'></div>", unsafe_allow_html=True)

        # Search + Excel Download
        col_vs, col_vdl = st.columns([2, 1])
        with col_vs:
            val_search = st.text_input("🔍 Cari Manajer / Nama Tim:", "", placeholder="Ketik nama tim / manajer...", key="val_search_input")

        display_val_df = val_df.copy()
        if val_search:
            display_val_df = display_val_df[
                display_val_df["Nama Tim"].str.contains(val_search, case=False, na=False) |
                display_val_df["Manajer"].str.contains(val_search, case=False, na=False)
            ]

        with col_vdl:
            val_excel_buf = BytesIO()
            with pd.ExcelWriter(val_excel_buf, engine="openpyxl") as writer:
                display_val_df.to_excel(writer, sheet_name="Nilai_Skuad", index=False)
            st.markdown("<div style='margin-top: 28px;'></div>", unsafe_allow_html=True)
            st.download_button(
                label="📊 Download Excel Nilai Skuad (.xlsx)",
                data=val_excel_buf.getvalue(),
                file_name=f"FPL_Nilai_Skuad_GW{selected_gw}_{league_id_input}.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                key="dl_squad_value_excel",
                use_container_width=True
            )

        # Main Table
        st.dataframe(
            display_val_df,
            use_container_width=True,
            hide_index=True,
            height=min(880, 42 + len(display_val_df) * 35),
            column_config={
                "Rank Nilai": st.column_config.NumberColumn("Rank Nilai", format="#%d", width="small"),
                "Rank Liga": st.column_config.NumberColumn("Rank Liga", format="#%d", width="small"),
                "Total Aset (£m)": st.column_config.NumberColumn("Total Aset (£m)", format="£%.1fm"),
                "Nilai Skuad (£m)": st.column_config.NumberColumn("Nilai Skuad (£m)", format="£%.1fm"),
                "Bank / ITB (£m)": st.column_config.NumberColumn("Bank / ITB (£m)", format="£%.1fm"),
                "Profit vs £100m": st.column_config.NumberColumn("Profit vs £100m", format="%+.1fm"),
                "Δ vs GW Lalu": st.column_config.NumberColumn("Δ vs GW Lalu", format="%+.1fm"),
                "Total Poin": st.column_config.NumberColumn("Total Poin", format="%d"),
                "Poin / £1m": st.column_config.NumberColumn("Poin / £1m", format="%.2f"),
            }
        )

        # Horizontal Stacked Bar Chart (Nilai Skuad + Bank)
        st.markdown("<div style='margin-top: 20px;'></div>", unsafe_allow_html=True)
        st.markdown("#### 📊 Komposisi Nilai Skuad vs Sisa Bank (ITB)")
        chart_val_df = display_val_df.iloc[::-1]
        fig_val = go.Figure()
        fig_val.add_trace(go.Bar(
            y=chart_val_df["Nama Tim"],
            x=chart_val_df["Nilai Skuad (£m)"],
            name="Nilai Skuad",
            orientation="h",
            marker=dict(color="#00FF87", line=dict(color="#00CC6A", width=1)),
            hovertemplate="<b>%{y}</b><br>Nilai Skuad: £%{x:.1f}m<extra></extra>"
        ))
        fig_val.add_trace(go.Bar(
            y=chart_val_df["Nama Tim"],
            x=chart_val_df["Bank / ITB (£m)"],
            name="Bank (ITB)",
            orientation="h",
            marker=dict(color="#02EFFF", line=dict(color="#00B8D4", width=1)),
            text=[f" £{v:.1f}m" for v in chart_val_df["Total Aset (£m)"]],
            textposition="outside",
            textfont=dict(color="#FFFFFF", size=12, family="Space Grotesk"),
            hovertemplate="<b>%{y}</b><br>Bank (ITB): £%{x:.1f}m<extra></extra>"
        ))
        min_x = max(90.0, float(chart_val_df["Nilai Skuad (£m)"].min()) - 4.0) if not chart_val_df.empty else 95.0
        max_x = float(chart_val_df["Total Aset (£m)"].max()) + 2.5 if not chart_val_df.empty else 106.0
        fig_val.add_vline(
            x=100.0,
            line_dash="dash",
            line_color="#FFB800",
            line_width=1.5,
            annotation_text="Modal £100m",
            annotation_position="top",
            annotation_font=dict(color="#FFB800", size=11)
        )
        fig_val.update_layout(
            barmode="stack",
            height=max(380, len(chart_val_df) * 30 + 90),
            margin=dict(l=10, r=60, t=35, b=20),
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(17,24,39,0.45)",
            font=dict(color="#E2E8F0", family="Plus Jakarta Sans"),
            xaxis=dict(title="Nilai (£m)", range=[min_x, max_x], gridcolor="rgba(255,255,255,0.06)"),
            yaxis=dict(title="", tickfont=dict(size=12, color="#F8FAFC")),
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
        )
        st.plotly_chart(fig_val, use_container_width=True)
    else:
        st.info("Belum ada data nilai skuad untuk ditampilkan.")

# ================= TAB 5: VISUAL HEAD-TO-HEAD & SQUAD PITCH =================
with tab5:
    st.markdown(f"### ⚔️ Visual Head-to-Head & Squad Comparison — GW{selected_gw}")
    
    if len(standings_df) < 2:
        st.info("Dibutuhkan minimal 2 manajer di dalam liga untuk perbandingan tim.")
    else:
        manager_names = [f"{row['Team Name']} ({row['Manager']})" for _, row in standings_df.iterrows()]
        manager_entries = standings_df["entry_id"].tolist()
        name_to_entry = dict(zip(manager_names, manager_entries))

        col_m1, col_m2 = st.columns(2)
        with col_m1:
            sel_m1 = st.selectbox("Pilih Tim 1:", manager_names, index=0)
        with col_m2:
            sel_m2 = st.selectbox("Pilih Tim 2:", manager_names, index=min(1, len(manager_names)-1))

        entry_1 = name_to_entry[sel_m1]
        entry_2 = name_to_entry[sel_m2]

        row_1 = standings_df[standings_df["entry_id"] == entry_1].iloc[0]
        row_2 = standings_df[standings_df["entry_id"] == entry_2].iloc[0]

        squad_1_list = row_1.get("squad", [])
        squad_2_list = row_2.get("squad", [])

        if not squad_1_list or not squad_2_list:
            st.info("⚠️ Data susunan pemain (squad) belum tersedia untuk GW ini (misal: sebelum batas waktu transfer GW dimulai).")
        else:
            squad_1 = {p["id"]: p for p in squad_1_list}
            squad_2 = {p["id"]: p for p in squad_2_list}

            common_ids = set(squad_1.keys()).intersection(set(squad_2.keys()))
            diff_1_ids = set(squad_1.keys()) - set(squad_2.keys())
            diff_2_ids = set(squad_2.keys()) - set(squad_1.keys())

            st.markdown(f"""
            <div style="background: rgba(255,255,255,0.03); border: 1px solid var(--card-border); border-radius: 12px; padding: 14px 18px; margin-bottom: 20px;">
                <b style="color: #00FF87;">🤝 Pemain Bersama ({len(common_ids)} / 15 Pemain):</b><br>
                <span style="color: #D1D8E0; font-size: 0.9rem;">
                    {" • ".join([f"<b>{squad_1[pid]['web_name']}</b> ({squad_1[pid]['team_short']})" for pid in common_ids]) if common_ids else "<i>Tidak ada pemain yang sama</i>"}
                </span>
            </div>
            """, unsafe_allow_html=True)

            col_s1, col_s2 = st.columns(2)

            with col_s1:
                st.markdown(f"#### 🛡️ {row_1['Team Name']}")
                st.caption(f"👑 **Kapten:** {row_1['Captain']} &nbsp;|&nbsp; 🔁 **Hits:** -{row_1['Transfer Cost']} pts")
                st.markdown(render_pitch_html(squad_1_list), unsafe_allow_html=True)
                
                st.markdown("##### ⚡ Pemain Diferensial (Hanya di Tim 1):")
                if diff_1_ids:
                    for pid in diff_1_ids:
                        p = squad_1[pid]
                        role_tag = " 👑 [C]" if p.get("is_captain") else (" [VC]" if p.get("is_vice_captain") else "")
                        bench_tag = " (Bench)" if not p.get("is_starting") else ""
                        st.markdown(f"- **{p['web_name']}** ({p['team_short']} - {p['position']}) £{p['now_cost']:.1f}m{role_tag}{bench_tag}")
                else:
                    st.write("_Tidak ada pemain pembeda._")

            with col_s2:
                st.markdown(f"#### 🛡️ {row_2['Team Name']}")
                st.caption(f"👑 **Kapten:** {row_2['Captain']} &nbsp;|&nbsp; 🔁 **Hits:** -{row_2['Transfer Cost']} pts")
                st.markdown(render_pitch_html(squad_2_list), unsafe_allow_html=True)
                
                st.markdown("##### ⚡ Pemain Diferensial (Hanya di Tim 2):")
                if diff_2_ids:
                    for pid in diff_2_ids:
                        p = squad_2[pid]
                        role_tag = " 👑 [C]" if p.get("is_captain") else (" [VC]" if p.get("is_vice_captain") else "")
                        bench_tag = " (Bench)" if not p.get("is_starting") else ""
                        st.markdown(f"- **{p['web_name']}** ({p['team_short']} - {p['position']}) £{p['now_cost']:.1f}m{role_tag}{bench_tag}")
                else:
                    st.write("_Tidak ada pemain pembeda._")


