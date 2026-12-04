from pathlib import Path
import joblib
import pandas as pd
import numpy as np
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.metrics import (
    average_precision_score,
    classification_report,
    confusion_matrix,
    f1_score,
    precision_recall_curve,
    roc_auc_score,
)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder
from xgboost import XGBClassifier

CSV_PATH = Path(r"D:\Do_An\DACS1\data\stroke_young_clean.csv")
MODEL_OUT = Path(r"D:\Do_An\DACS1\models\xgb_stroke_bundle.joblib")

def train() -> None:

    df=pd.read_csv(CSV_PATH)
    X=df.drop(columns=["stroke"])
    y=df["stroke"]

    # Train/Val/Test 
    X_train, X_temp, y_train, y_temp = train_test_split(
        X,y,test_size=0.3,random_state=42,stratify=y
    )
    X_val, X_test, y_val, y_test = train_test_split(
        X_temp,y_temp,test_size=0.5,random_state=42,stratify=y_temp
    )

    # Preprocessing
    cat_cols = [
        "employment",
        "smoking_status",
        "ecig_status",
        "smokeless_tobacco",
        "diabetes",
    ]
    num_cols = [ c for c in X.columns if c not in cat_cols]

    preprocess=ColumnTransformer(
        transformers=[
            ("num","passthrough",num_cols),
            (
                "cat",
                Pipeline([
                    ("impute",SimpleImputer(strategy="constant",fill_value=-1)),
                    ("onehot",OneHotEncoder(handle_unknown="ignore")),
                ]),
                cat_cols,
            ),
        ]
    )

    X_train_proc= preprocess.fit_transform(X_train)
    X_val_proc= preprocess.transform(X_val)
    X_test_proc= preprocess.transform(X_test)

    # Du lieu bi mat can bang, 
    # o day se xu ly dua tren can bang trong so lop
    n_neg = int((y_train==0).sum())
    n_pos = int((y_train==1).sum())
    scale_pos_weight = n_neg/n_pos
    print(f"Scale pos weight: {scale_pos_weight:.2f}")

    # Train model
    model = XGBClassifier(
        n_estimators=1000,
        learning_rate=0.03,
        max_depth=4,
        min_child_weight=10,
        subsample=0.8,
        colsample_bytree=0.8,
        reg_lambda=2.0,
        scale_pos_weight=scale_pos_weight,
        eval_metric="aucpr",
        early_stopping_rounds=50,
        random_state=42,
        n_jobs=-1,
    )

    model.fit(
        X_train_proc,
        y_train,
        eval_set=[(X_val_proc,y_val)],
        verbose=50,
    )

    val_probs= model.predict_proba(X_val_proc)[:,1]
    precisions, recalls, thresholds = precision_recall_curve(y_val,val_probs)
    f1_scores = 2*precisions[:-1]*recalls[:-1] / (precisions[:-1] + recalls[:-1] + 1e-9)
    best_thresh= float(thresholds[np.argmax(f1_scores)])

    test_probs= model.predict_proba(X_test_proc)[:,1]
    test_preds= (test_probs>=best_thresh).astype(int)

    roc_auc= float(roc_auc_score(y_test,test_probs))
    pr_auc= float(average_precision_score(y_test,test_probs))
    f1= float(f1_score(y_test,test_preds))


    #print("\n================ KẾT QUẢ TRÊN TẬP TEST ================")
    #print(f"Ngưỡng tối ưu (Val) : {best_thresh:.4f}")
    #print(f"ROC-AUC             : {roc_auc:.4f}")
    #print(f"PR-AUC              : {pr_auc:.4f}")
    #print(f"F1-score            : {f1:.4f}")
    #print("\nConfusion Matrix:")
    #print(confusion_matrix(y_test, test_preds))
    #print("\nClassification Report:")
    #print(classification_report(y_test, test_preds, digits=4))

    MODEL_OUT.parent.mkdir(parents=True, exist_ok=True)
    bundle= {
        "preprocess": preprocess,
        "model": model,
        "threshold": best_thresh,
        "low_threshold": round(best_thresh*0.5,4),
        "high_threshold": round(best_thresh,4),
        "feature_cols":list(X.columns),
        "metrics":{"roc_auc":roc_auc,"pr_auc":pr_auc,"f1":f1},
    }
    joblib.dump(bundle, MODEL_OUT)


if __name__=="__main__":
    train()