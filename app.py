import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, r2_score
from sklearn.model_selection import train_test_split

st.set_page_config(page_title="EcoMix AI", page_icon="🌿", layout="wide")

FEATURES = [
    "cement",
    "slag",
    "fly_ash",
    "water",
    "superplasticizer",
    "coarse_aggregate",
    "fine_aggregate",
    "age",
]
TARGET = "compressive_strength"

EMISSION_FACTORS = {
    "cement": 0.9,
    "slag": 0.07,
    "fly_ash": 0.02,
    "water": 0.0003,
    "superplasticizer": 2.5,
    "coarse_aggregate": 0.005,
    "fine_aggregate": 0.005,
}
COST_FACTORS = {
    "cement": 0.12,
    "slag": 0.06,
    "fly_ash": 0.04,
    "water": 0.001,
    "superplasticizer": 1.5,
    "coarse_aggregate": 0.015,
    "fine_aggregate": 0.015,
}


def inject_css():
    st.markdown(
        """
        <style>
            .hero {padding: 1rem 1.2rem; border:1px solid rgba(120,120,120,.2); border-radius:16px; margin-bottom:1rem;
                   background:linear-gradient(135deg, rgba(46,125,91,0.12), rgba(47,111,159,0.08));}
            .hero-title{font-size:2rem;font-weight:800;}
            .hero-sub{color:#2e7d5b;font-weight:600;}
            .card{padding:.8rem 1rem; border:1px solid rgba(120,120,120,.2); border-radius:14px; margin-bottom:.8rem;}
            .kpi-label{font-size:.82rem; color:#6b7280;}
            .kpi-val{font-size:1.35rem; font-weight:700; color:#2e7d5b;}
        </style>
        """,
        unsafe_allow_html=True,
    )


def sanitize(col: str) -> str:
    text = col.strip().lower()
    for ch in ["(", ")", "/", "-", ".", ","]:
        text = text.replace(ch, " ")
    return "_".join(text.split())


def map_columns(df: pd.DataFrame) -> pd.DataFrame:
    df = df.rename(columns={c: sanitize(c) for c in df.columns})
    mapped = {}
    for col in df.columns:
        if "cement" in col:
            mapped[col] = "cement"
        elif "blast" in col or "slag" in col:
            mapped[col] = "slag"
        elif "fly" in col and "ash" in col:
            mapped[col] = "fly_ash"
        elif "water" in col:
            mapped[col] = "water"
        elif "super" in col or "plasticizer" in col:
            mapped[col] = "superplasticizer"
        elif "coarse" in col:
            mapped[col] = "coarse_aggregate"
        elif "fine" in col:
            mapped[col] = "fine_aggregate"
        elif "age" in col:
            mapped[col] = "age"
        elif "strength" in col:
            mapped[col] = TARGET
    return df.rename(columns=mapped)


@st.cache_data
def load_dataset_from_path(path: str) -> pd.DataFrame:
    return normalize_dataset(pd.read_csv(path))


def load_dataset_from_upload(file) -> pd.DataFrame:
    return normalize_dataset(pd.read_csv(file))


def normalize_dataset(df: pd.DataFrame) -> pd.DataFrame:
    df = map_columns(df)
    required = FEATURES + [TARGET]
    missing = [c for c in required if c not in df.columns]
    if missing:
        raise ValueError(f"Missing required columns: {missing}")
    return df[required].dropna().copy()


@st.cache_resource
def train_model(df: pd.DataFrame):
    x = df[FEATURES]
    y = df[TARGET]
    x_train, x_test, y_train, y_test = train_test_split(x, y, test_size=0.2, random_state=42)
    model = RandomForestRegressor(n_estimators=300, random_state=42, n_jobs=-1)
    model.fit(x_train, y_train)
    pred = model.predict(x_test)
    return model, {"r2": r2_score(y_test, pred), "mae": mean_absolute_error(y_test, pred)}


def min_max_norm(s: pd.Series) -> pd.Series:
    s_min, s_max = s.min(), s.max()
    if s_max - s_min == 0:
        return pd.Series(0.0, index=s.index)
    return (s - s_min) / (s_max - s_min)


def estimate_co2(df: pd.DataFrame) -> pd.Series:
    out = pd.Series(0.0, index=df.index)
    for mat, factor in EMISSION_FACTORS.items():
        out += df[mat] * factor
    return out


def estimate_cost(df: pd.DataFrame) -> pd.Series:
    out = pd.Series(0.0, index=df.index)
    for mat, factor in COST_FACTORS.items():
        out += df[mat] * factor
    return out


def generate_candidates(df: pd.DataFrame, n: int) -> pd.DataFrame:
    rng = np.random.default_rng(42)
    ranges = {c: (df[c].min(), df[c].max()) for c in FEATURES}
    cand = pd.DataFrame({c: rng.uniform(lo, hi, n) for c, (lo, hi) in ranges.items()})
    cand["age"] = np.clip(np.round(cand["age"]), 1, None)
    return cand


def pick_best(feasible: pd.DataFrame, priority: str) -> pd.Series:
    if priority == "Lowest CO2":
        return feasible.loc[feasible["estimated_co2"].idxmin()]
    if priority == "Lowest Cost":
        return feasible.loc[feasible["estimated_cost"].idxmin()]
    score = (
        0.45 * min_max_norm(feasible["predicted_strength"])
        + 0.30 * (1 - min_max_norm(feasible["estimated_co2"]))
        + 0.25 * (1 - min_max_norm(feasible["estimated_cost"]))
    )
    return feasible.loc[score.idxmax()]


def kpi_card(title: str, value: str):
    st.markdown(
        f'<div class="card"><div class="kpi-label">{title}</div><div class="kpi-val">{value}</div></div>',
        unsafe_allow_html=True,
    )


