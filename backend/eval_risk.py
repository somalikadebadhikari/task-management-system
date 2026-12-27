"""Extended evaluation of the late-task risk model for the paper. Same features, same time split as ml_service.train.
Run from the backend folder:  python /home/claude/ieee_work/eval_risk.py"""
import sys, json, os
sys.path.insert(0, ".")
import numpy as np, pandas as pd
from sqlalchemy import text
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, roc_auc_score, brier_score_loss
from app.database import SessionLocal
from app.services import ml_service as M

db = SessionLocal()
syn = {r[0] for r in db.execute(text("select id::text from users where email like '%@synthetic-college.com'"))}
df = M.load_task_frame(db)
df = df[df["user_id"].isin(syn)].reset_index(drop=True)
X = M.training_matrix(df)
n = len(X); i_test, i_val = int(n*0.75), int(n*0.75*0.8)
tr, va, te = X.iloc[:i_val], X.iloc[i_val:i_test], X.iloc[i_test:]
print("tasks in frame", len(df), "completed rows", n, "train/val/test", len(tr), len(va), len(te))
yte = te["late"].values
out = {"n_tasks": int(len(df)), "rows": [len(tr), len(va), len(te)], "test_late_rate": round(float(yte.mean()),4),
       "baseline_acc": round(1-float(yte.mean()),4)}
def mac_f1(y, pred): return f1_score(y, pred, average="macro", zero_division=0)
def evaluate(name, p_va, p_te):
    t = M._pick_threshold(va["late"], p_va); pred = (p_te >= t).astype(int)
    return {"accuracy": round(accuracy_score(yte,pred),3), "macro_f1": round(mac_f1(yte,pred),3),
            "auc": round(roc_auc_score(yte,p_te),3), "late_recall": round(recall_score(yte,pred,zero_division=0),3),
            "late_precision": round(precision_score(yte,pred,zero_division=0),3), "threshold": round(t,2)}
models = {
 "Logistic regression": make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000, class_weight="balanced")),
 "Random forest": RandomForestClassifier(n_estimators=300, min_samples_leaf=10, class_weight="balanced_subsample", random_state=42, n_jobs=-1),
 "Gradient boosting": GradientBoostingClassifier(random_state=42),
}
res, probs = {}, {}
for k, m in models.items():
    m.fit(tr[M.FEATURES], tr["late"])
    pv, pt = m.predict_proba(va[M.FEATURES])[:,1], m.predict_proba(te[M.FEATURES])[:,1]
    res[k] = evaluate(k, pv, pt); probs[k] = pt
# heuristic baselines turned into scores (higher = more likely late)
def rank_score(col, sign):
    ref = np.sort(sign * tr[col].values.astype(float))
    f = lambda d: np.searchsorted(ref, sign * d[col].values.astype(float), side="right") / len(ref)
    return f(va), f(te)
res["FIFO (queue length at assignment)"] = evaluate("fifo", *rank_score("open_load", 1))
res["EDF (shorter time allowed = riskier)"] = evaluate("edf", *rank_score("days_allowed", -1))
out["models"] = res
# calibration of the chosen (logistic regression) model on the test set
p = probs["Logistic regression"]
bins = np.linspace(0,1,6); cal=[]
for a,b in zip(bins[:-1],bins[1:]):
    m = (p>=a)&((p<b)|(b==1)); 
    if m.sum(): cal.append({"bin":f"{a:.1f}-{b:.1f}","n":int(m.sum()),"mean_pred":round(float(p[m].mean()),3),"observed":round(float(yte[m].mean()),3)})
ece = sum(c["n"]*abs(c["mean_pred"]-c["observed"]) for c in cal)/len(p)
out["calibration"] = {"brier": round(brier_score_loss(yte,p),4), "brier_climatology": round(brier_score_loss(yte,np.full(len(yte),float(tr["late"].mean()))),4),
                      "ece": round(ece,4), "mean_predicted": round(float(p.mean()),3), "observed_rate": round(float(yte.mean()),3), "bins": cal}
# importance: standardised coefficients of the logistic model fitted on train
coef = models["Logistic regression"].named_steps["logisticregression"].coef_[0]
out["coef"] = {f: round(float(c),3) for f,c in zip(M.FEATURES, coef)}
json.dump(out, open("risk_eval.json","w"), indent=1)
print(json.dumps(out, indent=1))
