"""
app.py
Smart Green ENSIT — Main entry point

Run: streamlit run app.py

Install all deps:
    pip install streamlit plotly pandas numpy scikit-learn \
                openpyxl sqlalchemy reportlab streamlit-authenticator
"""

import streamlit as st

st.set_page_config(
    page_title="Smart Green ENSIT",
    page_icon="🌿",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Minimal auth without streamlit-authenticator ─────────────
# (If you have streamlit-authenticator installed, swap this block
#  with the full authenticator setup from the stack doc.)

USERS = {
    "admin":  {"password": "admin123",  "name": "Administrateur", "role": "admin"},
    "viewer": {"password": "viewer123", "name": "Visiteur",        "role": "viewer"},
    "jury":   {"password": "jury2024",  "name": "Jury Hackathon",  "role": "admin"},
}

# ── Custom CSS (login page) ───────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@300;400;700&family=Space+Mono&display=swap');

[data-testid="stAppViewContainer"] {
    background: linear-gradient(135deg, #0a1a0f 0%, #0d2818 100%);
}
[data-testid="stSidebar"] { background: #0a1a0f !important; }

.login-card {
    background: #0f2318;
    border: 1px solid #1e4030;
    border-radius: 16px;
    padding: 2.5rem 2rem;
    max-width: 420px;
    margin: 4rem auto;
    box-shadow: 0 8px 40px rgba(0,0,0,0.4);
}
.login-logo {
    font-family: 'Space Mono', monospace;
    font-size: 0.65rem;
    letter-spacing: 0.2em;
    color: #2dce6c;
    text-align: center;
    margin-bottom: 0.5rem;
}
.login-title {
    font-family: 'DM Sans', sans-serif;
    font-size: 1.8rem;
    font-weight: 700;
    color: #e8f5ed;
    text-align: center;
    margin-bottom: 0.3rem;
}
.login-sub {
    font-family: 'DM Sans', sans-serif;
    font-size: 0.85rem;
    color: #7aab8f;
    text-align: center;
    margin-bottom: 2rem;
}
</style>
""", unsafe_allow_html=True)

# ── Session state init ────────────────────────────────────────
if "authenticated" not in st.session_state:
    st.session_state.authenticated = False
    st.session_state.username = ""
    st.session_state.user_role = ""
    st.session_state.user_name = ""

# ── Login flow ────────────────────────────────────────────────
if not st.session_state.authenticated:

    st.markdown('<div class="login-card">', unsafe_allow_html=True)
    st.markdown('<div class="login-logo">HACKATHON 2024</div>', unsafe_allow_html=True)
    st.markdown('<div class="login-title">🌿 Smart Green ENSIT</div>', unsafe_allow_html=True)
    st.markdown('<div class="login-sub">Plateforme de Bilan Carbone Campus</div>', unsafe_allow_html=True)

    username = st.text_input("Identifiant", placeholder="admin / viewer / jury")
    password = st.text_input("Mot de passe", type="password", placeholder="••••••••")

    if st.button("Se connecter →", type="primary", use_container_width=True):
        user = USERS.get(username)
        if user and user["password"] == password:
            st.session_state.authenticated = True
            st.session_state.username  = username
            st.session_state.user_role = user["role"]
            st.session_state.user_name = user["name"]
            st.rerun()
        else:
            st.error("Identifiant ou mot de passe incorrect.")

    st.markdown("</div>", unsafe_allow_html=True)

    st.markdown("""
    <div style="text-align:center;margin-top:2rem;
                font-family:'Space Mono',monospace;font-size:0.6rem;color:#3d6b52;">
      Démo: admin/admin123 · viewer/viewer123 · jury/jury2024
    </div>
    """, unsafe_allow_html=True)

    st.stop()

# ── Authenticated: show sidebar nav + welcome ─────────────────
with st.sidebar:
    st.markdown(f"### 🌿 Smart Green ENSIT")
    st.caption(f"Connecté: **{st.session_state.user_name}**")
    st.caption(f"Rôle: `{st.session_state.user_role}`")
    st.divider()
    st.markdown("**Navigation**")
    st.page_link("pages/1_Dashboard.py",      label="📊 Tableau de bord",  icon="📊")
    st.page_link("pages/2_Data_Entry.py",     label="✏️ Saisie des données", icon="✏️")
    st.page_link("pages/3_AI_Simulation.py",  label="🤖 Simulation IA",    icon="🤖")
    st.page_link("pages/4_Export.py",         label="📥 Export & Rapports", icon="📥")
    st.divider()
    if st.button("🔓 Déconnexion", use_container_width=True):
        st.session_state.authenticated = False
        st.rerun()

# ── Landing page (shown at app.py root) ──────────────────────
st.markdown(f"""
<div style="text-align:center;padding:3rem 0 1rem;">
  <div style="font-family:'Space Mono',monospace;font-size:0.65rem;
              letter-spacing:0.2em;color:#2dce6c;margin-bottom:0.5rem;">
    BIENVENUE, {st.session_state.user_name.upper()}
  </div>
  <h1 style="font-family:'DM Sans',sans-serif;font-size:2.8rem;
             font-weight:700;color:#e8f5ed;margin:0;">
    🌿 Smart Green ENSIT
  </h1>
  <p style="font-family:'DM Sans',sans-serif;color:#7aab8f;
            font-size:1.1rem;margin-top:0.75rem;">
    Plateforme intelligente de gestion du Bilan Carbone Campus
  </p>
</div>
""", unsafe_allow_html=True)

col1, col2, col3, col4 = st.columns(4)

def nav_card(col, icon, title, desc, page, colour):
    col.markdown(f"""
    <a href="{page}" style="text-decoration:none;">
      <div style="background:#0f2318;border:1px solid #1e4030;border-radius:12px;
                  padding:1.5rem;text-align:center;cursor:pointer;
                  border-top:3px solid {colour};transition:all 0.2s;">
        <div style="font-size:2rem;margin-bottom:0.5rem;">{icon}</div>
        <div style="font-family:'DM Sans',sans-serif;font-weight:700;
                    color:#e8f5ed;font-size:1rem;margin-bottom:0.3rem;">{title}</div>
        <div style="font-family:'DM Sans',sans-serif;color:#7aab8f;font-size:0.8rem;">
          {desc}
        </div>
      </div>
    </a>
    """, unsafe_allow_html=True)

nav_card(col1, "📊", "Tableau de bord",   "KPIs · Scopes · Tendances",     "/Dashboard",     "#2dce6c")
nav_card(col2, "✏️", "Saisie des données", "Import CSV/Excel · Formulaires", "/Data_Entry",    "#ffa726")
nav_card(col3, "🤖", "Simulation IA",      "ARIMA · LSTM · Scénarios",       "/AI_Simulation", "#42a5f5")
nav_card(col4, "📥", "Export & Rapports",  "PDF officiel · Excel",           "/Export",        "#ef5350")

st.markdown("""
<div style="text-align:center;margin-top:3rem;
            font-family:'Space Mono',monospace;font-size:0.6rem;color:#3d6b52;">
  GHG Protocol · ADEME Base Carbone · Facteur STEG 0.493 kgCO₂e/kWh · Smart Green ENSIT 2024
</div>
""", unsafe_allow_html=True)