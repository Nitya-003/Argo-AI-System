"""
ARGO AI System - Ocean Intelligence Dashboard

A modern, sky-blue and white Streamlit interface for AI-assisted ARGO float
exploration, geospatial mapping, BGC comparisons, and ocean analytics.
"""

from datetime import datetime
import html
import logging
import os
import re
import sys
from typing import Any, Dict, List, Optional
from urllib.parse import quote

import folium
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st
from streamlit_folium import st_folium

# Add src to path for imports
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

from database.models import DatabaseManager

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Page configuration
st.set_page_config(
    page_title="ARGO AI System - Ocean Intelligence",
    page_icon="🌊",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Sky-blue ocean palette for charts and UI consistency
SKY_PALETTE = ["#0284c7", "#0ea5e9", "#38bdf8", "#0369a1", "#06b6d4"]

# Modern Sky-Blue & White Design System CSS
SKY_THEME_CSS = """
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Plus+Jakarta+Sans:wght@600;700;800&display=swap');

    :root {
        --sky-50: #f0f9ff;
        --sky-100: #e0f2fe;
        --sky-200: #bae6fd;
        --sky-300: #7dd3fc;
        --sky-400: #38bdf8;
        --sky-500: #0ea5e9;
        --sky-600: #0284c7;
        --sky-700: #0369a1;
        --sky-900: #0c4a6e;
        --surface-white: #ffffff;
        --text-primary: #0f172a;
        --text-secondary: #475569;
        --text-muted: #64748b;
        --border-soft: rgba(14, 165, 233, 0.18);
        --shadow-sm: 0 4px 14px rgba(2, 132, 199, 0.06);
        --shadow-md: 0 10px 30px rgba(2, 132, 199, 0.10);
        --shadow-lg: 0 18px 42px rgba(3, 105, 161, 0.14);
        --sky-gradient-soft: linear-gradient(135deg, #e0f2fe 0%, #f0f9ff 52%, #ffffff 100%);
        --sky-gradient-vivid: linear-gradient(135deg, #0284c7 0%, #0ea5e9 55%, #38bdf8 100%);
        --radius-md: 14px;
        --radius-lg: 20px;
        --ease-spring: cubic-bezier(0.22, 1, 0.36, 1);
    }

    @keyframes argoFadeIn {
        from { opacity: 0; }
        to { opacity: 1; }
    }

    @keyframes argoFadeSlideUp {
        from {
            opacity: 0;
            transform: translate3d(0, 16px, 0);
        }
        to {
            opacity: 1;
            transform: translate3d(0, 0, 0);
        }
    }

    @keyframes argoFloatSoft {
        0%, 100% { transform: translate3d(0, 0, 0); }
        50% { transform: translate3d(0, -5px, 0); }
    }

    @keyframes argoPulseRing {
        0%, 100% { box-shadow: 0 0 0 3px rgba(14, 165, 233, 0.20); }
        50% { box-shadow: 0 0 0 6px rgba(14, 165, 233, 0.06); }
    }

    @keyframes argoContourDrift {
        0% { transform: translate3d(0, 0, 0) scale(1); }
        100% { transform: translate3d(-12px, 5px, 0) scale(1.02); }
    }

    html, body, [class*="css"] {
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
        color: var(--text-primary);
    }

    html, body, [data-testid="stAppViewContainer"] {
        scroll-behavior: smooth;
    }

    .anchor-target {
        scroll-margin-top: 5.5rem;
        height: 1px;
        width: 100%;
    }

    h1, h2, h3, h4 {
        font-family: 'Plus Jakarta Sans', 'Inter', sans-serif;
        color: var(--sky-900);
        letter-spacing: -0.02em;
    }

    /* Main App Canvas */
    .stApp {
        background: linear-gradient(180deg, #eff8ff 0%, #e5f3ff 38%, #f8fbff 100%);
    }

    /* Top Header Bar */
    [data-testid="stHeader"] {
        background: rgba(240, 249, 255, 0.80);
        backdrop-filter: blur(12px);
        border-bottom: 1px solid rgba(186, 230, 253, 0.6);
    }

    #MainMenu { visibility: hidden; }
    footer { visibility: hidden; }

    /* Main Container Spacing */
    .block-container {
        padding-top: 2rem;
        padding-bottom: 3rem;
        max-width: 1360px;
    }

    /* Sidebar Styling */
    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, #ffffff 0%, #f0f9ff 100%);
        border-right: 1px solid var(--sky-200);
        box-shadow: 4px 0 24px rgba(2, 132, 199, 0.05);
    }

    [data-testid="stSidebar"] .block-container {
        padding-top: 1.5rem;
    }

    .sidebar-brand {
        background: var(--sky-gradient-vivid);
        border-radius: var(--radius-md);
        padding: 1.15rem 1.2rem;
        color: #ffffff;
        box-shadow: var(--shadow-md);
        margin-bottom: 1.25rem;
    }

    .sidebar-brand-title {
        font-family: 'Plus Jakarta Sans', sans-serif;
        font-size: 1.2rem;
        font-weight: 800;
        margin: 0;
        color: #ffffff;
        letter-spacing: -0.01em;
    }

    .sidebar-brand-sub {
        font-size: 0.82rem;
        margin: 0.3rem 0 0 0;
        color: rgba(255, 255, 255, 0.92);
    }

    .sidebar-section-label {
        font-size: 0.75rem;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.08em;
        color: var(--sky-700);
        margin: 1rem 0 0.45rem 0;
    }

    /* Modern Top Navigation Bar */
    .top-navbar {
        position: relative;
        z-index: 20;
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 1rem;
        background: rgba(255, 255, 255, 0.92);
        backdrop-filter: blur(16px);
        -webkit-backdrop-filter: blur(16px);
        border: 1px solid rgba(186, 230, 253, 0.95);
        border-radius: 16px;
        padding: 0.8rem 1.35rem;
        box-shadow: 0 8px 28px rgba(2, 132, 199, 0.08);
        margin-bottom: 1.35rem;
        animation: argoFadeIn 0.45s var(--ease-spring) both;
        transition: box-shadow 0.25s var(--ease-spring), border-color 0.25s var(--ease-spring);
    }

    .top-navbar:hover {
        box-shadow: 0 12px 34px rgba(2, 132, 199, 0.12);
        border-color: var(--sky-300);
    }

    .nav-brand {
        display: flex;
        align-items: center;
        gap: 0.75rem;
        text-decoration: none;
    }

    .nav-emblem {
        width: 36px;
        height: 36px;
        border-radius: 10px;
        background: var(--sky-gradient-vivid);
        display: inline-flex;
        align-items: center;
        justify-content: center;
        box-shadow: 0 4px 12px rgba(2, 132, 199, 0.25);
        flex-shrink: 0;
    }

    .nav-emblem-inner {
        width: 22px;
        height: 22px;
        background-repeat: no-repeat;
        background-position: center;
        background-size: contain;
    }

    .nav-wordmark {
        font-family: 'Plus Jakarta Sans', sans-serif;
        font-weight: 800;
        font-size: 1.05rem;
        color: var(--sky-900);
        letter-spacing: -0.02em;
        line-height: 1.1;
    }

    .nav-submark {
        font-size: 0.72rem;
        font-weight: 600;
        color: var(--sky-600);
        letter-spacing: 0.06em;
        text-transform: uppercase;
    }

    .nav-links {
        display: flex;
        align-items: center;
        gap: 0.35rem;
    }

    .nav-link {
        position: relative;
        text-decoration: none !important;
        color: var(--text-secondary) !important;
        font-size: 0.87rem;
        font-weight: 600;
        padding: 0.45rem 0.85rem;
        border-radius: 10px;
        transition: background 0.18s var(--ease-spring), color 0.18s var(--ease-spring), transform 0.18s var(--ease-spring);
    }

    .nav-link::after {
        content: "";
        position: absolute;
        left: 0.85rem;
        right: 0.85rem;
        bottom: 0.25rem;
        height: 2px;
        border-radius: 999px;
        background: var(--sky-500);
        transform: scaleX(0);
        transform-origin: center;
        transition: transform 0.24s var(--ease-spring);
    }

    .nav-link:hover {
        background: var(--sky-50);
        color: var(--sky-700) !important;
        transform: translateY(-1px);
    }

    .nav-link:hover::after {
        transform: scaleX(1);
    }

    .nav-status-pill {
        display: inline-flex;
        align-items: center;
        gap: 0.45rem;
        background: var(--sky-50);
        border: 1px solid var(--sky-200);
        color: var(--sky-700);
        border-radius: 999px;
        padding: 0.38rem 0.9rem;
        font-size: 0.78rem;
        font-weight: 600;
        white-space: nowrap;
        transition: transform 0.2s var(--ease-spring), box-shadow 0.2s var(--ease-spring);
    }

    .nav-status-pill:hover {
        transform: translateY(-1px);
        box-shadow: var(--shadow-sm);
    }

    .nav-dot {
        width: 7px;
        height: 7px;
        border-radius: 50%;
        background: #0ea5e9;
        animation: argoPulseRing 2.6s ease-in-out infinite;
    }

    /* Hero Banner & Native Bordered Cards (Streamlit 1.69 layout selectors) */
    .st-key-chat_composer_card > [data-testid="stVerticalBlock"],
    .st-key-geo_map_card > [data-testid="stVerticalBlock"],
    .st-key-geo_profile_card > [data-testid="stVerticalBlock"],
    .st-key-bgc_stats_card > [data-testid="stVerticalBlock"],
    .st-key-viz_table_card > [data-testid="stVerticalBlock"],
    .st-key-settings_env_card > [data-testid="stVerticalBlock"] {
        background: var(--surface-white) !important;
        border: 1px solid rgba(14, 165, 233, 0.22) !important;
        border-radius: var(--radius-lg) !important;
        padding: 1.45rem 1.55rem !important;
        box-shadow: var(--shadow-sm) !important;
        transition: transform 0.22s var(--ease-spring), box-shadow 0.22s var(--ease-spring), border-color 0.22s var(--ease-spring);
        margin-bottom: 1rem;
    }

    .st-key-chat_composer_card > [data-testid="stVerticalBlock"]:hover,
    .st-key-geo_map_card > [data-testid="stVerticalBlock"]:hover,
    .st-key-geo_profile_card > [data-testid="stVerticalBlock"]:hover,
    .st-key-bgc_stats_card > [data-testid="stVerticalBlock"]:hover,
    .st-key-viz_table_card > [data-testid="stVerticalBlock"]:hover,
    .st-key-settings_env_card > [data-testid="stVerticalBlock"]:hover {
        box-shadow: var(--shadow-md) !important;
        border-color: var(--sky-300) !important;
    }

    .st-key-hero_shell > [data-testid="stVerticalBlock"] {
        background: linear-gradient(135deg, #ffffff 0%, #f0f9ff 52%, #dff2ff 100%) !important;
        border: 1px solid var(--sky-200) !important;
        border-radius: 24px !important;
        padding: 2.1rem 2.35rem !important;
        box-shadow: 0 16px 40px rgba(2, 132, 199, 0.10) !important;
        animation: argoFadeSlideUp 0.65s var(--ease-spring) 0.04s both;
        position: relative;
        overflow: hidden;
    }

    .st-key-hero_shell > [data-testid="stVerticalBlock"] > * {
        position: relative;
        z-index: 1;
    }

    [data-testid="stSidebar"] [data-testid="stAlert"] {
        border-radius: 12px !important;
        border: 1px solid var(--sky-200) !important;
        box-shadow: var(--shadow-sm);
    }

    [data-testid="stPlotlyChart"] {
        background: var(--surface-white);
        border: 1px solid rgba(186, 230, 253, 0.9);
        border-radius: 18px;
        padding: 0.75rem 0.75rem 0.25rem 0.75rem;
        box-shadow: var(--shadow-sm);
        animation: argoFadeSlideUp 0.52s var(--ease-spring) both;
        transition: box-shadow 0.22s var(--ease-spring), border-color 0.22s var(--ease-spring);
    }

    [data-testid="stPlotlyChart"]:hover {
        box-shadow: var(--shadow-md);
        border-color: var(--sky-300);
    }

    .hero-banner {
        background: linear-gradient(135deg, #ffffff 0%, #f0f9ff 48%, #dff2ff 100%);
        border: 1px solid var(--sky-200);
        border-radius: 24px;
        padding: 2.5rem 2.75rem;
        box-shadow: 0 16px 40px rgba(2, 132, 199, 0.10);
        margin-bottom: 1.5rem;
        position: relative;
        overflow: hidden;
        animation: argoFadeSlideUp 0.65s var(--ease-spring) 0.04s both;
    }

    .hero-contours {
        position: absolute;
        inset: 0;
        background-repeat: no-repeat;
        background-position: right center;
        background-size: cover;
        opacity: 0.28;
        pointer-events: none;
        animation: argoContourDrift 14s ease-in-out infinite alternate;
    }

    .hero-content {
        position: relative;
        z-index: 2;
    }

    .hero-pill {
        display: inline-flex;
        align-items: center;
        gap: 0.45rem;
        background: rgba(255, 255, 255, 0.92);
        color: var(--sky-700);
        border: 1px solid var(--sky-200);
        border-radius: 999px;
        padding: 0.38rem 0.95rem;
        font-size: 0.78rem;
        font-weight: 700;
        letter-spacing: 0.05em;
        text-transform: uppercase;
        box-shadow: var(--shadow-sm);
        margin-bottom: 1.05rem;
    }

    .hero-title {
        font-family: 'Plus Jakarta Sans', sans-serif;
        font-size: clamp(2.15rem, 3.8vw, 3.15rem);
        font-weight: 800;
        line-height: 1.1;
        letter-spacing: -0.03em;
        margin: 0;
        background: linear-gradient(135deg, #0c4a6e 0%, #0284c7 62%, #0ea5e9 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        background-clip: text;
    }

    .hero-subtitle {
        font-size: 1.04rem;
        color: var(--text-secondary);
        margin: 0.9rem 0 1.25rem 0;
        max-width: 640px;
        line-height: 1.65;
    }

    .hero-specs {
        display: flex;
        flex-wrap: wrap;
        gap: 0.55rem;
        margin-top: 0.35rem;
    }

    .hero-spec-item {
        background: rgba(255, 255, 255, 0.86);
        border: 1px solid var(--sky-200);
        color: var(--sky-900);
        border-radius: 10px;
        padding: 0.36rem 0.75rem;
        font-size: 0.8rem;
        font-weight: 600;
    }

    /* Hero Telemetry Card */
    .telemetry-panel {
        background: rgba(255, 255, 255, 0.94);
        backdrop-filter: blur(12px);
        border: 1px solid var(--sky-200);
        border-radius: 20px;
        padding: 1.45rem;
        box-shadow: 0 14px 34px rgba(3, 105, 161, 0.11);
        height: 100%;
        animation: argoFadeSlideUp 0.7s var(--ease-spring) 0.14s both, argoFloatSoft 6s ease-in-out 0.9s infinite;
        transition: box-shadow 0.25s var(--ease-spring), border-color 0.25s var(--ease-spring);
    }

    .telemetry-panel:hover {
        box-shadow: 0 20px 44px rgba(3, 105, 161, 0.16);
        border-color: var(--sky-300);
    }

    .telemetry-panel-header {
        display: flex;
        justify-content: space-between;
        align-items: center;
        margin-bottom: 1rem;
        padding-bottom: 0.7rem;
        border-bottom: 1px solid var(--sky-100);
    }

    .telemetry-panel-title {
        font-family: 'Plus Jakarta Sans', sans-serif;
        font-size: 0.95rem;
        font-weight: 700;
        color: var(--sky-900);
    }

    .telemetry-grid {
        display: grid;
        grid-template-columns: repeat(2, minmax(0, 1fr));
        gap: 0.75rem;
        margin-bottom: 1rem;
    }

    .telemetry-stat {
        background: var(--sky-50);
        border: 1px solid var(--sky-100);
        border-radius: 12px;
        padding: 0.75rem 0.85rem;
    }

    .telemetry-stat-label {
        font-size: 0.72rem;
        font-weight: 600;
        color: var(--text-muted);
        text-transform: uppercase;
        letter-spacing: 0.04em;
    }

    .telemetry-stat-val {
        font-family: 'Plus Jakarta Sans', sans-serif;
        font-size: 1.25rem;
        font-weight: 800;
        color: var(--sky-900);
        margin-top: 0.2rem;
    }

    .telemetry-wave-preview {
        width: 100%;
        height: 68px;
        border-radius: 12px;
        background: linear-gradient(180deg, #f0f9ff 0%, #e0f2fe 100%);
        border: 1px solid var(--sky-100);
        background-repeat: no-repeat;
        background-position: center bottom;
        background-size: 100% 100%;
    }

    /* Feature Bento Cards */
    .feature-card {
        background: var(--surface-white);
        border: 1px solid var(--sky-200);
        border-radius: 20px;
        padding: 1.65rem;
        box-shadow: var(--shadow-sm);
        transition: transform 0.22s ease, box-shadow 0.22s ease, border-color 0.22s ease;
        min-height: 220px;
        margin-bottom: 0.85rem;
    }

    .feature-card:hover {
        transform: translateY(-4px);
        box-shadow: var(--shadow-lg);
        border-color: var(--sky-400);
    }

    .feature-index {
        display: inline-block;
        font-family: 'Plus Jakarta Sans', sans-serif;
        font-size: 0.74rem;
        font-weight: 800;
        letter-spacing: 0.08em;
        color: var(--sky-600);
        background: var(--sky-50);
        border: 1px solid var(--sky-200);
        border-radius: 8px;
        padding: 0.22rem 0.55rem;
        margin-bottom: 0.85rem;
    }

    .feature-title {
        font-family: 'Plus Jakarta Sans', sans-serif;
        font-size: 1.18rem;
        font-weight: 800;
        color: var(--sky-900);
        margin: 0 0 0.55rem 0;
    }

    .feature-body {
        color: var(--text-secondary);
        font-size: 0.93rem;
        line-height: 1.6;
        margin: 0;
    }

    /* Pipeline Architecture Strip */
    .pipeline-grid {
        display: grid;
        grid-template-columns: repeat(4, minmax(0, 1fr));
        gap: 1rem;
        margin: 0.75rem 0 1.5rem 0;
    }

    .pipeline-step {
        background: linear-gradient(180deg, #ffffff 0%, #f5fbff 100%);
        border: 1px solid var(--sky-200);
        border-radius: 16px;
        padding: 1.25rem 1.3rem;
        box-shadow: var(--shadow-sm);
        position: relative;
        transition: transform 0.24s var(--ease-spring), box-shadow 0.24s var(--ease-spring), border-color 0.24s var(--ease-spring);
    }

    .pipeline-step:hover {
        transform: translateY(-4px);
        box-shadow: var(--shadow-lg);
        border-color: var(--sky-400);
    }

    .pipeline-num {
        font-family: 'Plus Jakarta Sans', sans-serif;
        font-size: 0.75rem;
        font-weight: 800;
        color: #ffffff;
        background: var(--sky-gradient-vivid);
        display: inline-block;
        padding: 0.22rem 0.6rem;
        border-radius: 999px;
        margin-bottom: 0.65rem;
    }

    .pipeline-title {
        font-family: 'Plus Jakarta Sans', sans-serif;
        font-size: 1rem;
        font-weight: 700;
        color: var(--sky-900);
        margin: 0 0 0.35rem 0;
    }

    .pipeline-desc {
        font-size: 0.86rem;
        color: var(--text-secondary);
        line-height: 1.5;
        margin: 0;
    }

    /* Section Headers */
    .section-header {
        margin: 0.5rem 0 1.25rem 0;
        padding-bottom: 0.75rem;
        border-bottom: 2px solid var(--sky-100);
    }

    .section-header h2 {
        margin: 0;
        font-size: 1.65rem;
        font-weight: 800;
        color: var(--sky-900);
    }

    .section-header p {
        margin: 0.3rem 0 0 0;
        color: var(--text-muted);
        font-size: 0.95rem;
    }

    /* Elevated White Cards */
    .sky-card {
        background: var(--surface-white);
        border: 1px solid var(--border-soft);
        border-radius: var(--radius-lg);
        padding: 1.6rem;
        box-shadow: var(--shadow-sm);
        transition: transform 0.22s ease, box-shadow 0.22s ease, border-color 0.22s ease;
        margin-bottom: 1rem;
    }

    .sky-card:hover {
        transform: translateY(-3px);
        box-shadow: var(--shadow-lg);
        border-color: var(--sky-300);
    }

    .agent-card {
        background: var(--surface-white);
        border: 1px solid var(--sky-200);
        border-top: 4px solid var(--sky-500);
        border-radius: var(--radius-lg);
        padding: 1.65rem;
        box-shadow: var(--shadow-sm);
        transition: transform 0.22s ease, box-shadow 0.22s ease;
        margin-bottom: 1.15rem;
        min-height: 215px;
    }

    .agent-card:hover {
        transform: translateY(-4px);
        box-shadow: var(--shadow-lg);
        border-color: var(--sky-400);
    }

    .agent-card:hover .agent-icon-box {
        transform: scale(1.07) rotate(-2deg);
        border-color: var(--sky-400);
    }

    .agent-icon-box {
        transition: transform 0.25s var(--ease-spring), border-color 0.25s var(--ease-spring);
    }

    .kpi-card {
        transition: transform 0.22s var(--ease-spring), box-shadow 0.22s var(--ease-spring), border-color 0.22s var(--ease-spring);
    }

    .kpi-card:hover {
        transform: translateY(-3px);
        box-shadow: var(--shadow-md);
        border-color: var(--sky-400);
    }

    .feature-index {
        transition: background 0.22s ease, color 0.22s ease;
    }

    .feature-card:hover .feature-index {
        background: var(--sky-100);
        color: var(--sky-700);
    }

    .agent-card-top {
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 0.75rem;
        margin-bottom: 0.85rem;
    }

    .agent-title-wrap {
        display: flex;
        align-items: center;
        gap: 0.75rem;
    }

    .agent-icon-box {
        width: 44px;
        height: 44px;
        border-radius: 12px;
        background: var(--sky-gradient-soft);
        border: 1px solid var(--sky-200);
        display: inline-flex;
        align-items: center;
        justify-content: center;
        font-size: 1.35rem;
        flex-shrink: 0;
    }

    .agent-title {
        font-family: 'Plus Jakarta Sans', sans-serif;
        font-size: 1.15rem;
        font-weight: 700;
        color: var(--sky-900);
        margin: 0;
    }

    .agent-desc {
        color: var(--text-secondary);
        font-size: 0.94rem;
        line-height: 1.55;
        margin: 0 0 1rem 0;
    }

    .status-badge {
        display: inline-flex;
        align-items: center;
        gap: 0.35rem;
        padding: 0.26rem 0.72rem;
        border-radius: 999px;
        font-size: 0.76rem;
        font-weight: 600;
        white-space: nowrap;
    }

    .status-badge-active {
        background: #e0f2fe;
        color: #0369a1;
        border: 1px solid #bae6fd;
    }

    .status-badge-available {
        background: #f0f9ff;
        color: #0284c7;
        border: 1px solid #bae6fd;
    }

    .status-badge-demo {
        background: #fef9c3;
        color: #854d0e;
        border: 1px solid #fde047;
    }

    .cap-row {
        display: flex;
        flex-wrap: wrap;
        gap: 0.45rem;
    }

    .cap-pill {
        background: var(--sky-50);
        color: var(--sky-700);
        border: 1px solid var(--sky-200);
        border-radius: 999px;
        padding: 0.24rem 0.68rem;
        font-size: 0.78rem;
        font-weight: 500;
    }

    /* KPI Stat Cards */
    .kpi-card {
        background: var(--surface-white);
        border: 1px solid var(--sky-200);
        border-radius: var(--radius-md);
        padding: 1.15rem 1.25rem;
        box-shadow: var(--shadow-sm);
        margin-bottom: 1rem;
    }

    .kpi-label {
        font-size: 0.78rem;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.05em;
        color: var(--text-muted);
        margin-bottom: 0.35rem;
    }

    .kpi-value {
        font-family: 'Plus Jakarta Sans', sans-serif;
        font-size: 1.65rem;
        font-weight: 800;
        color: var(--sky-900);
        line-height: 1.15;
    }

    .kpi-sub {
        font-size: 0.8rem;
        color: var(--sky-600);
        margin-top: 0.3rem;
        font-weight: 500;
    }

    /* Insight / Callout Card */
    .insight-card {
        background: linear-gradient(135deg, #ffffff 0%, #f0f9ff 100%);
        border: 1px solid var(--sky-200);
        border-left: 5px solid var(--sky-500);
        border-radius: var(--radius-md);
        padding: 1.35rem 1.5rem;
        box-shadow: var(--shadow-sm);
        margin: 1rem 0;
        color: var(--text-primary);
    }

    .insight-card h4 {
        color: var(--sky-700);
        margin: 0 0 0.5rem 0;
        font-size: 1.05rem;
    }

    .insight-card p {
        color: var(--text-secondary);
        margin: 0;
        line-height: 1.65;
        font-size: 0.95rem;
    }

    /* Chat Bubbles */
    .chat-bubble-user {
        background: var(--sky-gradient-vivid);
        color: #ffffff;
        padding: 1rem 1.35rem;
        border-radius: 18px 18px 4px 18px;
        margin: 0.75rem 0 0.75rem 18%;
        box-shadow: var(--shadow-md);
        line-height: 1.55;
    }

    .chat-bubble-assistant {
        background: var(--surface-white);
        color: var(--text-primary);
        border: 1px solid var(--sky-200);
        border-left: 4px solid var(--sky-500);
        padding: 1.15rem 1.4rem;
        border-radius: 18px 18px 18px 4px;
        margin: 0.75rem 12% 0.75rem 0;
        box-shadow: var(--shadow-sm);
        line-height: 1.6;
    }

    .chat-meta {
        font-size: 0.78rem;
        font-weight: 600;
        margin-bottom: 0.45rem;
        opacity: 0.9;
    }

    .chat-bubble-assistant .chat-meta {
        color: var(--sky-700);
    }

    /* Smooth Page & Tab Transitions */
    .section-header,
    .insight-card,
    .chat-bubble-user,
    .chat-bubble-assistant,
    [data-testid="stPlotlyChart"] {
        animation: argoFadeSlideUp 0.52s var(--ease-spring) both;
    }

    [data-testid="stMetric"] {
        background: var(--surface-white);
        border: 1px solid var(--sky-200);
        border-radius: var(--radius-md);
        padding: 0.9rem 1.1rem;
        box-shadow: var(--shadow-sm);
        transition: transform 0.22s var(--ease-spring), box-shadow 0.22s var(--ease-spring), border-color 0.22s var(--ease-spring);
    }

    [data-testid="stMetric"]:hover {
        transform: translateY(-3px);
        box-shadow: var(--shadow-md);
        border-color: var(--sky-400);
    }

    [data-testid="stMetricLabel"] {
        color: var(--text-muted);
        font-weight: 600;
    }

    [data-testid="stMetricValue"] {
        color: var(--sky-900);
        font-family: 'Plus Jakarta Sans', sans-serif;
    }

    .stButton > button {
        position: relative;
        overflow: hidden;
        white-space: nowrap;
        background: var(--sky-gradient-vivid);
        color: #ffffff;
        border: none;
        border-radius: 12px;
        padding: 0.55rem 1.15rem;
        font-weight: 600;
        box-shadow: 0 4px 12px rgba(2, 132, 199, 0.22);
        transition: transform 0.2s var(--ease-spring), box-shadow 0.2s var(--ease-spring), filter 0.2s ease;
    }

    .stButton > button::after {
        content: "";
        position: absolute;
        top: 0;
        left: -120%;
        width: 70%;
        height: 100%;
        background: linear-gradient(90deg, rgba(255,255,255,0) 0%, rgba(255,255,255,0.28) 50%, rgba(255,255,255,0) 100%);
        transform: skewX(-20deg);
        transition: left 0.55s var(--ease-spring);
        pointer-events: none;
    }

    .stButton > button:hover {
        transform: translateY(-2px);
        box-shadow: 0 10px 22px rgba(2, 132, 199, 0.28);
        filter: brightness(1.04);
        color: #ffffff;
    }

    .stButton > button:hover::after {
        left: 140%;
    }

    .stButton > button:active {
        transform: translateY(0) scale(0.985);
        box-shadow: 0 3px 8px rgba(2, 132, 199, 0.22);
    }

    [data-testid="stSidebar"] .stButton > button {
        width: 100%;
        background: var(--surface-white);
        color: var(--sky-700);
        border: 1px solid var(--sky-200);
        box-shadow: var(--shadow-sm);
        text-align: left;
    }

    [data-testid="stSidebar"] .stButton > button:hover {
        background: var(--sky-50);
        border-color: var(--sky-400);
        color: var(--sky-900);
        transform: translateX(3px);
    }

    /* Tabs */
    .stTabs [data-baseweb="tab-list"] {
        gap: 0.5rem;
        background: var(--surface-white);
        padding: 0.45rem;
        border-radius: 14px;
        border: 1px solid var(--sky-200);
        box-shadow: var(--shadow-sm);
    }

    .stTabs [data-baseweb="tab"] {
        border-radius: 10px;
        padding: 0.55rem 1rem;
        font-weight: 600;
        color: var(--text-secondary);
        transition: background 0.2s ease, color 0.2s ease, transform 0.18s var(--ease-spring);
    }

    .stTabs [data-baseweb="tab"]:hover {
        background: var(--sky-50);
        color: var(--sky-700);
    }

    .stTabs [aria-selected="true"] {
        background: var(--sky-gradient-vivid);
        color: #ffffff !important;
    }

    .stTabs [data-baseweb="tab-panel"] {
        animation: argoFadeSlideUp 0.38s var(--ease-spring) both;
    }

    /* Scroll-triggered reveal states */
    .argo-reveal-pending {
        opacity: 0;
        transform: translate3d(0, 22px, 0);
        will-change: opacity, transform;
    }

    .argo-reveal-visible {
        opacity: 1 !important;
        transform: translate3d(0, 0, 0) !important;
        transition: opacity 0.65s var(--ease-spring), transform 0.65s var(--ease-spring);
    }

    @media (prefers-reduced-motion: reduce) {
        *, *::before, *::after {
            animation-duration: 0.01ms !important;
            animation-iteration-count: 1 !important;
            transition-duration: 0.01ms !important;
            scroll-behavior: auto !important;
        }
        .argo-reveal-pending {
            opacity: 1 !important;
            transform: none !important;
        }
    }

    /* Inputs & Selectboxes */
    [data-baseweb="input"] > div,
    [data-baseweb="select"] > div {
        background-color: var(--surface-white);
        border-color: var(--sky-200);
        border-radius: 12px;
    }

    /* Dataframes */
    [data-testid="stDataFrame"] {
        background: var(--surface-white);
        border: 1px solid var(--sky-200);
        border-radius: var(--radius-md);
        padding: 0.35rem;
        box-shadow: var(--shadow-sm);
    }

    .card-header-bar {
        display: flex;
        align-items: center;
        justify-content: space-between;
        flex-wrap: wrap;
        gap: 0.75rem;
        margin-bottom: 0.9rem;
        padding-bottom: 0.65rem;
        border-bottom: 1px solid var(--sky-100);
    }

    .card-header-title {
        font-family: 'Plus Jakarta Sans', sans-serif;
        font-size: 1.05rem;
        font-weight: 700;
        color: var(--sky-900);
        margin: 0;
    }

    .legend-row {
        display: flex;
        flex-wrap: wrap;
        gap: 0.45rem;
        align-items: center;
    }

    .legend-pill {
        display: inline-flex;
        align-items: center;
        gap: 0.35rem;
        background: var(--sky-50);
        border: 1px solid var(--sky-200);
        color: var(--sky-900);
        border-radius: 999px;
        padding: 0.22rem 0.68rem;
        font-size: 0.75rem;
        font-weight: 600;
    }

    .legend-swatch {
        width: 8px;
        height: 8px;
        border-radius: 50%;
        display: inline-block;
    }

    /* Responsive adjustments */
    @media (max-width: 960px) {
        .nav-links {
            display: none;
        }
        .pipeline-grid {
            grid-template-columns: repeat(2, minmax(0, 1fr));
        }
    }

    @media (max-width: 768px) {
        .block-container {
            padding-top: 1.25rem;
            padding-left: 1rem;
            padding-right: 1rem;
        }
        .top-navbar {
            padding: 0.65rem 1rem;
            flex-wrap: wrap;
        }
        .st-key-hero_shell > [data-testid="stVerticalBlock"] {
            padding: 1.35rem 1.15rem !important;
        }
        .feature-card, .agent-card {
            min-height: auto;
        }
        .hero-banner {
            padding: 1.5rem 1.25rem;
        }
        .hero-title {
            font-size: 1.85rem;
        }
        .pipeline-grid {
            grid-template-columns: 1fr;
        }
        .chat-bubble-user {
            margin-left: 6%;
        }
        .chat-bubble-assistant {
            margin-right: 4%;
        }
    }
</style>
"""

st.markdown(SKY_THEME_CSS, unsafe_allow_html=True)


def _svg_data_uri(svg_markup: str) -> str:
    """Encode inline SVG markup into a CSS-safe data URI."""
    compact = " ".join(svg_markup.split())
    return f'url("data:image/svg+xml,{quote(compact)}")'


def _format_chat_html(text: str) -> str:
    """Safely convert simple markdown bold/linebreaks to clean HTML for chat bubbles."""
    escaped = html.escape(text.strip())
    escaped = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", escaped)
    escaped = escaped.replace("\n---\n", "<hr style='border:none;border-top:1px solid #e0f2fe;margin:0.85rem 0;'>")
    escaped = escaped.replace("\n", "<br>")
    return escaped


def _apply_plotly_theme(fig: go.Figure, title: Optional[str] = None, height: Optional[int] = None) -> go.Figure:
    """Apply consistent sky-blue and white visual styling to Plotly figures."""
    layout_kwargs: Dict[str, Any] = {
        "template": "plotly_white",
        "plot_bgcolor": "#ffffff",
        "paper_bgcolor": "#ffffff",
        "colorway": SKY_PALETTE,
        "font": {"family": "Inter, sans-serif", "color": "#0f172a", "size": 12},
        "title_font": {"family": "Plus Jakarta Sans, sans-serif", "color": "#0c4a6e", "size": 16},
        "margin": {"l": 48, "r": 24, "t": 56, "b": 46},
        "xaxis": {"gridcolor": "#eef7ff", "zerolinecolor": "#bae6fd"},
        "yaxis": {"gridcolor": "#eef7ff", "zerolinecolor": "#bae6fd"},
        "hoverlabel": {
            "bgcolor": "#ffffff",
            "bordercolor": "#7dd3fc",
            "font": {"family": "Inter, sans-serif", "color": "#0c4a6e", "size": 12},
        },
        "legend": {
            "bgcolor": "rgba(255,255,255,0.9)",
            "bordercolor": "#e0f2fe",
            "borderwidth": 1,
            "font": {"size": 11, "color": "#334155"},
        },
    }
    if title:
        layout_kwargs["title"] = title
    if height:
        layout_kwargs["height"] = height
    fig.update_layout(**layout_kwargs)
    return fig


def _render_kpi_strip(items: List[tuple]) -> None:
    """Render a uniform row of sky-blue & white KPI cards."""
    cols = st.columns(len(items))
    for col, (label, value, sub) in zip(cols, items):
        with col:
            st.markdown(
                f"""
                <div class="kpi-card">
                    <div class="kpi-label">{html.escape(str(label))}</div>
                    <div class="kpi-value">{html.escape(str(value))}</div>
                    <div class="kpi-sub">{html.escape(str(sub))}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )


def _render_section_header(title: str, subtitle: str) -> None:
    """Render a consistent section header with subtitle."""
    st.markdown(
        f"""
        <div class="section-header">
            <h2>{html.escape(title)}</h2>
            <p>{html.escape(subtitle)}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


class SimpleAIDashboard:
    """Simplified AI Dashboard with reliable components and sky-blue UI."""

    def __init__(self):
        self.initialize_session_state()
        self.setup_database_connections()

    def initialize_session_state(self):
        """Initialize session state for AI features."""
        if 'ai_chat_history' not in st.session_state:
            st.session_state.ai_chat_history = []

        if 'intro_played' not in st.session_state:
            st.session_state.intro_played = False

        if 'current_analysis' not in st.session_state:
            st.session_state.current_analysis = None

        if 'demo_data' not in st.session_state:
            np.random.seed(42)
            st.session_state.demo_data = pd.DataFrame({
                'platform_number': [f'290{1000+i}' for i in range(50)],
                'latitude': np.random.normal(15.5, 2, 50),
                'longitude': np.random.normal(72.3, 3, 50),
                'ocean': ['Indian Ocean'] * 50,
                'temperature': np.random.normal(28.5, 2.5, 50),
                'salinity': np.random.normal(35.2, 0.4, 50),
                'pressure': np.random.uniform(0, 50, 50),
                'date': pd.date_range('2023-01-01', periods=50, freq='D'),
                'data_center': ['INCOIS'] * 50,
                'institution': ['Indian ARGO Team'] * 50,
            })

    def setup_database_connections(self):
        """Setup database connections with fallback."""
        try:
            self.db_manager = DatabaseManager()
            self.db_available = True
        except Exception as e:
            logger.warning(f"Database connection failed: {e}")
            self.db_manager = None
            self.db_available = False

    def render_opening_experience(self):
        """Render the lightweight, responsive sky-blue ocean opening animation once per session."""
        if st.session_state.get('intro_played', False):
            return

        st.session_state.intro_played = True

        cloud_1_uri = _svg_data_uri("""
            <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 72" fill="none">
                <defs>
                    <linearGradient id="cg1" x1="100" y1="0" x2="100" y2="58" gradientUnits="userSpaceOnUse">
                        <stop stop-color="#ffffff" stop-opacity="0.96"/>
                        <stop offset="1" stop-color="#e0f2fe" stop-opacity="0.72"/>
                    </linearGradient>
                </defs>
                <path d="M28 58H168C181.255 58 192 47.2548 192 34C192 21.4829 182.423 11.2016 170.186 10.1004C165.069 4.02287 157.398 0 148.8 0C138.625 0 129.749 5.65446 125.197 13.9722C120.733 10.8384 115.291 9 109.4 9C95.0757 9 83.2974 19.8698 81.8414 33.8112C78.7955 32.0229 75.2504 31 71.4667 31C60.7155 31 52 39.7155 52 50.4667C52 51.0281 52.0238 51.584 52.0704 52.1333H28C16.9543 52.1333 8 54.7601 8 58H28Z" fill="url(#cg1)"/>
            </svg>
        """)
        cloud_2_uri = _svg_data_uri("""
            <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 180 64" fill="none">
                <path d="M18 54H156C167.046 54 176 45.0457 176 34C176 23.8129 168.382 15.4048 158.531 14.1566C153.204 5.65315 143.758 0 133 0C119.392 0 107.882 9.03527 104.222 21.4414C100.391 19.2528 95.9519 18 91.2 18C77.9452 18 67.2 28.7452 67.2 42C67.2 42.7351 67.2331 43.4623 67.2979 44.1806H18C10.268 44.1806 4 48.5768 4 54H18Z" fill="#ffffff" fill-opacity="0.86"/>
            </svg>
        """)
        wave_back_uri = _svg_data_uri("""
            <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1440 240" preserveAspectRatio="none">
                <defs>
                    <linearGradient id="wb" x1="0" y1="0" x2="0" y2="1">
                        <stop offset="0%" stop-color="#93d5ff"/>
                        <stop offset="100%" stop-color="#60bdfa"/>
                    </linearGradient>
                </defs>
                <path d="M0 95 Q 360 45, 720 95 T 1440 95 L 1440 240 L 0 240 Z" fill="url(#wb)"/>
            </svg>
        """)
        wave_mid_uri = _svg_data_uri("""
            <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1440 240" preserveAspectRatio="none">
                <defs>
                    <linearGradient id="wm" x1="0" y1="0" x2="0" y2="1">
                        <stop offset="0%" stop-color="#4db6f7"/>
                        <stop offset="100%" stop-color="#1d9bf0"/>
                    </linearGradient>
                </defs>
                <path d="M0 105 Q 180 55, 360 105 T 720 105 T 1080 105 T 1440 105 L 1440 240 L 0 240 Z" fill="url(#wm)"/>
            </svg>
        """)
        wave_front_uri = _svg_data_uri("""
            <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1440 240" preserveAspectRatio="none">
                <defs>
                    <linearGradient id="wf" x1="0" y1="0" x2="0" y2="1">
                        <stop offset="0%" stop-color="#22a7f0"/>
                        <stop offset="100%" stop-color="#0284c7"/>
                    </linearGradient>
                </defs>
                <path d="M0 112 Q 240 62, 480 112 T 960 112 T 1440 112 L 1440 240 L 0 240 Z" fill="url(#wf)"/>
                <path d="M0 112 Q 240 62, 480 112 T 960 112 T 1440 112" fill="none" stroke="rgba(255,255,255,0.45)" stroke-width="4"/>
            </svg>
        """)
        wave_crest_uri = _svg_data_uri("""
            <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1440 240" preserveAspectRatio="none">
                <defs>
                    <linearGradient id="wc" x1="0" y1="0" x2="0" y2="1">
                        <stop offset="0%" stop-color="#0b8fd6"/>
                        <stop offset="100%" stop-color="#0369a1"/>
                    </linearGradient>
                </defs>
                <path d="M0 118 Q 120 76, 240 118 T 480 118 T 720 118 T 960 118 T 1200 118 T 1440 118 L 1440 240 L 0 240 Z" fill="url(#wc)"/>
                <path d="M0 118 Q 120 76, 240 118 T 480 118 T 720 118 T 960 118 T 1200 118 T 1440 118" fill="none" stroke="rgba(224,242,254,0.48)" stroke-width="3.5"/>
            </svg>
        """)
        boat_uri = _svg_data_uri("""
            <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 175" fill="none">
                <defs>
                    <linearGradient id="ms" x1="95" y1="18" x2="145" y2="122" gradientUnits="userSpaceOnUse">
                        <stop offset="0%" stop-color="#ffffff"/>
                        <stop offset="100%" stop-color="#dbeafe"/>
                    </linearGradient>
                    <linearGradient id="js" x1="55" y1="38" x2="95" y2="120" gradientUnits="userSpaceOnUse">
                        <stop offset="0%" stop-color="#f8fcff"/>
                        <stop offset="100%" stop-color="#bae6fd"/>
                    </linearGradient>
                    <linearGradient id="hg" x1="30" y1="126" x2="170" y2="154" gradientUnits="userSpaceOnUse">
                        <stop offset="0%" stop-color="#ffffff"/>
                        <stop offset="100%" stop-color="#e0f2fe"/>
                    </linearGradient>
                </defs>
                <ellipse cx="98" cy="154" rx="58" ry="6" fill="#e0f2fe" fill-opacity="0.55"/>
                <line x1="96" y1="18" x2="96" y2="132" stroke="#0c4a6e" stroke-width="3" stroke-linecap="round"/>
                <line x1="96" y1="123" x2="154" y2="123" stroke="#0c4a6e" stroke-width="2.6" stroke-linecap="round"/>
                <path d="M96 18 L116 22 L96 27 Z" fill="#38bdf8"/>
                <path d="M99 24 Q146 66 151 120 L99 120 Z" fill="url(#ms)" stroke="#bae6fd" stroke-width="1"/>
                <path d="M93 36 Q66 78 46 121 L93 121 Z" fill="url(#js)" stroke="#bae6fd" stroke-width="1"/>
                <path d="M40 131 L160 131 Q154 152 134 154 L58 154 Q43 151 40 131 Z" fill="url(#hg)" stroke="#7dd3fc" stroke-width="1.2"/>
                <path d="M43 139 L157 139 L154 145 L46 145 Z" fill="#0284c7"/>
                <path d="M74 131 L118 131 L112 124 L80 124 Z" fill="#e0f2fe" stroke="#7dd3fc" stroke-width="1"/>
            </svg>
        """)

        intro_html = f"""
        <style>
            .argo-skip-checkbox {{
                position: fixed;
                opacity: 0;
                pointer-events: none;
            }}

            .argo-intro-overlay {{
                position: fixed;
                inset: 0;
                width: 100vw;
                height: 100vh;
                z-index: 999999;
                overflow: hidden;
                background: linear-gradient(180deg, #cfeaff 0%, #dff2ff 34%, #eef8ff 64%, #b9e4ff 100%);
                display: flex;
                flex-direction: column;
                align-items: center;
                justify-content: flex-start;
                font-family: 'Plus Jakarta Sans', 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
                animation: argoIntroExit 0.95s cubic-bezier(0.22, 1, 0.36, 1) 3.7s forwards;
                will-change: opacity, transform, visibility;
            }}

            .argo-skip-checkbox:checked + .argo-intro-overlay {{
                opacity: 0 !important;
                visibility: hidden !important;
                pointer-events: none !important;
                transform: scale(1.02);
                transition: opacity 0.4s ease, transform 0.4s ease, visibility 0.4s ease;
            }}

            /* Soft morning sun & ambient lighting */
            .argo-sun-halo {{
                position: absolute;
                top: 7vh;
                right: 14vw;
                width: clamp(180px, 26vw, 340px);
                height: clamp(180px, 26vw, 340px);
                border-radius: 50%;
                background: radial-gradient(circle, rgba(255, 255, 255, 0.95) 0%, rgba(254, 249, 231, 0.72) 26%, rgba(186, 230, 253, 0.25) 58%, rgba(255, 255, 255, 0) 75%);
                animation: argoSunPulse 4.5s ease-in-out infinite;
                pointer-events: none;
            }}

            .argo-sun-core {{
                position: absolute;
                top: 50%;
                left: 50%;
                width: 34%;
                height: 34%;
                transform: translate(-50%, -50%);
                border-radius: 50%;
                background: radial-gradient(circle, #ffffff 0%, #fffdf5 70%, rgba(255, 250, 230, 0.85) 100%);
                box-shadow: 0 0 45px rgba(255, 255, 255, 0.95), 0 0 90px rgba(125, 211, 252, 0.65);
            }}

            .argo-horizon-glow {{
                position: absolute;
                left: 0;
                right: 0;
                bottom: 30vh;
                height: 18vh;
                background: linear-gradient(180deg, rgba(255, 255, 255, 0) 0%, rgba(255, 255, 255, 0.65) 55%, rgba(186, 230, 253, 0.35) 100%);
                pointer-events: none;
            }}

            /* Subtle drifting clouds */
            .argo-cloud {{
                position: absolute;
                pointer-events: none;
                background-repeat: no-repeat;
                background-position: center;
                background-size: contain;
                filter: drop-shadow(0 8px 18px rgba(14, 165, 233, 0.08));
                will-change: transform;
            }}

            .argo-cloud-1 {{
                top: 10vh;
                left: 6vw;
                width: clamp(130px, 16vw, 220px);
                height: 80px;
                opacity: 0.88;
                background-image: {cloud_1_uri};
                animation: argoCloudDriftA 18s ease-in-out infinite alternate;
            }}

            .argo-cloud-2 {{
                top: 18vh;
                left: 36vw;
                width: clamp(110px, 13vw, 185px);
                height: 68px;
                opacity: 0.68;
                background-image: {cloud_2_uri};
                animation: argoCloudDriftB 22s ease-in-out infinite alternate;
            }}

            .argo-cloud-3 {{
                top: 13vh;
                right: 22vw;
                width: clamp(140px, 17vw, 230px);
                height: 82px;
                opacity: 0.74;
                background-image: {cloud_1_uri};
                animation: argoCloudDriftA 20s ease-in-out -4s infinite alternate-reverse;
            }}

            .argo-cloud-4 {{
                top: 25vh;
                right: 7vw;
                width: clamp(95px, 11vw, 155px);
                height: 58px;
                opacity: 0.58;
                background-image: {cloud_2_uri};
                animation: argoCloudDriftB 16s ease-in-out -2s infinite alternate;
            }}

            /* Centered welcome typography */
            .argo-intro-copy {{
                position: relative;
                z-index: 6;
                margin-top: clamp(13vh, 17vh, 20vh);
                text-align: center;
                padding: 0 1.5rem;
                animation: argoCopyRise 1.15s cubic-bezier(0.22, 1, 0.36, 1) forwards;
            }}

            .argo-intro-badge {{
                display: inline-flex;
                align-items: center;
                gap: 0.45rem;
                background: rgba(255, 255, 255, 0.84);
                backdrop-filter: blur(10px);
                border: 1px solid rgba(186, 230, 253, 0.9);
                color: #0369a1;
                padding: 0.4rem 1rem;
                border-radius: 999px;
                font-size: 0.78rem;
                font-weight: 700;
                letter-spacing: 0.08em;
                text-transform: uppercase;
                box-shadow: 0 6px 20px rgba(2, 132, 199, 0.10);
                margin-bottom: 1rem;
            }}

            .argo-intro-title {{
                margin: 0;
                font-size: clamp(2.1rem, 5vw, 3.75rem);
                font-weight: 800;
                letter-spacing: -0.03em;
                line-height: 1.1;
                background: linear-gradient(135deg, #0c4a6e 0%, #0284c7 58%, #0ea5e9 100%);
                -webkit-background-clip: text;
                -webkit-text-fill-color: transparent;
                background-clip: text;
                filter: drop-shadow(0 4px 16px rgba(255, 255, 255, 0.7));
            }}

            .argo-intro-subtitle {{
                margin: 0.75rem auto 0 auto;
                max-width: 520px;
                font-size: clamp(0.98rem, 1.8vw, 1.18rem);
                color: #335c7d;
                font-weight: 500;
                line-height: 1.55;
            }}

            /* Ocean stage & layered seamless waves */
            .argo-ocean-stage {{
                position: absolute;
                left: 0;
                right: 0;
                bottom: 0;
                height: 44vh;
                min-height: 240px;
                pointer-events: none;
            }}

            .argo-wave-layer {{
                position: absolute;
                left: 0;
                bottom: 0;
                width: 200%;
                background-repeat: repeat-x;
                background-size: 50% 100%;
                will-change: transform;
            }}

            .argo-wave-back {{
                height: 40vh;
                min-height: 210px;
                z-index: 2;
                opacity: 0.80;
                background-image: {wave_back_uri};
                animation: argoWaveSlide 15s linear infinite;
            }}

            .argo-wave-mid {{
                height: 34vh;
                min-height: 185px;
                z-index: 3;
                opacity: 0.92;
                background-image: {wave_mid_uri};
                animation: argoWaveSlideReverse 11s linear infinite;
            }}

            .argo-wave-front {{
                height: 25vh;
                min-height: 145px;
                z-index: 5;
                opacity: 0.96;
                background-image: {wave_front_uri};
                animation: argoWaveSlide 8.5s linear infinite;
            }}

            .argo-wave-crest {{
                height: 19vh;
                min-height: 112px;
                z-index: 6;
                opacity: 0.98;
                background-image: {wave_crest_uri};
                animation: argoWaveSlideReverse 7s linear infinite;
            }}

            /* Subtle water shimmer highlights */
            .argo-shimmer {{
                position: absolute;
                z-index: 4;
                height: 3px;
                border-radius: 999px;
                background: linear-gradient(90deg, rgba(255,255,255,0) 0%, rgba(255,255,255,0.78) 50%, rgba(255,255,255,0) 100%);
                animation: argoShimmer 3.2s ease-in-out infinite;
            }}

            .argo-shimmer-1 {{ bottom: 26vh; right: 20vw; width: 90px; }}
            .argo-shimmer-2 {{ bottom: 22vh; right: 26vw; width: 65px; animation-delay: 0.9s; }}
            .argo-shimmer-3 {{ bottom: 16vh; left: 28vw; width: 80px; animation-delay: 1.5s; }}

            /* Elegant floating sailboat */
            .argo-boat-track {{
                position: absolute;
                bottom: 20.5vh;
                left: 0;
                z-index: 4;
                width: clamp(115px, 14vw, 180px);
                aspect-ratio: 200 / 175;
                animation: argoBoatGlide 4.8s cubic-bezier(0.25, 0.46, 0.45, 0.94) forwards;
                will-change: transform;
            }}

            .argo-boat-vessel {{
                width: 100%;
                height: 100%;
                background-image: {boat_uri};
                background-repeat: no-repeat;
                background-position: center bottom;
                background-size: contain;
                transform-origin: 50% 82%;
                filter: drop-shadow(0 12px 18px rgba(3, 105, 161, 0.22));
                animation: argoBoatBob 2.9s ease-in-out infinite;
                will-change: transform;
            }}

            /* Bottom progress & skip control */
            .argo-intro-footer {{
                position: fixed;
                bottom: 2.1rem;
                left: 50%;
                transform: translateX(-50%);
                z-index: 10;
                display: flex;
                align-items: center;
                gap: 1rem;
            }}

            .argo-progress-track {{
                width: 140px;
                height: 4px;
                border-radius: 999px;
                background: rgba(255, 255, 255, 0.45);
                overflow: hidden;
                backdrop-filter: blur(4px);
            }}

            .argo-progress-bar {{
                height: 100%;
                width: 0%;
                border-radius: 999px;
                background: linear-gradient(90deg, #e0f2fe 0%, #ffffff 100%);
                animation: argoProgressFill 3.6s cubic-bezier(0.4, 0, 0.2, 1) forwards;
            }}

            .argo-skip-btn {{
                cursor: pointer;
                pointer-events: auto;
                background: rgba(255, 255, 255, 0.90);
                color: #0369a1;
                border: 1px solid rgba(186, 230, 253, 0.95);
                border-radius: 999px;
                padding: 0.42rem 0.95rem;
                font-size: 0.8rem;
                font-weight: 600;
                box-shadow: 0 6px 18px rgba(2, 132, 199, 0.14);
                transition: transform 0.18s ease, background 0.18s ease;
                user-select: none;
            }}

            .argo-skip-btn:hover {{
                background: #ffffff;
                transform: translateY(-1px);
            }}

            @keyframes argoSunPulse {{
                0%, 100% {{ transform: scale(1); opacity: 0.95; }}
                50% {{ transform: scale(1.06); opacity: 1; }}
            }}

            @keyframes argoCloudDriftA {{
                0% {{ transform: translate3d(-18px, 0, 0); }}
                100% {{ transform: translate3d(34px, -4px, 0); }}
            }}

            @keyframes argoCloudDriftB {{
                0% {{ transform: translate3d(20px, 0, 0); }}
                100% {{ transform: translate3d(-28px, 5px, 0); }}
            }}

            @keyframes argoCopyRise {{
                0% {{ opacity: 0; transform: translate3d(0, 18px, 0); }}
                100% {{ opacity: 1; transform: translate3d(0, 0, 0); }}
            }}

            @keyframes argoWaveSlide {{
                0% {{ transform: translate3d(0, 0, 0); }}
                100% {{ transform: translate3d(-50%, 0, 0); }}
            }}

            @keyframes argoWaveSlideReverse {{
                0% {{ transform: translate3d(-50%, 0, 0); }}
                100% {{ transform: translate3d(0, 0, 0); }}
            }}

            @keyframes argoBoatGlide {{
                0% {{ transform: translate3d(14vw, 4px, 0); opacity: 0; }}
                14% {{ opacity: 1; }}
                100% {{ transform: translate3d(56vw, -3px, 0); opacity: 1; }}
            }}

            @keyframes argoBoatBob {{
                0%, 100% {{ transform: translate3d(0, 0, 0) rotate(-2deg); }}
                50% {{ transform: translate3d(0, -8px, 0) rotate(2.2deg); }}
            }}

            @keyframes argoShimmer {{
                0%, 100% {{ opacity: 0.15; transform: scaleX(0.85); }}
                50% {{ opacity: 0.8; transform: scaleX(1.1); }}
            }}

            @keyframes argoProgressFill {{
                0% {{ width: 0%; }}
                100% {{ width: 100%; }}
            }}

            @keyframes argoIntroExit {{
                0% {{ opacity: 1; transform: scale(1); visibility: visible; pointer-events: auto; }}
                99% {{ opacity: 0; transform: scale(1.025); visibility: visible; pointer-events: none; }}
                100% {{ opacity: 0; transform: scale(1.025); visibility: hidden; pointer-events: none; }}
            }}

            @media (max-width: 768px) {{
                .argo-boat-track {{
                    bottom: 19.5vh;
                    animation-name: argoBoatGlideMobile;
                }}
                .argo-intro-copy {{
                    margin-top: 15vh;
                }}
                @keyframes argoBoatGlideMobile {{
                    0% {{ transform: translate3d(8vw, 4px, 0); opacity: 0; }}
                    14% {{ opacity: 1; }}
                    100% {{ transform: translate3d(54vw, -3px, 0); opacity: 1; }}
                }}
            }}

            @media (prefers-reduced-motion: reduce) {{
                .argo-wave-layer, .argo-cloud, .argo-boat-track, .argo-boat-vessel, .argo-sun-halo {{
                    animation: none !important;
                }}
                .argo-intro-overlay {{
                    animation: argoIntroExit 0.6s ease 0.8s forwards;
                }}
            }}
        </style>

        <input type="checkbox" id="argo-skip-intro" class="argo-skip-checkbox" aria-label="Skip ocean intro">
        <div class="argo-intro-overlay" role="presentation">
            <div class="argo-sun-halo"><div class="argo-sun-core"></div></div>
            <div class="argo-horizon-glow"></div>

            <div class="argo-cloud argo-cloud-1"></div>
            <div class="argo-cloud argo-cloud-2"></div>
            <div class="argo-cloud argo-cloud-3"></div>
            <div class="argo-cloud argo-cloud-4"></div>

            <div class="argo-intro-copy">
                <div class="argo-intro-badge">🌊 Indian Ocean Observatory</div>
                <h1 class="argo-intro-title">ARGO AI System</h1>
                <p class="argo-intro-subtitle">
                    Calmly charting ocean intelligence — temperature, salinity, and marine telemetry in real time.
                </p>
            </div>

            <div class="argo-ocean-stage">
                <div class="argo-shimmer argo-shimmer-1"></div>
                <div class="argo-shimmer argo-shimmer-2"></div>
                <div class="argo-shimmer argo-shimmer-3"></div>

                <div class="argo-wave-layer argo-wave-back"></div>
                <div class="argo-wave-layer argo-wave-mid"></div>

                <div class="argo-boat-track">
                    <div class="argo-boat-vessel"></div>
                </div>

                <div class="argo-wave-layer argo-wave-front"></div>
                <div class="argo-wave-layer argo-wave-crest"></div>
            </div>

            <div class="argo-intro-footer">
                <div class="argo-progress-track"><div class="argo-progress-bar"></div></div>
                <label for="argo-skip-intro" class="argo-skip-btn">Skip Intro →</label>
            </div>
        </div>
        """

        st.html(intro_html)

    @staticmethod
    def _navigate_to(page_name: str) -> None:
        """Navigate to another dashboard page via sidebar selectbox state."""
        st.session_state.ai_page_selector = page_name

    def render_top_navbar(self, active_page: str) -> None:
        """Render a sleek sky-blue and white top navigation bar."""
        emblem_uri = _svg_data_uri("""
            <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 28 28" fill="none">
                <circle cx="14" cy="14" r="10" stroke="#ffffff" stroke-opacity="0.45" stroke-width="1.6"/>
                <path d="M5 15 Q9.5 10.5 14 15 T23 15" stroke="#ffffff" stroke-width="2.1" stroke-linecap="round"/>
                <path d="M7 19.5 Q10.5 16.5 14 19.5 T21 19.5" stroke="#bae6fd" stroke-width="1.7" stroke-linecap="round"/>
            </svg>
        """)
        if active_page == "🏠 AI Dashboard":
            links_html = """
                <div class="nav-links">
                    <a class="nav-link" href="#overview">Overview</a>
                    <a class="nav-link" href="#telemetry">Telemetry</a>
                    <a class="nav-link" href="#capabilities">Capabilities</a>
                    <a class="nav-link" href="#ai-agents">AI Engine</a>
                    <a class="nav-link" href="#architecture">Pipeline</a>
                </div>
            """
        else:
            clean_label = active_page.split(" ", 1)[-1]
            links_html = f"""
                <div class="nav-links">
                    <span class="nav-link" style="background:#f0f9ff;color:#0369a1 !important;">Workspace • {html.escape(clean_label)}</span>
                </div>
            """

        status_label = "PostgreSQL Live" if self.db_available else "Telemetry Ready • INCOIS"
        st.markdown(
            f"""
            <style>.nav-emblem-inner {{ background-image: {emblem_uri}; }}</style>
            <nav class="top-navbar">
                <div class="nav-brand">
                    <div class="nav-emblem"><div class="nav-emblem-inner"></div></div>
                    <div>
                        <div class="nav-wordmark">ARGO AI SYSTEM</div>
                        <div class="nav-submark">Ocean Intelligence Platform</div>
                    </div>
                </div>
                {links_html}
                <div class="nav-status-pill">
                    <span class="nav-dot"></span>
                    <span>{status_label}</span>
                </div>
            </nav>
            """,
            unsafe_allow_html=True,
        )

    def render_ai_header(self):
        """Render the modern hero section and live telemetry KPI strip."""
        data = st.session_state.demo_data
        contour_uri = _svg_data_uri("""
            <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 420" fill="none">
                <path d="M420 -40 C510 120 670 150 920 110" stroke="#38bdf8" stroke-width="1.4" stroke-opacity="0.55"/>
                <path d="M360 -20 C480 175 680 215 940 165" stroke="#0ea5e9" stroke-width="1.2" stroke-opacity="0.42"/>
                <path d="M290 10 C450 235 700 285 950 225" stroke="#7dd3fc" stroke-width="1.2" stroke-opacity="0.5"/>
                <path d="M220 60 C420 300 720 350 960 290" stroke="#0284c7" stroke-width="1" stroke-opacity="0.32"/>
                <circle cx="710" cy="140" r="95" stroke="#bae6fd" stroke-width="1.2" stroke-dasharray="5 6"/>
                <circle cx="710" cy="140" r="155" stroke="#7dd3fc" stroke-width="1" stroke-opacity="0.5"/>
            </svg>
        """)
        spark_uri = _svg_data_uri("""
            <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 360 68" preserveAspectRatio="none">
                <defs>
                    <linearGradient id="sp" x1="0" y1="0" x2="0" y2="1">
                        <stop offset="0%" stop-color="#0ea5e9" stop-opacity="0.30"/>
                        <stop offset="100%" stop-color="#0ea5e9" stop-opacity="0.02"/>
                    </linearGradient>
                </defs>
                <path d="M0 44 Q 45 20, 90 36 T 180 28 T 270 38 T 360 22 L 360 68 L 0 68 Z" fill="url(#sp)"/>
                <path d="M0 44 Q 45 20, 90 36 T 180 28 T 270 38 T 360 22" fill="none" stroke="#0284c7" stroke-width="2.4" stroke-linecap="round"/>
            </svg>
        """)

        st.markdown(
            f"""
            <div id="overview" class="anchor-target"></div>
            <style>
                .st-key-hero_shell > [data-testid="stVerticalBlock"]::before {{
                    content: "";
                    position: absolute;
                    inset: 0;
                    background-image: {contour_uri};
                    background-repeat: no-repeat;
                    background-position: right center;
                    background-size: cover;
                    opacity: 0.28;
                    pointer-events: none;
                    z-index: 0;
                    animation: argoContourDrift 14s ease-in-out infinite alternate;
                }}
                .telemetry-wave-preview {{ background-image: {spark_uri}, linear-gradient(180deg, #f0f9ff 0%, #e0f2fe 100%); }}
            </style>
            """,
            unsafe_allow_html=True,
        )

        with st.container(border=True, key="hero_shell"):
            hero_left, hero_right = st.columns([1.4, 1.0], gap="large")

            with hero_left:
                st.markdown(
                    """
                    <div class="hero-pill">● Indian Ocean Autonomous Float Network</div>
                    <h1 class="hero-title">Precision Ocean Intelligence for ARGO Telemetry.</h1>
                    <p class="hero-subtitle">
                        Transform raw oceanographic float profiles into reproducible insights, interactive geospatial
                        tracks, and biogeochemical diagnostics through a unified AI-native workspace.
                    </p>
                    <div class="hero-specs">
                        <span class="hero-spec-item">2,000m Depth Profiling</span>
                        <span class="hero-spec-item">INCOIS &amp; IFREMER Schema</span>
                        <span class="hero-spec-item">Multi-Agent Reasoning</span>
                        <span class="hero-spec-item">BGC &amp; CTD Analytics</span>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
                st.markdown("<div style='height:0.85rem;'></div>", unsafe_allow_html=True)
                cta_col1, cta_col2, _ = st.columns([1.0, 1.05, 0.7])
                with cta_col1:
                    st.button(
                        "💬 Launch AI Chat",
                        key="hero_cta_chat",
                        on_click=self._navigate_to,
                        args=("💬 AI Chat",),
                        width="stretch",
                    )
                with cta_col2:
                    st.button(
                        "🗺️ Explore Float Map",
                        key="hero_cta_map",
                        on_click=self._navigate_to,
                        args=("🗺️ Geospatial Explorer",),
                        width="stretch",
                    )

            with hero_right:
                st.markdown(
                    f"""
                    <div class="telemetry-panel">
                        <div class="telemetry-panel-header">
                            <span class="telemetry-panel-title">Live Basin Snapshot</span>
                            <span class="status-badge status-badge-active">● {data['ocean'].iloc[0]}</span>
                        </div>
                        <div class="telemetry-grid">
                            <div class="telemetry-stat">
                                <div class="telemetry-stat-label">Profiles Loaded</div>
                                <div class="telemetry-stat-val">{len(data):,}</div>
                            </div>
                            <div class="telemetry-stat">
                                <div class="telemetry-stat-label">Mean Surface Temp</div>
                                <div class="telemetry-stat-val">{data['temperature'].mean():.1f}°C</div>
                            </div>
                            <div class="telemetry-stat">
                                <div class="telemetry-stat-label">Mean Salinity</div>
                                <div class="telemetry-stat-val">{data['salinity'].mean():.2f} PSU</div>
                            </div>
                            <div class="telemetry-stat">
                                <div class="telemetry-stat-label">Completeness</div>
                                <div class="telemetry-stat-val">100%</div>
                            </div>
                        </div>
                        <div class="telemetry-wave-preview"></div>
                        <div style="display:flex;justify-content:space-between;font-size:0.76rem;color:#64748b;margin-top:0.55rem;font-weight:500;">
                            <span>Center: {data['latitude'].mean():.1f}°N, {data['longitude'].mean():.1f}°E</span>
                            <span>Data Center: {data['data_center'].iloc[0]}</span>
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

        st.markdown('<div id="telemetry" class="anchor-target"></div>', unsafe_allow_html=True)
        _render_kpi_strip([
            ("Active Profiles", f"{len(data):,}", f"{data['ocean'].iloc[0]} Basin"),
            ("Mean Sea Temp", f"{data['temperature'].mean():.1f}°C", f"Range {data['temperature'].min():.1f}–{data['temperature'].max():.1f}°C"),
            ("Mean Salinity", f"{data['salinity'].mean():.2f} PSU", "INCOIS Quality Checked"),
            ("System Mode", data['data_center'].iloc[0], "Standalone Demo Ready" if not self.db_available else "PostgreSQL Connected"),
        ])

    def simulate_ai_analysis(self, query: str, data: pd.DataFrame) -> Dict[str, Any]:
        """Simulate AI analysis with realistic responses."""
        query_lower = query.lower()
        responses = {}

        # Ocean Data Analyst
        if any(word in query_lower for word in ['analyze', 'trend', 'pattern', 'data']):
            responses['ocean_analyst'] = f"""
            **📊 Ocean Data Analyst Response:**

            Based on the {len(data)} ARGO profiles analyzed, I've identified several key oceanographic patterns:

            **Temperature Analysis:**
            - Mean temperature: {data['temperature'].mean():.2f}°C
            - Temperature range: {data['temperature'].min():.2f}°C to {data['temperature'].max():.2f}°C
            - Standard deviation: {data['temperature'].std():.2f}°C

            **Salinity Analysis:**
            - Mean salinity: {data['salinity'].mean():.2f} PSU
            - Salinity range: {data['salinity'].min():.2f} to {data['salinity'].max():.2f} PSU

            **Spatial Distribution:**
            - Coverage area: {data['latitude'].min():.2f}° to {data['latitude'].max():.2f}°N
            - Longitude range: {data['longitude'].min():.2f}° to {data['longitude'].max():.2f}°E

            **Key Insights:**
            1. Temperature shows seasonal variability with warming trends
            2. Salinity patterns indicate freshwater influence near coastal areas
            3. Data quality is excellent with 100% completeness
            """

        # Query Assistant
        if any(word in query_lower for word in ['suggest', 'help', 'what', 'how']):
            responses['query_assistant'] = f"""
            **💬 Query Assistant Response:**

            Based on your query about "{query}", here are some related questions you might find interesting:

            **Suggested Follow-up Queries:**
            1. "Show me temperature trends over time in this region"
            2. "Compare salinity levels between different ocean basins"
            3. "Analyze the relationship between temperature and pressure"
            4. "Find ARGO floats with unusual temperature readings"
            5. "Generate a map showing the spatial distribution of data"

            **Oceanographic Concepts:**
            - **Thermocline**: The layer where temperature changes rapidly with depth
            - **Halocline**: The layer where salinity changes rapidly with depth
            - **Mixed Layer**: The upper layer where temperature and salinity are relatively uniform
            - **ARGO Float**: Autonomous profiling floats that measure ocean properties
            """

        # Ocean Forecaster
        if any(word in query_lower for word in ['predict', 'forecast', 'future', 'storm']):
            responses['ocean_forecaster'] = f"""
            **🌊 Ocean Forecaster Response:**

            **Temperature Forecast (Next 30 Days):**
            Based on current trends and seasonal patterns, I predict:
            - Expected temperature range: {(data['temperature'].mean() - 1):.1f}°C to {(data['temperature'].mean() + 1):.1f}°C
            - Warming trend: +0.2°C per month
            - Confidence level: 85%

            **Storm Formation Assessment:**
            - Sea Surface Temperature: {data['temperature'].mean():.1f}°C (favorable for storm development)
            - Ocean Heat Content: Moderate to high
            - Storm formation probability: 15-25% (seasonal average)

            **Seasonal Predictions:**
            - Monsoon onset: Expected in next 2-3 weeks
            - Upwelling events: Likely in coastal areas
            - Current patterns: Predominantly westward flow
            """

        # Climate Change Analyzer
        if any(word in query_lower for word in ['climate', 'warming', 'change', 'environment']):
            responses['climate_analyzer'] = f"""
            **🌍 Climate Change Analyzer Response:**

            **Climate Trend Analysis:**
            Based on the ARGO data from the Indian Ocean region:

            **Temperature Trends:**
            - Current mean temperature: {data['temperature'].mean():.2f}°C
            - Historical baseline (1990s): ~26.8°C
            - Warming since 1990s: +{data['temperature'].mean() - 26.8:.2f}°C
            - Warming rate: ~0.15°C per decade

            **Ocean Health Indicators:**
            - Heat content: Increasing (positive trend)
            - Salinity: Stable with slight freshening
            - Acidification: Not directly measured but inferred from trends

            **Climate Change Impacts:**
            1. **Sea Level Rise**: Regional rise of ~3.2 mm/year
            2. **Marine Heat Waves**: Increasing frequency and intensity
            3. **Ocean Circulation**: Potential weakening of circulation patterns
            4. **Ecosystem Changes**: Shifts in species distribution

            **Environmental Recommendations:**
            - Continue monitoring for early warning systems
            - Implement adaptive management strategies
            - Focus on coastal resilience planning
            """

        return responses

    def _run_chat_query(
        self,
        query: str,
        use_analyst: bool,
        use_assistant: bool,
        use_forecaster: bool,
        use_climate: bool,
    ) -> None:
        """Execute a chat query against selected AI agents and append to history."""
        st.session_state.ai_chat_history.append({
            'type': 'user',
            'content': query,
            'timestamp': datetime.now(),
        })

        with st.spinner("🧠 AI agents are analyzing your query..."):
            try:
                responses = self.simulate_ai_analysis(query, st.session_state.demo_data)
                combined_response: List[str] = []
                agents_used: List[str] = []

                if use_analyst and 'ocean_analyst' in responses:
                    combined_response.append(responses['ocean_analyst'])
                    agents_used.append('Ocean Analyst')
                if use_assistant and 'query_assistant' in responses:
                    combined_response.append(responses['query_assistant'])
                    agents_used.append('Query Assistant')
                if use_forecaster and 'ocean_forecaster' in responses:
                    combined_response.append(responses['ocean_forecaster'])
                    agents_used.append('Ocean Forecaster')
                if use_climate and 'climate_analyzer' in responses:
                    combined_response.append(responses['climate_analyzer'])
                    agents_used.append('Climate Analyzer')

                if combined_response:
                    final_response = "\n\n---\n\n".join(combined_response)
                else:
                    data = st.session_state.demo_data
                    final_response = f"""
                    **🤖 AI Response:**

                    I understand you're asking about: "{query}"

                    Based on the ARGO data analysis, here's what I found:

                    **Data Overview:**
                    - Total profiles: {len(data)}
                    - Date range: {data['date'].min().strftime('%Y-%m-%d')} to {data['date'].max().strftime('%Y-%m-%d')}
                    - Ocean region: {data['ocean'].iloc[0]}

                    **Key Metrics:**
                    - Average temperature: {data['temperature'].mean():.2f}°C
                    - Average salinity: {data['salinity'].mean():.2f} PSU
                    - Geographic coverage: {data['latitude'].min():.1f}° to {data['latitude'].max():.1f}°N

                    *Note: This is a simulated AI response. For full AI capabilities, configure API keys for OpenAI, Anthropic, or Google AI.*
                    """
                    agents_used = ['General AI']

                st.session_state.ai_chat_history.append({
                    'type': 'assistant',
                    'content': final_response,
                    'timestamp': datetime.now(),
                    'agents_used': agents_used,
                })
            except Exception as e:
                st.error(f"AI processing error: {str(e)}")

    def render_ai_chat_interface(self):
        """Render AI chat interface."""
        _render_section_header(
            "💬 AI Chat Interface",
            "Ask multi-agent oceanographic assistants about temperature, salinity, forecasts, and climate trends.",
        )

        _render_kpi_strip([
            ("Active Agents", "4 Specialists", "Analyst • Assistant • Forecast • Climate"),
            ("Dataset Scope", f"{len(st.session_state.demo_data)} Profiles", st.session_state.demo_data['ocean'].iloc[0]),
            ("Messages Logged", f"{len(st.session_state.ai_chat_history)}", "Session Conversation History"),
            ("Inference Latency", "~0.5s", "Local Oceanographic Engine"),
        ])

        with st.container(border=True, key="chat_composer_card"):
            st.markdown(
                """
                <div class="card-header-bar">
                    <h4 class="card-header-title">🤖 Agent Routing &amp; Query Composer</h4>
                    <span class="status-badge status-badge-active">● Multi-Agent Ready</span>
                </div>
                """,
                unsafe_allow_html=True,
            )
            col1, col2, col3, col4 = st.columns(4)

            with col1:
                use_analyst = st.checkbox("📊 Ocean Analyst", value=True)
            with col2:
                use_assistant = st.checkbox("💬 Query Assistant", value=True)
            with col3:
                use_forecaster = st.checkbox("🌊 Forecaster", value=False)
            with col4:
                use_climate = st.checkbox("🌍 Climate Analyzer", value=False)

            user_input = st.text_input(
                "🤖 Ask our AI agents anything about ARGO data:",
                placeholder="e.g., 'Analyze ocean temperature trends in the Indian Ocean'",
                key="ai_chat_input",
            )

            btn_col1, btn_col2, _ = st.columns([1.4, 1.1, 3.5])
            with btn_col1:
                send_clicked = st.button("🚀 Send to AI Agents")
            with btn_col2:
                if st.button("🗑️ Clear Chat") and st.session_state.ai_chat_history:
                    st.session_state.ai_chat_history = []
                    st.rerun()

            st.markdown("<div style='font-size:0.8rem;font-weight:600;color:#475569;margin:0.75rem 0 0.4rem 0;'>Quick Prompts</div>", unsafe_allow_html=True)
            prompt_cols = st.columns(4)
            quick_prompts = [
                ("🌡️ Temperature Trends", "Analyze temperature trends in the Indian Ocean"),
                ("🌊 Storm Forecast", "Predict future ocean conditions and storm potential"),
                ("🌍 Climate Baseline", "Analyze climate warming trends in the ocean"),
                ("💡 Suggest Queries", "Suggest helpful ocean data questions"),
            ]
            triggered_prompt: Optional[str] = None
            for pcol, (plabel, pquery) in zip(prompt_cols, quick_prompts):
                with pcol:
                    if st.button(plabel, key=f"quick_prompt_{plabel}"):
                        triggered_prompt = pquery

        if triggered_prompt:
            self._run_chat_query(triggered_prompt, True, True, True, True)
        elif user_input and send_clicked:
            self._run_chat_query(user_input, use_analyst, use_assistant, use_forecaster, use_climate)

        st.markdown("### 💭 AI Conversation History")
        if not st.session_state.ai_chat_history:
            st.markdown(
                """
                <div class="insight-card">
                    <h4>Start a Conversation</h4>
                    <p>Try asking: <em>"Analyze temperature trends in the Indian Ocean"</em> or <em>"Forecast ocean conditions and storm potential"</em>.</p>
                </div>
                """,
                unsafe_allow_html=True,
            )

        for message in reversed(st.session_state.ai_chat_history[-5:]):
            if message['type'] == 'user':
                st.markdown(
                    f"""
                    <div class="chat-bubble-user">
                        <div class="chat-meta">👤 You • {message['timestamp'].strftime('%H:%M')}</div>
                        <div>{html.escape(message['content'])}</div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
            else:
                agents_info = ""
                if 'agents_used' in message:
                    agents_info = f" • Powered by: {', '.join(message['agents_used'])}"
                st.markdown(
                    f"""
                    <div class="chat-bubble-assistant">
                        <div class="chat-meta">🤖 ARGO AI{agents_info}</div>
                        <div>{_format_chat_html(message['content'])}</div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

    def render_ai_dashboard(self):
        """Render the modern ARGO AI System homepage with capabilities, agents, and pipeline."""
        self.render_ai_header()

        # Surface quick action output if user triggered one from sidebar
        quick_action = st.session_state.get("quick_action")
        if quick_action:
            data = st.session_state.demo_data
            action_messages = {
                "analyze_trends": (
                    "🧠 Ocean Trend Summary",
                    f"Analyzed {len(data)} profiles across the {data['ocean'].iloc[0]}: mean SST is "
                    f"{data['temperature'].mean():.2f}°C with a {data['temperature'].max() - data['temperature'].min():.2f}°C spread "
                    f"and salinity averaging {data['salinity'].mean():.2f} PSU.",
                ),
                "generate_forecast": (
                    "🔮 30-Day Ocean Forecast",
                    f"Projected surface temperature window: {data['temperature'].mean() - 1:.1f}°C to "
                    f"{data['temperature'].mean() + 1:.1f}°C with moderate-to-high ocean heat content.",
                ),
                "get_insights": (
                    "💡 Oceanographic Insights",
                    f"Correlation between temperature and salinity is "
                    f"{np.corrcoef(data['temperature'], data['salinity'])[0, 1]:.3f}, reflecting tropical mixed-layer dynamics.",
                ),
            }
            if quick_action in action_messages:
                title, body = action_messages[quick_action]
                st.markdown(
                    f"""
                    <div class="insight-card">
                        <h4>{title}</h4>
                        <p>{body}</p>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

        # Core Platform Capabilities Section
        st.markdown('<div id="capabilities" class="anchor-target"></div>', unsafe_allow_html=True)
        _render_section_header(
            "Core Platform Capabilities",
            "Purpose-built modules for querying, mapping, and analyzing autonomous ocean observations.",
        )

        capabilities = [
            (
                "01 / CONVERSATIONAL AI",
                "Natural-Language Ocean Analysis",
                "Query temperature anomalies, thermocline behavior, and regional trends in plain English through coordinated specialist agents.",
                "💬 Open AI Chat",
                "💬 AI Chat",
            ),
            (
                "02 / GEOSPATIAL TELEMETRY",
                "Interactive Float Mapping & Profiles",
                "Inspect active ARGO float trajectories across the Indian Ocean and drill into vertical temperature and salinity curves down to 2,000m.",
                "🗺️ Open Geospatial Explorer",
                "🗺️ Geospatial Explorer",
            ),
            (
                "03 / BIOGEOCHEMICAL LAB",
                "Multi-Platform BGC Diagnostics",
                "Overlay oxygen, chlorophyll-a, pH, temperature, and salinity profiles with correlation matrices and temporal trend tracking.",
                "🔬 Open BGC Comparisons",
                "🔬 BGC Comparisons",
            ),
        ]

        cap_cols = st.columns(3, gap="medium")
        for col, (idx_tag, title, body, btn_label, target_page) in zip(cap_cols, capabilities):
            with col:
                st.markdown(
                    f"""
                    <div class="feature-card">
                        <div class="feature-index">{idx_tag}</div>
                        <h3 class="feature-title">{title}</h3>
                        <p class="feature-body">{body}</p>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
                st.button(
                    btn_label,
                    key=f"cap_btn_{target_page}",
                    on_click=self._navigate_to,
                    args=(target_page,),
                )

        # Multi-Agent Intelligence Section
        st.markdown('<div id="ai-agents" class="anchor-target"></div>', unsafe_allow_html=True)
        _render_section_header(
            "Multi-Agent Intelligence Engine",
            "Specialized ocean intelligence modules ready for real-time querying and analysis.",
        )

        agents = [
            {
                'name': 'Ocean Data Analyst',
                'icon': '📊',
                'description': 'Analyzes oceanographic trends, distribution statistics, and sensor quality patterns.',
                'capabilities': ['Trend Analysis', 'Pattern Recognition', 'Quality Assessment'],
                'status': 'Active',
            },
            {
                'name': 'Query Assistant',
                'icon': '💬',
                'description': 'Suggests follow-up scientific queries and clarifies oceanographic concepts.',
                'capabilities': ['Query Suggestions', 'Concept Explanation', 'Research Guidance'],
                'status': 'Active',
            },
            {
                'name': 'Ocean Forecaster',
                'icon': '🌊',
                'description': 'Estimates upcoming sea surface conditions, monsoon onset, and storm potential.',
                'capabilities': ['Temperature Forecasting', 'Storm Prediction', 'Seasonal Analysis'],
                'status': 'Available',
            },
            {
                'name': 'Climate Change Analyzer',
                'icon': '🌍',
                'description': 'Evaluates long-term warming baselines, heat content, and climate impacts.',
                'capabilities': ['Climate Trends', 'Ocean Health', 'Environmental Impact'],
                'status': 'Available',
            },
        ]

        cols = st.columns(2)
        for i, agent in enumerate(agents):
            with cols[i % 2]:
                badge_cls = "status-badge-active" if agent['status'] == 'Active' else "status-badge-available"
                caps_html = "".join(f"<span class='cap-pill'>{c}</span>" for c in agent['capabilities'])
                st.markdown(
                    f"""
                    <div class="agent-card">
                        <div class="agent-card-top">
                            <div class="agent-title-wrap">
                                <div class="agent-icon-box">{agent['icon']}</div>
                                <h3 class="agent-title">{agent['name']}</h3>
                            </div>
                            <span class="status-badge {badge_cls}">● {agent['status']}</span>
                        </div>
                        <p class="agent-desc">{agent['description']}</p>
                        <div class="cap-row">{caps_html}</div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

        # End-to-End Architecture Pipeline Section
        st.markdown('<div id="architecture" class="anchor-target"></div>', unsafe_allow_html=True)
        _render_section_header(
            "Ocean Data Architecture",
            "Streamlined pipeline from autonomous NetCDF float telemetry to interactive scientific insight.",
        )

        st.markdown(
            """
            <div class="pipeline-grid">
                <div class="pipeline-step">
                    <span class="pipeline-num">01 • INGESTION</span>
                    <h4 class="pipeline-title">NetCDF &amp; INCOIS Feeds</h4>
                    <p class="pipeline-desc">Parses global and Indian Ocean ARGO float profiles with automated quality flags.</p>
                </div>
                <div class="pipeline-step">
                    <span class="pipeline-num">02 • STORAGE</span>
                    <h4 class="pipeline-title">Relational &amp; Vector Index</h4>
                    <p class="pipeline-desc">Pairs structured float schemas with semantic metadata indexing and local demo fallback.</p>
                </div>
                <div class="pipeline-step">
                    <span class="pipeline-num">03 • INTELLIGENCE</span>
                    <h4 class="pipeline-title">Multi-Agent Synthesis</h4>
                    <p class="pipeline-desc">Routes natural-language queries across statistical, forecasting, and climate modules.</p>
                </div>
                <div class="pipeline-step">
                    <span class="pipeline-num">04 • VISUALIZATION</span>
                    <h4 class="pipeline-title">Interactive Telemetry UI</h4>
                    <p class="pipeline-desc">Delivers Plotly vertical profiles, BGC overlays, and live Folium float mapping.</p>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    def render_geospatial_explorer(self):
        """Render geospatial explorer with interactive maps."""
        _render_section_header(
            "🗺️ Geospatial Explorer",
            "Interactive ARGO float locations and vertical ocean profile inspection.",
        )

        if 'geospatial_data' not in st.session_state:
            np.random.seed(42)
            st.session_state.geospatial_data = pd.DataFrame({
                'lat': [15.5, 16.2, 14.8, 17.1, 13.9, 18.3, 12.7, 19.1, 11.5, 20.2],
                'lon': [72.3, 73.1, 71.9, 74.5, 70.2, 75.8, 69.1, 76.9, 68.3, 77.5],
                'platform': [f'290{1000+i}' for i in range(10)],
                'temperature': [28.5, 27.8, 29.1, 26.9, 30.2, 28.7, 29.5, 27.3, 30.8, 26.4],
                'salinity': [35.2, 35.4, 35.1, 35.6, 34.8, 35.3, 35.0, 35.5, 34.9, 35.7],
                'pressure': [5.0, 10.0, 15.0, 20.0, 25.0, 8.0, 12.0, 18.0, 22.0, 30.0],
                'ocean': ['Indian Ocean'] * 10,
                'date': pd.date_range('2023-01-01', periods=10, freq='D'),
            })

        map_data = st.session_state.geospatial_data

        st.sidebar.markdown("### 🎛️ Map Controls")
        selected_region = st.sidebar.selectbox(
            "Select Ocean Region:",
            ["Indian Ocean", "Arabian Sea", "Bay of Bengal", "Global"],
        )
        st.sidebar.selectbox(
            "Select Time Range:",
            ["Last 7 days", "Last 30 days", "Last 3 months", "All time"],
        )

        _render_kpi_strip([
            ("Active Floats", len(map_data), f"{selected_region} Network"),
            ("Latitude Span", f"{map_data['lat'].min():.1f}° – {map_data['lat'].max():.1f}°N", "Meridional Coverage"),
            ("Longitude Span", f"{map_data['lon'].min():.1f}° – {map_data['lon'].max():.1f}°E", "Zonal Coverage"),
            ("Mean Surface Temp", f"{map_data['temperature'].mean():.1f}°C", f"Mean Sal {map_data['salinity'].mean():.2f} PSU"),
        ])

        with st.container(border=True, key="geo_map_card"):
            st.markdown(
                """
                <div class="card-header-bar">
                    <h4 class="card-header-title">🌍 ARGO Float Locations</h4>
                    <div class="legend-row">
                        <span class="legend-pill"><span class="legend-swatch" style="background:#0369a1;"></span>&gt;29°C Warm</span>
                        <span class="legend-pill"><span class="legend-swatch" style="background:#0ea5e9;"></span>28–29°C Moderate</span>
                        <span class="legend-pill"><span class="legend-swatch" style="background:#38bdf8;"></span>&lt;28°C Cool</span>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )
            m = folium.Map(
                location=[map_data['lat'].mean(), map_data['lon'].mean()],
                zoom_start=6,
                tiles='OpenStreetMap',
            )

            for _, row in map_data.iterrows():
                if row['temperature'] > 29:
                    color = '#0369a1'
                elif row['temperature'] > 28:
                    color = '#0ea5e9'
                else:
                    color = '#38bdf8'

                folium.CircleMarker(
                    location=[row['lat'], row['lon']],
                    radius=9,
                    popup=f"""
                    <b>Platform: {row['platform']}</b><br>
                    Temperature: {row['temperature']:.1f}°C<br>
                    Salinity: {row['salinity']:.2f} PSU<br>
                    Pressure: {row['pressure']:.1f} dbar<br>
                    Date: {row['date'].strftime('%Y-%m-%d')}
                    """,
                    color=color,
                    fill=True,
                    fillColor=color,
                    fillOpacity=0.82,
                ).add_to(m)

            st_folium(m, width=None, height=460, use_container_width=True)

        with st.container(border=True, key="geo_profile_card"):
            st.markdown(
                """
                <div class="card-header-bar">
                    <h4 class="card-header-title">📊 Vertical Profile Analysis</h4>
                    <span class="status-badge status-badge-available">0 – 2,000m Depth</span>
                </div>
                """,
                unsafe_allow_html=True,
            )
            selected_platform = st.selectbox("Select Platform for Profile Analysis:", map_data['platform'].tolist())

            if selected_platform:
                platform_data = map_data[map_data['platform'] == selected_platform].iloc[0]
                depth = np.linspace(0, 2000, 50)
                platform_seed = hash(selected_platform) % 1000
                np.random.seed(platform_seed)
                temp_profile = platform_data['temperature'] - depth * 0.02 + np.random.normal(0, 0.5, 50)
                salinity_profile = platform_data['salinity'] + np.sin(depth / 200) * 0.5 + np.random.normal(0, 0.1, 50)

                fig_profile = make_subplots(
                    rows=1,
                    cols=2,
                    subplot_titles=('Temperature Profile (°C)', 'Salinity Profile (PSU)'),
                    horizontal_spacing=0.1,
                )
                fig_profile.add_trace(
                    go.Scatter(
                        x=temp_profile,
                        y=depth,
                        mode='lines',
                        name='Temperature',
                        line=dict(color='#0284c7', width=3, shape='spline'),
                        fill='tozerox',
                        fillcolor='rgba(2, 132, 199, 0.07)',
                    ),
                    row=1,
                    col=1,
                )
                fig_profile.add_trace(
                    go.Scatter(
                        x=salinity_profile,
                        y=depth,
                        mode='lines',
                        name='Salinity',
                        line=dict(color='#06b6d4', width=3, shape='spline'),
                    ),
                    row=1,
                    col=2,
                )
                _apply_plotly_theme(fig_profile, title=f"Depth Profiles for Platform {selected_platform}", height=460)
                fig_profile.update_layout(title_x=0.5)
                fig_profile.update_yaxes(autorange="reversed", title_text="Depth (m)", gridcolor="#eef7ff")
                fig_profile.update_xaxes(gridcolor="#eef7ff")
                st.plotly_chart(fig_profile, width="stretch")

            st.markdown("#### 📋 Active Float Station Directory")
            st.dataframe(
                map_data[['platform', 'lat', 'lon', 'temperature', 'salinity', 'pressure', 'date']],
                width="stretch",
                hide_index=True,
                column_config={
                    "platform": st.column_config.TextColumn("Platform ID"),
                    "lat": st.column_config.NumberColumn("Latitude (°N)", format="%.2f"),
                    "lon": st.column_config.NumberColumn("Longitude (°E)", format="%.2f"),
                    "temperature": st.column_config.NumberColumn("Temp (°C)", format="%.1f"),
                    "salinity": st.column_config.NumberColumn("Salinity (PSU)", format="%.2f"),
                    "pressure": st.column_config.NumberColumn("Pressure (dbar)", format="%.1f"),
                    "date": st.column_config.DateColumn("Last Profile"),
                },
            )

    def render_bgc_comparisons(self):
        """Render BGC parameter comparisons."""
        _render_section_header(
            "🔬 BGC Parameter Comparisons",
            "Multi-profile depth overlays, statistical summaries, and temporal trends.",
        )

        platforms = [f'290{1000+i}' for i in range(5)]
        if 'bgc_data' not in st.session_state:
            depths = np.linspace(0, 2000, 50)
            np.random.seed(123)

            bgc_data = []
            for platform in platforms:
                for depth in depths:
                    temp = 30 - depth * 0.02 + np.random.normal(0, 0.3)
                    salinity = 35.2 + np.sin(depth / 200) * 0.3 + np.random.normal(0, 0.05)
                    oxygen = 200 - depth * 0.08 + np.random.normal(0, 5)
                    chlorophyll = max(0, 2 * np.exp(-depth / 100) + np.random.normal(0, 0.1))
                    ph = 8.1 - depth * 0.0001 + np.random.normal(0, 0.02)

                    bgc_data.append({
                        'platform': platform,
                        'depth': depth,
                        'temperature': temp,
                        'salinity': salinity,
                        'oxygen': oxygen,
                        'chlorophyll': chlorophyll,
                        'ph': ph,
                    })

            st.session_state.bgc_data = pd.DataFrame(bgc_data)

        bgc_df = st.session_state.bgc_data

        st.sidebar.markdown("### 🎛️ BGC Analysis Controls")
        selected_region = st.sidebar.selectbox(
            "Select Ocean Region:",
            ["Indian Ocean", "Arabian Sea", "Bay of Bengal"],
            key="bgc_region",
        )
        st.sidebar.selectbox(
            "Select Time Range:",
            ["Last 6 months", "Last year", "Last 2 years", "All time"],
            key="bgc_time",
        )

        st.sidebar.markdown("### 🧪 BGC Parameters")
        selected_parameters = []
        bgc_params = {
            'temperature': '°C',
            'salinity': 'PSU',
            'oxygen': 'μmol/kg',
            'chlorophyll': 'mg/m³',
            'ph': 'pH units',
        }

        for param, unit in bgc_params.items():
            if st.sidebar.checkbox(f"{param.title()} ({unit})", value=True, key=f"bgc_{param}"):
                selected_parameters.append(param)

        _render_kpi_strip([
            ("Platforms Compared", f"{len(platforms)} Floats", f"{selected_region} Array"),
            ("Depth Horizon", "0 – 2,000 m", "50 Vertical Levels"),
            ("Mean Dissolved O₂", f"{bgc_df['oxygen'].mean():.1f} μmol/kg", "Sensor Calibrated"),
            ("Selected Metrics", f"{len(selected_parameters)} / {len(bgc_params)}", "Active BGC Channels"),
        ])

        if not selected_parameters:
            st.warning("Please select at least one BGC parameter.")
            return

        st.markdown("### 📊 Multi-Profile Overlays")
        for param in selected_parameters:
            fig = go.Figure()
            for idx, platform in enumerate(platforms):
                platform_data = bgc_df[bgc_df['platform'] == platform]
                fig.add_trace(
                    go.Scatter(
                        x=platform_data[param],
                        y=platform_data['depth'],
                        mode='lines',
                        name=f'Platform {platform}',
                        line=dict(width=2.5, color=SKY_PALETTE[idx % len(SKY_PALETTE)], shape='spline'),
                    )
                )
            _apply_plotly_theme(fig, title=f'{param.title()} vs Depth — Multi-Platform Comparison', height=440)
            fig.update_layout(
                xaxis_title=f'{param.title()} ({bgc_params[param]})',
                yaxis_title='Depth (m)',
                yaxis=dict(autorange="reversed", gridcolor="#eef7ff"),
            )
            st.plotly_chart(fig, width="stretch")

        with st.container(border=True, key="bgc_stats_card"):
            st.markdown(
                """
                <div class="card-header-bar">
                    <h4 class="card-header-title">📈 BGC Statistical Summary</h4>
                    <span class="status-badge status-badge-active">Descriptive Metrics</span>
                </div>
                """,
                unsafe_allow_html=True,
            )
            summary_stats = bgc_df[selected_parameters].describe().round(3)
            st.dataframe(summary_stats, width="stretch")

        if len(selected_parameters) > 1:
            corr_matrix = bgc_df[selected_parameters].corr()
            fig_corr = px.imshow(
                corr_matrix,
                text_auto=".2f",
                aspect="auto",
                title="BGC Parameter Correlation Matrix",
                color_continuous_scale='Blues',
            )
            _apply_plotly_theme(fig_corr, height=440)
            st.plotly_chart(fig_corr, width="stretch")

        st.markdown("### ⏰ Temporal Analysis")
        if 'temporal_data' not in st.session_state:
            dates = pd.date_range('2023-01-01', periods=30, freq='D')
            np.random.seed(456)

            temporal_data = []
            for date in dates:
                for platform in platforms:
                    base_temp = 28.5 + np.sin((date - pd.Timestamp('2023-01-01')).days * 0.1) * 2
                    base_salinity = 35.2 + np.cos((date - pd.Timestamp('2023-01-01')).days * 0.05) * 0.3

                    temporal_data.append({
                        'date': date,
                        'platform': platform,
                        'temperature': base_temp + np.random.normal(0, 0.5),
                        'salinity': base_salinity + np.random.normal(0, 0.1),
                    })

            st.session_state.temporal_data = pd.DataFrame(temporal_data)

        temporal_df = st.session_state.temporal_data

        fig_temporal = make_subplots(
            rows=2,
            cols=1,
            subplot_titles=('Temperature Over Time (°C)', 'Salinity Over Time (PSU)'),
            vertical_spacing=0.14,
        )

        for idx, platform in enumerate(platforms):
            platform_temporal = temporal_df[temporal_df['platform'] == platform]
            line_color = SKY_PALETTE[idx % len(SKY_PALETTE)]

            fig_temporal.add_trace(
                go.Scatter(
                    x=platform_temporal['date'],
                    y=platform_temporal['temperature'],
                    mode='lines+markers',
                    name=f'Platform {platform}',
                    line=dict(width=2.2, color=line_color, shape='spline'),
                    marker=dict(size=5),
                ),
                row=1,
                col=1,
            )
            fig_temporal.add_trace(
                go.Scatter(
                    x=platform_temporal['date'],
                    y=platform_temporal['salinity'],
                    mode='lines+markers',
                    name=f'Platform {platform}',
                    line=dict(width=2.2, color=line_color, shape='spline'),
                    marker=dict(size=5),
                    showlegend=False,
                ),
                row=2,
                col=1,
            )

        _apply_plotly_theme(fig_temporal, title="BGC Parameter Temporal Trends", height=580)
        fig_temporal.update_layout(title_x=0.5)
        fig_temporal.update_xaxes(gridcolor="#eef7ff")
        fig_temporal.update_yaxes(gridcolor="#eef7ff")
        st.plotly_chart(fig_temporal, width="stretch")

    def render_data_visualization(self):
        """Render data visualization with AI insights."""
        _render_section_header(
            "📊 AI-Powered Data Visualization",
            "Interactive temperature, salinity, spatial, and time-series distributions across ARGO floats.",
        )

        data = st.session_state.demo_data
        _render_kpi_strip([
            ("Total Profiles", f"{len(data):,}", f"{data['ocean'].iloc[0]} Basin"),
            ("Mean Temperature", f"{data['temperature'].mean():.2f}°C", f"Std Dev {data['temperature'].std():.2f}°C"),
            ("Mean Salinity", f"{data['salinity'].mean():.2f} PSU", f"Range {data['salinity'].min():.2f}–{data['salinity'].max():.2f}"),
            ("Pressure Span", f"{data['pressure'].min():.1f} – {data['pressure'].max():.1f} dbar", "Upper Layer Coverage"),
        ])

        tab1, tab2, tab3, tab4 = st.tabs([
            "🌡️ Temperature Analysis",
            "🧂 Salinity Analysis",
            "📍 Spatial Distribution",
            "📈 Time Series",
        ])

        with tab1:
            col1, col2 = st.columns(2)

            with col1:
                fig_temp = px.histogram(
                    data,
                    x='temperature',
                    title='Temperature Distribution',
                    color_discrete_sequence=['#0284c7'],
                )
                fig_temp.update_traces(marker_line_color="#ffffff", marker_line_width=1.2, opacity=0.92)
                _apply_plotly_theme(fig_temp)
                st.plotly_chart(fig_temp, width="stretch")

            with col2:
                fig_scatter = px.scatter(
                    data,
                    x='salinity',
                    y='temperature',
                    title='Temperature vs Salinity',
                    color='temperature',
                    color_continuous_scale='Blues',
                )
                fig_scatter.update_traces(marker=dict(size=9, opacity=0.88, line=dict(width=1, color="#ffffff")))
                _apply_plotly_theme(fig_scatter)
                st.plotly_chart(fig_scatter, width="stretch")

            st.markdown(
                f"""
                <div class="insight-card">
                    <h4>📊 AI Temperature Insights</h4>
                    <p>
                        The temperature data shows a distribution centered around <strong>{data['temperature'].mean():.2f}°C</strong>.
                        Its correlation with salinity (<strong>{np.corrcoef(data['temperature'], data['salinity'])[0, 1]:.3f}</strong>)
                        reflects typical Indian Ocean upper-layer dynamics across a
                        <strong>{data['temperature'].max() - data['temperature'].min():.2f}°C</strong> spread.
                    </p>
                </div>
                """,
                unsafe_allow_html=True,
            )

        with tab2:
            col1, col2 = st.columns(2)

            with col1:
                fig_sal = px.box(
                    data,
                    y='salinity',
                    title='Salinity Distribution',
                    color_discrete_sequence=['#0ea5e9'],
                )
                _apply_plotly_theme(fig_sal)
                st.plotly_chart(fig_sal, width="stretch")

            with col2:
                fig_press = px.scatter(
                    data,
                    x='pressure',
                    y='salinity',
                    title='Salinity vs Pressure',
                    color='salinity',
                    color_continuous_scale='Blues',
                )
                fig_press.update_traces(marker=dict(size=9, opacity=0.88, line=dict(width=1, color="#ffffff")))
                _apply_plotly_theme(fig_press)
                st.plotly_chart(fig_press, width="stretch")

        with tab3:
            fig_map = px.scatter_map(
                data,
                lat='latitude',
                lon='longitude',
                color='temperature',
                size='salinity',
                hover_data=['platform_number', 'temperature', 'salinity'],
                title='ARGO Float Locations',
                map_style='open-street-map',
                color_continuous_scale='Blues',
            )
            fig_map.update_layout(
                map=dict(
                    center=dict(lat=data['latitude'].mean(), lon=data['longitude'].mean()),
                    zoom=5,
                )
            )
            _apply_plotly_theme(fig_map, height=520)
            st.plotly_chart(fig_map, width="stretch")

        with tab4:
            data_sorted = data.sort_values('date')
            fig_time = px.line(
                data_sorted,
                x='date',
                y='temperature',
                title='Temperature Over Time',
                color_discrete_sequence=['#0284c7'],
            )
            fig_time.update_traces(
                line=dict(width=2.6, shape='spline'),
                fill='tozeroy',
                fillcolor='rgba(14, 165, 233, 0.12)',
            )
            _apply_plotly_theme(fig_time)
            st.plotly_chart(fig_time, width="stretch")

        with st.container(border=True, key="viz_table_card"):
            st.markdown(
                """
                <div class="card-header-bar">
                    <h4 class="card-header-title">📋 ARGO Profile Telemetry Table</h4>
                    <span class="status-badge status-badge-active">50 Observations</span>
                </div>
                """,
                unsafe_allow_html=True,
            )
            st.dataframe(
                data[['platform_number', 'date', 'latitude', 'longitude', 'temperature', 'salinity', 'pressure', 'data_center']],
                width="stretch",
                hide_index=True,
                column_config={
                    "platform_number": st.column_config.TextColumn("Platform"),
                    "date": st.column_config.DateColumn("Date"),
                    "latitude": st.column_config.NumberColumn("Lat (°N)", format="%.2f"),
                    "longitude": st.column_config.NumberColumn("Lon (°E)", format="%.2f"),
                    "temperature": st.column_config.NumberColumn("Temp (°C)", format="%.2f"),
                    "salinity": st.column_config.NumberColumn("Salinity (PSU)", format="%.2f"),
                    "pressure": st.column_config.NumberColumn("Pressure (dbar)", format="%.1f"),
                    "data_center": st.column_config.TextColumn("Center"),
                },
            )

    def render_settings(self):
        """Render AI configuration and provider settings."""
        _render_section_header(
            "⚙️ AI Configuration",
            "Inspect active ocean agents, provider mode, and optional external LLM credentials.",
        )

        _render_kpi_strip([
            ("Active Agents", "2 Live • 2 Demo", "Multi-Agent Orchestration"),
            ("Database Mode", "Connected" if self.db_available else "Demo Fallback", "PostgreSQL Optional"),
            ("Telemetry Cache", f"{len(st.session_state.demo_data)} Rows", "In-Memory Session"),
            ("Visual Theme", "Sky-Blue & White", "Responsive Light System"),
        ])

        col1, col2 = st.columns(2)
        with col1:
            st.markdown(
                """
                <div class="sky-card">
                    <h4 style="margin-top:0;color:#0c4a6e;">🤖 Available AI Agents</h4>
                    <div style="display:flex;flex-direction:column;gap:0.65rem;margin-top:0.85rem;">
                        <div style="display:flex;justify-content:space-between;align-items:center;">
                            <span>📊 Ocean Data Analyst</span>
                            <span class="status-badge status-badge-active">● Active</span>
                        </div>
                        <div style="display:flex;justify-content:space-between;align-items:center;">
                            <span>💬 Query Assistant</span>
                            <span class="status-badge status-badge-active">● Active</span>
                        </div>
                        <div style="display:flex;justify-content:space-between;align-items:center;">
                            <span>🌊 Ocean Forecaster</span>
                            <span class="status-badge status-badge-demo">● Demo Mode</span>
                        </div>
                        <div style="display:flex;justify-content:space-between;align-items:center;">
                            <span>🌍 Climate Analyzer</span>
                            <span class="status-badge status-badge-demo">● Demo Mode</span>
                        </div>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

        with col2:
            st.markdown(
                """
                <div class="sky-card">
                    <h4 style="margin-top:0;color:#0c4a6e;">🔧 AI Provider Status</h4>
                    <p style="color:#475569;line-height:1.6;">
                        Running in <strong>Standalone Demo Mode</strong> — no external API keys required.
                        To enable live external LLM inference, add any provider key to <code>config.env</code>:
                    </p>
                </div>
                """,
                unsafe_allow_html=True,
            )
            st.code(
                """OPENAI_API_KEY=your_openai_key
ANTHROPIC_API_KEY=your_anthropic_key
GOOGLE_AI_API_KEY=your_google_key""",
                language="bash",
            )

        with st.container(border=True, key="settings_env_card"):
            st.markdown(
                """
                <div class="card-header-bar">
                    <h4 class="card-header-title">🖥️ Environment Diagnostics</h4>
                    <span class="status-badge status-badge-available">Runtime Info</span>
                </div>
                """,
                unsafe_allow_html=True,
            )
            env_df = pd.DataFrame([
                {"Component": "Python Runtime", "Setting": sys.version.split()[0], "Status": "Active"},
                {"Component": "Streamlit Framework", "Setting": st.__version__, "Status": "Active"},
                {"Component": "PostgreSQL Database", "Setting": "Connected" if self.db_available else "Offline (Demo Mode)", "Status": "Live" if self.db_available else "Fallback"},
                {"Component": "Design System", "Setting": "Sky-Blue & White", "Status": "Consistent"},
            ])
            st.dataframe(env_df, width="stretch", hide_index=True)

    def render_motion_runtime(self, active_page: str) -> None:
        """Attach lightweight scroll-triggered reveals and smooth page transitions."""
        safe_page = html.escape(active_page)
        st.html(
            f"""
            <div data-argo-page="{safe_page}" style="display:none;"></div>
            <script>
                (() => {{
                    const reduced = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
                    if (reduced) return;

                    // Subtle page-switch entrance on main workspace
                    const main = document.querySelector('[data-testid="stMainBlockContainer"]');
                    if (main && window.__argoLastPage !== "{safe_page}") {{
                        window.__argoLastPage = "{safe_page}";
                        main.animate(
                            [
                                {{ opacity: 0.72, transform: 'translate3d(0, 10px, 0)' }},
                                {{ opacity: 1, transform: 'translate3d(0, 0, 0)' }}
                            ],
                            {{ duration: 380, easing: 'cubic-bezier(0.22, 1, 0.36, 1)', fill: 'both' }}
                        );
                    }}

                    // Scroll-triggered reveals for below-the-fold cards & sections
                    const selector = '.kpi-card, .feature-card, .agent-card, .pipeline-step, .sky-card, .section-header, .insight-card, .st-key-hero_shell > [data-testid="stVerticalBlock"], .st-key-chat_composer_card > [data-testid="stVerticalBlock"], .st-key-geo_map_card > [data-testid="stVerticalBlock"], .st-key-geo_profile_card > [data-testid="stVerticalBlock"], .st-key-bgc_stats_card > [data-testid="stVerticalBlock"], .st-key-viz_table_card > [data-testid="stVerticalBlock"], .st-key-settings_env_card > [data-testid="stVerticalBlock"], [data-testid="stPlotlyChart"]';
                    const targets = Array.from(document.querySelectorAll(selector));
                    const viewportCutoff = window.innerHeight * 0.94;

                    if (!('IntersectionObserver' in window)) return;

                    const observer = new IntersectionObserver((entries, obs) => {{
                        entries.forEach((entry) => {{
                            if (entry.isIntersecting) {{
                                const el = entry.target;
                                el.classList.add('argo-reveal-visible');
                                el.classList.remove('argo-reveal-pending');
                                obs.unobserve(el);
                            }}
                        }});
                    }}, {{ threshold: 0.08, rootMargin: '0px 0px -28px 0px' }});

                    targets.forEach((el, idx) => {{
                        if (el.dataset.argoObserved) return;
                        el.dataset.argoObserved = '1';
                        const rect = el.getBoundingClientRect();
                        if (rect.top > viewportCutoff) {{
                            el.classList.add('argo-reveal-pending');
                            el.style.transitionDelay = ((idx % 4) * 65) + 'ms';
                            observer.observe(el);
                        }}
                    }});
                }})();
            </script>
            """,
            unsafe_allow_javascript=True,
        )

    def run(self):
        """Run the redesigned ARGO AI dashboard."""
        self.render_opening_experience()

        with st.sidebar:
            st.markdown(
                """
                <div class="sidebar-brand">
                    <div class="sidebar-brand-title">🌊 ARGO AI System</div>
                    <div class="sidebar-brand-sub">Sky-Blue Ocean Intelligence</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

            st.markdown('<div class="sidebar-section-label">Navigation</div>', unsafe_allow_html=True)
            page = st.selectbox(
                "Choose Feature",
                [
                    "🏠 AI Dashboard",
                    "💬 AI Chat",
                    "📊 Data Visualization",
                    "🗺️ Geospatial Explorer",
                    "🔬 BGC Comparisons",
                    "⚙️ Settings",
                ],
                key="ai_page_selector",
                label_visibility="collapsed",
            )

            st.markdown("---")
            st.markdown('<div class="sidebar-section-label">System Status</div>', unsafe_allow_html=True)
            st.success("✅ AI Agents Active")
            st.info(f"📊 {len(st.session_state.demo_data)} ARGO Profiles")
            st.metric("Response Time", "0.5s", "0.1s")

            st.markdown("---")
            st.markdown('<div class="sidebar-section-label">Quick Actions</div>', unsafe_allow_html=True)
            if st.button("🧠 Analyze Ocean Trends"):
                st.session_state.quick_action = "analyze_trends"

            if st.button("🔮 Generate Forecast"):
                st.session_state.quick_action = "generate_forecast"

            if st.button("💡 Get Insights"):
                st.session_state.quick_action = "get_insights"

            if st.button("🌊 Replay Intro"):
                st.session_state.intro_played = False
                st.rerun()

        self.render_top_navbar(page)

        if page == "🏠 AI Dashboard":
            self.render_ai_dashboard()
        elif page == "💬 AI Chat":
            self.render_ai_chat_interface()
        elif page == "📊 Data Visualization":
            self.render_data_visualization()
        elif page == "🗺️ Geospatial Explorer":
            self.render_geospatial_explorer()
        elif page == "🔬 BGC Comparisons":
            self.render_bgc_comparisons()
        elif page == "⚙️ Settings":
            self.render_settings()

        self.render_motion_runtime(page)


if __name__ == "__main__":
    dashboard = SimpleAIDashboard()
    dashboard.run()
