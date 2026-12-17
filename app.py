"""
LottoStat Enterprise 7.7
Historical lottery analysis, ticket generation and ticket management.

Lottery draws are random and independent. Historical statistics cannot
predict future winning numbers or improve the mathematical odds.

7.7 changes:
- Classic lottery-portal theme matching the reference screenshot:
  steel-blue outer frame, warm cream panel, deep teal banner,
  pale gold draw strips, and golden-yellow lottery balls.
- All 7.4–7.6 statistical features, bug fixes, odds table, and spend tracker retained.
"""

import json
import math
import sqlite3
import uuid
import secrets
from collections import Counter
from datetime import date, datetime
from pathlib import Path

import numpy as np
import pandas as pd
import streamlit as st

APP_DIR = Path(__file__).resolve().parent
DB_PATH = APP_DIR / "saved_tickets.sqlite3"
CSV_PATH = APP_DIR / "olg_data.csv"

GAMES = {
    "Lotto Max": {"draw_size": 7, "max_number": 52},
    "Lotto 6/49": {"draw_size": 6, "max_number": 49},
}

LOTTO_MAX_LAUNCH = pd.Timestamp("2009-09-25")
LOTTO_MAX_50_START = pd.Timestamp("2019-05-14")
LOTTO_MAX_52_START = pd.Timestamp("2026-04-14")

st.set_page_config(
    page_title="LottoStat Enterprise 7.7",
    page_icon="💎",
    layout="wide",
    initial_sidebar_state="expanded",
)

# -------------------- DESIGN (CLASSIC LOTTERY PORTAL THEME) --------------------

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');

html, body, [class*="css"] {
    font-family: 'Plus Jakarta Sans', sans-serif;
    color: #1C3144;
}

