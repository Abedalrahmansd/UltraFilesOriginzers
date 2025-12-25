# web_ui.py
"""
UltraFileOrganizer Pro — Web UI (Streamlit)
Run: streamlit run web_ui.py
"""
import streamlit as st
import os
import sys
import json
import time
import hashlib
from pathlib import Path
from typing import List, Dict, Optional
import plotly.express as px
import plotly.graph_objects as go
import pandas as pd

# Add current dir to path to import core
sys.path.append(str(Path(__file__).parent))

from ultra_organizer_v4 import (
    FileAnalyzer, OrganizationEngine, OrganizationStrategy,
    Config, Utils, FileInfo, OrganizationReport, SemanticEngine, FIMDatabase
)

# =============== SESSION STATE INIT ===============
if 'analyzer' not in st.session_state:
    st.session_state.analyzer = FileAnalyzer()
if 'engine' not in st.session_state:
    st.session_state.engine = OrganizationEngine(OrganizationStrategy.SMART)
if 'scanned_files' not in st.session_state:
    st.session_state.scanned_files = []
if 'current_dir' not in st.session_state:
    st.session_state.current_dir = str(Path.home())
if 'report' not in st.session_state:
    st.session_state.report = None

# =============== PAGE CONFIG ===============
st.set_page_config(
    page_title="🚀 UltraFileOrganizer Pro",
    page_icon="📂",
    layout="wide",
    initial_sidebar_state="expanded"
)

# =============== SIDEBAR ===============
st.sidebar.image("https://emojipedia-us.s3.dualstack.us-west-1.amazonaws.com/thumbs/240/apple/325/folder_1f4c1.png", width=60)
st.sidebar.title("📁 UltraFileOrganizer Pro")
st.sidebar.markdown("---")

# Directory input
st.session_state.current_dir = st.sidebar.text_input(
    "📁 Target Directory",
    value=st.session_state.current_dir,
    help="Enter path to organize (e.g., C:\\Users\\You\\Downloads)"
)

# Strategy selector
strategy_map = {
    "📁 By Type": OrganizationStrategy.BY_TYPE,
    "📅 By Date": OrganizationStrategy.BY_DATE,
    "📏 By Size": OrganizationStrategy.BY_SIZE,
    "🧠 Smart": OrganizationStrategy.SMART,
    "✨ v4 Semantic": OrganizationStrategy.V4_SEMANTIC,
}
selected_strategy_name = st.sidebar.selectbox("🎯 Strategy", list(strategy_map.keys()))
selected_strategy = strategy_map[selected_strategy_name]

recursive = st.sidebar.checkbox("🔁 Recursive", value=False)
dry_run = st.sidebar.checkbox("🧪 Dry Run", value=True)

st.sidebar.markdown("---")
st.sidebar.info("""
💡 **Pro Tips**
- Always try **Dry Run** first
- Use **v4 Semantic** for AI-powered magic
- FIM detects file tampering in real-time
""")

# =============== MAIN PAGE ===============
st.title("🚀 UltraFileOrganizer Pro — Ultimate Edition")
st.markdown("### *The world’s first locally-run, semantic, self-protecting file intelligence platform*")

tab1, tab2, tab3, tab4 = st.tabs(["🔍 Scan", "🧠 v4 Intelligence", "🛡️ FIM", "📊 Analytics"])

# =============== TAB 1: SCAN & ORGANIZE ===============
with tab1:
    col1, col2, col3 = st.columns([2, 1, 1])
    
    with col1:
        if st.button("🔍 Scan Directory", type="primary", use_container_width=True):
            if not os.path.isdir(st.session_state.current_dir):
                st.error(f"❌ Directory not found: `{st.session_state.current_dir}`")
            else:
                with st.spinner(f"Scanning {st.session_state.current_dir}..."):
                    start = time.time()
                    files = st.session_state.analyzer.scan_directory(
                        st.session_state.current_dir, recursive=recursive
                    )
                    st.session_state.scanned_files = files
                    duration = time.time() - start
                
                st.success(f"✅ Scanned {len(files)} files in {duration:.1f}s")
        
        if st.session_state.scanned_files:
            st.subheader("📁 Files Found")
            df = pd.DataFrame([
                {
                    "Name": f.name,
                    "Size": Utils.format_size(f.size),
                    "Type": f.category,
                    "Modified": Utils.format_date(f.modified),
                    "Path": f.path
                }
                for f in st.session_state.scanned_files
            ])
            st.dataframe(df, use_container_width=True, height=300)
    
    with col2:
        st.metric("📁 Files", len(st.session_state.scanned_files))
        if st.session_state.scanned_files:
            total_size = sum(f.size for f in st.session_state.scanned_files)
            st.metric("💾 Total Size", Utils.format_size(total_size))
    
    with col3:
        if st.button("🔄 Find Duplicates", use_container_width=True):
            if st.session_state.scanned_files:
                with st.spinner("Finding duplicates..."):
                    dups = st.session_state.analyzer.find_duplicates(st.session_state.scanned_files)
                    st.session_state.duplicates = dups
                st.info(f"Found {len(dups)} duplicate sets")
            else:
                st.warning("Scan first!")
    
    st.markdown("---")
    if st.button("🚀 Organize Now!", type="primary", use_container_width=True, disabled=not st.session_state.scanned_files):
        with st.spinner(f"Organizing with **{selected_strategy_name}** strategy..."):
            engine = OrganizationEngine(selected_strategy)
            report = engine.organize(st.session_state.current_dir, recursive=recursive, dry_run=dry_run)
            st.session_state.report = report
        
        if dry_run:
            st.info("🧪 **Dry Run Complete** — no files were moved")
        else:
            st.success("✅ Organization complete!")
        
        # Show report
        report = st.session_state.report
        if report:
            cols = st.columns(4)
            cols[0].metric("Files", report.total_files)
            cols[1].metric("Moved", report.files_moved, delta="✅")
            cols[2].metric("Skipped", report.files_skipped, delta="⚠️")
            cols[3].metric("Duplicates", report.duplicates_found, delta="🔁")

