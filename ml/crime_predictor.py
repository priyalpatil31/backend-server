import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder, StandardScaler
from sklearn.ensemble import RandomForestClassifier, GradientBoostingRegressor
from sklearn.metrics import mean_squared_error, r2_score, accuracy_score
import pickle
import os
import warnings
warnings.filterwarnings('ignore')

class CrimeSafetyPredictor:
    def __init__(self, model_dir='crime_models'):
        self.model_dir = model_dir
        os.makedirs(model_dir, exist_ok=True)

        self.location_stats_path = os.path.join(model_dir, 'location_stats.pkl')
        self.classifier_path = os.path.join(model_dir, 'risk_classifier.pkl')
        self.regressor_path = os.path.join(model_dir, 'safety_regressor.pkl')
        self.scaler_path = os.path.join(model_dir, 'scaler.pkl')
        self.encoders_path = os.path.join(model_dir, 'encoders.pkl')

        self.load_models()

    def load_models(self):
        if os.path.exists(self.location_stats_path):
            with open(self.location_stats_path, 'rb') as f:
                self.location_stats = pickle.load(f)
            print(f"✓ Loaded {len(self.location_stats)} locations")
        else:
            self.location_stats = {}

        if os.path.exists(self.classifier_path):
            self.risk_classifier = pickle.load(open(self.classifier_path, 'rb'))
            self.safety_regressor = pickle.load(open(self.regressor_path, 'rb'))
            self.scaler = pickle.load(open(self.scaler_path, 'rb'))
            self.encoders = pickle.load(open(self.encoders_path, 'rb'))
            print("✓ Models loaded")
        else:
            self.risk_classifier = None
            self.safety_regressor = None
            self.scaler = None
            self.encoders = {}

    def add_data(self, csv_path):
        df = pd.read_csv(csv_path)
        df.columns = df.columns.str.strip().str.lower().str.replace(' ', '_')

        df['location'] = df['location'].astype(str).str.title()
        df['type_of_crime'] = df['type_of_crime'].astype(str).str.title()

        violent_keywords = [
            'murder','assault','rape','kidnap','robbery',
            'dacoity','abduction','riot','acid'
        ]

        for location in df['location'].unique():
            loc_df = df[df['location'] == location]
            total = len(loc_df)

            violent = sum(
                any(k in c.lower() for k in violent_keywords)
                for c in loc_df['type_of_crime']
            )

            safety = max(0, 100 - total*2 - violent*5)

            self.location_stats[location] = {
                'total_crimes': total,
                'violent_crimes': violent,
                'unique_crime_types': loc_df['type_of_crime'].nunique(),
                'violent_ratio': violent/total if total else 0,
                'most_common_crime': loc_df['type_of_crime'].mode()[0],
                'safety_score': safety,
                'risk_rating': 'Neutral' if safety>=75 else 'Negative' if safety>=45 else 'Positive'
            }

        pickle.dump(self.location_stats, open(self.location_stats_path, 'wb'))
        print("✓ Data added")

    def train_models(self):
        data = []
        for s in self.location_stats.values():
            data.append(s)

        df = pd.DataFrame(data)

        X = df[['total_crimes','violent_crimes','unique_crime_types','violent_ratio']]
        y_score = df['safety_score']
        y_risk = df['risk_rating']

        self.encoders['risk'] = LabelEncoder()
        y_risk = self.encoders['risk'].fit_transform(y_risk)

        self.scaler = StandardScaler()
        X = self.scaler.fit_transform(X)

        self.safety_regressor = GradientBoostingRegressor()
        self.risk_classifier = RandomForestClassifier()

        self.safety_regressor.fit(X, y_score)
        self.risk_classifier.fit(X, y_risk)

        pickle.dump(self.safety_regressor, open(self.regressor_path,'wb'))
        pickle.dump(self.risk_classifier, open(self.classifier_path,'wb'))
        pickle.dump(self.scaler, open(self.scaler_path,'wb'))
        pickle.dump(self.encoders, open(self.encoders_path,'wb'))

        print("✓ Models trained")

    def predict(self, location):
        if location not in self.location_stats:
            return None

        s = self.location_stats[location]
        X = [[
            s['total_crimes'],
            s['violent_crimes'],
            s['unique_crime_types'],
            s['violent_ratio']
        ]]
        X = self.scaler.transform(X)

        score = self.safety_regressor.predict(X)[0]
        risk = self.encoders['risk'].inverse_transform(
            self.risk_classifier.predict(X)
        )[0]

        return {
            'location': location,
            'safety_score': round(score,2),
            'risk_rating': risk
        }
