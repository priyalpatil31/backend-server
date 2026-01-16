import pandas as pd
import numpy as np
import os
import pickle
from sklearn.ensemble import RandomForestRegressor
from sklearn.preprocessing import StandardScaler


class CrimeSafetyPredictor:
    def __init__(self):
        self.dataframes = []
        self.location_stats = None
        self.model = None
        self.scaler = StandardScaler()
        self.model_path = "crime_models"
        os.makedirs(self.model_path, exist_ok=True)

    # ---------- FEATURE 1: LOAD CSV ----------
    def add_data(self, csv_path):
        df = pd.read_csv(csv_path, encoding="latin1")
        df.columns = df.columns.str.lower().str.strip()

        if "location" not in df.columns:
            raise ValueError("CSV must contain a 'location' column")

        df["location"] = df["location"].astype(str).str.strip().str.lower()
        self.dataframes.append(df)

    # ---------- FEATURE 2–4: CLEAN + AGGREGATE ----------
    def preprocess(self):
        full_df = pd.concat(self.dataframes, ignore_index=True)

        crime_col = next(
            (c for c in full_df.columns if "crime" in c),
            None
        )

        if not crime_col:
            raise ValueError("No crime type column found")

        full_df["is_violent"] = full_df[crime_col].astype(str).str.contains(
            "murder|rape|assault|kidnap", case=False, na=False
        )

        grouped = full_df.groupby("location").agg(
            total_crimes=("location", "count"),
            violent_crimes=("is_violent", "sum")
        ).reset_index()

        grouped["violent_ratio"] = (
            grouped["violent_crimes"] / grouped["total_crimes"]
        )

        self.location_stats = grouped

    # ---------- FEATURE 5: TRAIN MODEL ----------
    def train_models(self):
        self.preprocess()

        X = self.location_stats[
            ["total_crimes", "violent_crimes", "violent_ratio"]
        ]
        y = 100 - (self.location_stats["violent_ratio"] * 100)

        X_scaled = self.scaler.fit_transform(X)

        self.model = RandomForestRegressor(
            n_estimators=150,
            random_state=42
        )
        self.model.fit(X_scaled, y)

        with open(f"{self.model_path}/model.pkl", "wb") as f:
            pickle.dump(self.model, f)

        with open(f"{self.model_path}/scaler.pkl", "wb") as f:
            pickle.dump(self.scaler, f)

    # ---------- FEATURE 6–7: PREDICT ----------
    def predict(self, location):
        if self.model is None:
            raise ValueError("Model not trained")

        location = location.strip().lower()
        row = self.location_stats[
            self.location_stats["location"] == location
        ]

        if row.empty:
            return None

        X = row[
            ["total_crimes", "violent_crimes", "violent_ratio"]
        ]
        X_scaled = self.scaler.transform(X)

        score = float(self.model.predict(X_scaled)[0])

        if score >= 70:
            rating = "Safe"
        elif score >= 40:
            rating = "Moderate"
        else:
            rating = "Unsafe"

        return {
            "location": location.title(),
            "safety_score": round(score, 2),
            "risk_rating": rating,
            "total_crimes": int(row["total_crimes"].values[0]),
            "violent_crimes": int(row["violent_crimes"].values[0])
        }
