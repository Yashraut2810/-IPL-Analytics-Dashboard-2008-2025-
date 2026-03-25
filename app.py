import streamlit as st
import pandas as pd

# ---------------- PAGE CONFIG ----------------
st.set_page_config(page_title="IPL Dashboard", layout="wide")

# ---------------- TITLE ----------------
st.title("🏏 IPL Analytics Dashboard")

# ---------------- LOAD DATA ----------------
@st.cache_data
def load_data():
    try:
        df = pd.read_csv(r"C:\Users\Dell\Desktop\IPL_AI\IPL.csv", low_memory=False)
        return df
    except Exception as e:
        st.error(f"Error loading file: {e}")
        return None

df = load_data()

if df is None:
    st.stop()

# ---------------- DATA CLEANING ----------------
for col in ['runs_batter', 'runs_extras', 'runs_total', 'over', 'ball']:
    if col in df.columns:
        df[col] = pd.to_numeric(df[col], errors='coerce')

# Phase
if 'phase' not in df.columns:
    def get_phase(over):
        if over <= 6:
            return "Powerplay"
        elif over <= 15:
            return "Middle"
        else:
            return "Death"
    df['phase'] = df['over'].apply(get_phase)

# Boundary
df['is_boundary'] = df['runs_batter'].apply(lambda x: 1 if x in [4,6] else 0)

# Wicket
df['is_wicket'] = df['bowler_wicket'] if 'bowler_wicket' in df.columns else 0

# Valid ball
if 'valid_ball' not in df.columns:
    df['valid_ball'] = 1

# ---------------- SIDEBAR ----------------
st.sidebar.header("Filters")

season = st.sidebar.selectbox(
    "Select Season",
    sorted(df['season'].dropna().unique())
)

team = st.sidebar.selectbox(
    "Select Batting Team",
    sorted(df['batting_team'].dropna().unique())
)

filtered_df = df[
    (df['season'] == season) &
    (df['batting_team'] == team)
]

# ---------------- KPIs ----------------
st.subheader("📊 Key Stats")

col1, col2, col3 = st.columns(3)

col1.metric("Total Runs", int(filtered_df['runs_batter'].sum()))
col2.metric("Total Wickets", int(filtered_df['is_wicket'].sum()))
col3.metric("Boundaries", int(filtered_df['is_boundary'].sum()))

# ---------------- AWARDS ----------------
st.subheader("🏆 Season Awards")

col1, col2 = st.columns(2)

orange_cap = (
    filtered_df.groupby('batter')['runs_batter']
    .sum()
    .sort_values(ascending=False)
    .head(1)
)

purple_cap = (
    filtered_df.groupby('bowler')['is_wicket']
    .sum()
    .sort_values(ascending=False)
    .head(1)
)

col1.metric("🟠 Orange Cap", orange_cap.index[0] if not orange_cap.empty else "N/A")
col2.metric("🟣 Purple Cap", purple_cap.index[0] if not purple_cap.empty else "N/A")

# ---------------- TOP BATSMEN ----------------
st.subheader("🏏 Top Batsmen")

top_players = (
    filtered_df.groupby('batter')['runs_batter']
    .sum()
    .sort_values(ascending=False)
    .head(10)
)

st.bar_chart(top_players)

# ---------------- TOP BOWLERS ----------------
st.subheader("🎯 Top Bowlers")

top_bowlers = (
    filtered_df.groupby('bowler')['is_wicket']
    .sum()
    .sort_values(ascending=False)
    .head(10)
)

st.bar_chart(top_bowlers)

# ---------------- PHASE ----------------
st.subheader("🔥 Runs by Phase")

phase_runs = filtered_df.groupby('phase')['runs_batter'].sum()
st.bar_chart(phase_runs)

# ---------------- STRIKE RATE ----------------
st.subheader("⚡ Strike Rate Leaders")

player_stats = filtered_df.groupby('batter').agg({
    'runs_batter': 'sum',
    'valid_ball': 'sum'
}).reset_index()

player_stats = player_stats[player_stats['valid_ball'] > 0]

player_stats['strike_rate'] = (
    player_stats['runs_batter'] / player_stats['valid_ball']
) * 100

top_sr = (
    player_stats[player_stats['valid_ball'] > 50]
    .sort_values(by='strike_rate', ascending=False)
    .head(10)
)

if not top_sr.empty:
    st.bar_chart(top_sr.set_index('batter')['strike_rate'])

# ---------------- ECONOMY ----------------
st.subheader("💸 Best Economy Bowlers")

bowling = filtered_df.groupby('bowler').agg({
    'runs_total': 'sum',
    'valid_ball': 'sum'
}).reset_index()

bowling = bowling[bowling['valid_ball'] > 30]

bowling['overs'] = bowling['valid_ball'] / 6
bowling['economy'] = bowling['runs_total'] / bowling['overs']

best_economy = bowling.sort_values(by='economy').head(10)

if not best_economy.empty:
    st.bar_chart(best_economy.set_index('bowler')['economy'])

# ---------------- PLAYER ANALYSIS ----------------
st.subheader("👤 Player Analysis")

player = st.selectbox("Select Player", sorted(df['batter'].dropna().unique()))

player_df = df[df['batter'] == player]

col1, col2 = st.columns(2)

runs = int(player_df['runs_batter'].sum())
balls = player_df['valid_ball'].sum()

sr = round((runs / balls) * 100, 2) if balls > 0 else 0

col1.metric("Total Runs", runs)
col2.metric("Strike Rate", sr)

# ---------------- WINNERS ----------------
if 'winner' in df.columns:
    st.subheader("🏆 Match Winners")

    winners = (
        df[df['season'] == season]
        .groupby('winner')
        .size()
        .sort_values(ascending=False)
    )

    st.bar_chart(winners)

# ---------------- EMERGING PLAYER ----------------
st.subheader("🌟 Emerging Player (AI Logic)")

emerging = player_stats[player_stats['valid_ball'] > 100]

emerging = emerging.sort_values(by='strike_rate', ascending=False).head(1)

if not emerging.empty:
    st.success(f"Emerging Player: {emerging.iloc[0]['batter']}")

# ---------------- DATA VIEW ----------------
with st.expander("🔍 View Data"):
    st.dataframe(filtered_df.head(100))