# =============== TAB 2: v4 INTELLIGENCE ===============
with tab2:
    st.subheader("🧠 v4 Semantic Intelligence")
    st.caption("Local AI — no data leaves your machine")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("### 🏷️ Auto-Tag Files")
        if st.button("🏷️ Generate Semantic Tags", use_container_width=True):
            if st.session_state.scanned_files:
                with st.spinner("Generating tags..."):
                    engine = SemanticEngine()
                    tags_by_file = []
                    for f in st.session_state.scanned_files:
                        tags = engine.auto_tag(f)
                        tags_by_file.append((f.name, ", ".join(f"#{t}" for t in tags)))
                    df_tags = pd.DataFrame(tags_by_file, columns=["File", "Tags"])
                    st.dataframe(df_tags, use_container_width=True)
            else:
                st.warning("Scan files first!")
    
    with col2:
        st.markdown("### 🔍 Semantic Search")
        query = st.text_input("Enter search query", placeholder="e.g., Q4 budget spreadsheet")
        if st.button("🔍 Search Semantically", use_container_width=True) and query:
            if st.session_state.scanned_files:
                with st.spinner("Searching by meaning..."):
                    engine = SemanticEngine()
                    if engine.model:
                        q_emb = engine.model.encode([query])
                        results = []
                        for f in st.session_state.scanned_files:
                            if f.embedding is None:
                                f.embedding = engine.embed_file(f)
                            if f.embedding:
                                import numpy as np
                                sim = np.dot(q_emb[0], f.embedding) / (np.linalg.norm(q_emb[0]) * np.linalg.norm(f.embedding))
                                if sim > 0.3:
                                    results.append((sim, f))
                        results.sort(key=lambda x: x[0], reverse=True)
                        if results:
                            df_res = pd.DataFrame([
                                {"Similarity": f"{s:.2f}", "File": f.name, "Type": f.category}
                                for s, f in results[:10]
                            ])
                            st.dataframe(df_res, use_container_width=True)
                        else:
                            st.info("No relevant files found.")
            else:
                st.warning("Scan files first!")

# =============== TAB 3: FIM ===============
with tab3:
    st.subheader("🛡️ File Integrity Monitoring (FIM)")
    st.caption("Track every change. Detect tampering. Roll back instantly.")
    
    fim_db = FIMDatabase()
    existing_paths = fim_db.get_all_paths()
    
    col1, col2 = st.columns(2)
    with col1:
        st.metric("🛡️ Monitored Files", len(existing_paths))
    
    with col2:
        if st.button("🆕 Build Baseline", use_container_width=True):
            if st.session_state.scanned_files:
                with st.spinner("Building FIM baseline..."):
                    for f in st.session_state.scanned_files:
                        if f.hash:
                            fim_db.save_hash(f.path, f.hash, f.size, f.modified)
                st.success("✅ FIM baseline updated!")
            else:
                st.warning("Scan files first!")

    st.markdown("---")
    st.markdown("### 📜 Recent Events")
    try:
        with sqlite3.connect(fim_db.db_path) as conn:
            df_events = pd.read_sql_query("SELECT * FROM events ORDER BY timestamp DESC LIMIT 20", conn)
            if not df_events.empty:
                df_events['timestamp'] = pd.to_datetime(df_events['timestamp'], unit='s')
                st.dataframe(df_events[['timestamp', 'event_type', 'path']], use_container_width=True)
            else:
                st.info("No FIM events yet.")
    except:
        st.info("Run baseline first to enable FIM logging.")

# =============== TAB 4: ANALYTICS ===============
with tab4:
    st.subheader("📊 Advanced Analytics")
    
    if st.session_state.scanned_files:
        # Category pie
        cats = [f.category for f in st.session_state.scanned_files]
        cat_counts = pd.Series(cats).value_counts()
        fig1 = px.pie(
            values=cat_counts.values,
            names=cat_counts.index,
            title="📁 Files by Type",
            color_discrete_sequence=px.colors.qualitative.Bold
        )
        st.plotly_chart(fig1, use_container_width=True)
        
        # Size distribution
        sizes = [f.size for f in st.session_state.scanned_files]
        fig2 = px.histogram(
            x=sizes,
            log_x=True,
            nbins=50,
            title="📏 File Size Distribution (log scale)",
            labels={"x": "File Size (bytes)", "y": "Count"}
        )
        st.plotly_chart(fig2, use_container_width=True)
        
        # Timeline
        dates = [f.modified for f in st.session_state.scanned_files]
        fig3 = px.histogram(
            x=dates,
            nbins=30,
            title="📅 File Modification Timeline",
            labels={"x": "Date", "y": "Files Modified"}
        )
        st.plotly_chart(fig3, use_container_width=True)
    else:
        st.info("Scan a directory to see analytics.")

# =============== FOOTER ===============
st.markdown("---")
st.caption("⚡ UltraFileOrganizer Pro v4 — **Your files. Understood. Protected. Organized.** | All AI runs locally.")
