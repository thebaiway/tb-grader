import streamlit as st
import pandas as pd
from datetime import date
import requests
import pybaseball as pb
from pybaseball import (
    chadwick_register,
    statcast_batter,
    statcast_pitcher,
    statcast_batter_exitvelo_barrels,
)

st.set_page_config(page_title="TB Grader V2", page_icon="⚾", layout="wide")

st.markdown("""
<style>
.stApp {
    background: #eef3f5;
    color: #111827;
}

html, body, .stApp, .stMarkdown, .stText, p, span, div, label,
h1, h2, h3, h4, h5, h6 {
    color: #111827 !important;
}

.main-header {
    background: #ffffff;
    border: 1px solid #b7d7dc;
    border-top: 6px solid #2f9aa0;
    padding: 24px 28px;
    border-radius: 8px;
    margin-bottom: 22px;
}

.logo-title {
    font-size: 48px;
    font-weight: 900;
    color: #2f9aa0 !important;
}

.logo-subtitle {
    color: #374151 !important;
    font-size: 17px;
}

.stat-card {
    background: #ffffff;
    border: 1px solid #b8cfd4;
    border-radius: 10px;
    padding: 20px;
    min-height: 115px;
    box-shadow: 0 2px 7px rgba(0,0,0,.08);
}

.stat-label {
    font-size: 13px;
    font-weight: 800;
    color: #4b5563 !important;
    text-transform: uppercase;
}

.stat-value {
    font-size: 42px;
    font-weight: 900;
    color: #111827 !important;
}

.good { color: #178a3b !important; }
.mid { color: #b45309 !important; }
.bad { color: #c62828 !important; }

.section-title {
    color: #111827 !important;
    font-size: 27px;
    font-weight: 900;
    border-bottom: 2px solid #2f9aa0;
    padding-bottom: 6px;
    margin-top: 28px;
    margin-bottom: 12px;
}

.decision-play {
    background: #dff5e8;
    border: 2px solid #178a3b;
    color: #14532d !important;
    padding: 22px;
    border-radius: 10px;
    font-size: 34px;
    font-weight: 900;
    text-align: center;
}

.decision-sit {
    background: #fff2d5;
    border: 2px solid #d98900;
    color: #7c4a03 !important;
    padding: 22px;
    border-radius: 10px;
    font-size: 34px;
    font-weight: 900;
    text-align: center;
}

.decision-pass {
    background: #fde2e2;
    border: 2px solid #c62828;
    color: #7f1d1d !important;
    padding: 22px;
    border-radius: 10px;
    font-size: 34px;
    font-weight: 900;
    text-align: center;
}

.stButton > button {
    background-color: #2f9aa0;
    color: white !important;
    border: none;
    border-radius: 6px;
    padding: 0.6rem 1.2rem;
    font-weight: 900;
}

.stButton > button:hover {
    background-color: #247f84;
    color: white !important;
}

button[data-baseweb="tab"] p,
button[data-baseweb="tab"] div,
button[data-baseweb="tab"] span {
    color: #111827 !important;
    font-weight: 800 !important;
}

button[data-baseweb="tab"][aria-selected="true"] {
    background: #2f9aa0 !important;
}

button[data-baseweb="tab"][aria-selected="true"] p,
button[data-baseweb="tab"][aria-selected="true"] div,
button[data-baseweb="tab"][aria-selected="true"] span {
    color: #ffffff !important;
}

input, textarea {
    color: #111827 !important;
    background-color: #ffffff !important;
}

[data-baseweb="select"] {
    background-color: #ffffff !important;
}

[data-baseweb="select"] * {
    color: #0f766e !important;
    font-weight: 800 !important;
}

[role="listbox"] {
    background-color: #ffffff !important;
    border: 1px solid #2f9aa0 !important;
}

[role="option"] {
    background-color: #ffffff !important;
    color: #0f766e !important;
    font-weight: 800 !important;
}

[role="option"]:hover,
[aria-selected="true"] {
    background-color: #dff5f3 !important;
    color: #0f766e !important;
}

[data-testid="stRadio"] label,
[data-testid="stRadio"] span,
[data-testid="stRadio"] p {
    color: #111827 !important;
}

[data-testid="stDataFrame"] {
    background: white;
    border: 1px solid #b8cfd4;
    border-radius: 8px;
}

[data-testid="stDataFrame"] * {
    color: #111827 !important;
}

[data-testid="stAlert"] * {
    color: #111827 !important;
}
</style>
""", unsafe_allow_html=True)