def main():
    inject_css()
    st.markdown(
        """
        <div class="hero">
            <div class="hero-title">EcoMix AI</div>
            <div class="hero-sub">AI-Powered Sustainable Concrete Mix Optimization</div>
            <div>Decision-support dashboard for strength, CO2, and cost trade-off optimization.</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.sidebar.header("Controls")
    min_strength = st.sidebar.slider("Minimum compressive strength (MPa)", 5.0, 100.0, 35.0, 1.0)
    max_co2 = st.sidebar.slider("Maximum CO2", 50.0, 900.0, 400.0, 10.0)
    max_cost = st.sidebar.slider("Maximum cost", 20.0, 300.0, 150.0, 5.0)
    priority = st.sidebar.selectbox("Priority", ["Lowest CO2", "Lowest Cost", "Best Balance"])
    n_candidates = st.sidebar.slider("Candidate mixes", 1000, 20000, 5000, 1000)
    st.sidebar.divider()
    uploaded_file = st.sidebar.file_uploader(
        "Upload concrete_data.csv",
        type=["csv"],
        help="Optional. If provided, this file is used instead of local concrete_data.csv",
    )

    df = None
    data_source = ""
    if uploaded_file is not None:
        try:
            df = load_dataset_from_upload(uploaded_file)
            data_source = "Uploaded CSV"
            st.sidebar.success("Using uploaded dataset.")
        except Exception as exc:
            st.sidebar.error(f"Uploaded file error: {exc}")
    else:
        try:
            df = load_dataset_from_path("concrete_data.csv")
            data_source = "Local file: concrete_data.csv"
            st.sidebar.info("Using local concrete_data.csv")
        except FileNotFoundError:
            st.error("Dataset not found. Upload `concrete_data.csv` from sidebar, or place it in project folder.")
        except Exception as exc:
            st.error(f"Local dataset error: {exc}")

    if df is None:
        st.info("Tip: download the UCI Concrete Compressive Strength dataset and save/upload it as CSV.")
        st.stop()

    st.caption(f"Data source: {data_source} | Rows: {len(df):,}")

    model, metrics = train_model(df)
    if not st.button("Run AI Optimization", type="primary", use_container_width=True):
        st.warning("Set inputs, then click Run AI Optimization.")
        st.stop()

    with st.spinner("Running optimization..."):
        candidates = generate_candidates(df, n_candidates)
        candidates["predicted_strength"] = model.predict(candidates[FEATURES])
        candidates["estimated_co2"] = estimate_co2(candidates)
        candidates["estimated_cost"] = estimate_cost(candidates)
        feasible = candidates[
            (candidates["predicted_strength"] >= min_strength)
            & (candidates["estimated_co2"] <= max_co2)
            & (candidates["estimated_cost"] <= max_cost)
        ].copy()

    if feasible.empty:
        st.error("No feasible mixes found. Relax constraints and rerun.")
        st.stop()

    best = pick_best(feasible, priority)
    st.success(f"Optimization complete. Feasible mixes: {len(feasible):,}")

    c1, c2, c3, c4, c5 = st.columns(5)
    with c1:
        kpi_card("Predicted Strength", f"{best['predicted_strength']:.2f} MPa")
    with c2:
        kpi_card("Estimated CO2", f"{best['estimated_co2']:.2f}")
    with c3:
        kpi_card("Estimated Cost", f"{best['estimated_cost']:.2f}")
    with c4:
        kpi_card("Model R2", f"{metrics['r2']:.3f}")
    with c5:
        kpi_card("Model MAE", f"{metrics['mae']:.2f}")

    st.subheader("Best Recommended Mix")
    rec_cols = FEATURES + ["predicted_strength", "estimated_co2", "estimated_cost"]
    st.dataframe(pd.DataFrame([best[rec_cols]]), use_container_width=True, hide_index=True)

    st.subheader("Top 10 Mixes")
    if priority == "Lowest CO2":
        top10 = feasible.nsmallest(10, "estimated_co2")
    elif priority == "Lowest Cost":
        top10 = feasible.nsmallest(10, "estimated_cost")
    else:
        top10 = feasible.nlargest(10, "predicted_strength")
    st.dataframe(top10[rec_cols].reset_index(drop=True), use_container_width=True)

    st.subheader("Visualizations")
    v1, v2 = st.columns(2)
    with v1:
        fig = px.scatter(
            feasible,
            x="estimated_co2",
            y="estimated_cost",
            color="predicted_strength",
            hover_data=FEATURES,
            title="CO2 vs Cost",
            color_continuous_scale="Viridis",
        )
        st.plotly_chart(fig, use_container_width=True)
    with v2:
        front = feasible[["estimated_co2", "estimated_cost", "predicted_strength"]].copy()
        front["neg_strength"] = -front["predicted_strength"]
        vals = front[["estimated_co2", "estimated_cost", "neg_strength"]].to_numpy()
        keep = np.ones(vals.shape[0], dtype=bool)
        for i, p in enumerate(vals):
            if not keep[i]:
                continue
            dominated = np.all(vals <= p, axis=1) & np.any(vals < p, axis=1)
            keep[dominated] = False
        pareto = feasible[keep]
        pfig = go.Figure()
        pfig.add_trace(go.Scatter(x=feasible["estimated_co2"], y=feasible["estimated_cost"], mode="markers", name="Feasible", marker=dict(size=6, color="rgba(120,120,120,0.35)")))
        pfig.add_trace(go.Scatter(x=pareto["estimated_co2"], y=pareto["estimated_cost"], mode="markers+lines", name="Pareto Front", marker=dict(size=7, color="#2e7d5b"), line=dict(color="#2e7d5b")))
        pfig.update_layout(title="Pareto-style Frontier", xaxis_title="Estimated CO2", yaxis_title="Estimated Cost")
        st.plotly_chart(pfig, use_container_width=True)


if __name__ == "__main__":
    main()
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, r2_score
from sklearn.model_selection import train_test_split

st.set_page_config(
    page_title="EcoMix AI",
    page_icon="🌿",
    layout="wide",
    initial_sidebar_state="expanded",
)

FEATURES = [
    "cement",
    "slag",
    "fly_ash",
    "water",
    "superplasticizer",
    "coarse_aggregate",
    "fine_aggregate",
    "age",
]
TARGET = "compressive_strength"

DEFAULT_CONSTRAINTS = {
    "min_strength": 35.0,
    "max_co2": 400.0,
    "max_cost": 150.0,
    "priority": "Best Balance",
    "n_candidates": 5000,
}

EMISSION_FACTORS = {
    "cement": 0.9,
    "slag": 0.07,
    "fly_ash": 0.02,
    "water": 0.0003,
    "superplasticizer": 2.5,
    "coarse_aggregate": 0.005,
    "fine_aggregate": 0.005,
}

COST_FACTORS = {
    "cement": 0.12,
    "slag": 0.06,
    "fly_ash": 0.04,
    "water": 0.001,
    "superplasticizer": 1.5,
    "coarse_aggregate": 0.015,
    "fine_aggregate": 0.015,
}

DISPLAY_NAMES = {
    "cement": "Cement",
    "slag": "Blast Furnace Slag",
    "fly_ash": "Fly Ash",
    "water": "Water",
    "superplasticizer": "Superplasticizer",
    "coarse_aggregate": "Coarse Aggregate",
    "fine_aggregate": "Fine Aggregate",
    "age": "Age (days)",
    "predicted_strength": "Predicted Strength (MPa)",
    "estimated_co2": "Estimated CO2",
    "estimated_cost": "Estimated Cost",
}


def inject_custom_css() -> None:
    st.markdown(
        """
        <style>
        :root {
            --eco-primary: #2e7d5b;
            --eco-bg-soft: rgba(76, 159, 112, 0.08);
            --eco-text-muted: #6b7280;
        }
        .main > div { padding-top: 1.2rem; }
        .hero-card {
            border: 1px solid rgba(120, 120, 120, 0.2);
            border-radius: 16px;
            padding: 1.1rem 1.2rem;
            background: linear-gradient(
                135deg,
                rgba(46, 125, 91, 0.11) 0%,
                rgba(47, 111, 159, 0.08) 100%
            );
            margin-bottom: 1rem;
            animation: fadeIn 0.45s ease-in-out;
        }
        .hero-title { font-size: 2rem; font-weight: 800; margin-bottom: 0.2rem; }
        .hero-subtitle { font-size: 1.05rem; color: var(--eco-primary); font-weight: 600; }
        .hero-desc { font-size: 0.95rem; color: var(--eco-text-muted); line-height: 1.45; }
        .soft-card {
            border: 1px solid rgba(120, 120, 120, 0.2);
            border-radius: 14px;
            padding: 0.9rem 1rem;
            background: var(--eco-bg-soft);
            margin-bottom: 0.9rem;
        }
        .kpi-card {
            border: 1px solid rgba(120, 120, 120, 0.2);
            border-radius: 14px;
            padding: 0.9rem 1rem;
            background: rgba(255, 255, 255, 0.04);
            margin-bottom: 0.9rem;
        }
        .kpi-label { color: var(--eco-text-muted); font-size: 0.82rem; margin-bottom: 0.25rem; }
        .kpi-value { font-size: 1.45rem; font-weight: 700; color: var(--eco-primary); }
        .badge {
            display: inline-block;
            border-radius: 999px;
            padding: 0.22rem 0.6rem;
            font-size: 0.74rem;
            font-weight: 600;
            margin-right: 0.35rem;
            border: 1px solid rgba(120, 120, 120, 0.25);
        }
        .badge-success { background: rgba(76, 159, 112, 0.16); }
        .badge-info { background: rgba(47, 111, 159, 0.16); }
        @keyframes fadeIn { from { opacity: 0; } to { opacity: 1; } }
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_hero() -> None:
    st.markdown(
        """
        <div class="hero-card">
            <div class="hero-title">EcoMix AI</div>
            <div class="hero-subtitle">AI-Powered Sustainable Concrete Mix Optimization</div>
            <div class="hero-desc">
                Decision-support platform for low-carbon concrete design.
                Set performance and sustainability constraints, then let AI
                recommend optimized mixes with clear trade-off insights.
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def sanitize_name(col: str) -> str:
    clean = col.strip().lower()
    for ch in ["(", ")", "/", "-", ".", ","]:
        clean = clean.replace(ch, " ")
    return "_".join(clean.split())


def map_to_canonical(df: pd.DataFrame) -> pd.DataFrame:
    df = df.rename(columns={c: sanitize_name(c) for c in df.columns})
    mapped = {}
    for col in df.columns:
        if "cement" in col:
            mapped[col] = "cement"
        elif "blast" in col or "slag" in col:
            mapped[col] = "slag"
        elif "fly" in col and "ash" in col:
            mapped[col] = "fly_ash"
        elif "water" in col:
            mapped[col] = "water"
        elif "super" in col or "plasticizer" in col:
            mapped[col] = "superplasticizer"
        elif "coarse" in col:
            mapped[col] = "coarse_aggregate"
        elif "fine" in col:
            mapped[col] = "fine_aggregate"
        elif "age" in col:
            mapped[col] = "age"
        elif "strength" in col:
            mapped[col] = TARGET
    return df.rename(columns=mapped)


@st.cache_data
def load_dataset(path: str) -> pd.DataFrame:
    df = map_to_canonical(pd.read_csv(path))
    required = FEATURES + [TARGET]
    missing = [c for c in required if c not in df.columns]
    if missing:
        raise ValueError(f"Missing required columns: {missing}")
    return df[required].dropna().copy()


@st.cache_resource
def train_model(df: pd.DataFrame):
    X = df[FEATURES]
    y = df[TARGET]
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
    model = RandomForestRegressor(n_estimators=320, random_state=42, n_jobs=-1)
    model.fit(X_train, y_train)
    y_pred = model.predict(X_test)
    metrics = {"r2": r2_score(y_test, y_pred), "mae": mean_absolute_error(y_test, y_pred)}
    return model, metrics


def min_max_norm(series: pd.Series) -> pd.Series:
    s_min, s_max = series.min(), series.max()
    if s_max - s_min == 0:
        return pd.Series(0.0, index=series.index)
    return (series - s_min) / (s_max - s_min)


def estimate_co2(data: pd.DataFrame) -> pd.Series:
    total = pd.Series(0.0, index=data.index)
    for mat, factor in EMISSION_FACTORS.items():
        total += data[mat] * factor
    return total


def estimate_cost(data: pd.DataFrame) -> pd.Series:
    total = pd.Series(0.0, index=data.index)
    for mat, factor in COST_FACTORS.items():
        total += data[mat] * factor
    return total


def generate_candidates(df: pd.DataFrame, n_candidates: int) -> pd.DataFrame:
    ranges = {c: (df[c].min(), df[c].max()) for c in FEATURES}
    rng = np.random.default_rng(42)
    out = pd.DataFrame({c: rng.uniform(low, high, n_candidates) for c, (low, high) in ranges.items()})
    out["age"] = np.clip(np.round(out["age"]), 1, None)
    return out


def score_feasible(feasible: pd.DataFrame) -> pd.DataFrame:
    scored = feasible.copy()
    scored["strength_norm"] = min_max_norm(scored["predicted_strength"])
    scored["co2_norm"] = min_max_norm(scored["estimated_co2"])
    scored["cost_norm"] = min_max_norm(scored["estimated_cost"])
    scored["balance_score"] = 0.45 * scored["strength_norm"] + 0.30 * (1 - scored["co2_norm"]) + 0.25 * (1 - scored["cost_norm"])
    return scored


def pick_best(scored: pd.DataFrame, priority: str) -> pd.Series:
    if priority == "Lowest CO2":
        return scored.loc[scored["estimated_co2"].idxmin()]
    if priority == "Lowest Cost":
        return scored.loc[scored["estimated_cost"].idxmin()]
    return scored.loc[scored["balance_score"].idxmax()]


def render_kpi_card(title: str, value: str, icon: str, progress_pct: int) -> None:
    st.markdown(
        f"""
        <div class="kpi-card">
            <div class="kpi-label">{icon} {title}</div>
            <div class="kpi-value">{value}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.progress(int(max(0, min(100, progress_pct))))


def render_sidebar_controls(df: pd.DataFrame):
    st.sidebar.header("Control Panel")
    st.sidebar.caption("Set constraints and optimization preference.")

    if st.sidebar.button("Reset to Defaults", use_container_width=True):
        for key, val in DEFAULT_CONSTRAINTS.items():
            st.session_state[key] = val
        st.toast("Inputs reset to default values.", icon="🔄")

    for key, val in DEFAULT_CONSTRAINTS.items():
        st.session_state.setdefault(key, val)

    min_strength = st.sidebar.slider("Minimum compressive strength (MPa)", 5.0, 100.0, float(st.session_state["min_strength"]), 1.0, key="min_strength")
    max_co2 = st.sidebar.slider("Maximum CO2 emissions", 50.0, 900.0, float(st.session_state["max_co2"]), 10.0, key="max_co2")
    max_cost = st.sidebar.slider("Maximum budget / cost", 20.0, 300.0, float(st.session_state["max_cost"]), 5.0, key="max_cost")
    priority = st.sidebar.selectbox("Optimization priority", ["Lowest CO2", "Lowest Cost", "Best Balance"], index=["Lowest CO2", "Lowest Cost", "Best Balance"].index(st.session_state["priority"]), key="priority")
    n_candidates = st.sidebar.slider("Candidate mixes to evaluate", 1000, 20000, int(st.session_state["n_candidates"]), 1000, key="n_candidates")

    if min_strength > df[TARGET].max() * 1.25:
        st.sidebar.warning("Minimum strength is very high for this dataset.")
    if max_co2 < 100:
        st.sidebar.warning("Maximum CO2 is strict and may remove most candidates.")
    if max_cost < 40:
        st.sidebar.warning("Maximum cost is strict and may remove most candidates.")

    return min_strength, max_co2, max_cost, priority, n_candidates


def prepare_recommendations(model, base_df: pd.DataFrame, min_strength: float, max_co2: float, max_cost: float, priority: str, n_candidates: int):
    with st.spinner("Running AI prediction and optimization..."):
        candidates = generate_candidates(base_df, n_candidates)
        candidates["predicted_strength"] = model.predict(candidates[FEATURES])
        candidates["estimated_co2"] = estimate_co2(candidates)
        candidates["estimated_cost"] = estimate_cost(candidates)
        feasible = candidates[
            (candidates["predicted_strength"] >= min_strength)
            & (candidates["estimated_co2"] <= max_co2)
            & (candidates["estimated_cost"] <= max_cost)
        ].copy()
        if feasible.empty:
            return candidates, feasible, pd.DataFrame(), None
        scored = score_feasible(feasible)
        recommended = pick_best(scored, priority)
        if priority == "Lowest CO2":
            scored = scored.sort_values("estimated_co2", ascending=True)
        elif priority == "Lowest Cost":
            scored = scored.sort_values("estimated_cost", ascending=True)
        else:
            scored = scored.sort_values("balance_score", ascending=False)
        return candidates, feasible, scored, recommended


def build_pareto_front(df: pd.DataFrame) -> pd.DataFrame:
    data = df[["estimated_co2", "estimated_cost", "predicted_strength"]].copy()
    data["neg_strength"] = -data["predicted_strength"]
    values = data[["estimated_co2", "estimated_cost", "neg_strength"]].to_numpy()
    is_pareto = np.ones(values.shape[0], dtype=bool)
    for i, point in enumerate(values):
        if not is_pareto[i]:
            continue
        dominates = np.all(values <= point, axis=1) & np.any(values < point, axis=1)
        is_pareto[dominates] = False
    return df[is_pareto]


def render_top_mix_and_rankings(recommended: pd.Series, scored: pd.DataFrame, priority: str):
    st.subheader("Optimization Results")
    st.markdown(f'<span class="badge badge-success">Recommended</span><span class="badge badge-info">Priority: {priority}</span>', unsafe_allow_html=True)
    with st.expander("Best Recommended Concrete Mix", expanded=True):
        rec_df = pd.DataFrame([recommended[FEATURES + ["predicted_strength", "estimated_co2", "estimated_cost"]]])
        st.dataframe(rec_df.rename(columns=DISPLAY_NAMES), use_container_width=True, hide_index=True)
    ranked = scored.copy().reset_index(drop=True)
    ranked.insert(0, "Rank", ranked.index + 1)
    cols = ["Rank"] + FEATURES + ["predicted_strength", "estimated_co2", "estimated_cost", "balance_score"]
    st.dataframe(ranked[[c for c in cols if c in ranked.columns]].head(10).rename(columns=DISPLAY_NAMES), use_container_width=True, hide_index=True)


def render_visualizations(scored: pd.DataFrame):
    c1, c2 = st.columns(2)
    with c1:
        fig_scatter = px.scatter(scored, x="estimated_co2", y="estimated_cost", color="predicted_strength", hover_data=FEATURES, title="CO2 vs Cost (colored by predicted strength)", color_continuous_scale="Viridis")
        st.plotly_chart(fig_scatter, use_container_width=True)
    with c2:
        top_strength = scored.nlargest(12, "predicted_strength").copy().reset_index(drop=True)
        top_strength["mix_id"] = top_strength.index + 1
        fig_strength = px.bar(top_strength, x="mix_id", y="predicted_strength", color="estimated_co2", title="Strength Comparison", labels={"mix_id": "Mix ID"}, color_continuous_scale="Teal")
        st.plotly_chart(fig_strength, use_container_width=True)
    c3, c4 = st.columns(2)
    with c3:
        pareto = build_pareto_front(scored)
        fig_pareto = go.Figure()
        fig_pareto.add_trace(go.Scatter(x=scored["estimated_co2"], y=scored["estimated_cost"], mode="markers", name="Feasible Mixes", marker=dict(size=7, color="rgba(90,90,90,0.35)")))
        fig_pareto.add_trace(go.Scatter(x=pareto["estimated_co2"], y=pareto["estimated_cost"], mode="markers+lines", name="Pareto Front", marker=dict(size=8, color="#2e7d5b"), line=dict(color="#2e7d5b", width=2)))
        fig_pareto.update_layout(title="Pareto-style Trade-off Frontier", xaxis_title="Estimated CO2", yaxis_title="Estimated Cost")
        st.plotly_chart(fig_pareto, use_container_width=True)
    with c4:
        comp = scored.head(1)[FEATURES[:-1]].melt(var_name="material", value_name="quantity").replace({"material": DISPLAY_NAMES})
        fig_pie = px.pie(comp, names="material", values="quantity", title="Material Composition", hole=0.45, color_discrete_sequence=px.colors.sequential.Greens)
        st.plotly_chart(fig_pie, use_container_width=True)


def render_help_panel():
    with st.expander("Help and Documentation", expanded=False):
        st.markdown(
            """
            - Set constraints in the sidebar.
            - Click **Run AI Optimization**.
            - Review KPI cards, ranked mixes, and interactive charts.
            - If no mix appears, relax constraints and run again.
            """
        )


def main():
    inject_custom_css()
    render_hero()
    s1, s2, s3 = st.columns(3)
    s1.info("System Status: Ready")
    s2.caption("Flow: Configure -> Predict -> Optimize")
    s3.caption("Focus: Sustainability + engineering performance")

    try:
        df = load_dataset("concrete_data.csv")
    except FileNotFoundError:
        st.error("Dataset not found. Add `concrete_data.csv` to this folder.")
        st.stop()
    except Exception as exc:
        st.error(f"Data loading error: {exc}")
        st.stop()

    model, metrics = train_model(df)
    min_strength, max_co2, max_cost, priority, n_candidates = render_sidebar_controls(df)

    if not st.button("Run AI Optimization", type="primary", use_container_width=True):
        st.warning("Set your inputs, then click Run AI Optimization.")
        render_help_panel()
        return

    candidates, feasible, scored, rec = prepare_recommendations(model, df, min_strength, max_co2, max_cost, priority, n_candidates)
    st.success(f"Optimization finished. Candidates: {len(candidates):,} | Feasible: {len(feasible):,}")

    if feasible.empty:
        st.error("No feasible mix found. Relax constraints and try again.")
        render_help_panel()
        return

    st.subheader("AI Prediction Section")
    k1, k2, k3, k4, k5 = st.columns(5)
    with k1:
        render_kpi_card("Predicted Strength", f"{rec['predicted_strength']:.2f} MPa", "🏗️", int(min(100, (rec["predicted_strength"] / 80) * 100)))
    with k2:
        render_kpi_card("Estimated CO2", f"{rec['estimated_co2']:.2f}", "🌿", int(max(0, 100 - (rec["estimated_co2"] / 700) * 100)))
    with k3:
        render_kpi_card("Estimated Cost", f"{rec['estimated_cost']:.2f}", "💰", int(max(0, 100 - (rec["estimated_cost"] / 250) * 100)))
    with k4:
        render_kpi_card("Model R2", f"{metrics['r2']:.3f}", "🧠", int(max(0, min(100, metrics["r2"] * 100))))
    with k5:
        render_kpi_card("Model MAE", f"{metrics['mae']:.2f}", "📉", int(max(0, 100 - metrics["mae"] * 2)))

    render_top_mix_and_rankings(rec, scored, priority)
    render_visualizations(scored)
    render_help_panel()


if __name__ == "__main__":
    main()
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, r2_score
from sklearn.model_selection import train_test_split

st.set_page_config(
    page_title="EcoMix AI",
    page_icon="🌿",
    layout="wide",
    initial_sidebar_state="expanded",
)

FEATURES = [
    "cement",
    "slag",
    "fly_ash",
    "water",
    "superplasticizer",
    "coarse_aggregate",
    "fine_aggregate",
    "age",
]
TARGET = "compressive_strength"

DEFAULT_CONSTRAINTS = {
    "min_strength": 35.0,
    "max_co2": 400.0,
    "max_cost": 150.0,
    "priority": "Best Balance",
    "n_candidates": 5000,
}

EMISSION_FACTORS = {
    "cement": 0.9,
    "slag": 0.07,
    "fly_ash": 0.02,
    "water": 0.0003,
    "superplasticizer": 2.5,
    "coarse_aggregate": 0.005,
    "fine_aggregate": 0.005,
}

COST_FACTORS = {
    "cement": 0.12,
    "slag": 0.06,
    "fly_ash": 0.04,
    "water": 0.001,
    "superplasticizer": 1.5,
    "coarse_aggregate": 0.015,
    "fine_aggregate": 0.015,
}

DISPLAY_NAMES = {
    "cement": "Cement",
    "slag": "Blast Furnace Slag",
    "fly_ash": "Fly Ash",
    "water": "Water",
    "superplasticizer": "Superplasticizer",
    "coarse_aggregate": "Coarse Aggregate",
    "fine_aggregate": "Fine Aggregate",
    "age": "Age (days)",
    "predicted_strength": "Predicted Strength (MPa)",
    "estimated_co2": "Estimated CO2",
    "estimated_cost": "Estimated Cost",
}


def inject_custom_css() -> None:
    st.markdown(
        """
        <style>
        :root {
            --eco-primary: #2e7d5b;
            --eco-accent: #4c9f70;
            --eco-info: #2f6f9f;
            --eco-warning: #cc8a00;
            --eco-bg-soft: rgba(76, 159, 112, 0.08);
            --eco-text-muted: #6b7280;
        }
        .main > div { padding-top: 1.2rem; }
        .hero-card {
            border: 1px solid rgba(120, 120, 120, 0.2);
            border-radius: 16px;
            padding: 1.1rem 1.2rem;
            background: linear-gradient(
                135deg,
                rgba(46, 125, 91, 0.11) 0%,
                rgba(47, 111, 159, 0.08) 100%
            );
            margin-bottom: 1rem;
            animation: fadeIn 0.45s ease-in-out;
        }
        .hero-title {
            font-size: 2rem;
            font-weight: 800;
            letter-spacing: 0.2px;
            margin-bottom: 0.2rem;
        }
        .hero-subtitle {
            font-size: 1.05rem;
            color: var(--eco-primary);
            margin-bottom: 0.55rem;
            font-weight: 600;
        }
        .hero-desc {
            font-size: 0.95rem;
            color: var(--eco-text-muted);
            line-height: 1.45;
        }
        .soft-card {
            border: 1px solid rgba(120, 120, 120, 0.2);
            border-radius: 14px;
            padding: 0.9rem 1rem;
            background: var(--eco-bg-soft);
            margin-bottom: 0.9rem;
        }
        .kpi-card {
            border: 1px solid rgba(120, 120, 120, 0.2);
            border-radius: 14px;
            padding: 0.9rem 1rem;
            background: rgba(255, 255, 255, 0.04);
            margin-bottom: 0.9rem;
            animation: fadeIn 0.55s ease-in-out;
        }
        .kpi-label {
            color: var(--eco-text-muted);
            font-size: 0.82rem;
            margin-bottom: 0.25rem;
        }
        .kpi-value {
            font-size: 1.45rem;
            font-weight: 700;
            color: var(--eco-primary);
        }
        .badge {
            display: inline-block;
            border-radius: 999px;
            padding: 0.22rem 0.6rem;
            font-size: 0.74rem;
            font-weight: 600;
            margin-right: 0.35rem;
            margin-bottom: 0.3rem;
            border: 1px solid rgba(120, 120, 120, 0.25);
        }
        .badge-success { background: rgba(76, 159, 112, 0.16); }
        .badge-info { background: rgba(47, 111, 159, 0.16); }
        @keyframes fadeIn {
            from { opacity: 0; transform: translateY(4px); }
            to { opacity: 1; transform: translateY(0); }
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_hero() -> None:
    st.markdown(
        """
        <div class="hero-card">
            <div class="hero-title">EcoMix AI</div>
            <div class="hero-subtitle">AI-Powered Sustainable Concrete Mix Optimization</div>
            <div class="hero-desc">
                Decision-support platform for low-carbon concrete design.
                Set performance and sustainability constraints, then let AI
                recommend optimized mixes with clear trade-off insights.
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def sanitize_name(col: str) -> str:
    clean = col.strip().lower()
    for ch in ["(", ")", "/", "-", ".", ","]:
        clean = clean.replace(ch, " ")
    return "_".join(clean.split())


def map_to_canonical(df: pd.DataFrame) -> pd.DataFrame:
    df = df.rename(columns={c: sanitize_name(c) for c in df.columns})
    mapped = {}
    for col in df.columns:
        if "cement" in col:
            mapped[col] = "cement"
        elif "blast" in col or "slag" in col:
            mapped[col] = "slag"
        elif "fly" in col and "ash" in col:
            mapped[col] = "fly_ash"
        elif "water" in col:
            mapped[col] = "water"
        elif "super" in col or "plasticizer" in col:
            mapped[col] = "superplasticizer"
        elif "coarse" in col:
            mapped[col] = "coarse_aggregate"
        elif "fine" in col:
            mapped[col] = "fine_aggregate"
        elif "age" in col:
            mapped[col] = "age"
        elif "strength" in col:
            mapped[col] = TARGET
    return df.rename(columns=mapped)


@st.cache_data
def load_dataset(path: str) -> pd.DataFrame:
    df = map_to_canonical(pd.read_csv(path))
    required = FEATURES + [TARGET]
    missing = [c for c in required if c not in df.columns]
    if missing:
        raise ValueError(f"Missing required columns: {missing}")
    return df[required].dropna().copy()


@st.cache_resource
def train_model(df: pd.DataFrame):
    X = df[FEATURES]
    y = df[TARGET]
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
    model = RandomForestRegressor(n_estimators=320, random_state=42, n_jobs=-1)
    model.fit(X_train, y_train)
    y_pred = model.predict(X_test)
    metrics = {"r2": r2_score(y_test, y_pred), "mae": mean_absolute_error(y_test, y_pred)}
    return model, metrics


def min_max_norm(series: pd.Series) -> pd.Series:
    s_min, s_max = series.min(), series.max()
    if s_max - s_min == 0:
        return pd.Series(0.0, index=series.index)
    return (series - s_min) / (s_max - s_min)


def estimate_co2(data: pd.DataFrame) -> pd.Series:
    total = pd.Series(0.0, index=data.index)
    for mat, factor in EMISSION_FACTORS.items():
        total += data[mat] * factor
    return total


def estimate_cost(data: pd.DataFrame) -> pd.Series:
    total = pd.Series(0.0, index=data.index)
    for mat, factor in COST_FACTORS.items():
        total += data[mat] * factor
    return total


def generate_candidates(df: pd.DataFrame, n_candidates: int) -> pd.DataFrame:
    ranges = {c: (df[c].min(), df[c].max()) for c in FEATURES}
    rng = np.random.default_rng(42)
    out = pd.DataFrame({c: rng.uniform(low, high, n_candidates) for c, (low, high) in ranges.items()})
    out["age"] = np.clip(np.round(out["age"]), 1, None)
    return out


def score_feasible(feasible: pd.DataFrame) -> pd.DataFrame:
    scored = feasible.copy()
    scored["strength_norm"] = min_max_norm(scored["predicted_strength"])
    scored["co2_norm"] = min_max_norm(scored["estimated_co2"])
    scored["cost_norm"] = min_max_norm(scored["estimated_cost"])
    scored["balance_score"] = 0.45 * scored["strength_norm"] + 0.30 * (1 - scored["co2_norm"]) + 0.25 * (1 - scored["cost_norm"])
    return scored


def pick_best(scored: pd.DataFrame, priority: str) -> pd.Series:
    if priority == "Lowest CO2":
        return scored.loc[scored["estimated_co2"].idxmin()]
    if priority == "Lowest Cost":
        return scored.loc[scored["estimated_cost"].idxmin()]
    return scored.loc[scored["balance_score"].idxmax()]


def render_kpi_card(title: str, value: str, icon: str, progress_pct: int) -> None:
    st.markdown(
        f"""
        <div class="kpi-card">
            <div class="kpi-label">{icon} {title}</div>
            <div class="kpi-value">{value}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.progress(int(max(0, min(100, progress_pct))))


def render_sidebar_controls(df: pd.DataFrame):
    st.sidebar.header("Control Panel")
    st.sidebar.caption("Set constraints and optimization preference.")

    if st.sidebar.button("Reset to Defaults", use_container_width=True):
        for key, val in DEFAULT_CONSTRAINTS.items():
            st.session_state[key] = val
        st.toast("Inputs reset to default values.", icon="🔄")

    for key, val in DEFAULT_CONSTRAINTS.items():
        st.session_state.setdefault(key, val)

    min_strength = st.sidebar.slider(
        "Minimum compressive strength (MPa)",
        min_value=5.0,
        max_value=100.0,
        value=float(st.session_state["min_strength"]),
        step=1.0,
        help="Feasible mixes must meet or exceed this value.",
        key="min_strength",
    )
    max_co2 = st.sidebar.slider(
        "Maximum CO2 emissions",
        min_value=50.0,
        max_value=900.0,
        value=float(st.session_state["max_co2"]),
        step=10.0,
        help="Upper bound for estimated total CO2.",
        key="max_co2",
    )
    max_cost = st.sidebar.slider(
        "Maximum budget / cost",
        min_value=20.0,
        max_value=300.0,
        value=float(st.session_state["max_cost"]),
        step=5.0,
        help="Upper bound for estimated cost.",
        key="max_cost",
    )
    priority = st.sidebar.selectbox(
        "Optimization priority",
        ["Lowest CO2", "Lowest Cost", "Best Balance"],
        index=["Lowest CO2", "Lowest Cost", "Best Balance"].index(st.session_state["priority"]),
        help="Best Balance optimizes strength, CO2, and cost together.",
        key="priority",
    )
    n_candidates = st.sidebar.slider(
        "Candidate mixes to evaluate",
        min_value=1000,
        max_value=20000,
        value=int(st.session_state["n_candidates"]),
        step=1000,
        help="Higher values improve search depth, but run slower.",
        key="n_candidates",
    )

    if min_strength > df[TARGET].max() * 1.25:
        st.sidebar.warning("Minimum strength is very high for this dataset.")
    if max_co2 < 100:
        st.sidebar.warning("Maximum CO2 is strict and may remove most candidates.")
    if max_cost < 40:
        st.sidebar.warning("Maximum cost is strict and may remove most candidates.")

    return min_strength, max_co2, max_cost, priority, n_candidates


def prepare_recommendations(model, base_df: pd.DataFrame, min_strength: float, max_co2: float, max_cost: float, priority: str, n_candidates: int):
    with st.spinner("Running AI prediction and optimization..."):
        candidates = generate_candidates(base_df, n_candidates)
        candidates["predicted_strength"] = model.predict(candidates[FEATURES])
        candidates["estimated_co2"] = estimate_co2(candidates)
        candidates["estimated_cost"] = estimate_cost(candidates)
        feasible = candidates[
            (candidates["predicted_strength"] >= min_strength)
            & (candidates["estimated_co2"] <= max_co2)
            & (candidates["estimated_cost"] <= max_cost)
        ].copy()
        if feasible.empty:
            return candidates, feasible, pd.DataFrame(), None
        scored = score_feasible(feasible)
        recommended = pick_best(scored, priority)
        if priority == "Lowest CO2":
            scored = scored.sort_values("estimated_co2", ascending=True)
        elif priority == "Lowest Cost":
            scored = scored.sort_values("estimated_cost", ascending=True)
        else:
            scored = scored.sort_values("balance_score", ascending=False)
        return candidates, feasible, scored, recommended


def build_pareto_front(df: pd.DataFrame) -> pd.DataFrame:
    data = df[["estimated_co2", "estimated_cost", "predicted_strength"]].copy()
    data["neg_strength"] = -data["predicted_strength"]
    values = data[["estimated_co2", "estimated_cost", "neg_strength"]].to_numpy()
    is_pareto = np.ones(values.shape[0], dtype=bool)
    for i, point in enumerate(values):
        if not is_pareto[i]:
            continue
        dominates = np.all(values <= point, axis=1) & np.any(values < point, axis=1)
        is_pareto[dominates] = False
    return df[is_pareto]


def render_top_mix_and_rankings(recommended: pd.Series, scored: pd.DataFrame, priority: str):
    st.subheader("Optimization Results")
    st.markdown(
        f'<span class="badge badge-success">Recommended</span><span class="badge badge-info">Priority: {priority}</span>',
        unsafe_allow_html=True,
    )
    with st.expander("Best Recommended Concrete Mix", expanded=True):
        rec_df = pd.DataFrame([recommended[FEATURES + ["predicted_strength", "estimated_co2", "estimated_cost"]]])
        st.dataframe(rec_df.rename(columns=DISPLAY_NAMES), use_container_width=True, hide_index=True)

    st.markdown("#### Ranked Alternative Mixes")
    ranked = scored.copy().reset_index(drop=True)
    ranked.insert(0, "Rank", ranked.index + 1)
    cols = ["Rank"] + FEATURES + ["predicted_strength", "estimated_co2", "estimated_cost", "balance_score"]
    st.dataframe(ranked[[c for c in cols if c in ranked.columns]].head(10).rename(columns=DISPLAY_NAMES), use_container_width=True, hide_index=True)


def render_visualizations(scored: pd.DataFrame):
    st.subheader("Interactive Data Visualizations")
    c1, c2 = st.columns(2)
    with c1:
        fig_scatter = px.scatter(
            scored,
            x="estimated_co2",
            y="estimated_cost",
            color="predicted_strength",
            hover_data=FEATURES,
            title="CO2 vs Cost (colored by predicted strength)",
            color_continuous_scale="Viridis",
        )
        st.plotly_chart(fig_scatter, use_container_width=True)
    with c2:
        top_strength = scored.nlargest(12, "predicted_strength").copy().reset_index(drop=True)
        top_strength["mix_id"] = top_strength.index + 1
        fig_strength = px.bar(
            top_strength,
            x="mix_id",
            y="predicted_strength",
            color="estimated_co2",
            title="Strength Comparison (Top 12 by strength)",
            labels={"mix_id": "Mix ID"},
            color_continuous_scale="Teal",
        )
        st.plotly_chart(fig_strength, use_container_width=True)

    c3, c4 = st.columns(2)
    with c3:
        pareto = build_pareto_front(scored)
        fig_pareto = go.Figure()
        fig_pareto.add_trace(go.Scatter(x=scored["estimated_co2"], y=scored["estimated_cost"], mode="markers", name="Feasible Mixes", marker=dict(size=7, color="rgba(90,90,90,0.35)")))
        fig_pareto.add_trace(go.Scatter(x=pareto["estimated_co2"], y=pareto["estimated_cost"], mode="markers+lines", name="Pareto Front", marker=dict(size=8, color="#2e7d5b"), line=dict(color="#2e7d5b", width=2)))
        fig_pareto.update_layout(title="Pareto-style Trade-off Frontier", xaxis_title="Estimated CO2", yaxis_title="Estimated Cost")
        st.plotly_chart(fig_pareto, use_container_width=True)
    with c4:
        comp = scored.head(1)[FEATURES[:-1]].melt(var_name="material", value_name="quantity").replace({"material": DISPLAY_NAMES})
        fig_pie = px.pie(comp, names="material", values="quantity", title="Material Composition (Recommended Mix)", hole=0.45, color_discrete_sequence=px.colors.sequential.Greens)
        st.plotly_chart(fig_pie, use_container_width=True)


def render_scenario_analysis(model, df: pd.DataFrame):
    st.subheader("Scenario Analysis")
    st.markdown('<div class="soft-card">Compare two scenarios side-by-side for fast decisions.</div>', unsafe_allow_html=True)
    left, right = st.columns(2)

    def run(container, name: str):
        with container:
            st.markdown(f"#### {name}")
            s_strength = st.slider(f"{name} - Min Strength", 5.0, 100.0, 35.0, 1.0, key=f"{name}_s")
            s_co2 = st.slider(f"{name} - Max CO2", 50.0, 900.0, 400.0, 10.0, key=f"{name}_c")
            s_cost = st.slider(f"{name} - Max Cost", 20.0, 300.0, 150.0, 5.0, key=f"{name}_k")
            s_priority = st.selectbox(f"{name} - Priority", ["Lowest CO2", "Lowest Cost", "Best Balance"], key=f"{name}_p")
            _, feasible, _, rec = prepare_recommendations(model, df, s_strength, s_co2, s_cost, s_priority, 4000)
            if feasible.empty:
                st.error("No feasible mixes for this scenario.")
                return None
            return {"Scenario": name, "Priority": s_priority, "Predicted Strength": round(rec["predicted_strength"], 2), "Estimated CO2": round(rec["estimated_co2"], 2), "Estimated Cost": round(rec["estimated_cost"], 2), "Feasible Mixes": len(feasible)}

    rows = [r for r in [run(left, "Scenario A"), run(right, "Scenario B")] if r is not None]
    if rows:
        st.markdown("#### Scenario Comparison Summary")
        st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)


def render_help_panel():
    st.subheader("Help and Documentation")
    with st.expander("How to use EcoMix AI", expanded=False):
        st.markdown(
            """
            **Inputs**
            - Minimum compressive strength: target structural performance.
            - Maximum CO2 emissions: sustainability cap.
            - Maximum budget/cost: material budget cap.
            - Priority: `Lowest CO2`, `Lowest Cost`, or `Best Balance`.

            **AI prediction**
            - A Random Forest model predicts compressive strength.
            - Model quality is shown with R2 and MAE.

            **Optimization logic**
            1. Generate random candidate mixes from realistic data ranges.
            2. Predict strength for each mix.
            3. Estimate CO2 and cost.
            4. Filter by your constraints.
            5. Rank and recommend based on priority.
            """
        )


def main():
    inject_custom_css()
    render_hero()

    s1, s2, s3 = st.columns(3)
    s1.info("System Status: Ready")
    s2.caption("Flow: Configure -> Predict -> Optimize -> Compare")
    s3.caption("Focus: Sustainability + engineering performance")

    try:
        df = load_dataset("concrete_data.csv")
    except FileNotFoundError:
        st.error("Dataset not found. Add `concrete_data.csv` to this folder.")
        st.stop()
    except Exception as exc:
        st.error(f"Data loading error: {exc}")
        st.stop()

    model, metrics = train_model(df)
    min_strength, max_co2, max_cost, priority, n_candidates = render_sidebar_controls(df)

    if not st.button("Run AI Optimization", type="primary", use_container_width=True):
        st.warning("Set your inputs, then click Run AI Optimization.")
        render_help_panel()
        return

    candidates, feasible, scored, rec = prepare_recommendations(
        model, df, min_strength, max_co2, max_cost, priority, n_candidates
    )
    st.success(f"Optimization finished. Candidates: {len(candidates):,} | Feasible: {len(feasible):,}")

    if feasible.empty:
        st.error("No feasible mix found. Relax constraints and try again.")
        render_help_panel()
        return

    st.subheader("AI Prediction Section")
    k1, k2, k3, k4, k5 = st.columns(5)
    with k1:
        render_kpi_card("Predicted Strength", f"{rec['predicted_strength']:.2f} MPa", "🏗️", int(min(100, (rec["predicted_strength"] / 80) * 100)))
    with k2:
        render_kpi_card("Estimated CO2", f"{rec['estimated_co2']:.2f}", "🌿", int(max(0, 100 - (rec["estimated_co2"] / 700) * 100)))
    with k3:
        render_kpi_card("Estimated Cost", f"{rec['estimated_cost']:.2f}", "💰", int(max(0, 100 - (rec["estimated_cost"] / 250) * 100)))
    with k4:
        render_kpi_card("Model R2", f"{metrics['r2']:.3f}", "🧠", int(max(0, min(100, metrics["r2"] * 100))))
    with k5:
        render_kpi_card("Model MAE", f"{metrics['mae']:.2f}", "📉", int(max(0, 100 - metrics["mae"] * 2)))

    render_top_mix_and_rankings(rec, scored, priority)
    render_visualizations(scored)
    render_scenario_analysis(model, df)
    render_help_panel()


if __name__ == "__main__":
    main()


st.set_page_config(
    page_title="EcoMix AI",
    page_icon="🌿",
    layout="wide",
    initial_sidebar_state="expanded",
)


FEATURES = [
    "cement",
    "slag",
    "fly_ash",
    "water",
    "superplasticizer",
    "coarse_aggregate",
    "fine_aggregate",
    "age",
]
TARGET = "compressive_strength"

DEFAULT_CONSTRAINTS = {
    "min_strength": 35.0,
    "max_co2": 400.0,
    "max_cost": 150.0,
    "priority": "Best Balance",
    "n_candidates": 5000,
}

EMISSION_FACTORS = {
    "cement": 0.9,
    "slag": 0.07,
    "fly_ash": 0.02,
    "water": 0.0003,
    "superplasticizer": 2.5,
    "coarse_aggregate": 0.005,
    "fine_aggregate": 0.005,
}

COST_FACTORS = {
    "cement": 0.12,
    "slag": 0.06,
    "fly_ash": 0.04,
    "water": 0.001,
    "superplasticizer": 1.5,
    "coarse_aggregate": 0.015,
    "fine_aggregate": 0.015,
}

DISPLAY_NAMES = {
    "cement": "Cement",
    "slag": "Blast Furnace Slag",
    "fly_ash": "Fly Ash",
    "water": "Water",
    "superplasticizer": "Superplasticizer",
    "coarse_aggregate": "Coarse Aggregate",
    "fine_aggregate": "Fine Aggregate",
    "age": "Age (days)",
    "predicted_strength": "Predicted Strength (MPa)",
    "estimated_co2": "Estimated CO2",
    "estimated_cost": "Estimated Cost",
}


def inject_custom_css() -> None:
    """Modern, card-based styling with accessibility-aware contrast."""
    st.markdown(
        """
        <style>
        :root {
            --eco-primary: #2e7d5b;
            --eco-accent: #4c9f70;
            --eco-info: #2f6f9f;
            --eco-warning: #cc8a00;
            --eco-bg-soft: rgba(76, 159, 112, 0.08);
            --eco-text-muted: #6b7280;
        }

        .main > div {
            padding-top: 1.2rem;
        }

        .hero-card {
            border: 1px solid rgba(120, 120, 120, 0.2);
            border-radius: 16px;
            padding: 1.1rem 1.2rem;
            background: linear-gradient(
                135deg,
                rgba(46, 125, 91, 0.11) 0%,
                rgba(47, 111, 159, 0.08) 100%
            );
            margin-bottom: 1rem;
            animation: fadeIn 0.45s ease-in-out;
        }

        .hero-title {
            font-size: 2rem;
            font-weight: 800;
            letter-spacing: 0.2px;
            margin-bottom: 0.2rem;
        }

        .hero-subtitle {
            font-size: 1.05rem;
            color: var(--eco-primary);
            margin-bottom: 0.55rem;
            font-weight: 600;
        }

        .hero-desc {
            font-size: 0.95rem;
            color: var(--eco-text-muted);
            line-height: 1.45;
        }

        .soft-card {
            border: 1px solid rgba(120, 120, 120, 0.2);
            border-radius: 14px;
            padding: 0.9rem 1rem;
            background: var(--eco-bg-soft);
            margin-bottom: 0.9rem;
        }

        .kpi-card {
            border: 1px solid rgba(120, 120, 120, 0.2);
            border-radius: 14px;
            padding: 0.9rem 1rem;
            background: rgba(255, 255, 255, 0.04);
            margin-bottom: 0.9rem;
            animation: fadeIn 0.55s ease-in-out;
        }

        .kpi-label {
            color: var(--eco-text-muted);
            font-size: 0.82rem;
            margin-bottom: 0.25rem;
        }

        .kpi-value {
            font-size: 1.45rem;
            font-weight: 700;
            color: var(--eco-primary);
        }

        .badge {
            display: inline-block;
            border-radius: 999px;
            padding: 0.22rem 0.6rem;
            font-size: 0.74rem;
            font-weight: 600;
            margin-right: 0.35rem;
            margin-bottom: 0.3rem;
            border: 1px solid rgba(120, 120, 120, 0.25);
        }

        .badge-success { background: rgba(76, 159, 112, 0.16); }
        .badge-info { background: rgba(47, 111, 159, 0.16); }
        .badge-warn { background: rgba(204, 138, 0, 0.16); }

        @keyframes fadeIn {
            from { opacity: 0; transform: translateY(4px); }
            to { opacity: 1; transform: translateY(0); }
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_hero() -> None:
    st.markdown(
        """
        <div class="hero-card">
            <div class="hero-title">EcoMix AI</div>
            <div class="hero-subtitle">AI-Powered Sustainable Concrete Mix Optimization</div>
            <div class="hero-desc">
                Decision-support platform for low-carbon concrete design.
                Set performance and sustainability constraints, then let AI
                recommend optimized mixes with clear trade-off insights.
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def sanitize_name(col: str) -> str:
    clean = col.strip().lower()
    for ch in ["(", ")", "/", "-", ".", ","]:
        clean = clean.replace(ch, " ")
    return "_".join(clean.split())


def map_to_canonical(df: pd.DataFrame) -> pd.DataFrame:
    cleaned = {c: sanitize_name(c) for c in df.columns}
    df = df.rename(columns=cleaned)
    mapped = {}
    for col in df.columns:
        if "cement" in col:
            mapped[col] = "cement"
        elif "blast" in col or "slag" in col:
            mapped[col] = "slag"
        elif "fly" in col and "ash" in col:
            mapped[col] = "fly_ash"
        elif "water" in col:
            mapped[col] = "water"
        elif "super" in col or "plasticizer" in col:
            mapped[col] = "superplasticizer"
        elif "coarse" in col:
            mapped[col] = "coarse_aggregate"
        elif "fine" in col:
            mapped[col] = "fine_aggregate"
        elif "age" in col:
            mapped[col] = "age"
        elif "strength" in col:
            mapped[col] = "compressive_strength"
    return df.rename(columns=mapped)


@st.cache_data
def load_dataset(path: str) -> pd.DataFrame:
    df = pd.read_csv(path)
    df = map_to_canonical(df)
    required = FEATURES + [TARGET]
    missing = [c for c in required if c not in df.columns]
    if missing:
        raise ValueError(
            f"Missing required columns after cleaning: {missing}. "
            "Please check concrete_data.csv."
        )
    return df[required].dropna().copy()


@st.cache_resource
def train_model(df: pd.DataFrame):
    X = df[FEATURES]
    y = df[TARGET]
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42
    )
    model = RandomForestRegressor(
        n_estimators=320,
        random_state=42,
        n_jobs=-1,
    )
    model.fit(X_train, y_train)
    y_pred = model.predict(X_test)
    metrics = {
        "r2": r2_score(y_test, y_pred),
        "mae": mean_absolute_error(y_test, y_pred),
    }
    return model, metrics


def min_max_norm(series: pd.Series) -> pd.Series:
    s_min, s_max = series.min(), series.max()
    if s_max - s_min == 0:
        return pd.Series(0.0, index=series.index)
    return (series - s_min) / (s_max - s_min)


def estimate_co2(data: pd.DataFrame) -> pd.Series:
    total = pd.Series(0.0, index=data.index)
    for material, factor in EMISSION_FACTORS.items():
        total += data[material] * factor
    return total


def estimate_cost(data: pd.DataFrame) -> pd.Series:
    total = pd.Series(0.0, index=data.index)
    for material, factor in COST_FACTORS.items():
        total += data[material] * factor
    return total


def generate_candidates(df: pd.DataFrame, n_candidates: int) -> pd.DataFrame:
    ranges = {c: (df[c].min(), df[c].max()) for c in FEATURES}
    rng = np.random.default_rng(42)
    out = pd.DataFrame(
        {col: rng.uniform(low, high, n_candidates) for col, (low, high) in ranges.items()}
    )
    out["age"] = np.clip(np.round(out["age"]), 1, None)
    return out


def score_feasible(feasible: pd.DataFrame) -> pd.DataFrame:
    scored = feasible.copy()
    scored["strength_norm"] = min_max_norm(scored["predicted_strength"])
    scored["co2_norm"] = min_max_norm(scored["estimated_co2"])
    scored["cost_norm"] = min_max_norm(scored["estimated_cost"])
    scored["balance_score"] = (
        0.45 * scored["strength_norm"]
        + 0.30 * (1 - scored["co2_norm"])
        + 0.25 * (1 - scored["cost_norm"])
    )
    return scored


def pick_best(scored: pd.DataFrame, priority: str) -> pd.Series:
    if priority == "Lowest CO2":
        return scored.loc[scored["estimated_co2"].idxmin()]
    if priority == "Lowest Cost":
        return scored.loc[scored["estimated_cost"].idxmin()]
    return scored.loc[scored["balance_score"].idxmax()]


def render_kpi_card(title: str, value: str, icon: str, progress_pct: int) -> None:
    st.markdown(
        f"""
        <div class="kpi-card">
            <div class="kpi-label">{icon} {title}</div>
            <div class="kpi-value">{value}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.progress(int(max(0, min(100, progress_pct))))


def render_sidebar_controls(df: pd.DataFrame):
    st.sidebar.header("Control Panel")
    st.sidebar.caption("Set constraints and optimization preference.")

    if st.sidebar.button("Reset to Defaults", use_container_width=True):
        for key, val in DEFAULT_CONSTRAINTS.items():
            st.session_state[key] = val
        st.toast("Inputs reset to default values.", icon="🔄")

    for key, val in DEFAULT_CONSTRAINTS.items():
        st.session_state.setdefault(key, val)

    min_strength = st.sidebar.slider(
        "Minimum compressive strength (MPa)",
        min_value=5.0,
        max_value=100.0,
        value=float(st.session_state["min_strength"]),
        step=1.0,
        help="Feasible mixes must have predicted strength at or above this value.",
        key="min_strength",
    )
    max_co2 = st.sidebar.slider(
        "Maximum CO2 emissions",
        min_value=50.0,
        max_value=900.0,
        value=float(st.session_state["max_co2"]),
        step=10.0,
        help="Upper bound for estimated total CO2 based on material factors.",
        key="max_co2",
    )
    max_cost = st.sidebar.slider(
        "Maximum budget / cost",
        min_value=20.0,
        max_value=300.0,
        value=float(st.session_state["max_cost"]),
        step=5.0,
        help="Upper bound for estimated total material cost.",
        key="max_cost",
    )
    priority = st.sidebar.selectbox(
        "Optimization priority",
        ["Lowest CO2", "Lowest Cost", "Best Balance"],
        index=["Lowest CO2", "Lowest Cost", "Best Balance"].index(
            st.session_state["priority"]
        ),
        help="Select objective focus. Best Balance optimizes strength, CO2, and cost together.",
        key="priority",
    )
    n_candidates = st.sidebar.slider(
        "Candidate mixes to evaluate",
        min_value=1000,
        max_value=20000,
        value=int(st.session_state["n_candidates"]),
        step=1000,
        help="More candidates can improve optimization quality but may run slower.",
        key="n_candidates",
    )

    with st.sidebar.expander("Quick guidance", expanded=False):
        st.markdown(
            """
            - Increase **Maximum CO2** or **Maximum budget** if no solution appears.
            - Increase **candidate mixes** for deeper search.
            - Use **Best Balance** for presentation-friendly trade-off decisions.
            """
        )

    # Validation and error prevention (heuristics 5 and 9)
    warnings = []
    if min_strength > df[TARGET].max() * 1.25:
        warnings.append("Minimum strength is very high relative to dataset range.")
    if max_co2 < 100:
        warnings.append("Maximum CO2 is strict and may remove most candidates.")
    if max_cost < 40:
        warnings.append("Maximum cost is strict and may remove most candidates.")

    for msg in warnings:
        st.sidebar.warning(msg)

    return min_strength, max_co2, max_cost, priority, n_candidates


def prepare_recommendations(
    model,
    base_df: pd.DataFrame,
    min_strength: float,
    max_co2: float,
    max_cost: float,
    priority: str,
    n_candidates: int,
):
    with st.spinner("Running AI prediction and stochastic optimization..."):
        candidates = generate_candidates(base_df, n_candidates)
        candidates["predicted_strength"] = model.predict(candidates[FEATURES])
        candidates["estimated_co2"] = estimate_co2(candidates)
        candidates["estimated_cost"] = estimate_cost(candidates)

        feasible = candidates[
            (candidates["predicted_strength"] >= min_strength)
            & (candidates["estimated_co2"] <= max_co2)
            & (candidates["estimated_cost"] <= max_cost)
        ].copy()
        if feasible.empty:
            return candidates, feasible, pd.DataFrame(), None

        scored = score_feasible(feasible)
        recommendation = pick_best(scored, priority)
        scored = scored.sort_values(
            by=(
                "estimated_co2"
                if priority == "Lowest CO2"
                else "estimated_cost"
                if priority == "Lowest Cost"
                else "balance_score"
            ),
            ascending=(priority != "Best Balance"),
        )
        return candidates, feasible, scored, recommendation


def build_pareto_front(df: pd.DataFrame) -> pd.DataFrame:
    """
    Pareto set on minimizing CO2 and Cost while maximizing Strength.
    We transform strength into -strength to keep minimization comparison simple.
    """
    data = df[["estimated_co2", "estimated_cost", "predicted_strength"]].copy()
    data["neg_strength"] = -data["predicted_strength"]
    values = data[["estimated_co2", "estimated_cost", "neg_strength"]].to_numpy()

    is_pareto = np.ones(values.shape[0], dtype=bool)
    for i, point in enumerate(values):
        if not is_pareto[i]:
            continue
        dominates = np.all(values <= point, axis=1) & np.any(values < point, axis=1)
        is_pareto[dominates] = False
    return df[is_pareto]


def render_top_mix_and_rankings(recommended: pd.Series, scored: pd.DataFrame, priority: str):
    st.subheader("Optimization Results")
    st.markdown(
        '<span class="badge badge-success">Recommended</span>'
        f'<span class="badge badge-info">Priority: {priority}</span>',
        unsafe_allow_html=True,
    )

    with st.expander("Best Recommended Concrete Mix", expanded=True):
        rec_df = pd.DataFrame([recommended[FEATURES + ["predicted_strength", "estimated_co2", "estimated_cost"]]])
        rec_df = rec_df.rename(columns=DISPLAY_NAMES)
        st.dataframe(rec_df, use_container_width=True, hide_index=True)

    st.markdown("#### Ranked Alternative Mixes")
    ranked = scored.copy().reset_index(drop=True)
    ranked.insert(0, "Rank", ranked.index + 1)
    show_cols = ["Rank"] + FEATURES + ["predicted_strength", "estimated_co2", "estimated_cost", "balance_score"]
    show_cols = [c for c in show_cols if c in ranked.columns]
    st.dataframe(
        ranked[show_cols].head(10).rename(columns=DISPLAY_NAMES),
        use_container_width=True,
        hide_index=True,
    )


def render_visualizations(feasible: pd.DataFrame, scored: pd.DataFrame):
    st.subheader("Interactive Data Visualizations")
    c1, c2 = st.columns(2)

    with c1:
        fig_scatter = px.scatter(
            scored,
            x="estimated_co2",
            y="estimated_cost",
            color="predicted_strength",
            hover_data=FEATURES,
            title="CO2 vs Cost (colored by predicted strength)",
            color_continuous_scale="Viridis",
        )
        st.plotly_chart(fig_scatter, use_container_width=True)

    with c2:
        top_strength = scored.nlargest(12, "predicted_strength").copy().reset_index(drop=True)
        top_strength["mix_id"] = top_strength.index + 1
        fig_strength = px.bar(
            top_strength,
            x="mix_id",
            y="predicted_strength",
            color="estimated_co2",
            title="Strength Comparison (Top 12 by strength)",
            labels={"mix_id": "Mix ID"},
            color_continuous_scale="Teal",
        )
        st.plotly_chart(fig_strength, use_container_width=True)

    c3, c4 = st.columns(2)

    with c3:
        pareto = build_pareto_front(scored)
        fig_pareto = go.Figure()
        fig_pareto.add_trace(
            go.Scatter(
                x=scored["estimated_co2"],
                y=scored["estimated_cost"],
                mode="markers",
                name="Feasible Mixes",
                marker=dict(size=7, color="rgba(90,90,90,0.35)"),
            )
        )
        fig_pareto.add_trace(
            go.Scatter(
                x=pareto["estimated_co2"],
                y=pareto["estimated_cost"],
                mode="markers+lines",
                name="Pareto Front",
                marker=dict(size=8, color="#2e7d5b"),
                line=dict(color="#2e7d5b", width=2),
            )
        )
        fig_pareto.update_layout(
            title="Pareto-style Trade-off Frontier",
            xaxis_title="Estimated CO2",
            yaxis_title="Estimated Cost",
        )
        st.plotly_chart(fig_pareto, use_container_width=True)

    with c4:
        composition = (
            scored[FEATURES[:-1]]
            .head(1)
            .melt(var_name="material", value_name="quantity")
            .replace({"material": DISPLAY_NAMES})
        )
        fig_pie = px.pie(
            composition,
            names="material",
            values="quantity",
            title="Material Composition (Recommended Mix)",
            hole=0.45,
            color_discrete_sequence=px.colors.sequential.Greens,
        )
        st.plotly_chart(fig_pie, use_container_width=True)


def render_scenario_analysis(model, df: pd.DataFrame):
    st.subheader("Scenario Analysis")
    st.markdown(
        '<div class="soft-card">Compare two scenarios side-by-side for fast decision support.</div>',
        unsafe_allow_html=True,
    )
    col_left, col_right = st.columns(2)

    def run_scenario(container, name: str):
        with container:
            st.markdown(f"#### {name}")
            s_strength = st.slider(
                f"{name} - Min Strength",
                min_value=5.0,
                max_value=100.0,
                value=35.0,
                step=1.0,
                key=f"{name}_strength",
            )
            s_co2 = st.slider(
                f"{name} - Max CO2",
                min_value=50.0,
                max_value=900.0,
                value=400.0,
                step=10.0,
                key=f"{name}_co2",
            )
            s_cost = st.slider(
                f"{name} - Max Cost",
                min_value=20.0,
                max_value=300.0,
                value=150.0,
                step=5.0,
                key=f"{name}_cost",
            )
            s_priority = st.selectbox(
                f"{name} - Priority",
                options=["Lowest CO2", "Lowest Cost", "Best Balance"],
                key=f"{name}_priority",
            )

            _, feasible, scored, rec = prepare_recommendations(
                model, df, s_strength, s_co2, s_cost, s_priority, 4000
            )
            if feasible.empty:
                st.error("No feasible mixes in this scenario.")
                return None
            return {
                "Scenario": name,
                "Priority": s_priority,
                "Predicted Strength": round(rec["predicted_strength"], 2),
                "Estimated CO2": round(rec["estimated_co2"], 2),
                "Estimated Cost": round(rec["estimated_cost"], 2),
                "Feasible Mixes": len(feasible),
            }

    left_result = run_scenario(col_left, "Scenario A")
    right_result = run_scenario(col_right, "Scenario B")

    rows = [r for r in [left_result, right_result] if r is not None]
    if rows:
        st.markdown("#### Scenario Comparison Summary")
        st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)


def render_help_panel():
    st.subheader("Help and Documentation")
    with st.expander("How to use EcoMix AI", expanded=False):
        st.markdown(
            """
            **Inputs**
            - **Minimum compressive strength:** target structural performance.
            - **Maximum CO2 emissions:** sustainability cap for environmental impact.
            - **Maximum budget/cost:** spending cap for material selection.
            - **Priority:** objective focus (`Lowest CO2`, `Lowest Cost`, `Best Balance`).

            **AI prediction**
            - A `RandomForestRegressor` predicts compressive strength from material inputs.
            - Test-set quality indicators are shown as R2 and MAE.

            **Optimization logic**
            1. Generate random candidate mixes inside realistic data ranges.
            2. Predict strength for each candidate.
            3. Estimate CO2 and cost from predefined factors.
            4. Keep only mixes satisfying your constraints.
            5. Rank by selected priority and recommend best option.

            **If no solution appears**
            - Relax one or more constraints, especially CO2 or cost.
            - Increase candidate count for broader stochastic search.
            """
        )


def main():
    inject_custom_css()
    render_hero()

    # Visibility and status messaging for user confidence
    status_col1, status_col2, status_col3 = st.columns(3)
    status_col1.info("System Status: Waiting for constraints.")
    status_col2.caption("Workflow: Configure -> Predict -> Optimize -> Compare")
    status_col3.caption("Design goal: Sustainable + cost-aware concrete decisions")

    try:
        df = load_dataset("concrete_data.csv")
    except FileNotFoundError:
        st.error("Dataset not found. Please add `concrete_data.csv` to this folder.")
        st.stop()
    except Exception as exc:
        st.error(f"Data loading error: {exc}")
        st.stop()

    model, metrics = train_model(df)

    min_strength, max_co2, max_cost, priority, n_candidates = render_sidebar_controls(df)

    # Trigger optimization
    run_clicked = st.button("Run AI Optimization", type="primary", use_container_width=True)
    if not run_clicked:
        st.warning("Set your inputs, then click **Run AI Optimization**.")
        render_help_panel()
        return

    candidates, feasible, scored, recommended = prepare_recommendations(
        model, df, min_strength, max_co2, max_cost, priority, n_candidates
    )

    # Feedback and recovery-friendly messaging
    st.success(
        f"Optimization completed. Generated {len(candidates):,} candidates, "
        f"found {len(feasible):,} feasible mixes."
    )

    if feasible.empty:
        st.error("No feasible mix found for current constraints.")
        st.info(
            "Try lowering minimum strength, increasing max CO2, or increasing max budget."
        )
        render_help_panel()
        return

    # AI prediction KPI cards with confidence-like progress bars
    st.subheader("AI Prediction Snapshot")
    k1, k2, k3, k4, k5 = st.columns(5)
    with k1:
        render_kpi_card("Predicted Strength", f"{recommended['predicted_strength']:.2f} MPa", "🏗️", int(min(100, (recommended["predicted_strength"] / 80) * 100)))
    with k2:
        render_kpi_card("Estimated CO2", f"{recommended['estimated_co2']:.2f}", "🌿", int(max(0, 100 - (recommended["estimated_co2"] / 700) * 100)))
    with k3:
        render_kpi_card("Estimated Cost", f"{recommended['estimated_cost']:.2f}", "💰", int(max(0, 100 - (recommended["estimated_cost"] / 250) * 100)))
    with k4:
        render_kpi_card("Model R2", f"{metrics['r2']:.3f}", "🧠", int(max(0, min(100, metrics["r2"] * 100))))
    with k5:
        render_kpi_card("Model MAE", f"{metrics['mae']:.2f}", "📉", int(max(0, 100 - metrics["mae"] * 2)))

    render_top_mix_and_rankings(recommended, scored, priority)
    render_visualizations(feasible, scored)
    render_scenario_analysis(model, df)
    render_help_panel()


if __name__ == "__main__":
    main()


st.set_page_config(
    page_title="Low-Carbon Concrete Mix Optimizer",
    page_icon="🧱",
    layout="wide",
)


# Canonical feature names used across the app
FEATURES = [
    "cement",
    "slag",
    "fly_ash",
    "water",
    "superplasticizer",
    "coarse_aggregate",
    "fine_aggregate",
    "age",
]

TARGET = "compressive_strength"


# Emission factors (kg CO2 per kg material)
EMISSION_FACTORS = {
    "cement": 0.9,
    "slag": 0.07,
    "fly_ash": 0.02,
    "water": 0.0003,
    "superplasticizer": 2.5,
    "coarse_aggregate": 0.005,
    "fine_aggregate": 0.005,
}


# Cost factors (currency units per kg material)
COST_FACTORS = {
    "cement": 0.12,
    "slag": 0.06,
    "fly_ash": 0.04,
    "water": 0.001,
    "superplasticizer": 1.5,
    "coarse_aggregate": 0.015,
    "fine_aggregate": 0.015,
}


def _sanitize_column_name(col: str) -> str:
    """Lowercase and remove noisy symbols for easier matching."""
    clean = col.strip().lower()
    for ch in ["(", ")", "/", "-", ".", ","]:
        clean = clean.replace(ch, " ")
    clean = "_".join(clean.split())
    return clean


def _map_columns_to_canonical(df: pd.DataFrame) -> pd.DataFrame:
    """
    Map many possible UCI column names to the canonical names
    used in this app.
    """
    raw_to_clean = {c: _sanitize_column_name(c) for c in df.columns}
    df = df.rename(columns=raw_to_clean)

    mapped = {}
    for col in df.columns:
        if "cement" in col:
            mapped[col] = "cement"
        elif "blast" in col or "slag" in col:
            mapped[col] = "slag"
        elif "fly" in col and "ash" in col:
            mapped[col] = "fly_ash"
        elif "water" in col:
            mapped[col] = "water"
        elif "super" in col or "plasticizer" in col:
            mapped[col] = "superplasticizer"
        elif "coarse" in col:
            mapped[col] = "coarse_aggregate"
        elif "fine" in col:
            mapped[col] = "fine_aggregate"
        elif col == "age" or "age" in col:
            mapped[col] = "age"
        elif "strength" in col:
            mapped[col] = "compressive_strength"

    df = df.rename(columns=mapped)
    return df


@st.cache_data
def load_data(csv_path: str) -> pd.DataFrame:
    """Load CSV and keep only the columns needed by the app."""
    df = pd.read_csv(csv_path)
    df = _map_columns_to_canonical(df)

    required_cols = FEATURES + [TARGET]
    missing = [c for c in required_cols if c not in df.columns]
    if missing:
        raise ValueError(
            f"Missing required columns after cleaning/mapping: {missing}. "
            "Please verify concrete_data.csv format."
        )

    df = df[required_cols].copy()
    df = df.dropna()
    return df


@st.cache_resource
def train_model(df: pd.DataFrame):
    """Train/test split and Random Forest model training."""
    X = df[FEATURES]
    y = df[TARGET]

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42
    )

    model = RandomForestRegressor(
        n_estimators=300,
        random_state=42,
        n_jobs=-1,
    )
    model.fit(X_train, y_train)

    y_pred = model.predict(X_test)
    metrics = {
        "r2": r2_score(y_test, y_pred),
        "mae": mean_absolute_error(y_test, y_pred),
    }
    return model, metrics


def generate_candidate_mixes(df: pd.DataFrame, n_candidates: int = 5000) -> pd.DataFrame:
    """
    Generate random candidate concrete mixes using min/max ranges
    observed in the dataset.
    """
    rng = np.random.default_rng(42)
    ranges = {col: (df[col].min(), df[col].max()) for col in FEATURES}

    candidates = pd.DataFrame(
        {
            col: rng.uniform(low, high, n_candidates)
            for col, (low, high) in ranges.items()
        }
    )

    # Age is usually discrete in days; round to nearest integer and keep >= 1.
    candidates["age"] = np.clip(np.round(candidates["age"]), 1, None)
    return candidates


def estimate_co2(df: pd.DataFrame) -> pd.Series:
    """Estimate total CO2 from material quantities and emission factors."""
    total = pd.Series(0.0, index=df.index)
    for material, factor in EMISSION_FACTORS.items():
        total += df[material] * factor
    return total


def estimate_cost(df: pd.DataFrame) -> pd.Series:
    """Estimate total material cost from simple unit costs."""
    total = pd.Series(0.0, index=df.index)
    for material, factor in COST_FACTORS.items():
        total += df[material] * factor
    return total


def min_max_norm(series: pd.Series) -> pd.Series:
    """Safe min-max normalization (returns zeros if no spread)."""
    s_min = series.min()
    s_max = series.max()
    if s_max - s_min == 0:
        return pd.Series(0.0, index=series.index)
    return (series - s_min) / (s_max - s_min)


def pick_recommended_mix(filtered: pd.DataFrame, priority: str) -> pd.Series:
    """Pick one recommended mix based on selected optimization priority."""
    if priority == "Lowest CO₂":
        best_idx = filtered["estimated_co2"].idxmin()
        return filtered.loc[best_idx]

    if priority == "Lowest Cost":
        best_idx = filtered["estimated_cost"].idxmin()
        return filtered.loc[best_idx]

    # Best Balance: maximize strength, minimize CO2 and cost
    strength_norm = min_max_norm(filtered["predicted_strength"])
    co2_norm = min_max_norm(filtered["estimated_co2"])
    cost_norm = min_max_norm(filtered["estimated_cost"])

    # Higher score is better.
    # + strength contribution
    # - CO2 and cost penalties
    balance_score = strength_norm - 0.5 * co2_norm - 0.5 * cost_norm
    best_idx = balance_score.idxmax()
    return filtered.loc[best_idx]


def main():
    st.title("🧱 Stochastic Optimization for Low-Carbon Concrete Mix Design")
    st.write(
        "This prototype predicts concrete compressive strength and recommends "
        "mixes that satisfy user constraints on strength, CO₂, and cost."
    )

    # Sidebar user controls
    st.sidebar.header("Optimization Constraints")
    min_strength = st.sidebar.number_input(
        "Minimum required strength (MPa)",
        min_value=0.0,
        value=35.0,
        step=1.0,
    )
    max_co2 = st.sidebar.number_input(
        "Maximum allowed CO₂ (kg/m³ mix, estimated)",
        min_value=0.0,
        value=400.0,
        step=10.0,
    )
    max_cost = st.sidebar.number_input(
        "Maximum allowed cost (estimated units)",
        min_value=0.0,
        value=150.0,
        step=5.0,
    )
    priority = st.sidebar.selectbox(
        "Priority",
        options=["Lowest CO₂", "Lowest Cost", "Best Balance"],
    )
    n_candidates = st.sidebar.slider(
        "Number of random candidate mixes",
        min_value=1000,
        max_value=20000,
        value=5000,
        step=1000,
    )

    # Data and model
    try:
        df = load_data("concrete_data.csv")
    except FileNotFoundError:
        st.error(
            "Could not find `concrete_data.csv` in the project folder. "
            "Please add the dataset file and rerun."
        )
        st.stop()
    except Exception as exc:
        st.error(f"Data loading issue: {exc}")
        st.stop()

    model, metrics = train_model(df)

    col_a, col_b = st.columns(2)
    col_a.metric("Model R² (test set)", f"{metrics['r2']:.3f}")
    col_b.metric("Model MAE (test set)", f"{metrics['mae']:.3f} MPa")

    # Candidate generation + prediction + estimates
    candidates = generate_candidate_mixes(df, n_candidates=n_candidates)
    candidates["predicted_strength"] = model.predict(candidates[FEATURES])
    candidates["estimated_co2"] = estimate_co2(candidates)
    candidates["estimated_cost"] = estimate_cost(candidates)

    # Constraint filtering
    feasible = candidates[
        (candidates["predicted_strength"] >= min_strength)
        & (candidates["estimated_co2"] <= max_co2)
        & (candidates["estimated_cost"] <= max_cost)
    ].copy()

    st.subheader("Optimization Results")
    st.write(f"Generated candidate mixes: **{len(candidates):,}**")
    st.write(f"Feasible mixes after constraints: **{len(feasible):,}**")

    if feasible.empty:
        st.warning(
            "No mixes satisfy the current constraints. Try relaxing one or more limits."
        )
        st.stop()

    recommended = pick_recommended_mix(feasible, priority=priority)

    st.markdown("### Recommended Mix")
    res_col1, res_col2, res_col3 = st.columns(3)
    res_col1.metric("Predicted Strength (MPa)", f"{recommended['predicted_strength']:.2f}")
    res_col2.metric("Estimated CO₂", f"{recommended['estimated_co2']:.2f}")
    res_col3.metric("Estimated Cost", f"{recommended['estimated_cost']:.2f}")

    mix_display_cols = FEATURES + ["predicted_strength", "estimated_co2", "estimated_cost"]
    st.dataframe(
        pd.DataFrame([recommended[mix_display_cols]]).rename(
            columns={
                "cement": "Cement",
                "slag": "Blast Furnace Slag",
                "fly_ash": "Fly Ash",
                "water": "Water",
                "superplasticizer": "Superplasticizer",
                "coarse_aggregate": "Coarse Aggregate",
                "fine_aggregate": "Fine Aggregate",
                "age": "Age",
                "predicted_strength": "Predicted Strength",
                "estimated_co2": "Estimated CO₂",
                "estimated_cost": "Estimated Cost",
            }
        ),
        use_container_width=True,
    )

    st.markdown("### Top 10 Feasible Mixes")
    if priority == "Lowest CO₂":
        top10 = feasible.nsmallest(10, "estimated_co2")
    elif priority == "Lowest Cost":
        top10 = feasible.nsmallest(10, "estimated_cost")
    else:
        strength_norm = min_max_norm(feasible["predicted_strength"])
        co2_norm = min_max_norm(feasible["estimated_co2"])
        cost_norm = min_max_norm(feasible["estimated_cost"])
        feasible["balance_score"] = strength_norm - 0.5 * co2_norm - 0.5 * cost_norm
        top10 = feasible.nlargest(10, "balance_score")

    st.dataframe(
        top10[mix_display_cols].reset_index(drop=True),
        use_container_width=True,
    )

    st.markdown("### CO₂ vs Cost (Colored by Predicted Strength)")
    fig = px.scatter(
        feasible,
        x="estimated_co2",
        y="estimated_cost",
        color="predicted_strength",
        hover_data=FEATURES,
        title="Feasible Mixes: CO₂ vs Cost",
    )
    fig.update_layout(
        xaxis_title="Estimated CO₂",
        yaxis_title="Estimated Cost",
    )
    st.plotly_chart(fig, use_container_width=True)


if __name__ == "__main__":
    main()
