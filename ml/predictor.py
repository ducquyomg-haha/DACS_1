from pathlib import Path
import joblib
import pandas as pd

MODEL_PATH= Path(r"D:\Do_An\DACS1\models\xgb_stroke_bundle.joblib")


class StrokePredictor:
    def __init__(self,model_path:Path=MODEL_PATH)->None:
        bundle= joblib.load(model_path)
        self.preprocess = bundle["preprocess"]
        self.model = bundle["model"]
        self.low_threshold = float(bundle["low_threshold"])
        self.high_threshold = float(bundle["high_threshold"])

        self.feature_cols = bundle.get("feature_cols") or bundle["features_cols"]

    def _build_recommendation(self,features: dict,risk_level: str)-> str:
        tips=[]
        if features.get("smoking_status") in (1,2):
            tips.append("Giảm dần và bỏ thuốc lá để giảm mạnh nguy cơ tắc nghẽn mạch máu.")
        if features.get("ecig_status") in (2, 3):
            tips.append("Hạn chế/ngừng sử dụng thuốc lá điện tử (vape).")
        if features.get("exercise_30d") == 0:
            tips.append("Duy trì vận động ít nhất 30 phút/ngày (đi bộ nhanh, chạy bộ, bơi...).")
        if features.get("bmi") is not None and float(features["bmi"]) >= 25:
            tips.append("Kiểm soát cân nặng để đưa chỉ số BMI về vùng khỏe mạnh (18.5 - 24.9).")
        if features.get("ment_bad_days") is not None and int(features["ment_bad_days"]) >= 10:
            tips.append("Ngủ đủ giấc và giảm áp lực/stress kéo dài trong công việc, học tập.")
        if features.get("binge_drinking") == 1 or (
            features.get("drinks_per_day") is not None and float(features["drinks_per_day"]) >= 1.0
        ):
            tips.append("Hạn chế rượu bia, tránh uống quá độ theo đợt.")
        if features.get("diabetes") == 1 or features.get("heart_attack") == 1 or features.get("coronary_heart_disease") == 1:
            tips.append("Tuân thủ phác đồ điều trị và tái khám định kỳ các bệnh lý nền.")
        if risk_level == "CAO":
            header = "CẢNH BÁO NGUY CƠ CAO: Bạn nên chủ động đi khám sàng lọc tim mạch - thần kinh sớm."
        elif risk_level == "TRUNG_BINH":
            header = "NGUY CƠ TRUNG BÌNH: Cần điều chỉnh lối sống và theo dõi định kỳ hằng tuần."
        else:
            header = "NGUY CƠ THẤP: Duy trì thói quen sinh hoạt lành mạnh hiện tại."

        body = "\n- ".join(tips) if tips else "Tiếp tục duy trì chế độ ăn uống, vận động và kiểm tra định kỳ."
        disclaimer = "(*) Kết quả chỉ mang tính tham khảo sàng lọc sớm, không thay thế chẩn đoán của bác sĩ."

        return f"{header}\n\nGợi ý cải thiện:\n- {body}\n\n{disclaimer}"

    def predict(self,features: dict)->dict:
        row = {col:features.get(col,None) for col in self.feature_cols}
        X_df = pd.DataFrame([row], columns=self.feature_cols).astype(float)
        X_proc= self.preprocess.transform(X_df)

        prob = float(self.model.predict_proba(X_proc)[0,1])
        risk_score= round(prob*100.0,2)

        if prob>= self.high_threshold:
            risk_level="CAO"
            risk_label="Nguy cơ CAO"
        elif prob >= self.low_threshold:
            risk_level = "TRUNG_BINH"
            risk_label = "Nguy cơ TRUNG BÌNH"
        else:
            risk_level = "THAP"
            risk_label = "Nguy cơ THẤP"
        return {
            "probability": prob,
            "risk_score": risk_score,
            "risk_level": risk_level,
            "risk_label":risk_label,
            "recommendation": self._build_recommendation(features, risk_level),
        }


if __name__ == "__main__":
    predictor = StrokePredictor()

    sample_user = {
        "age": 28, "is_male": 1, "bmi": 30.5, "education": 6, "employment": 1, "income": 7,
        "exercise_30d": 0, "smoking_status": 1, "ecig_status": 3, "smokeless_tobacco": 3,
        "binge_drinking": 1, "drinks_per_day": 1.0, "general_health": 4,
        "phys_bad_days": 10, "ment_bad_days": 20, "diff_walking": 0, "last_checkup": 3,
        "med_cost_barrier": 0, "heart_attack": 0, "coronary_heart_disease": 0,
        "diabetes": 3, "kidney_disease": 0, "depression": 1, "copd": 0,
    }

    before = predictor.predict(sample_user)
    print(f"HIỆN TẠI : {before['risk_score']}/100 ({before['risk_label']})")

    improved = dict(sample_user)
    improved.update({"smoking_status": 3, "exercise_30d": 1, "bmi": 22.5, "ment_bad_days": 3, "binge_drinking": 0})
    after = predictor.predict(improved)
    print(f"WHAT-IF  : {after['risk_score']}/100 ({after['risk_label']})")
    print(f"-> Giảm  : {before['risk_score'] - after['risk_score']:.2f} điểm rủi ro!")