st.markdown("""
<div class="main-header">
    <div class="logo-title">TB Grader</div>
    <div class="logo-subtitle">Savant-style total bases grading, pitcher targeting, matchup logic, and Top Plays Today.</div>
</div>
""", unsafe_allow_html=True)

TODAY = date.today()
SEASON_START = date(TODAY.year, 3, 1)

def format_decimal(v):
    if v is None or pd.isna(v):
        return "N/A"
    return f"{float(v):.3f}"

def format_percent(v):
    if v is None or pd.isna(v):
        return "N/A"
    return f"{float(v):.1f}%"

def grade_class(value):
    value = str(value)
    if value.startswith("A"):
        return "good"
    if value.startswith("B") or value.startswith("C"):
        return "mid"
    return "bad"

def pitcher_label_class(label):
    if label == "Target":
        return "bad"
    if label == "Caution":
        return "mid"
    return "good"

def stat_card(label, value, css_class=""):
    st.markdown(
        f"""
        <div class="stat-card">
            <div class="stat-label">{label}</div>
            <div class="stat-value {css_class}">{value}</div>
        </div>
        """,
        unsafe_allow_html=True
    )

def section_title(title):
    st.markdown(f'<div class="section-title">{title}</div>', unsafe_allow_html=True)

def decision_banner(decision):
    if decision in ["AUTO BET", "PLAY"]:
        css = "decision-play"
    elif decision == "SITUATIONAL":
        css = "decision-sit"
    else:
        css = "decision-pass"
    st.markdown(f'<div class="{css}">{decision}</div>', unsafe_allow_html=True)

@st.cache_data
def load_players():
    df = chadwick_register(save=False)
    df = df[df["key_mlbam"].notna()].copy()
    df["key_mlbam"] = df["key_mlbam"].astype(int)
    df["full_name"] = (
        df["name_first"].fillna("").astype(str).str.title()
        + " "
        + df["name_last"].fillna("").astype(str).str.title()
    ).str.strip()
    return df.sort_values("full_name")

def search_players(name):
    if not name or len(name.strip()) < 2:
        return pd.DataFrame()
    df = load_players()
    return df[
        df["full_name"].str.lower().str.contains(name.lower(), regex=False, na=False)
    ].head(25)

def find_player_by_name(name):
    matches = search_players(name)
    if matches.empty:
        return None
    return int(matches.iloc[0]["key_mlbam"]), matches.iloc[0]["full_name"]

@st.cache_data(ttl=3600)
def load_batter_exitvelo():
    return statcast_batter_exitvelo_barrels(TODAY.year)

@st.cache_data(ttl=3600)
def load_batter_expected():
    func = getattr(pb, "statcast_batter_expected_stats", None)
    return func(TODAY.year) if func else pd.DataFrame()

@st.cache_data(ttl=3600)
def load_pitcher_exitvelo():
    func = getattr(pb, "statcast_pitcher_exitvelo_barrels", None)
    return func(TODAY.year) if func else pd.DataFrame()

@st.cache_data(ttl=3600)
def load_pitcher_expected():
    func = getattr(pb, "statcast_pitcher_expected_stats", None)
    return func(TODAY.year) if func else pd.DataFrame()

def find_col(df, possible):
    if df.empty:
        return None
    clean_map = {
        str(c).lower().replace("_", "").replace(" ", "").replace("%", ""): c
        for c in df.columns
    }
    for name in possible:
        key = name.lower().replace("_", "").replace(" ", "").replace("%", "")
        if key in clean_map:
            return clean_map[key]
    return None

