# Sustainable Low-Carbon Concrete Mix Optimizer (Capstone Prototype)

This project is a simple Python Streamlit app for:
**"A Stochastic Optimization Framework for Sustainable Low-Carbon Concrete Mix Design."**

The app:
- Trains a `RandomForestRegressor` on the UCI Concrete Compressive Strength dataset.
- Generates many random candidate concrete mixes.
- Predicts compressive strength for each candidate.
- Estimates CO2 and cost using simple material factors.
- Recommends the best feasible mix based on user-selected priority.

## 1) Project Files

- `app.py` - Main Streamlit app (all logic in one file).
- `requirements.txt` - Python dependencies.
- `concrete_data.csv` - Dataset file (you need to place this in the project root).

## 2) Dataset

Use the **Concrete Compressive Strength** dataset from the UCI Machine Learning Repository.

Save the CSV file as:

`concrete_data.csv`

in the same folder as `app.py`.

The app expects these input features:
- Cement
- Blast Furnace Slag
- Fly Ash
- Water
- Superplasticizer
- Coarse Aggregate
- Fine Aggregate
- Age

Target:
- Concrete compressive strength

The app includes column name cleaning/mapping so common UCI column formats still work.

## 3) Setup

1. Create and activate a virtual environment (recommended):

```bash
python -m venv .venv
```

Windows PowerShell:

```bash
.venv\Scripts\Activate.ps1
```

2. Install dependencies:

```bash
pip install -r requirements.txt
```

## 4) Run the App

```bash
streamlit run app.py
```

Then open the local URL shown in the terminal (usually `http://localhost:8501`).

## 5) How to Use

In the sidebar, set:
- Minimum required strength
- Maximum allowed CO2
- Maximum allowed cost
- Priority:
  - Lowest CO2
  - Lowest Cost
  - Best Balance
- Number of random candidate mixes

The app will:
1. Train a Random Forest model.
2. Generate random candidate mixes from realistic feature ranges (dataset min/max).
3. Predict strength for each mix.
4. Estimate CO2 and cost.
5. Filter feasible mixes by your constraints.
6. Recommend the best mix by selected priority.

## 6) Outputs

Dashboard outputs include:
- Model performance (R2 and MAE on test set)
- Best recommended mix
- Predicted strength
- Estimated CO2
- Estimated cost
- Table of top 10 feasible mixes
- Scatter plot: CO2 vs cost (colored by predicted strength)

## 7) Notes

- This is a prototype for educational/capstone purposes.
- Cost and emission factors are simplified assumptions.
- The optimization is stochastic because candidate mixes are randomly generated.
