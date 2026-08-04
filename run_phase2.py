import os
import pandas as pd
import numpy as np
import joblib
import warnings
warnings.filterwarnings('ignore')

from sklearn.linear_model import LogisticRegression
from sklearn.tree import DecisionTreeClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.svm import SVC
from sklearn.neighbors import KNeighborsClassifier
from xgboost import XGBClassifier

from sklearn.model_selection import StratifiedKFold, cross_val_score, GridSearchCV
from sklearn.metrics import (accuracy_score, roc_auc_score, precision_score, 
                             recall_score, f1_score, matthews_corrcoef, 
                             confusion_matrix, roc_curve)
from sklearn.preprocessing import LabelEncoder

import matplotlib.pyplot as plt
import seaborn as sns

def load_data(disease, splits_dir="data/splits"):
    X_train = pd.read_csv(os.path.join(splits_dir, f"{disease}_X_train.csv"))
    y_train = pd.read_csv(os.path.join(splits_dir, f"{disease}_y_train.csv")).values.ravel()
    X_test = pd.read_csv(os.path.join(splits_dir, f"{disease}_X_test.csv"))
    y_test = pd.read_csv(os.path.join(splits_dir, f"{disease}_y_test.csv")).values.ravel()
    
    # Remap labels to {0, 1} if they aren't already (e.g. liver uses {1, 2})
    unique_labels = sorted(set(y_train) | set(y_test))
    if unique_labels != [0, 1]:
        le = LabelEncoder()
        le.fit(unique_labels)
        y_train = le.transform(y_train)
        y_test = le.transform(y_test)
        print(f"  [INFO] Labels remapped: {unique_labels} -> [0, 1]")
    
    return X_train, y_train, X_test, y_test

def get_models(y_train):
    pos_count = sum(y_train == 1)
    neg_count = sum(y_train == 0)
    scale_pos = neg_count / pos_count if pos_count > 0 else 1

    models = {
        'Logistic Regression': LogisticRegression(class_weight='balanced', random_state=42),
        'Decision Tree': DecisionTreeClassifier(class_weight='balanced', random_state=42),
        'Random Forest': RandomForestClassifier(n_estimators=100, class_weight='balanced', random_state=42),
        'Support Vector Machine': SVC(kernel='rbf', probability=True, class_weight='balanced', random_state=42),
        'K-Nearest Neighbours': KNeighborsClassifier(n_neighbors=5),
        'XGBoost': XGBClassifier(scale_pos_weight=scale_pos, eval_metric='logloss', random_state=42)
    }
    return models

grids = {
    'Random Forest': {'n_estimators': [50, 100, 200], 'max_depth': [None, 5, 10]},
    'XGBoost': {'learning_rate': [0.01, 0.1], 'n_estimators': [100, 200], 'max_depth': [3, 5, 7]},
    'Logistic Regression': {'C': [0.01, 0.1, 1, 10], 'solver': ['lbfgs', 'saga']}
}

def plot_confusion_matrix(cm, disease, model_name, output_dir):
    plt.figure(figsize=(6, 5))
    cm_norm = cm.astype('float') / cm.sum(axis=1)[:, np.newaxis]
    sns.heatmap(cm_norm, annot=True, fmt='.2%', cmap='Blues')
    plt.title(f'Confusion Matrix - {disease.capitalize()} - {model_name}\nNormalized')
    plt.ylabel('True Label (0: Negative, 1: Positive)')
    plt.xlabel('Predicted Label (0: Negative, 1: Positive)')
    
    # Adding string annotations
    # Typically, a confusion matrix is:
    # [[TN, FP],
    #  [FN, TP]]
    labels = np.array([["True Negative", "False Positive"],
                       ["False Negative\n(Critical)", "True Positive"]])
    
    # We can overlay labels
    for i in range(2):
        for j in range(2):
            plt.text(j+0.5, i+0.7, labels[i, j], ha='center', va='center', color='red' if labels[i, j].startswith('False') else 'green', fontsize=9)
            
    plt.savefig(os.path.join(output_dir, f"cm_{disease}_{model_name.replace(' ', '_')}.png"), bbox_inches='tight')
    plt.close()