def get_row_by_player_id(df, player_id):
    if df.empty:
        return None
    player_col = find_col(df, ["player_id", "id", "key_mlbam"])
    if player_col is None:
        return None
    row = df[df[player_col].astype(str) == str(player_id)]
    return row.iloc[0] if not row.empty else None

def safe_get(row, cols):
    if row is None:
        return None
    for col in cols:
        if col in row.index:
            val = row.get(col)
            if val is not None and not pd.isna(val):
                return float(val)
    return None

def total_bases(df):
    return df["events"].map({
        "single": 1,
        "double": 2,
        "triple": 3,
        "home_run": 4,
    }).fillna(0)

def calc_ops_vs_handed(df, hand):
    df = df.copy()
    df["TB"] = total_bases(df)
    ev = df[df["p_throws"] == hand].dropna(subset=["events"])

    hit_events = ["single", "double", "triple", "home_run"]
    non_ab_events = [
        "walk", "intent_walk", "hit_by_pitch",
        "sac_bunt", "sac_fly", "catcher_interf",
    ]

    hits = ev["events"].isin(hit_events).sum()
    walks = ev["events"].isin(["walk", "intent_walk"]).sum()
    hbp = ev["events"].eq("hit_by_pitch").sum()
    sf = ev["events"].eq("sac_fly").sum()
    ab = (~ev["events"].isin(non_ab_events)).sum()
    tb = ev["TB"].sum()

    obp_den = ab + walks + hbp + sf
    obp = (hits + walks + hbp) / obp_den if obp_den else 0
    slg = tb / ab if ab else 0
    return obp + slg

def calculate_k_rate_from_statcast(df):
    events = df.dropna(subset=["events"])
    if len(events) == 0:
        return None
    return events["events"].eq("strikeout").mean() * 100

def get_batter_stats(player_id, df):
    expected = load_batter_expected()
    expected_row = get_row_by_player_id(expected, player_id)

    exitvelo = load_batter_exitvelo()
    exitvelo_row = get_row_by_player_id(exitvelo, player_id)

    xslg_col = find_col(expected, ["xslg", "x_slg", "est_slg"])
    xwoba_col = find_col(expected, ["xwoba", "x_woba", "est_woba"])
    k_col = find_col(expected, [
        "k_percent", "k%", "kpercent", "K %", "K%",
        "strikeout_percent", "so_percent", "SO%", "strikeout rate"
    ])

    xslg = expected_row[xslg_col] if expected_row is not None and xslg_col else None
    xwoba = expected_row[xwoba_col] if expected_row is not None and xwoba_col else None
    k_rate = expected_row[k_col] if expected_row is not None and k_col else None

    if k_rate is not None and not pd.isna(k_rate):
        k_rate = float(k_rate)
        if k_rate < 1:
            k_rate *= 100

    if k_rate is None or pd.isna(k_rate):
        k_rate = calculate_k_rate_from_statcast(df)

    barrel = safe_get(exitvelo_row, ["brl_percent"])
    hard_hit = safe_get(exitvelo_row, ["ev95percent"])

    return {
        "xSLG": float(xslg) if xslg is not None and not pd.isna(xslg) else None,
        "Barrel %": barrel,
        "Hard Hit %": hard_hit,
        "xwOBA": float(xwoba) if xwoba is not None and not pd.isna(xwoba) else None,
        "K %": float(k_rate) if k_rate is not None and not pd.isna(k_rate) else None,
    }

