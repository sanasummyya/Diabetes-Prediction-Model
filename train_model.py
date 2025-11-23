import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import StandardScaler
import pickle

dataset = pd.read_csv(r"C:\Users\ADMIN\Downloads\diabetes.csv")

cols_to_replace = ["Glucose", "BloodPressure", "SkinThickness", "Insulin", "BMI"]
dataset[cols_to_replace] = dataset[cols_to_replace].replace(0, np.nan)

for col in cols_to_replace:
    dataset[col].fillna(dataset[col].mean(), inplace=True)

features = ["Glucose", "BMI", "Age"]
X = dataset[features]
Y = dataset["Outcome"]

scaler = StandardScaler()
X_scaled = scaler.fit_transform(X)

X_train, X_test, Y_train, Y_test = train_test_split(
    X_scaled, Y, test_size=0.2, random_state=42, stratify=Y
)

model = RandomForestClassifier(n_estimators=11, criterion='entropy', random_state=42)
model.fit(X_train, Y_train)

with open('model.pkl', 'wb') as file:
    pickle.dump({'model': model, 'scaler': scaler}, file)

print("✅ model.pkl created successfully using Glucose, BMI, and Age.")
