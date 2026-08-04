"""Quick test: verify prediction engine works for all 3 diseases."""
import sys, os, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from utils.explain import explain_prediction

TESTS = {
    "diabetes": {"Pregnancies":2,"Glucose":120,"BloodPressure":70,"SkinThickness":20,
                 "Insulin":80,"BMI":25.0,"DiabetesPedigreeFunction":0.3,"Age":35},
    "heart":    {"age":50,"sex":1,"cp":0,"trestbps":120,"chol":200,"fbs":0,"restecg":0,
                 "thalach":150,"exang":0,"oldpeak":1.0,"slope":1,"ca":0,"thal":2},
    "liver":    {"Age":40,"Gender":1,"Total_Bilirubin":1.0,"Direct_Bilirubin":0.3,
                 "Alkaline_Phosphotase":200,"Alamine_Aminotransferase":40,
                 "Aspartate_Aminotransferase":45,"Total_Protiens":6.5,
                 "Albumin":3.5,"Albumin_and_Globulin_Ratio":1.0},
}

for disease, patient in TESTS.items():
    print(f"\n{'='*50}")
    print(f"Testing {disease.upper()} predictor...")
    start = time.time()
    result = explain_prediction(patient, disease)
    elapsed = time.time() - start
    print(f"  Risk Score:  {result['risk_score']:.4f} ({result['risk_score']*100:.1f}%)")
    print(f"  Risk Tier:   {result['risk_tier']}")
    print(f"  Top Features: {len(result['top_features'])}")
    for i, f in enumerate(result['top_features'], 1):
        print(f"    {i}. {f['sentence']}")
    print(f"  Waterfall Plot: {'YES' if result.get('shap_waterfall_plot') else 'NO'}")
    print(f"  Time: {elapsed:.2f}s")

print(f"\n{'='*50}")
print("ALL 3 DISEASE PREDICTORS WORKING!")
print(f"{'='*50}")