def recent_form(df):
    df = df.copy()
    df["TB"] = total_bases(df)
    rows = []

    for game_date, group in df.groupby("game_date"):
        singles = int((group["events"] == "single").sum())
        doubles = int((group["events"] == "double").sum())
        triples = int((group["events"] == "triple").sum())
        homers = int((group["events"] == "home_run").sum())
        hits = singles + doubles + triples + homers
        tb = int(group["TB"].sum())

        summary = []
        if singles:
            summary.append(f"{singles} 1B")
        if doubles:
            summary.append(f"{doubles} 2B")
        if triples:
            summary.append(f"{triples} 3B")
        if homers:
            summary.append(f"{homers} HR")

        rows.append({
            "Date": game_date,
            "Hits": hits,
            "1B": singles,
            "2B": doubles,
            "3B": triples,
            "HR": homers,
            "TB": tb,
            "Summary": ", ".join(summary) if summary else "No hits",
            "2+ TB": "Yes" if tb >= 2 else "No",
        })

    games = pd.DataFrame(rows).sort_values("Date", ascending=False).head(7)
    recent_count = int((games["TB"] >= 2).sum()) if not games.empty else 0
    return recent_count, games

def grade_batter(pass_count, recent_count):
    if pass_count >= 5:
        base = "A"
    elif pass_count == 4:
        base = "B"
    elif pass_count == 3:
        base = "C"
    else:
        return "F"

    if recent_count >= 5:
        return base + "+"
    elif recent_count <= 2:
        return base + "-"
    return base

def evaluate_batter(stats):
    checks = [
        ("xSLG", stats.get("xSLG"), ".450+", lambda v: v >= .450),
        ("Barrel %", stats.get("Barrel %"), "8%+", lambda v: v >= 8),
        ("Hard Hit %", stats.get("Hard Hit %"), "40%+", lambda v: v >= 40),
        ("xwOBA", stats.get("xwOBA"), ".340+", lambda v: v >= .340),
        ("K %", stats.get("K %"), "Below 25%", lambda v: v < 25),
        ("OPS vs Handed", stats.get("OPS vs Handed"), ".850+", lambda v: v >= .850),
    ]

    rows = []
    for metric, value, threshold, rule in checks:
        if value is None or pd.isna(value):
            result = "Fail"
            shown = "N/A"
        else:
            result = "Pass" if rule(value) else "Fail"
            shown = format_percent(value) if "%" in metric else format_decimal(value)

        rows.append({
            "Metric": metric,
            "Player Stat": shown,
            "Threshold": threshold,
            "Result": result,
        })

    return pd.DataFrame(rows)

def calculate_statcast_whip(df):
    events = df.dropna(subset=["events"]).copy()
    hit_events = ["single", "double", "triple", "home_run"]
    walk_events = ["walk", "intent_walk"]

    hits = events["events"].isin(hit_events).sum()
    walks = events["events"].isin(walk_events).sum()

    out_events = [
        "field_out", "force_out", "grounded_into_double_play",
        "strikeout", "strikeout_double_play", "double_play",
        "sac_fly", "sac_bunt",
    ]

    outs_recorded = events["events"].isin(out_events).sum()
    innings_pitched = outs_recorded / 3

    if innings_pitched <= 0:
        return None
    return (hits + walks) / innings_pitched

def get_pitcher_hand(df):
    if "p_throws" not in df.columns or df["p_throws"].dropna().empty:
        return "R"
    return df["p_throws"].dropna().mode().iloc[0]

def get_pitcher_stats(player_id, df):
    expected = load_pitcher_expected()
    expected_row = get_row_by_player_id(expected, player_id)

    exitvelo = load_pitcher_exitvelo()
    exitvelo_row = get_row_by_player_id(exitvelo, player_id)

    xslg_col = find_col(expected, ["xslg", "x_slg", "est_slg"])
    xwoba_col = find_col(expected, ["xwoba", "x_woba", "est_woba"])
    k_col = find_col(expected, [
        "k_percent", "k%", "kpercent", "K %", "K%",
        "strikeout_percent", "so_percent", "SO%", "strikeout rate"
    ])

    xslg = expected_row[xslg_col] if expected_row is not None and xslg_col else None
    xwoba = expected_row[xwoba_col] if expected_row is not None and xwoba_col else None
    k_rate = expected_row[k_col] if expected_row is not None and k_col else None

    if k_rate is not None and not pd.isna(k_rate):
        k_rate = float(k_rate)
        if k_rate < 1:
            k_rate *= 100

    if k_rate is None or pd.isna(k_rate):
        k_rate = calculate_k_rate_from_statcast(df)

    barrel = safe_get(exitvelo_row, ["brl_percent"])
    hard_hit = safe_get(exitvelo_row, ["ev95percent"])
    whip = calculate_statcast_whip(df)

    return {
        "xSLG Allowed": float(xslg) if xslg is not None and not pd.isna(xslg) else None,
        "Barrel % Allowed": barrel,
        "Hard Hit % Allowed": hard_hit,
        "K %": float(k_rate) if k_rate is not None and not pd.isna(k_rate) else None,
        "xwOBA Allowed": float(xwoba) if xwoba is not None and not pd.isna(xwoba) else None,
        "WHIP": whip,
    }