def main():
    diseases = ['diabetes', 'heart', 'liver']
    base_dir = r"e:\TAMIL PROJECT\Medisence Ai"
    splits_dir = os.path.join(base_dir, "data", "splits")
    models_dir = os.path.join(base_dir, "models")
    plots_dir = os.path.join(base_dir, "notebooks", "plots", "phase2")
    
    os.makedirs(models_dir, exist_ok=True)
    os.makedirs(plots_dir, exist_ok=True)
    
    results = []
    
    for disease in diseases:
        disease_models_dir = os.path.join(models_dir, disease)
        os.makedirs(disease_models_dir, exist_ok=True)
        
        X_train, y_train, X_test, y_test = load_data(disease, splits_dir)
        models = get_models(y_train)
        
        disease_results = []
        roc_data = {}
        
        print(f"\n========== Evaluating Disease: {disease.upper()} ==========")
        for name, model in models.items():
            print(f"[{disease}] Training {name}...")
            skf = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
            cv_scores = cross_val_score(model, X_train, y_train, cv=skf, scoring='roc_auc', n_jobs=1)
            model.fit(X_train, y_train)
            
            disease_results.append({
                'Disease': disease,
                'Algorithm': name,
                'CV_AUC_Mean': cv_scores.mean(),
                'CV_AUC_Std': cv_scores.std(),
                'model': model
            })
            
        disease_results.sort(key=lambda x: x['CV_AUC_Mean'], reverse=True)
        top_2 = [r['Algorithm'] for r in disease_results[:2]]
        print(f"[{disease}] Top 2 models by CV AUC: {top_2}")
        
        for r in disease_results:
            name = r['Algorithm']
            model = r['model']
            
            if name in top_2 and name in grids:
                print(f"[{disease}] Tuning {name}...")
                skf = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
                grid_search = GridSearchCV(model, grids[name], cv=skf, scoring='roc_auc', n_jobs=1)
                grid_search.fit(X_train, y_train)
                r['model'] = grid_search.best_estimator_
                print(f"[{disease}] Tuned {name} best CV AUC: {grid_search.best_score_:.4f}")
            
            model_path = os.path.join(disease_models_dir, f"{name.replace(' ', '_')}.pkl")
            joblib.dump(r['model'], model_path)
            
        best_model_name = disease_results[0]['Algorithm']
        print(f"[{disease}] Overall Best Model: {best_model_name}")
        
        for r in disease_results:
            name = r['Algorithm']
            model = r['model']
            
            y_pred = model.predict(X_test)
            y_proba = model.predict_proba(X_test)[:, 1]
            
            r['Accuracy'] = accuracy_score(y_test, y_pred)
            r['AUC_ROC'] = roc_auc_score(y_test, y_proba)
            r['Precision'] = precision_score(y_test, y_pred, zero_division=0)
            r['Recall'] = recall_score(y_test, y_pred, zero_division=0)
            r['F1'] = f1_score(y_test, y_pred, zero_division=0)
            r['MCC'] = matthews_corrcoef(y_test, y_pred)
            r['is_best'] = (name == best_model_name)
            
            cm = confusion_matrix(y_test, y_pred)
            plot_confusion_matrix(cm, disease, name, plots_dir)
            
            fpr, tpr, _ = roc_curve(y_test, y_proba)
            roc_data[name] = (fpr, tpr, r['AUC_ROC'])
            
            del r['model']
            results.append(r)
            
        plt.figure(figsize=(10, 8))
        for name, (fpr, tpr, roc_auc) in roc_data.items():
            plt.plot(fpr, tpr, label=f"{name} (AUC = {roc_auc:.3f})")
            plt.fill_between(fpr, tpr, alpha=0.05)
            
        plt.plot([0, 1], [0, 1], 'k--')
        plt.xlim([0.0, 1.0])
        plt.ylim([0.0, 1.05])
        plt.xlabel('False Positive Rate')
        plt.ylabel('True Positive Rate')
        plt.title(f'ROC Curves - {disease.capitalize()}')
        plt.legend(loc="lower right")
        plt.savefig(os.path.join(plots_dir, f"roc_curves_{disease}.png"), bbox_inches='tight')
        plt.close()

    df_results = pd.DataFrame(results)
    cols = ['Disease', 'Algorithm', 'Accuracy', 'AUC_ROC', 'Precision', 'Recall', 'F1', 'MCC', 'CV_AUC_Mean', 'CV_AUC_Std', 'is_best']
    df_results = df_results[cols]
    
    df_results.to_csv(os.path.join(base_dir, "benchmark_results.csv"), index=False)
    
    plt.figure(figsize=(12, 6))
    sns.barplot(data=df_results, x='Disease', y='AUC_ROC', hue='Algorithm')
    plt.title('AUC-ROC Comparison Across Algorithms per Disease')
    plt.ylim(0, 1)
    plt.legend(bbox_to_anchor=(1.05, 1), loc=2, borderaxespad=0.)
    plt.tight_layout()
    plt.savefig(os.path.join(plots_dir, f"auc_roc_comparison.png"))
    plt.close()

    plt.figure(figsize=(12, 6))
    sns.barplot(data=df_results, x='Disease', y='F1', hue='Algorithm')
    plt.title('F1 Score Comparison Across All Models')
    plt.ylim(0, 1)
    plt.legend(bbox_to_anchor=(1.05, 1), loc=2, borderaxespad=0.)
    plt.tight_layout()
    plt.savefig(os.path.join(plots_dir, f"f1_comparison.png"))
    plt.close()

    plt.figure(figsize=(12, 6))
    sns.barplot(data=df_results, x='Disease', y='Recall', hue='Algorithm')
    plt.title('Recall Comparison Across All Models (Critical for False Negatives)')
    plt.ylim(0, 1)
    plt.legend(bbox_to_anchor=(1.05, 1), loc=2, borderaxespad=0.)
    plt.tight_layout()
    plt.savefig(os.path.join(plots_dir, f"recall_comparison.png"))
    plt.close()
    
    print("\nPhase 2 completed and outputs saved successfully.")

if __name__ == "__main__":
    main()
