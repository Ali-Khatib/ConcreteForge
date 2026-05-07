# EcoMixAI - Sustainable Concrete Mix Optimization

EcoMixAI is an interactive decision-support app for comparing and selecting sustainable concrete mixes based on performance, carbon impact, and cost.

## What It Does

- Set practical constraints for:
  - Minimum compressive strength
  - Maximum CO2 emissions
  - Maximum cost
  - Optimization strategy
- Rank candidate concrete mixes by selected strategy:
  - `Lowest CO2`
  - `Lowest cost`
  - `Highest strength`
  - `Balanced` (weighted trade-off)
- Explore outputs through:
  - Recommended mix snapshot cards
  - Optimization results table
  - Composition and trade-off charts

## Tech Stack

- Frontend: React + Vite + Tailwind CSS + Recharts
- Backend: Python (Flask app in `app.py`)

## Project Structure

- `frontend/` - React UI
- `app.py` - backend/server logic
- `requirements.txt` - Python dependencies
- `start.txt` - startup notes/command reference

## Local Setup

### 1) Backend

```bash
pip install -r requirements.txt
python app.py
```

### 2) Frontend

```bash
cd frontend
npm install
npm run dev
```

Then open the local URL shown by Vite (usually `http://localhost:5173`).

## How to UseS

1. Open the app and scroll to **Constraint Inputs**.
2. Enter your strength, CO2, and budget limits.
3. Select an optimization strategy.
4. Click **Recommend Mix**.
5. Review ranked results and charts; click rows to inspect a specific mix.

## Notes

- UI includes scroll reveal transitions and interactive neon-green glass styling.