def evaluate_pitcher(stats):
    checks = [
        ("xSLG Allowed", stats.get("xSLG Allowed"), "Over .450", lambda v: v > .450),
        ("Barrel % Allowed", stats.get("Barrel % Allowed"), "Over 8%", lambda v: v > 8),
        ("Hard Hit % Allowed", stats.get("Hard Hit % Allowed"), "Over 40%", lambda v: v > 40),
        ("K %", stats.get("K %"), "Below 20%", lambda v: v < 20),
        ("xwOBA Allowed", stats.get("xwOBA Allowed"), "Over .320", lambda v: v > .320),
        ("WHIP", stats.get("WHIP"), "Over 1.30", lambda v: v > 1.30),
    ]

    rows = []
    for metric, value, threshold, fail_rule in checks:
        if value is None or pd.isna(value):
            result = "N/A"
            shown = "N/A"
        else:
            result = "Fail" if fail_rule(value) else "Pass"
            shown = format_percent(value) if "%" in metric else format_decimal(value)

        rows.append({
            "Metric": metric,
            "Pitcher Stat": shown,
            "Bad Threshold": threshold,
            "Result": result,
        })

    return pd.DataFrame(rows)

def pitcher_label(fail_count):
    if fail_count >= 4:
        return "Target"
    elif fail_count == 3:
        return "Caution"
    return "Avoid"

def bet_decision(batter_grade, pitcher_fail_count):
    if batter_grade == "A+" and pitcher_fail_count >= 4:
        return "AUTO BET"
    elif batter_grade in ["A+", "A"] and pitcher_fail_count >= 4:
        return "PLAY"
    elif batter_grade in ["A-", "B+"] and pitcher_fail_count >= 5:
        return "SITUATIONAL"
    return "PASS"

def player_options(matches):
    return {
        f"{row.full_name} | {row.key_mlbam}": int(row.key_mlbam)
        for _, row in matches.iterrows()
    }

@st.cache_data(ttl=900)
def get_schedule(selected_date):
    url = "https://statsapi.mlb.com/api/v1/schedule"
    params = {
        "sportId": 1,
        "date": selected_date.strftime("%Y-%m-%d"),
        "hydrate": "probablePitcher"
    }
    data = requests.get(url, params=params, timeout=20).json()
    games = []
    for d in data.get("dates", []):
        for g in d.get("games", []):
            away = g["teams"]["away"]["team"]["name"]
            home = g["teams"]["home"]["team"]["name"]
            away_pitcher = g["teams"]["away"].get("probablePitcher", {})
            home_pitcher = g["teams"]["home"].get("probablePitcher", {})
            games.append({
                "gamePk": g["gamePk"],
                "away": away,
                "home": home,
                "away_pitcher_name": away_pitcher.get("fullName"),
                "away_pitcher_id": away_pitcher.get("id"),
                "home_pitcher_name": home_pitcher.get("fullName"),
                "home_pitcher_id": home_pitcher.get("id"),
                "label": f"{away} @ {home}"
            })
    return games

