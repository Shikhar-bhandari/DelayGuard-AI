"""
Train and save the delay probability classifier.
Run:  python ml/train.py
"""

import json
import sys
from pathlib import Path

import joblib
import numpy as np
from sklearn.model_selection import train_test_split, cross_val_score
from sklearn.metrics import roc_auc_score, classification_report
from xgboost import XGBClassifier

sys.path.insert(0, str(Path(__file__).parent.parent))
from ml.features import build_feature_matrix

MODEL_PATH = Path("ml/delay_model.joblib")


def train():
    print("Building feature matrix from historical data...")
    X, y = build_feature_matrix(split="train")
    print(f"  {len(X)} milestone records  |  {y.mean():.1%} delayed")

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )

    model = XGBClassifier(
        n_estimators=300,
        max_depth=5,
        learning_rate=0.05,
        subsample=0.8,
        colsample_bytree=0.8,
        scale_pos_weight=(y == 0).sum() / (y == 1).sum(),  # handle imbalance
        eval_metric="logloss",
        random_state=42,
        verbosity=0,
    )

    model.fit(
        X_train, y_train,
        eval_set=[(X_test, y_test)],
        verbose=False,
    )

    y_prob = model.predict_proba(X_test)[:, 1]
    auc    = roc_auc_score(y_test, y_prob)
    cv_auc = cross_val_score(model, X, y, cv=5, scoring="roc_auc").mean()

    print(f"\n  Test AUC  : {auc:.3f}")
    print(f"  5-fold AUC: {cv_auc:.3f}")
    print(f"\n{classification_report(y_test, model.predict(X_test))}")

    # Feature importance
    importances = dict(zip(X.columns, model.feature_importances_))
    top = sorted(importances.items(), key=lambda x: -x[1])[:5]
    print("  Top features:")
    for feat, imp in top:
        print(f"    {feat:<30} {imp:.3f}")

    joblib.dump(model, MODEL_PATH)
    print(f"\nModel saved → {MODEL_PATH}")
    return model


if __name__ == "__main__":
    train()
