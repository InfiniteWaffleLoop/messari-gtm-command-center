import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px

# ---------- Page setup ----------
st.set_page_config(page_title="Messari GTM Command Center", layout="wide")
PRIMARY_BG = "#0B0C10"
TEAL = "#00E0BE"       # Activation
BLUE = "#5DB7FF"       # Adoption
GOLD = "#C9A86A"       # Revenue
TEXT = "#E6E6E6"
MUTED = "#9EA3A8"

st.markdown(f"""
<style>
    .stApp {{ background-color: {PRIMARY_BG}; color: {TEXT}; }}
    .block-container {{ padding-top: 1rem; padding-bottom: 2rem; }}
    h1, h2, h3, h4 {{ color: {TEXT}; }}
    .metric-label {{ color: {MUTED}; }}
</style>
""", unsafe_allow_html=True)

st.title("Messari GTM Command Center")
st.caption("A live view of how marketing drives activation, adoption, pipeline, and revenue.")

# ---------- Sidebar: campaign presets and levers ----------
st.sidebar.header("Campaign Preset")
preset = st.sidebar.selectbox("Choose a preset", ["Enterprise ROI Series", "Developer Launchpad"])

def preset_vals(name):
    if name == "Enterprise ROI Series":
        return dict(
            mql=180, mql2sql=0.28, sql2opp=0.35, win=0.30, cycle=4, asp=80000,
            act=0.62, adp=0.58
        )
    else:  # Developer Launchpad
        return dict(
            mql=220, mql2sql=0.25, sql2opp=0.32, win=0.26, cycle=3, asp=65000,
            act=0.65, adp=0.60
        )

pv = preset_vals(preset)

st.sidebar.header("Levers")
mql = st.sidebar.number_input("Monthly MQLs", min_value=0, value=pv["mql"], step=10)
mql2sql = st.sidebar.slider("MQL → SQL", 0.05, 0.60, float(pv["mql2sql"]), 0.01)
sql2opp = st.sidebar.slider("SQL → Opportunity", 0.05, 0.60, float(pv["sql2opp"]), 0.01)
winrate = st.sidebar.slider("Opportunity Win Rate", 0.05, 0.60, float(pv["win"]), 0.01)
cycle = st.sidebar.slider("Sales Cycle (months)", 1, 12, int(pv["cycle"]), 1)
asp = st.sidebar.number_input("Average ARR per Deal", min_value=10000, value=int(pv["asp"]), step=5000)

st.sidebar.header("Adoption Targets")
activation_rate = st.sidebar.slider("Activation Rate target", 0.10, 0.95, float(pv["act"]), 0.01)
adoption_rate = st.sidebar.slider("Adoption Rate target", 0.10, 0.95, float(pv["adp"]), 0.01)

# ---------- Simulation over 12 months ----------
months = ["Nov","Dec","Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct"]
n = len(months)

monthly_mqls = np.full(n, int(mql))
sqls = (monthly_mqls * mql2sql).astype(int)
opps = (sqls * sql2opp).astype(int)
wins = (opps * winrate).astype(int)

# apply sales cycle lag: wins close 'cycle' months after created
closed = np.zeros(n, dtype=int)
for i, w in enumerate(wins):
    j = i + cycle - 1
    if j < n:
        closed[j] += w

arr_closed = closed * asp
cum_arr = np.cumsum(arr_closed)

# simple adoption curves (for the line chart, purely illustrative)
act_curve = np.linspace(max(0.3, activation_rate-0.25), activation_rate, n)
adp_curve = np.linspace(max(0.2, adoption_rate-0.25), adoption_rate, n)
rev_curve = (cum_arr / max(1, cum_arr.max()))  # normalize 0..1 for plotting together

# ---------- KPI header ----------
k1, k2, k3, k4 = st.columns(4)
k1.metric("Activation Rate", f"{int(activation_rate*100)}%", f"{int((activation_rate - 0.5)*100)}% vs baseline")
k2.metric("Adoption Rate", f"{int(adoption_rate*100)}%", f"{int((adoption_rate - 0.45)*100)}% vs baseline")
k3.metric("Pipeline Influenced", f"${int(opps.sum()*asp*0.6):,}", "est.")
k4.metric("Marketing-Attributed ARR", f"${int(cum_arr[-1]*0.6):,}", "year-to-date")

st.markdown("---")

# ---------- Line chart: Activation, Adoption, Revenue index ----------
df_lines = pd.DataFrame({
    "Month": months,
    "Activation": act_curve,
    "Adoption": adp_curve,
    "Revenue Index": rev_curve
})
fig_lines = px.line(
    df_lines, x="Month", y=["Activation","Adoption","Revenue Index"],
    markers=True,
    color_discrete_map={"Activation": TEAL, "Adoption": BLUE, "Revenue Index": GOLD},
    title="Growth Over Time: Activation, Adoption, Revenue"
)
fig_lines.update_layout(plot_bgcolor=PRIMARY_BG, paper_bgcolor=PRIMARY_BG, font_color=TEXT)
st.plotly_chart(fig_lines, use_container_width=True)

# ---------- Funnel and ARR by month ----------
left, right = st.columns(2)

with left:
    df_funnel = pd.DataFrame({
        "Stage": ["MQLs","SQLs","Opportunities","Wins (closing)"],
        "Count": [monthly_mqls.sum(), sqls.sum(), opps.sum(), closed.sum()]
    })
    fig_bar = px.bar(df_funnel, x="Stage", y="Count", title="Funnel Totals (12 months)")
    fig_bar.update_traces(marker_color=[MUTED, TEAL, BLUE, GOLD])
    fig_bar.update_layout(plot_bgcolor=PRIMARY_BG, paper_bgcolor=PRIMARY_BG, font_color=TEXT)
    st.plotly_chart(fig_bar, use_container_width=True)

with right:
    df_arr = pd.DataFrame({"Month": months, "ARR Closed": arr_closed, "Cumulative ARR": cum_arr})
    fig_arr = px.bar(df_arr, x="Month", y="ARR Closed", title="ARR Closed per Month")
    fig_arr.update_traces(marker_color=GOLD)
    fig_arr.update_layout(plot_bgcolor=PRIMARY_BG, paper_bgcolor=PRIMARY_BG, font_color=TEXT)
    st.plotly_chart(fig_arr, use_container_width=True)

st.markdown("### Campaign Snapshot")
if preset == "Enterprise ROI Series":
    st.success("Enterprise ROI Series: stronger SQL quality and higher win rates through ROI proof and ABM focus.")
else:
    st.info("Developer Launchpad: faster activation and deeper adoption through docs, tutorials, and community builds.")

st.caption("All figures are simulated for demo purposes. Use the levers to see how precision and enablement change outcomes.")