@st.cache_data(ttl=900)
def get_confirmed_lineups(game_pk):
    url = f"https://statsapi.mlb.com/api/v1/game/{game_pk}/boxscore"
    data = requests.get(url, timeout=20).json()

    result = {"away": [], "home": []}

    for side in ["away", "home"]:
        team = data.get("teams", {}).get(side, {})
        players = team.get("players", {})
        batting_order = team.get("battingOrder", [])

        for i, player_key in enumerate(batting_order, start=1):
            player = players.get(f"ID{player_key}", {})
            person = player.get("person", {})
            if person.get("id") and person.get("fullName"):
                result[side].append({
                    "id": int(person["id"]),
                    "name": person["fullName"],
                    "order": i,
                    "source": "MLB Confirmed"
                })

    return result

def clean_lineup_name(line):
    clean = line.strip()
    if not clean:
        return ""

    clean = clean.replace("\t", " ")
    if ". " in clean[:5]:
        clean = clean.split(". ", 1)[1]

    for marker in [" (L)", " (R)", " (S)", " DH", " RF", " LF", " CF", " SS", " 1B", " 2B", " 3B", " C"]:
        clean = clean.replace(marker, "")

    return clean.strip()

def parse_pasted_names(text):
    hitters = []
    for i, line in enumerate(text.splitlines(), start=1):
        clean = clean_lineup_name(line)
        if not clean:
            continue
        hitters.append({
            "name": clean,
            "order": i,
            "source": "Pasted"
        })
    return hitters

def grade_one_matchup(batter_id, batter_name, pitcher_id, pitcher_name, order=None, source=None):
    bdf = statcast_batter(str(SEASON_START), str(TODAY), batter_id)
    pdf = statcast_pitcher(str(SEASON_START), str(TODAY), pitcher_id)

    if bdf.empty or pdf.empty:
        return None

    pitcher_hand = get_pitcher_hand(pdf)

    bstats = get_batter_stats(batter_id, bdf)
    bstats["OPS vs Handed"] = calc_ops_vs_handed(bdf, pitcher_hand)

    bresults = evaluate_batter(bstats)
    batter_passes = int((bresults["Result"] == "Pass").sum())
    recent_count, _ = recent_form(bdf)
    batter_grade = grade_batter(batter_passes, recent_count)

    pstats = get_pitcher_stats(pitcher_id, pdf)
    presults = evaluate_pitcher(pstats)
    pitcher_fails = int((presults["Result"] == "Fail").sum())
    decision = bet_decision(batter_grade, pitcher_fails)

    return {
        "Order": order,
        "Lineup Source": source,
        "Batter": batter_name,
        "Pitcher": pitcher_name,
        "Pitcher Hand": pitcher_hand,
        "Batter Grade": batter_grade,
        "Batter Passes": f"{batter_passes}/6",
        "Recent 2+ TB": f"{recent_count}/7",
        "Pitcher Fails": f"{pitcher_fails}/6",
        "Decision": decision
    }

tab1, tab2, tab3, tab4 = st.tabs([
    "Batter Lookup",
    "Pitcher Lookup",
    "Matchup Bet Engine",
    "Top Plays Today"
])