/* Outer steel-blue canvas like the classic lottery portal background */
.stApp,
[data-testid="stAppViewContainer"] {
    background: linear-gradient(180deg, #8BA8C2 0%, #7696B3 100%) !important;
    color: #1C3144 !important;
}

/* Framed warm cream main panel */
.block-container {
    max-width: 1480px !important;
    background: #FBF5DC;
    border: 3px solid #B6D3EA;
    border-radius: 12px;
    padding: 1.8rem 2.2rem 2.2rem !important;
    margin-top: 1.2rem !important;
    margin-bottom: 2rem !important;
    box-shadow: 0 14px 36px rgba(15, 46, 74, 0.35);
}

[data-testid="stHeader"] {
    height: 2.2rem !important;
    background: transparent !important;
}

/* Sidebar — classic slate-blue vertical menu like reference left nav */
section[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #275373 0%, #1D405C 100%) !important;
    border-right: 3px solid #16334A !important;
}

section[data-testid="stSidebar"] * {
    color: #F2F7FB !important;
}

section[data-testid="stSidebar"] hr {
    border-color: #466F8F !important;
}

/* Make sidebar inputs readable cream boxes */
section[data-testid="stSidebar"] [data-baseweb="select"] > div,
section[data-testid="stSidebar"] input,
section[data-testid="stSidebar"] [data-testid="stFileUploader"] {
    background-color: #FBF5DC !important;
    color: #123047 !important;
    border-radius: 8px !important;
}

section[data-testid="stSidebar"] [data-baseweb="select"] span,
section[data-testid="stSidebar"] [data-baseweb="select"] div {
    color: #123047 !important;
}

[data-testid="stBottom"] > div {
    background: transparent !important;
}

/* Hero bar — deep teal-blue like "Canada Lotto Numbers" header */
.hero {
    background: linear-gradient(180deg, #167BA6 0%, #0D6087 100%);
    color: #FFFFFF !important;
    font-size: clamp(26px, 3.6vw, 40px);
    font-weight: 800;
    text-align: center;
    padding: 12px 20px;
    border-radius: 8px;
    border: 2px solid #084968;
    line-height: 1.2;
    letter-spacing: -0.4px;
    box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.28), 0 4px 10px rgba(8, 47, 71, 0.25);
    margin-bottom: 0;
}

/* Subhero — pale gold draw strip like "Lotto 6/49 Dec 16 2026" */
.subhero {
    background: #F2DE87;
    color: #143047 !important;
    text-align: center;
    font-size: 12px;
    font-weight: 800;
    letter-spacing: 1.6px;
    padding: 8px 14px;
    border-radius: 6px;
    border: 1px solid #CEB350;
    margin-top: 8px;
    margin-bottom: 18px;
    box-shadow: 0 2px 4px rgba(20, 48, 71, 0.08);
}

/* Warm cream/amber notice banner */
.warning {
    background: #FFF8D8;
    border: 1px solid #D5BA56;
    color: #4B3A00;
    border-radius: 10px;
    padding: 11px 15px;
    font-size: 13px;
    box-shadow: 0 2px 5px rgba(20, 48, 71, 0.06);
}

/* Ticket card — warm ivory with classic gold & blue framing */
.ticket {
    background: #FFFDF3;
    border: 2px solid #B8D4EA;
    border-top: 6px solid #136E97;
    border-radius: 14px;
    padding: 20px;
    margin: 12px 0;
    box-shadow: 0 6px 18px rgba(19, 62, 94, 0.12);
}

.ballrow {
    display: flex;
    flex-wrap: wrap;
    justify-content: center;
    gap: 10px;
    margin: 18px 0;
}

/* Golden-yellow lottery balls with dark numbers like the reference image */
.ball {
    width: 46px;
    height: 46px;
    border-radius: 50%;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    color: #162635 !important;
    font-weight: 900;
    font-size: 17px;
    background: radial-gradient(circle at 32% 28%, #FFF099 0%, #F8C825 55%, #D8A000 100%);
    border: 1px solid #B98600;
    box-shadow: 0 3px 7px rgba(0, 0, 0, 0.28), inset 0 1px 2px rgba(255, 255, 255, 0.65);
}

/* Tabs — classic portal strip with teal active tab */
[data-testid="stTabs"] [data-baseweb="tab-list"] {
    gap: 6px;
    background: #E6EEF4;
    padding: 6px;
    border-radius: 10px;
    border: 1px solid #B9D1E4;
}

[data-testid="stTabs"] [data-baseweb="tab"] {
    border-radius: 7px;
    padding: 9px 16px;
    font-weight: 700;
    color: #1A4262;
    background: transparent;
}

[data-testid="stTabs"] [aria-selected="true"] {
    background: linear-gradient(180deg, #1578A3 0%, #0E6087 100%) !important;
    color: #FFFFFF !important;
    box-shadow: 0 2px 6px rgba(14, 96, 135, 0.28);
}

[data-testid="stTabs"] [aria-selected="true"] p {
    color: #FFFFFF !important;
    font-weight: 800 !important;
}

/* Primary button — classic teal-blue with gold-tinted border */
div[data-testid="stButton"] button[kind="primary"],
button[data-testid="baseButton-primary"] {
    background: linear-gradient(180deg, #1578A3 0%, #0D5D84 100%) !important;
    color: #FFFFFF !important;
    border: 1px solid #084764 !important;
    border-radius: 9px !important;
    font-weight: 800 !important;
    letter-spacing: 0.4px;
    padding: 11px 18px !important;
    box-shadow: 0 3px 8px rgba(8, 71, 100, 0.28);
}

div[data-testid="stButton"] button[kind="primary"]:hover,
button[data-testid="baseButton-primary"]:hover {
    background: linear-gradient(180deg, #1D8AB8 0%, #126E99 100%) !important;
    border-color: #D5B443 !important;
}

/* Secondary buttons — cream with gold border */
div[data-testid="stButton"] button[kind="secondary"],
button[data-testid="baseButton-secondary"] {
    background: #FFF9E2 !important;
    color: #143B58 !important;
    border: 1px solid #C9AE4E !important;
    border-radius: 9px !important;
    font-weight: 700 !important;
}

div[data-testid="stButton"] button[kind="secondary"]:hover {
    border-color: #0E6087 !important;
    background: #F5E8AE !important;
}

/* Expanders & dataframes */
[data-testid="stExpander"] {
    background: #FFFDF4 !important;
    border: 1px solid #C8D7DF !important;
    border-radius: 10px !important;
}

[data-testid="stDataFrame"] {
    border: 1px solid #C8D7DF !important;
    border-radius: 8px !important;
    background: #FFFFFF !important;
}

/* Metric cards — warm cream with gold top accent */
[data-testid="stMetric"] {
    background: #FFFDF3;
    border: 1px solid #D4C57C;
    border-top: 4px solid #136E97;
    border-radius: 10px;
    padding: 12px 14px;
    box-shadow: 0 2px 7px rgba(19, 62, 94, 0.08);
}

[data-testid="stMetricValue"] {
    color: #0E5A7E !important;
}

[data-testid="stAlert"] {
    border-radius: 9px !important;
}

/* Section subheaders with pale gold underline feel */
h3 {
    color: #113B59 !important;
    border-bottom: 2px solid #E5D282;
    padding-bottom: 4px;
}

/* MOBILE PHONE SUPPORT */

@media screen and (max-width: 640px) {
    .block-container {
        padding-left: 12px !important;
        padding-right: 12px !important;
        padding-top: 1.2rem !important;
        margin-top: 0.5rem !important;
        border-width: 2px !important;
    }

    .hero {
        font-size: 25px !important;
    }

    .subhero {
        font-size: 9px !important;
        letter-spacing: 1px !important;
        margin-bottom: 14px !important;
    }

    div[data-testid="stHorizontalBlock"] {
        flex-wrap: wrap !important;
        gap: 8px !important;
    }

    div[data-testid="column"] {
        min-width: 100% !important;
        flex: 1 1 100% !important;
    }

    div[data-testid="stSelectbox"] {
        width: 100% !important;
    }

    div[data-testid="stTabs"] div[role="tablist"] {
        display: flex !important;
        flex-wrap: nowrap !important;
        overflow-x: auto !important;
        overflow-y: hidden !important;
        white-space: nowrap !important;
        -webkit-overflow-scrolling: touch !important;
        scrollbar-width: thin !important;
        gap: 5px !important;
    }

    div[data-testid="stTabs"] button[role="tab"] {
        flex: 0 0 auto !important;
        font-size: 12px !important;
        padding: 9px 12px !important;
    }

    div[data-testid="stButton"] button {
        width: 100% !important;
        min-height: 46px !important;
        font-size: 13px !important;
    }

    .ballrow {
        gap: 6px !important;
        margin: 14px 0 !important;
    }

    .ball {
        width: 36px !important;
        height: 36px !important;
        font-size: 13px !important;
    }

    .ticket {
        padding: 14px !important;
    }

    h1 {font-size: 24px !important;}
    h2 {font-size: 21px !important;}
    h3 {font-size: 18px !important;}

    div[data-testid="stDataFrame"],
    div[data-testid="stTable"] {
        max-width: 100% !important;
        overflow-x: auto !important;
    }

    div[data-testid="stMetricValue"] {
        font-size: 24px !important;
    }

    div[data-testid="stMetricLabel"] {
        font-size: 12px !important;
    }

    .warning {
        font-size: 12px !important;
        padding: 10px !important;
    }

    section[data-testid="stSidebar"] {
        min-width: 250px !important;
    }
}
</style>
""", unsafe_allow_html=True)


# -------------------- LOTTERY RULES --------------------

def lotto_max_pool_size(draw_date):
    d = pd.Timestamp(draw_date)

    if d < LOTTO_MAX_LAUNCH:
        return 0
    if d < LOTTO_MAX_50_START:
        return 49
    if d < LOTTO_MAX_52_START:
        return 50
    return 52


def pool_size_for(game, draw_date):
    if game == "Lotto 6/49":
        return 49
    return lotto_max_pool_size(draw_date)


# -------------------- DATA IMPORT --------------------

def normalize_columns(df):
    out = df.copy()
    out.columns = [str(c).strip() for c in out.columns]

    aliases = {
        "Draw Date": "Date",
        "draw_date": "Date",
        "date": "Date",
        "Bonus Number": "Bonus",
        "bonus": "Bonus",
        "BonusNumber": "Bonus",
    }

    out = out.rename(columns=aliases)
    rename = {}

    for c in out.columns:
        low = str(c).lower().replace("_", " ").strip()

        for i in range(1, 8):
            if low in {
                f"num{i}",
                f"number {i}",
                f"winning number {i}",
                f"winning{i}",
                f"n{i}",
            }:
                rename[c] = f"Num{i}"
                break

    out = out.rename(columns=rename)

    if not any(f"Num{i}" in out.columns for i in range(1, 8)):
        candidates = [
            c for c in out.columns
            if c not in ["Date", "Bonus"]
        ]

        if len(candidates) >= 6:
            for i, c in enumerate(candidates[:7], 1):
                out = out.rename(columns={c: f"Num{i}"})

    return out


def read_and_prepare(raw_df):
    data = normalize_columns(raw_df)

    if "Date" not in data.columns:
        raise ValueError("Your CSV must contain a Date column.")

    for i in range(1, 8):
        if f"Num{i}" not in data.columns:
            data[f"Num{i}"] = np.nan

    if "Bonus" not in data.columns:
        data["Bonus"] = np.nan

    data["Date"] = pd.to_datetime(
        data["Date"], errors="coerce"
    )

    for c in [f"Num{i}" for i in range(1, 8)] + ["Bonus"]:
        data[c] = pd.to_numeric(data[c], errors="coerce")

    report = {
        "input_rows": len(data),
        "invalid_date": int(data["Date"].isna().sum()),
        "invalid_rows": 0,
        "duplicate_rows": 0,
        "valid_rows": 0,
        "issues": [],
    }

    records = []

    for _, row in data.iterrows():
        if pd.isna(row["Date"]):
            continue

        values = [row[f"Num{i}"] for i in range(1, 8)]
        present = [pd.notna(x) for x in values]
        count = sum(present)

        if count not in (6, 7):
            report["invalid_rows"] += 1
            continue

        if present[:count] != [True] * count or any(present[count:]):
            report["invalid_rows"] += 1
            continue

        numbers = [int(values[i]) for i in range(count)]

        if any(float(values[i]) != numbers[i] for i in range(count)):
            report["invalid_rows"] += 1
            continue

        game = "Lotto Max" if count == 7 else "Lotto 6/49"
        maximum = pool_size_for(game, row["Date"])

        if (
            maximum == 0
            or len(set(numbers)) != count
            or min(numbers) < 1
            or max(numbers) > maximum
        ):
            report["invalid_rows"] += 1
            continue

        bonus = None

        if pd.notna(row["Bonus"]):
            b = int(row["Bonus"])
            if 1 <= b <= maximum and b not in numbers:
                bonus = b

        records.append({
            "Date": pd.Timestamp(row["Date"]).normalize(),
            "Game": game,
            "Numbers": tuple(sorted(numbers)),
            "Bonus": bonus,
            "PoolSize": maximum,
        })

    clean = pd.DataFrame(records)

    if clean.empty:
        return clean, report

    before = len(clean)

    clean = clean.sort_values("Date").drop_duplicates(
        subset=["Date", "Game"],
        keep="last",
    ).reset_index(drop=True)

    report["duplicate_rows"] = before - len(clean)
    report["valid_rows"] = len(clean)

    if report["invalid_rows"]:
        report["issues"].append(
            f"{report['invalid_rows']} invalid rows were excluded."
        )

    return clean, report


# -------------------- DATABASE --------------------

def db_connect():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with db_connect() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS ticket_batches (
                batch_id TEXT PRIMARY KEY,
                game TEXT NOT NULL,
                draw_date TEXT NOT NULL,
                generated_at TEXT NOT NULL,
                generation_seed INTEGER,
                tickets_json TEXT NOT NULL,
                winning_numbers_json TEXT,
                checked_at TEXT
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS ticket_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date TEXT,
                game TEXT,
                cost REAL,
                prize REAL DEFAULT 0,
                note TEXT
            )
        """)
        conn.commit()


def save_ticket_batch(game, draw_date, seed, tickets, note=""):
    batch_id = uuid.uuid4().hex[:12].upper()

    payload = {
        "lines": [[int(n) for n in line] for line in tickets],
        "model_note": note,
    }

    with db_connect() as conn:
        conn.execute("""
            INSERT INTO ticket_batches
            (batch_id, game, draw_date, generated_at,
             generation_seed, tickets_json)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            batch_id,
            game,
            draw_date.isoformat(),
            datetime.now().isoformat(timespec="seconds"),
            int(seed),
            json.dumps(payload),
        ))
        conn.commit()

    return batch_id


def load_ticket_batches(game=None):
    with db_connect() as conn:
        if game:
            rows = conn.execute(
                "SELECT * FROM ticket_batches WHERE game=? ORDER BY generated_at DESC",
                (game,),
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM ticket_batches ORDER BY generated_at DESC"
            ).fetchall()

    return [dict(r) for r in rows]


def delete_ticket_batch(batch_id):
    with db_connect() as conn:
        conn.execute(
            "DELETE FROM ticket_batches WHERE batch_id=?",
            (batch_id,),
        )
        conn.commit()


def extract_saved_lines(payload):
    """Backward-compatible ticket line extractor for v5.0 and v7.x payloads."""
    if isinstance(payload, dict):
        if "lines" in payload and isinstance(payload["lines"], list):
            return payload["lines"]
        for v in payload.values():
            if isinstance(v, list) and v and isinstance(v[0], list):
                return v
    elif isinstance(payload, list):
        return payload
    return []


# -------------------- NUMBER STATISTICS --------------------

def safe_z_score(observed, expected, variance):
    if variance <= 0:
        return 0.0
    return (observed - expected) / math.sqrt(variance)


def calculate_number_stats(draws, max_number, recent_window=50):
    observed = np.zeros(max_number, dtype=int)
    expected = np.zeros(max_number, dtype=float)
    variance = np.zeros(max_number, dtype=float)
    last_seen = np.full(max_number, -1, dtype=int)
    eligible = np.zeros(max_number, dtype=int)

    for idx, row in enumerate(draws.itertuples(index=False)):
        pool = int(row.PoolSize)
        numbers = row.Numbers
        p = len(numbers) / pool

        expected[:pool] += p
        variance[:pool] += p * (1 - p)
        eligible[:pool] += 1

        for n in numbers:
            observed[n - 1] += 1
            last_seen[n - 1] = idx

    recent = draws.tail(recent_window)
    recent_obs = np.zeros(max_number, dtype=int)
    recent_exp = np.zeros(max_number, dtype=float)

    for row in recent.itertuples(index=False):
        pool = int(row.PoolSize)
        p = len(row.Numbers) / pool
        recent_exp[:pool] += p

        for n in row.Numbers:
            recent_obs[n - 1] += 1

    z = np.array([
        safe_z_score(observed[i], expected[i], variance[i])
        for i in range(max_number)
    ])

    oe = np.divide(
        observed, expected,
        out=np.zeros(max_number),
        where=expected > 0,
    )

    recent_ratio = np.divide(
        recent_obs, recent_exp,
        out=np.zeros(max_number),
        where=recent_exp > 0,
    )

    gaps = np.where(
        last_seen >= 0,
        len(draws) - 1 - last_seen,
        len(draws),
    )

    windows = {}

    for window in (20, 50, 100, 200, 500):
        part = draws.tail(window)
        o = np.zeros(max_number, dtype=int)
        e = np.zeros(max_number, dtype=float)

        for row in part.itertuples(index=False):
            pool = int(row.PoolSize)
            e[:pool] += len(row.Numbers) / pool

            for n in row.Numbers:
                o[n - 1] += 1

        windows[window] = np.divide(
            o, e,
            out=np.zeros(max_number),
            where=e > 0,
        )

    def percentile(values):
        return pd.Series(values).rank(pct=True).to_numpy()

    score = (
        0.30 * percentile(z)
        + 0.20 * percentile(oe)
        + 0.20 * percentile(recent_ratio)
        + 0.30 * np.mean([
            percentile(windows[w])
            for w in (20, 50, 100, 200, 500)
        ], axis=0)
    )

    rows = []

    for i in range(max_number):
        item = {
            "Number": i + 1,
            "Observed": int(observed[i]),
            "Expected": float(expected[i]),
            "Eligible Draws": int(eligible[i]),
            "Z-Score": float(z[i]),
            "Obs/Exp": float(oe[i]),
            "Recent Observed": int(recent_obs[i]),
            "Recent Ratio": float(recent_ratio[i]),
            "Gap": int(gaps[i]),
            "Descriptive Score": float(score[i]),
        }

        for w in (20, 50, 100, 200, 500):
            item[f"Ratio Last {w}"] = float(windows[w][i])

        rows.append(item)

    stats = pd.DataFrame(rows).sort_values(
        "Descriptive Score",
        ascending=False,
    ).reset_index(drop=True)

    stats.insert(0, "Rank", np.arange(1, len(stats) + 1))

    chi = float(np.sum(
        np.divide(
            (observed - expected) ** 2,
            expected,
            out=np.zeros(max_number),
            where=expected > 0,
        )
    ))

    return stats, {
        "chi_square": chi,
        "draw_count": len(draws),
    }


# -------------------- PAIR ANALYSIS --------------------

def calculate_pair_stats(draws, max_number):
    observed = np.zeros((max_number, max_number), dtype=int)
    expected = np.zeros((max_number, max_number), dtype=float)

    for row in draws.itertuples(index=False):
        pool = int(row.PoolSize)
        numbers = row.Numbers
        d = len(numbers)

        p2 = d * (d - 1) / (pool * (pool - 1))
        expected[:pool, :pool] += p2

        for i in range(d):
            for j in range(i + 1, d):
                a = numbers[i] - 1
                b = numbers[j] - 1
                observed[a, b] += 1
                observed[b, a] += 1

    prior = 5.0
    lift = (observed + prior) / (expected + prior)
    np.fill_diagonal(lift, 0)

    return observed, expected, lift


# -------------------- TICKET RULES --------------------

def group_number(n):
    return (n - 1) // 10


def ticket_rule_check(
    numbers,
    birthday_max=3,
    max_per_group=2,
    require_parity=True,
    max_adjacent_pairs=2,
):
    s = sorted(int(n) for n in numbers)

    if len(set(s)) != len(s):
        return False, "Duplicate numbers"

    if sum(n <= 31 for n in s) > birthday_max:
        return False, "Too many numbers between 1 and 31"

    groups = Counter(group_number(n) for n in s)

    if max(groups.values()) > max_per_group:
        return False, "Too many numbers in one decade group"

    odds = sum(n % 2 for n in s)
    evens = len(s) - odds

    if require_parity and (odds < 2 or evens < 2):
        return False, "Odd/even balance failed"

    adjacent = sum(
        1 for a, b in zip(s, s[1:])
        if b - a == 1
    )

    if adjacent > max_adjacent_pairs:
        return False, "Too many consecutive pairs"

    for n in s:
        if n + 1 in s and n + 2 in s:
            return False, "Three consecutive numbers"

    return True, "OK"


# -------------------- COMBINATION SCORING --------------------

def score_combination(numbers, stats, pair_lift):
    s = sorted(numbers)
    indexed = stats.set_index("Number")

    number_score = float(np.mean([
        indexed.loc[n, "Descriptive Score"] for n in s
    ]))

    pairs = [
        pair_lift[a - 1, b - 1]
        for i, a in enumerate(s)
        for b in s[i + 1:]
    ]

    pair_score = float(np.mean(pairs)) if pairs else 1.0

    groups = Counter(group_number(n) for n in s)
    group_spread = len(groups) / len(s)

    high_count = sum(n > 31 for n in s)
    target_high = len(s) / 2

    high_balance = 1 - min(
        1,
        abs(high_count - target_high) / max(1, target_high),
    )

    odd_count = sum(n % 2 for n in s)

    parity_balance = 1 - min(
        1,
        abs(odd_count - len(s) / 2) / max(1, len(s) / 2),
    )

    adjacent = sum(
        1 for a, b in zip(s, s[1:])
        if b - a == 1
    )

    consecutive_score = max(0, 1 - adjacent / 3)

    total = (
        45 * number_score
        + 15 * min(pair_score / 1.5, 1)
        + 15 * group_spread
        + 10 * high_balance
        + 10 * parity_balance
        + 5 * consecutive_score
    )

    breakdown = {
        "Historical descriptive score": round(45 * number_score, 2),
        "Smoothed pair score": round(
            15 * min(pair_score / 1.5, 1), 2
        ),
        "Group spread": round(15 * group_spread, 2),
        "Low/high balance": round(10 * high_balance, 2),
        "Odd/even balance": round(10 * parity_balance, 2),
        "Consecutive preference": round(5 * consecutive_score, 2),
        "Mean smoothed pair ratio": round(pair_score, 3),
        "Total preference score": round(total, 2),
    }

    return total, breakdown


# -------------------- NUMBER GENERATOR --------------------

def generate_best_ticket(
    stats,
    pair_lift,
    max_number,
    draw_size,
    candidates=12000,
    seed=None,
    birthday_max=3,
    max_per_group=2,
):
    rng = np.random.default_rng(seed)

    base = stats.set_index("Number")[
        "Descriptive Score"
    ].reindex(range(1, max_number + 1)).to_numpy()

    base = np.nan_to_num(base, nan=0.5)

    weights = 0.75 + 0.50 * base
    weights = weights / weights.sum()

    best = None
    best_score = -1
    best_breakdown = None
    seen = set()

    for _ in range(int(candidates)):
        combo = tuple(sorted(
            rng.choice(
                np.arange(1, max_number + 1),
                size=draw_size,
                replace=False,
                p=weights,
            ).tolist()
        ))

        if combo in seen:
            continue

        seen.add(combo)

        valid, _ = ticket_rule_check(
            combo,
            birthday_max=birthday_max,
            max_per_group=max_per_group,
        )

        if not valid:
            continue

        score, breakdown = score_combination(
            combo, stats, pair_lift
        )

        if score > best_score:
            best = combo
            best_score = score
            best_breakdown = breakdown

    if best is None:
        for _ in range(10000):
            combo = tuple(sorted(
                rng.choice(
                    np.arange(1, max_number + 1),
                    size=draw_size,
                    replace=False,
                ).tolist()
            ))

            valid, _ = ticket_rule_check(
                combo,
                birthday_max=birthday_max,
                max_per_group=max_per_group,
            )

            if not valid:
                continue

            score, breakdown = score_combination(
                combo, stats, pair_lift
            )

            if score > best_score:
                best = combo
                best_score = score
                best_breakdown = breakdown

    if best is None:
        combo = tuple(sorted(
            rng.choice(
                np.arange(1, max_number + 1),
                size=draw_size,
                replace=False,
            ).tolist()
        ))
        best = combo
        best_score, best_breakdown = score_combination(
            combo, stats, pair_lift
        )

    return list(best), float(best_score), best_breakdown


def generate_multi_line_slip(
    stats,
    pair_lift,
    max_number,
    draw_size,
    lines=4,
    seed=None,
    birthday_max=3,
    max_per_group=2,
):
    rng = np.random.default_rng(seed)
    output = []
    used = Counter()

    for _ in range(lines):
        adjusted = stats.copy()

        adjusted["Descriptive Score"] *= adjusted["Number"].map(
            lambda n: 1 / (1 + used[int(n)] * 0.7)
        )

        line, _, _ = generate_best_ticket(
            adjusted,
            pair_lift,
            max_number,
            draw_size,
            candidates=3500,
            seed=int(rng.integers(0, 2**31 - 1)),
            birthday_max=birthday_max,
            max_per_group=max_per_group,
        )

        output.append(line)

        for n in line:
            used[n] += 1

    return output


# -------------------- PRIZE CHECKER --------------------

def evaluate_line(game, ticket_nums, winning_nums, bonus=None):
    ticket = set(ticket_nums)
    winning = set(winning_nums)

    matches = sorted(ticket & winning)
    count = len(matches)

    bonus_hit = (
        bonus is not None
        and bonus in ticket
        and bonus not in winning
    )

    if game == "Lotto Max":
        tiers = {
            (7, False): "JACKPOT",
            (6, True): "6/7 + Bonus",
            (6, False): "6/7",
            (5, True): "5/7 + Bonus",
            (5, False): "5/7",
            (4, True): "4/7 + Bonus",
            (4, False): "4/7",
            (3, True): "3/7 + Bonus",
            (3, False): "FREE PLAY (3/7)",
        }
    else:
        tiers = {
            (6, False): "JACKPOT",
            (5, True): "5/6 + Bonus",
            (5, False): "5/6",
            (4, True): "4/6 + Bonus",
            (4, False): "4/6",
            (3, True): "3/6 + Bonus",
            (3, False): "3/6",
            (2, True): "FREE PLAY (2/6 + Bonus)",
        }

    return {
        "matches": matches,
        "match_count": count,
        "bonus_hit": bonus_hit,
        "tier": tiers.get((count, bonus_hit), "No Prize"),
    }


def parse_number_line(text, expected_count, maximum):
    try:
        values = [
            int(x) for x in text.replace(",", " ").split()
        ]
    except ValueError:
        return None, "Enter whole numbers separated by spaces or commas."

    if len(values) != expected_count:
        return None, f"Enter exactly {expected_count} numbers."

    if len(set(values)) != expected_count:
        return None, "Numbers must not repeat."

    if any(n < 1 or n > maximum for n in values):
        return None, f"Numbers must be between 1 and {maximum}."

    return sorted(values), None


# -------------------- DISPLAY HELPERS --------------------

def render_balls(numbers):
    html = '<div class="ballrow">'

    for n in sorted(numbers):
        html += f'<span class="ball">{int(n):02d}</span>'

    html += "</div>"

    st.markdown(html, unsafe_allow_html=True)


def get_pair_table(draws, max_number, top_n=15):
    observed, expected, lift = calculate_pair_stats(
        draws, max_number
    )

    rows = []

    for a in range(max_number):
        for b in range(a + 1, max_number):
            rows.append({
                "Pair": f"{a+1:02d} & {b+1:02d}",
                "Observed Together": int(observed[a, b]),
                "Expected Together": round(float(expected[a, b]), 2),
                "Smoothed Ratio": round(float(lift[a, b]), 3),
            })

    return pd.DataFrame(rows).sort_values(
        ["Smoothed Ratio", "Observed Together"],
        ascending=False,
    ).head(top_n)


def expected_matches_table(game):
    draw_size = GAMES[game]["draw_size"]
    max_number = GAMES[game]["max_number"]
    total = math.comb(max_number, draw_size)

    rows = []

    for k in range(draw_size + 1):
        ways = (
            math.comb(draw_size, k)
            * math.comb(max_number - draw_size, draw_size - k)
        )
        p = ways / total

        if p >= 1e-4:
            prob_str = f"{p * 100:.4f}%"
        else:
            prob_str = f"{p * 100:.6f}%"

        rows.append({
            "Matches": k,
            "Probability": prob_str,
            "1 in": f"1 in {int(round(1 / p)):,}" if p > 0 else "—",
        })

    return pd.DataFrame(rows)


# -------------------- BACKTESTING --------------------

def walk_forward_backtest(
    draws,
    game,
    test_count=50,
    seed=20261217,
    birthday_max=3,
    max_per_group=2,
):
    if len(draws) < 35:
        return pd.DataFrame(), "At least 35 historical draws are recommended."

    start = max(30, len(draws) - int(test_count))
    rng = np.random.default_rng(seed)
    records = []

    for idx in range(start, len(draws)):
        train = draws.iloc[:idx].copy()
        actual = draws.iloc[idx]

        historical_max = int(actual["PoolSize"])
        draw_size = GAMES[game]["draw_size"]

        stats, _ = calculate_number_stats(
            train, historical_max
        )

        _, _, lift = calculate_pair_stats(
            train, historical_max
        )

        strategy, _, _ = generate_best_ticket(
            stats,
            lift,
            historical_max,
            draw_size,
            candidates=1800,
            seed=seed + idx,
            birthday_max=birthday_max,
            max_per_group=max_per_group,
        )

        random_line = sorted(
            rng.choice(
                np.arange(1, historical_max + 1),
                size=draw_size,
                replace=False,
            ).tolist()
        )

        winning = list(actual["Numbers"])
        bonus = actual["Bonus"]

        strategy_eval = evaluate_line(
            game, strategy, winning, bonus
        )

        random_eval = evaluate_line(
            game, random_line, winning, bonus
        )

        records.append({
            "Draw Date": pd.Timestamp(actual["Date"]).date().isoformat(),
            "Eligible Pool": historical_max,
            "Strategy Matches": strategy_eval["match_count"],
            "Random Matches": random_eval["match_count"],
            "Strategy Prize Tier": strategy_eval["tier"],
            "Random Prize Tier": random_eval["tier"],
            "Strategy Ticket": " ".join(
                f"{n:02d}" for n in strategy
            ),
            "Random Ticket": " ".join(
                f"{n:02d}" for n in random_line
            ),
        })

    return pd.DataFrame(records), None


def bootstrap_mean_difference(a, b, seed=17, reps=3000):
    a = np.asarray(a, dtype=float)
    b = np.asarray(b, dtype=float)

    if len(a) == 0 or len(a) != len(b):
        return None

    difference = a - b
    rng = np.random.default_rng(seed)

    samples = rng.choice(
        difference,
        size=(reps, len(difference)),
        replace=True,
    ).mean(axis=1)

    return (
        float(difference.mean()),
        float(np.quantile(samples, 0.025)),
        float(np.quantile(samples, 0.975)),
    )


# -------------------- MAIN APPLICATION --------------------

def main():
    init_db()

    st.markdown(
        '<div class="hero">LottoStat Enterprise</div>',
        unsafe_allow_html=True,
    )

    st.markdown(
        '<div class="subhero">VERSION 7.7 · CANADA LOTTERY ANALYTICS · MOBILE FRIENDLY</div>',
        unsafe_allow_html=True,
    )

    st.markdown("""
    <div class="warning">
    <b>Important:</b> Lottery draws are random and independent.
    Historical statistics cannot predict future winning numbers.
    The combination score is a preference score, not a probability of winning.
    </div>
    """, unsafe_allow_html=True)

    # -------------------- LOAD DATA --------------------

    uploaded = st.sidebar.file_uploader(
        "Upload or replace historical CSV",
        type=["csv"],
    )

    if uploaded is not None:
        raw = pd.read_csv(uploaded)
        source = "Uploaded CSV"
    elif CSV_PATH.exists():
        raw = pd.read_csv(CSV_PATH)
        source = "olg_data.csv"
    else:
        st.error("Could not find olg_data.csv. Upload your historical CSV.")
        st.stop()

    try:
        all_data, report = read_and_prepare(raw)
    except Exception as exc:
        st.error(f"Could not read your CSV: {exc}")
        st.stop()

    if all_data.empty:
        st.error("No valid lottery draws found.")
        st.stop()

    # -------------------- TOP GAME SELECTOR --------------------

    status_cols = st.columns([1.1, 1.25, 1.35, 1.8, 1.15])

    status_cols[0].markdown("**● ENGINE READY**")

    game = status_cols[1].selectbox(
        "Lottery game",
        list(GAMES.keys()),
        label_visibility="collapsed",
        key="main_game",
    )

    game_draws = all_data[
        all_data["Game"] == game
    ].copy()

    game_draws = game_draws.sort_values(
        "Date"
    ).reset_index(drop=True)

    if game_draws.empty:
        st.error(f"No valid historical draws found for {game}.")
        st.stop()

    latest_date = pd.Timestamp(game_draws["Date"].max())
    first_date = pd.Timestamp(game_draws["Date"].min())

    current_max = pool_size_for(game, latest_date)
    draw_size = GAMES[game]["draw_size"]

    status_cols[2].markdown(
        f"**{len(game_draws):,} valid draws**"
    )

    status_cols[3].markdown(
        f"**{first_date:%Y-%m-%d} → {latest_date:%Y-%m-%d}**"
    )

    status_cols[4].markdown(
        f"**Pool: 1–{current_max}**"
    )

    st.caption(f"Historical data source: {source}")

    # -------------------- SIDEBAR SETTINGS --------------------

    with st.sidebar:
        st.markdown("## ⚙️ Ticket Settings")

        birthday_max = st.slider(
            "Maximum numbers 1–31",
            0,
            draw_size,
            min(3, draw_size),
            help="A ticket preference, not a prediction.",
        )

        max_per_group = st.slider(
            "Maximum per decade group",
            2,
            4,
            2,
            help="Minimum 2 is required — no valid ticket can exist with 1 per group.",
        )

        candidate_count = st.select_slider(
            "Combination search size",
            options=[2000, 5000, 12000, 20000, 30000],
            value=12000,
        )

        st.caption(
            "A larger search checks more combinations but takes longer."
        )

    # -------------------- ANALYSIS --------------------

    stats, meta = calculate_number_stats(
        game_draws,
        current_max,
        recent_window=50,
    )

    _, _, pair_lift = calculate_pair_stats(
        game_draws,
        current_max,
    )

    # -------------------- NAVIGATION --------------------

    tabs = st.tabs([
        "🎟️ Recommended",
        "📊 Frequency",
        "🧪 Backtest",
        "💾 Saved",
        "🧠 Intelligence",
        "🔎 Ticket Audit",
        "🛡️ Data Quality",
    ])

    # =========================================================
    # TAB 1: RECOMMENDED TICKET
    # =========================================================

    with tabs[0]:

        st.subheader("Recommended ticket")

        st.write(
            "The engine evaluates historical number statistics, "
            "smoothed pairs and your selected ticket preferences."
        )

        if st.button(
            "GENERATE RECOMMENDED TICKET",
            type="primary",
            use_container_width=True,
        ):

            with st.spinner(
                "Analyzing historical data and combinations..."
            ):

                generation_seed = secrets.randbelow(2147483647)

                ticket, score, breakdown = generate_best_ticket(
                    stats,
                    pair_lift,
                    current_max,
                    draw_size,
                    candidates=candidate_count,
                    seed=generation_seed,
                    birthday_max=birthday_max,
                    max_per_group=max_per_group,
                )

            st.session_state["v73_ticket"] = ticket
            st.session_state["v73_game"] = game
            st.session_state["v73_score"] = score
            st.session_state["v73_breakdown"] = breakdown
            st.session_state["v73_actual_seed"] = generation_seed
            st.session_state["v73_generated"] = datetime.now().strftime(
                "%Y-%m-%d %H:%M:%S"
            )

        if (
            st.session_state.get("v73_game") == game
            and st.session_state.get("v73_ticket")
        ):

            ticket = st.session_state["v73_ticket"]

            st.markdown(
                '<div class="ticket">',
                unsafe_allow_html=True,
            )

            st.markdown(
                f"**{game.upper()} · RECOMMENDED COMBINATION**"
            )

            render_balls(ticket)

            c1, c2, c3, c4 = st.columns(4)

            c1.metric("Numbers", len(ticket))
            c2.metric("Sum", sum(ticket))
            c3.metric("Range", max(ticket) - min(ticket))
            c4.metric(
                "Preference score",
                f"{st.session_state['v73_score']:.1f}/100",
            )

            st.markdown("</div>", unsafe_allow_html=True)

            st.caption(
                f"Generated: {st.session_state['v73_generated']} "
                f"· Seed: {st.session_state['v73_actual_seed']}"
            )

            valid, message = ticket_rule_check(
                ticket,
                birthday_max,
                max_per_group,
            )

            if valid:
                st.success("All selected ticket preferences passed.")
            else:
                st.warning(message)

            st.markdown(
                "#### Real odds for this ticket "
                "(no strategy can change these)"
            )
            st.dataframe(
                expected_matches_table(game),
                use_container_width=True,
                hide_index=True,
            )
            expected_per_line = (
                GAMES[game]["draw_size"] ** 2 / GAMES[game]["max_number"]
            )
            st.caption(
                f"Expected matches per line for {game} is **{expected_per_line:.3f}**. "
                "Every valid ticket — including Quick Pick — has the same "
                "probability of winning at each tier."
            )

            st.markdown("#### Why these numbers were selected")

            ticket_rows = stats[
                stats["Number"].isin(ticket)
            ].sort_values("Number")

            st.dataframe(
                ticket_rows[[
                    "Number",
                    "Rank",
                    "Observed",
                    "Expected",
                    "Eligible Draws",
                    "Z-Score",
                    "Obs/Exp",
                    "Recent Observed",
                    "Gap",
                    "Ratio Last 20",
                    "Ratio Last 50",
                    "Ratio Last 100",
                    "Ratio Last 200",
                    "Ratio Last 500",
                ]],
                use_container_width=True,
                hide_index=True,
            )

            st.markdown("#### Score breakdown")

            st.dataframe(
                pd.DataFrame(
                    list(st.session_state["v73_breakdown"].items()),
                    columns=["Component", "Score"],
                ),
                use_container_width=True,
                hide_index=True,
            )

            st.caption(
                "The descriptive score is a *preference fit* based on historical "
                "frequency and your distribution rules. Under a fair draw, "
                "every valid ticket — including a Quick Pick — has identical "
                "1-in-K probability of winning. A high score is not a higher "
                "win chance."
            )

            st.divider()

            draw_date = st.date_input(
                "Target draw date",
                value=date.today(),
                key="v73_draw_date",
            )

            if st.button("SAVE RECOMMENDED TICKET"):

                bid = save_ticket_batch(
                    game,
                    draw_date,
                    int(st.session_state["v73_actual_seed"]),
                    [ticket],
                    "Version 7.7 recommended combination",
                )

                st.success(f"Ticket saved. Reference: {bid}")

            with st.expander("Generate multi-line slip"):

                line_count = st.radio(
                    "Number of lines",
                    [4, 8],
                    horizontal=True,
                    key="v73_line_count",
                )

                if st.button("GENERATE MULTI-LINE SLIP"):

                    slip_seed = secrets.randbelow(2147483647)

                    lines = generate_multi_line_slip(
                        stats,
                        pair_lift,
                        current_max,
                        draw_size,
                        lines=line_count,
                        seed=slip_seed,
                        birthday_max=birthday_max,
                        max_per_group=max_per_group,
                    )

                    st.session_state["v73_slip"] = lines
                    st.session_state["v73_slip_game"] = game
                    st.session_state["v73_slip_seed"] = slip_seed

            if (
                st.session_state.get("v73_slip_game") == game
                and st.session_state.get("v73_slip")
            ):

                lines = st.session_state["v73_slip"]

                st.markdown("**Generated lines**")

                for i, line in enumerate(lines, 1):
                    st.write(
                        f"Line {i}: "
                        + " · ".join(f"{n:02d}" for n in line)
                    )

                slip_date = st.date_input(
                    "Slip draw date",
                    value=date.today(),
                    key="v73_slip_date",
                )

                if st.button("SAVE MULTI-LINE SLIP"):

                    bid = save_ticket_batch(
                        game,
                        slip_date,
                        st.session_state["v73_slip_seed"],
                        lines,
                        "Version 7.7 multi-line slip",
                    )

                    st.success(f"Slip saved. Reference: {bid}")

        else:
            st.info(
                "Click Generate Recommended Ticket to create your numbers."
            )

    # =========================================================
    # TAB 2: FREQUENCY
    # =========================================================

    with tabs[1]:

        st.subheader("Historical frequency analysis")

        st.caption(
            f"{len(game_draws):,} valid draws · "
            f"{first_date:%Y-%m-%d} to {latest_date:%Y-%m-%d}"
        )

        sort_by = st.selectbox(
            "Sort numbers by",
            [
                "Descriptive Score",
                "Z-Score",
                "Observed",
                "Recent Ratio",
                "Gap",
            ],
        )

        display = stats.sort_values(
            sort_by,
            ascending=(sort_by == "Gap"),
        )

        st.dataframe(
            display,
            use_container_width=True,
            hide_index=True,
        )

        st.download_button(
            "DOWNLOAD FREQUENCY CSV",
            stats.to_csv(index=False).encode("utf-8"),
            f"{game.lower().replace(' ', '_')}_frequency.csv",
            "text/csv",
        )

        chart_df = stats.sort_values("Number").set_index("Number")

        st.markdown("#### Historical appearances")
        st.bar_chart(chart_df["Observed"])

        st.markdown("#### Recent frequency ratio")
        st.bar_chart(chart_df["Recent Ratio"])

        st.markdown(
            "#### Observed vs Expected — the only chart that matters"
        )
        oe_chart = stats.sort_values("Number").set_index("Number")[
            ["Observed", "Expected"]
        ]
        st.bar_chart(oe_chart)
        st.caption(
            "For a fair machine, the two bars hug each other for every number. "
            "Visible divergence would be the only reason to suspect bias — "
            "you won't see it, because lotteries are audited to be random."
        )

    # =========================================================
    # TAB 3: BACKTESTING
    # =========================================================

    with tabs[2]:

        st.subheader("Walk-forward backtesting")

        st.write(
            "Each test ticket is generated using only historical draws "
            "that occurred before the test draw. The sidebar settings "
            "(birthday max, group cap) are applied identically to both "
            "the recommended ticket and each backtest ticket."
        )

        maximum_tests = max(
            15,
            min(500, len(game_draws) - 30),
        )

        test_count = st.slider(
            "Number of historical draws to test",
            min_value=15,
            max_value=maximum_tests,
            value=min(50, maximum_tests),
            step=5,
        )

        if st.button(
            "RUN WALK-FORWARD BACKTEST",
            type="primary",
        ):

            with st.spinner(
                "Running historical tests. Please wait..."
            ):

                result, error = walk_forward_backtest(
                    game_draws,
                    game,
                    test_count,
                    20261217,
                    birthday_max=birthday_max,
                    max_per_group=max_per_group,
                )

            if error:
                st.warning(error)
            else:
                st.session_state["v73_backtest"] = result
                st.session_state["v73_backtest_game"] = game

        if (
            st.session_state.get("v73_backtest_game") == game
            and isinstance(
                st.session_state.get("v73_backtest"),
                pd.DataFrame,
            )
        ):

            result = st.session_state["v73_backtest"]

            a = result["Strategy Matches"].to_numpy()
            b = result["Random Matches"].to_numpy()

            difference = bootstrap_mean_difference(a, b)

            c1, c2, c3, c4 = st.columns(4)

            c1.metric("Test draws", len(result))
            c2.metric("Strategy average", f"{a.mean():.3f}")
            c3.metric("Random average", f"{b.mean():.3f}")
            c4.metric("Strategy best", f"{a.max()} matches")

            if difference:
                st.write(
                    f"Mean difference: {difference[0]:+.3f} "
                    f"(95% interval: {difference[1]:+.3f} "
                    f"to {difference[2]:+.3f})"
                )
                st.caption(
                    "If the 95% interval includes zero, the strategy and "
                    "random perform identically — which is the expected "
                    "outcome for a fair lottery."
                )

            st.dataframe(
                result,
                use_container_width=True,
                hide_index=True,
            )

            st.download_button(
                "DOWNLOAD BACKTEST CSV",
                result.to_csv(index=False).encode("utf-8"),
                "lottostat_backtest.csv",
                "text/csv",
            )

            st.caption(
                "Past performance does not establish future performance."
            )

    # =========================================================
    # TAB 4: SAVED TICKETS
    # =========================================================

    with tabs[3]:

        st.subheader("Saved tickets")

        saved = load_ticket_batches(game)

        if not saved:
            st.info("No saved tickets for this game yet.")

        else:
            summary = []

            for item in saved:
                try:
                    payload = json.loads(item["tickets_json"])
                    lines = extract_saved_lines(payload)
                    line_text = " | ".join(
                        " ".join(f"{int(n):02d}" for n in line)
                        for line in lines
                    )
                except Exception:
                    line_text = "Could not read ticket"

                summary.append({
                    "Batch ID": item["batch_id"],
                    "Draw date": item["draw_date"],
                    "Generated": item["generated_at"],
                    "Seed": item["generation_seed"],
                    "Ticket lines": line_text,
                })

            st.dataframe(
                pd.DataFrame(summary),
                use_container_width=True,
                hide_index=True,
            )

            selected_id = st.selectbox(
                "Select saved batch",
                [x["batch_id"] for x in saved],
            )

            selected = next(
                x for x in saved
                if x["batch_id"] == selected_id
            )

            try:
                payload = json.loads(selected["tickets_json"])
                lines = extract_saved_lines(payload)

                st.markdown("**Saved ticket details**")

                for i, line in enumerate(lines, 1):
                    st.write(
                        f"Line {i}: "
                        + " · ".join(f"{int(n):02d}" for n in line)
                    )

            except Exception as exc:
                st.error(f"Could not read saved batch: {exc}")

            confirm_delete = st.checkbox(
                "I confirm that I want to delete this saved batch."
            )

            if st.button(
                "DELETE SELECTED BATCH",
                disabled=not confirm_delete,
            ):
                delete_ticket_batch(selected_id)
                st.success("Saved batch deleted.")
                st.rerun()

        st.divider()
        st.markdown("#### 💰 Spend & prize tracker")
        st.caption(
            "The only honest performance measure. Log every ticket you buy "
            "and every prize you win. Over weeks and months the net line "
            "will show the truth about expected value."
        )

        c1, c2, c3 = st.columns(3)

        spend_cost = c1.number_input(
            "Ticket cost ($)",
            0.0, 100.0, 3.0, 0.5,
            key="spend_cost",
        )
        spend_prize = c2.number_input(
            "Prize won ($)",
            0.0, 100000.0, 0.0, 1.0,
            key="spend_prize",
        )
        spend_game_sel = c3.selectbox(
            "Game",
            list(GAMES.keys()),
            index=list(GAMES.keys()).index(game),
            key="spend_game_sel",
        )

        spend_note = st.text_input(
            "Note (optional)",
            value="",
            key="spend_note",
        )

        if st.button("LOG TICKET"):
            with db_connect() as conn:
                conn.execute(
                    "INSERT INTO ticket_log "
                    "(date, game, cost, prize, note) "
                    "VALUES (?, ?, ?, ?, ?)",
                    (
                        datetime.now().isoformat(timespec="seconds"),
                        spend_game_sel,
                        float(spend_cost),
                        float(spend_prize),
                        spend_note,
                    ),
                )
                conn.commit()
            st.success("Ticket logged.")

        try:
            with db_connect() as conn:
                spend_df = pd.read_sql(
                    "SELECT id, date, game, cost, prize, note "
                    "FROM ticket_log ORDER BY id DESC",
                    conn,
                )
        except Exception:
            spend_df = pd.DataFrame()

        if not spend_df.empty:
            spend_df["net"] = spend_df["prize"] - spend_df["cost"]

            st.dataframe(
                spend_df,
                use_container_width=True,
                hide_index=True,
            )

            m1, m2, m3 = st.columns(3)
            m1.metric("Total spend", f"${spend_df['cost'].sum():.2f}")
            m2.metric("Total prizes", f"${spend_df['prize'].sum():.2f}")
            m3.metric(
                "Net (prizes − spend)",
                f"${spend_df['net'].sum():+.2f}",
            )
        else:
            st.info("No tickets logged yet.")

    # =========================================================
    # TAB 5: INTELLIGENCE
    # =========================================================

    with tabs[4]:

        st.subheader("Historical intelligence dashboard")

        st.write("These are historical descriptions, not forecasts.")

        hot = stats.sort_values(
            "Z-Score", ascending=False
        ).head(5)

        cold = stats.sort_values(
            "Z-Score", ascending=True
        ).head(5)

        overdue = stats.sort_values(
            "Gap", ascending=False
        ).head(5)

        c1, c2, c3 = st.columns(3)

        c1.markdown("**Highest historical Z-scores**")
        c1.write(", ".join(
            f"{int(n):02d}" for n in hot["Number"]
        ))

        c2.markdown("**Lowest historical Z-scores**")
        c2.write(", ".join(
            f"{int(n):02d}" for n in cold["Number"]
        ))

        c3.markdown("**Longest current gaps**")
        c3.write(", ".join(
            f"{int(n):02d}" for n in overdue["Number"]
        ))

        st.markdown("#### Consistent descriptive rankings")

        st.dataframe(
            stats[[
                "Number",
                "Eligible Draws",
                "Ratio Last 20",
                "Ratio Last 50",
                "Ratio Last 100",
                "Ratio Last 200",
                "Ratio Last 500",
                "Descriptive Score",
            ]].sort_values(
                "Descriptive Score",
                ascending=False,
            ).head(15),
            use_container_width=True,
            hide_index=True,
        )

        st.markdown("#### Historical number pairs")

        st.dataframe(
            get_pair_table(game_draws, current_max, 20),
            use_container_width=True,
            hide_index=True,
        )

        st.markdown("#### Historical diagnostic")

        st.metric(
            "Chi-square statistic",
            f"{meta['chi_square']:.2f}",
        )

        st.caption(
            "A descriptive statistic, not proof of fairness or a prediction."
        )

    # =========================================================
    # TAB 6: TICKET AUDIT
    # =========================================================

    with tabs[5]:

        st.subheader("Ticket audit and prize checker")

        audit_game = st.selectbox(
            "Game for ticket audit",
            list(GAMES.keys()),
            index=list(GAMES.keys()).index(game),
            key="audit_game",
        )

        audit_count = GAMES[audit_game]["draw_size"]
        audit_max = GAMES[audit_game]["max_number"]

        c1, c2 = st.columns(2)

        with c1:
            winning_text = st.text_input(
                "Winning numbers",
                value=(
                    "14 33 34 35 38 47 50"
                    if audit_game == "Lotto Max"
                    else "6 17 24 25 41 46"
                ),
            )

        with c2:
            bonus_value = st.number_input(
                "Bonus number (0 if none)",
                min_value=0,
                max_value=audit_max,
                value=7 if audit_game == "Lotto Max" else 32,
            )

        ticket_text = st.text_area(
            "Your ticket lines (one line per row)",
            height=150,
            placeholder="Enter your numbers here, one ticket per line.",
        )

        if st.button("CHECK TICKETS", type="primary"):

            winning, error = parse_number_line(
                winning_text,
                audit_count,
                audit_max,
            )

            if error:
                st.error(error)

            else:
                rows = []
                bonus = bonus_value if bonus_value > 0 else None

                for i, text in enumerate(ticket_text.splitlines(), 1):
                    if not text.strip():
                        continue

                    line, line_error = parse_number_line(
                        text,
                        audit_count,
                        audit_max,
                    )

                    if line_error:
                        rows.append({
                            "Line": i,
                            "Numbers": text,
                            "Matches": "—",
                            "Matched numbers": "—",
                            "Bonus hit": "—",
                            "Result": f"Invalid: {line_error}",
                        })
                        continue

                    result = evaluate_line(
                        audit_game,
                        line,
                        winning,
                        bonus,
                    )

                    rows.append({
                        "Line": i,
                        "Numbers": " ".join(
                            f"{n:02d}" for n in line
                        ),
                        "Matches": result["match_count"],
                        "Matched numbers": ", ".join(
                            map(str, result["matches"])
                        ) or "—",
                        "Bonus hit": (
                            "Yes" if result["bonus_hit"] else "No"
                        ),
                        "Result": result["tier"],
                    })

                if rows:
                    st.dataframe(
                        pd.DataFrame(rows),
                        use_container_width=True,
                        hide_index=True,
                    )
                else:
                    st.warning("Enter at least one ticket line.")

    # =========================================================
    # TAB 7: DATA QUALITY
    # =========================================================

    with tabs[6]:

        st.subheader("Historical data quality")

        c1, c2, c3, c4 = st.columns(4)

        c1.metric("CSV rows", report["input_rows"])
        c2.metric("Valid draws", report["valid_rows"])
        c3.metric("Excluded rows", report["invalid_rows"])
        c4.metric("Duplicates", report["duplicate_rows"])

        st.write(f"Data source: **{source}**")
        st.write(f"Latest draw: **{latest_date:%Y-%m-%d}**")
        st.write(f"Current number pool: **1–{current_max}**")

        if report["issues"]:
            for issue in report["issues"]:
                st.warning(issue)
        else:
            st.success("No validation warnings detected.")

        st.markdown("#### Recent imported draws")

        recent = game_draws.tail(15).copy()

        recent["Numbers"] = recent["Numbers"].apply(
            lambda x: " ".join(f"{n:02d}" for n in x)
        )

        st.dataframe(
            recent[[
                "Date",
                "Game",
                "Numbers",
                "Bonus",
                "PoolSize",
            ]],
            use_container_width=True,
            hide_index=True,
        )

        cleaned = game_draws.copy()

        cleaned["Numbers"] = cleaned["Numbers"].apply(
            lambda x: " ".join(map(str, x))
        )

        st.download_button(
            "DOWNLOAD CLEANED HISTORICAL DATA",
            cleaned.to_csv(index=False).encode("utf-8"),
            f"{game.lower().replace(' ', '_')}_cleaned.csv",
            "text/csv",
        )

    # -------------------- FOOTER --------------------

    st.markdown("---")

    st.caption(
        "LottoStat Enterprise 7.7 · Classic Lottery Portal Theme · "
        "Mobile-friendly design · Local CSV and SQLite storage · "
        "For historical analysis and entertainment."
    )


if __name__ == "__main__":
    main()
