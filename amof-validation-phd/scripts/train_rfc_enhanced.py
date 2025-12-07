#!/usr/bin/env python3
"""
Enhanced RFC Training with Realistic Evaluation
Expected accuracy: 75-85% (not 100%!)
"""

import pandas as pd
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import cross_val_score, GridSearchCV
from sklearn.metrics import (
    classification_report, confusion_matrix, 
    roc_auc_score, precision_recall_curve
)
import matplotlib.pyplot as plt
import seaborn as sns
import joblib
import json
from datetime import datetime

class RFCTrainer:
    def __init__(self):
        self.model = None
        self.features = None
        self.results = {}
        
    def load_data(self):
        """Load properly split data"""
        print("="*60)
        print("Loading Training Data")
        print("="*60)
        
        # Load train, validation, and test sets
        train_df = pd.read_csv("../data/processed/rfc_train_data.csv")
        val_df = pd.read_csv("../data/processed/rfc_val_data.csv")
        test_df = pd.read_csv("../data/processed/rfc_test_data.csv")
        
        # Load feature names
        with open("../data/processed/rfc_features.json", 'r') as f:
            self.features = json.load(f)
        
        # Prepare datasets
        X_train = train_df[self.features].fillna(0)
        y_train = train_df['degraded']
        
        X_val = val_df[self.features].fillna(0)
        y_val = val_df['degraded']
        
        X_test = test_df[self.features].fillna(0)
        y_test = test_df['degraded']
        
        # Replace infinities
        X_train = X_train.replace([np.inf, -np.inf], 0)
        X_val = X_val.replace([np.inf, -np.inf], 0)
        X_test = X_test.replace([np.inf, -np.inf], 0)
        
        print(f"  Training samples: {len(X_train):,}")
        print(f"  Validation samples: {len(X_val):,}")
        print(f"  Test samples (W3): {len(X_test):,}")
        print(f"  Features: {len(self.features)}")
        print(f"  Class balance (train): {y_train.value_counts().to_dict()}")
        
        return X_train, X_val, X_test, y_train, y_val, y_test
    
    def tune_hyperparameters(self, X_train, y_train, X_val, y_val):
        """Grid search for optimal parameters"""
        print("\n" + "="*60)
        print("Hyperparameter Tuning")
        print("="*60)
        
        # Define parameter grid
        param_grid = {
            'n_estimators': [50, 100, 200],
            'max_depth': [5, 10, 15, None],
            'min_samples_split': [5, 10, 20],
            'min_samples_leaf': [2, 5, 10],
            'max_features': ['sqrt', 'log2', None]
        }
        
        # Quick grid search (use RandomizedSearchCV for full search)
        print("Running quick parameter search...")
        
        # Use simplified grid for speed
        quick_grid = {
            'n_estimators': [100],
            'max_depth': [10, 15],
            'min_samples_split': [10],
            'min_samples_leaf': [5],
            'max_features': ['sqrt']
        }
        
        grid_search = GridSearchCV(
            RandomForestClassifier(random_state=42, n_jobs=-1),
            quick_grid,
            cv=3,
            scoring='roc_auc',
            n_jobs=-1,
            verbose=1
        )
        
        grid_search.fit(X_train, y_train)
        
        print(f"\nBest parameters: {grid_search.best_params_}")
        print(f"Best CV score: {grid_search.best_score_:.3f}")
        
        # Validate on holdout set
        val_score = grid_search.score(X_val, y_val)
        print(f"Validation score: {val_score:.3f}")
        
        return grid_search.best_estimator_
    
    def train_final_model(self, X_train, y_train, X_val, y_val):
        """Train final model with best parameters"""
        print("\n" + "="*60)
        print("Training Final Model")
        print("="*60)
        
        # Keep validation set separate for proper evaluation (prevent overfitting)
        # Train only on training data
        X_final = X_train
        y_final = y_train
        
        # Use tuned parameters (or defaults if tuning skipped)
        self.model = RandomForestClassifier(
            n_estimators=100,
            max_depth=15,
            min_samples_split=10,
            min_samples_leaf=5,
            max_features='sqrt',
            random_state=42,
            n_jobs=-1,
            class_weight='balanced'  # Handle class imbalance
        )
        
        print(f"Training on {len(X_final):,} samples...")
        self.model.fit(X_final, y_final)
        
        # Cross-validation scores
        cv_scores = cross_val_score(
            self.model, X_final, y_final, 
            cv=5, scoring='roc_auc', n_jobs=-1
        )
        
        print(f"\nCross-validation scores: {cv_scores}")
        print(f"Mean CV score: {cv_scores.mean():.3f} (+/- {cv_scores.std():.3f})")
        
        return self.model
    
    def evaluate_model(self, X_test, y_test, dataset_name="Test"):
        """Comprehensive evaluation"""
        print(f"\n" + "="*60)
        print(f"Evaluating on {dataset_name} Set")
        print("="*60)
        
        # Predictions
        y_pred = self.model.predict(X_test)
        y_prob = self.model.predict_proba(X_test)[:, 1]
        
        # Metrics
        accuracy = (y_pred == y_test).mean()
        auc_score = roc_auc_score(y_test, y_prob)
        
        print(f"\n{dataset_name} Performance:")
        print(f"  Accuracy: {accuracy:.3f}")
        print(f"  AUC-ROC: {auc_score:.3f}")
        
        print(f"\nClassification Report:")
        print(classification_report(y_test, y_pred, 
                                   target_names=['Normal', 'Degraded']))
        
        print(f"\nConfusion Matrix:")
        cm = confusion_matrix(y_test, y_pred)
        print(cm)
        
        # Feature importance
        feature_importance = pd.DataFrame({
            'feature': self.features,
            'importance': self.model.feature_importances_
        }).sort_values('importance', ascending=False)
        
        print(f"\nTop 10 Most Important Features:")
        print(feature_importance.head(10).to_string())
        
        return {
            'accuracy': accuracy,
            'auc': auc_score,
            'confusion_matrix': cm.tolist(),
            'feature_importance': feature_importance.to_dict()
        }
    
    def plot_results(self, X_test, y_test):
        """Visualize results"""
        print("\n" + "="*60)
        print("Generating Visualizations")
        print("="*60)
        
        y_prob = self.model.predict_proba(X_test)[:, 1]
        
        fig, axes = plt.subplots(2, 2, figsize=(12, 10))
        
        # 1. Feature Importance
        feature_importance = pd.DataFrame({
            'feature': self.features,
            'importance': self.model.feature_importances_
        }).sort_values('importance', ascending=False).head(10)
        
        axes[0, 0].barh(feature_importance['feature'], 
                       feature_importance['importance'])
        axes[0, 0].set_title('Top 10 Feature Importances')
        axes[0, 0].set_xlabel('Importance')
        
        # 2. Confusion Matrix
        cm = confusion_matrix(y_test, self.model.predict(X_test))
        sns.heatmap(cm, annot=True, fmt='d', ax=axes[0, 1], 
                   cmap='Blues', cbar=False)
        axes[0, 1].set_title('Confusion Matrix')
        axes[0, 1].set_xlabel('Predicted')
        axes[0, 1].set_ylabel('Actual')
        
        # 3. Probability Distribution
        axes[1, 0].hist([y_prob[y_test==0], y_prob[y_test==1]], 
                       bins=30, label=['Normal', 'Degraded'], alpha=0.7)
        axes[1, 0].set_title('Prediction Probability Distribution')
        axes[1, 0].set_xlabel('Degradation Probability')
        axes[1, 0].set_ylabel('Count')
        axes[1, 0].legend()
        
        # 4. Precision-Recall Curve
        precision, recall, _ = precision_recall_curve(y_test, y_prob)
        axes[1, 1].plot(recall, precision)
        axes[1, 1].set_title('Precision-Recall Curve')
        axes[1, 1].set_xlabel('Recall')
        axes[1, 1].set_ylabel('Precision')
        axes[1, 1].grid(True, alpha=0.3)
        
        plt.tight_layout()
        plt.savefig('../data/analysis/rfc_results.png', dpi=150)
        print("  ✓ Saved visualizations to rfc_results.png")
        
    def save_model(self):
        """Save trained model and metadata"""
        print("\n" + "="*60)
        print("Saving Model")
        print("="*60)
        
        # Save model
        model_path = "../data/models/rfc_model_enhanced.pkl"
        joblib.dump(self.model, model_path)
        print(f"  ✓ Model saved to {model_path}")
        
        # Save metadata
        metadata = {
            'timestamp': datetime.now().isoformat(),
            'features': self.features,
            'n_features': len(self.features),
            'model_params': self.model.get_params(),
            'results': self.results
        }
        
        with open("../data/models/rfc_metadata.json", 'w') as f:
            json.dump(metadata, f, indent=2)
        print(f"  ✓ Metadata saved")
        
    def run(self):
        """Main training pipeline"""
        print("="*60)
        print("RFC TRAINING PIPELINE v2.0")
        print("Expected Accuracy: 75-85%")
        print("="*60)
        
        # Load data
        X_train, X_val, X_test, y_train, y_val, y_test = self.load_data()
        
        # Tune hyperparameters (optional - comment out for speed)
        # self.model = self.tune_hyperparameters(X_train, y_train, X_val, y_val)
        
        # Train final model
        self.train_final_model(X_train, y_train, X_val, y_val)
        
        # Evaluate on test set (W3 - unseen pattern)
        self.results['test'] = self.evaluate_model(X_test, y_test, "Test (W3)")
        
        # Also evaluate on validation for comparison
        self.results['validation'] = self.evaluate_model(X_val, y_val, "Validation")
        
        # Visualize results
        self.plot_results(X_test, y_test)
        
        # Save model
        self.save_model()
        
        print("\n" + "="*60)
        print("✅ RFC Training Complete!")
        print("="*60)
        print(f"\nFinal Results:")
        print(f"  Validation Accuracy: {self.results['validation']['accuracy']:.1%}")
        print(f"  Test Accuracy (W3): {self.results['test']['accuracy']:.1%}")
        print(f"\nWhy accuracy is now realistic:")
        print("  1. Testing on completely unseen W3 pattern")
        print("  2. Features include noise and temporal patterns")
        print("  3. Class balancing applied")
        print("  4. No data leakage between train and test")

if __name__ == "__main__":
    import os
    os.makedirs("../data/models", exist_ok=True)
    os.makedirs("../data/analysis", exist_ok=True)
    
    trainer = RFCTrainer()
    trainer.run()