with tab1:
    st.subheader("Batter 6-Prong Test")
    name = st.text_input("Search batter", placeholder="Julio, Cal, Aaron, etc.", key="batter_only")
    hand = st.radio("Pitcher throws", ["R", "L"], horizontal=True, key="batter_hand")
    matches = search_players(name)

    if not matches.empty:
        options = player_options(matches)
        selected = st.selectbox("Select batter", list(options.keys()), key="batter_select_only")

        if st.button("Grade Batter", key="grade_batter_only"):
            player_id = options[selected]
            clean_name = selected.split("|")[0].strip()

            with st.spinner("Pulling batter data..."):
                df = statcast_batter(str(SEASON_START), str(TODAY), player_id)

            if df.empty:
                st.error("No data found for this batter.")
            else:
                stats = get_batter_stats(player_id, df)
                stats["OPS vs Handed"] = calc_ops_vs_handed(df, hand)
                results = evaluate_batter(stats)
                pass_count = int((results["Result"] == "Pass").sum())
                recent_count, games = recent_form(df)
                final_grade = grade_batter(pass_count, recent_count)
                fails = results[results["Result"] == "Fail"]

                st.header(clean_name)
                c1, c2, c3 = st.columns(3)
                with c1:
                    stat_card("Grade", final_grade, grade_class(final_grade))
                with c2:
                    stat_card("Pass Count", f"{pass_count}/6")
                with c3:
                    stat_card("Recent 2+ TB", f"{recent_count}/7")

                section_title("Breakdown")
                st.dataframe(results, use_container_width=True, hide_index=True)
                section_title("Fails")
                if fails.empty:
                    st.success("No fails. 6/6 profile.")
                else:
                    st.dataframe(fails, use_container_width=True, hide_index=True)
                section_title("Recent Games Detail")
                st.dataframe(games, use_container_width=True, hide_index=True)

    elif name:
        st.warning("No matching batter found.")

with tab2:
    st.subheader("Pitcher Target Test")
    pname = st.text_input("Search pitcher", placeholder="Skubal, Gilbert, Yamamoto, etc.", key="pitcher_only")
    pmatches = search_players(pname)

    if not pmatches.empty:
        poptions = player_options(pmatches)
        pselected = st.selectbox("Select pitcher", list(poptions.keys()), key="pitcher_select_only")

        if st.button("Grade Pitcher", key="grade_pitcher_only"):
            pitcher_id = poptions[pselected]
            clean_pitcher = pselected.split("|")[0].strip()

            with st.spinner("Pulling pitcher data..."):
                pdf = statcast_pitcher(str(SEASON_START), str(TODAY), pitcher_id)

            if pdf.empty:
                st.error("No pitcher data found.")
            else:
                pstats = get_pitcher_stats(pitcher_id, pdf)
                presults = evaluate_pitcher(pstats)
                fail_count = int((presults["Result"] == "Fail").sum())
                label = pitcher_label(fail_count)
                pfails = presults[presults["Result"] == "Fail"]

                st.header(clean_pitcher)
                c1, c2 = st.columns(2)
                with c1:
                    stat_card("Pitcher Label", label, pitcher_label_class(label))
                with c2:
                    stat_card("Fail Count", f"{fail_count}/6")
                section_title("Breakdown")
                st.dataframe(presults, use_container_width=True, hide_index=True)
                section_title("Fails")
                if pfails.empty:
                    st.success("No fails. Avoid attacking this pitcher.")
                else:
                    st.dataframe(pfails, use_container_width=True, hide_index=True)

    elif pname:
        st.warning("No matching pitcher found.")

with tab3:
    st.subheader("Matchup Bet Engine")
    batter_name = st.text_input("Search batter", key="matchup_batter")
    pitcher_name = st.text_input("Search pitcher", key="matchup_pitcher")
    batter_matches = search_players(batter_name)
    pitcher_matches = search_players(pitcher_name)

    if not batter_matches.empty and not pitcher_matches.empty:
        batter_options = player_options(batter_matches)
        pitcher_options = player_options(pitcher_matches)
        selected_batter = st.selectbox("Select batter", list(batter_options.keys()), key="matchup_batter_select")
        selected_pitcher = st.selectbox("Select pitcher", list(pitcher_options.keys()), key="matchup_pitcher_select")

        if st.button("Grade Matchup", key="grade_matchup"):
            result = grade_one_matchup(
                batter_options[selected_batter],
                selected_batter.split("|")[0].strip(),
                pitcher_options[selected_pitcher],
                selected_pitcher.split("|")[0].strip()
            )

            if result is None:
                st.error("Missing batter or pitcher data.")
            else:
                st.header(f"{result['Batter']} vs {result['Pitcher']}")
                st.caption(f"Pitcher throws: {result['Pitcher Hand']}")
                decision_banner(result["Decision"])
                c1, c2, c3 = st.columns(3)
                with c1:
                    stat_card("Batter Grade", result["Batter Grade"], grade_class(result["Batter Grade"]))
                with c2:
                    stat_card("Pitcher Fails", result["Pitcher Fails"])
                with c3:
                    stat_card("Recent 2+ TB", result["Recent 2+ TB"])

    elif batter_name or pitcher_name:
        st.info("Search and select both a batter and pitcher.")

with tab4:
    st.subheader("Top Plays Today")

    selected_date = st.date_input("Date", value=TODAY)
    games = get_schedule(selected_date)

    if not games:
        st.warning("No MLB games found for this date.")
    else:
        game_labels = [g["label"] for g in games]
        selected_game_label = st.selectbox("Select game", game_labels)
        game = next(g for g in games if g["label"] == selected_game_label)

        st.write(
            f"**Away probable:** {game['away_pitcher_name'] or 'Not listed'}  |  "
            f"**Home probable:** {game['home_pitcher_name'] or 'Not listed'}"
        )

        lineup_side = st.radio(
            "Grade hitters from:",
            ["Away team vs Home pitcher", "Home team vs Away pitcher"],
            horizontal=True
        )

        use_confirmed = st.checkbox("Use MLB confirmed lineup only if paste box is empty", value=True)

        pasted = st.text_area(
            "Paste hitter names here to override MLB lineup",
            placeholder="1. Luis Rengifo\n2. William Contreras\n3. Gary Sánchez"
        )

        if st.button("Find Top Plays", key="top_plays_button"):
            if lineup_side == "Away team vs Home pitcher":
                pitcher_id = game["home_pitcher_id"]
                pitcher_name = game["home_pitcher_name"]
                side = "away"
            else:
                pitcher_id = game["away_pitcher_id"]
                pitcher_name = game["away_pitcher_name"]
                side = "home"

            if not pitcher_id:
                st.error("No probable pitcher listed for this side yet.")
            else:
                hitters = []

                pasted_hitters = parse_pasted_names(pasted)

                if pasted_hitters:
                    for hitter in pasted_hitters:
                        found = find_player_by_name(hitter["name"])
                        if found:
                            hitter_id, clean = found
                            hitters.append({
                                "id": hitter_id,
                                "name": clean,
                                "order": hitter["order"],
                                "source": "Pasted"
                            })
                elif use_confirmed:
                    confirmed = get_confirmed_lineups(game["gamePk"])
                    hitters = confirmed.get(side, [])

                if not hitters:
                    st.warning("No pasted lineup or MLB confirmed lineup found. Paste hitter names and try again.")
                else:
                    rows = []
                    progress = st.progress(0)

                    for i, hitter in enumerate(hitters):
                        with st.spinner(f"Grading {hitter['name']}..."):
                            result = grade_one_matchup(
                                hitter["id"],
                                hitter["name"],
                                int(pitcher_id),
                                pitcher_name,
                                hitter.get("order"),
                                hitter.get("source")
                            )
                            if result:
                                rows.append(result)
                        progress.progress((i + 1) / len(hitters))

                    if not rows:
                        st.error("No playable data returned.")
                    else:
                        out = pd.DataFrame(rows)

                        decision_rank = {
                            "AUTO BET": 1,
                            "PLAY": 2,
                            "SITUATIONAL": 3,
                            "PASS": 4
                        }

                        grade_rank = {
                            "A+": 1, "A": 2, "A-": 3,
                            "B+": 4, "B": 5, "B-": 6,
                            "C+": 7, "C": 8, "C-": 9,
                            "F": 10
                        }

                        out["Decision Rank"] = out["Decision"].map(decision_rank).fillna(99)
                        out["Grade Rank"] = out["Batter Grade"].map(grade_rank).fillna(99)
                        out = out.sort_values(["Decision Rank", "Grade Rank", "Order"]).drop(columns=["Decision Rank", "Grade Rank"])

                        section_title("Ranked Top Plays")
                        st.dataframe(out, use_container_width=True, hide_index=True)
