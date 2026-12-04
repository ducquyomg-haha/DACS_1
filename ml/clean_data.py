from pathlib import Path
import numpy as np
import pandas as pd

XPT_PATH = Path(r"C:\Users\ADMIN\Downloads\NHANES2024.xpt")
OUT_CSV= Path(r"D:\Do_An\DACS1\data\stroke_young_clean.csv")
MAX_AGE = 49

SELECTED_COLUMNS = [
     "CVDSTRK3", #label
     "_AGE80", "SEXVAR", "_BMI5", "EDUCA", "EMPLOY1", "INCOME3",
     "EXERANY2", "_SMOKER3", "ECIGNOW3", "USENOW3", "_RFBING6", "DROCDY4_",
     "GENHLTH", "PHYSHLTH", "MENTHLTH", "DIFFWALK", "CHECKUP1", "MEDCOST1",
     "CVDINFR4", "CVDCRHD4", "DIABETE4", "CHCKDNY2", "ADDEPEV3", "CHCCOPD3",
]

def clean_data()-> None:

    df = pd.read_sas(XPT_PATH, format="xport")[SELECTED_COLUMNS].copy()

    #print(len(df),df.shape[1])

    df = df[df["CVDSTRK3"].isin([1, 2])].copy()

    df["stroke"] = (df["CVDSTRK3"]==1).astype(int)

    df.drop(columns=["CVDSTRK3"], inplace=True)

    df = df[(df["_AGE80"] >= 18) & (df["_AGE80"] <= MAX_AGE)].copy()


    cols_79 = [ #Cac cot co ma dac biet gay kho hieu
        "EXERANY2", "ECIGNOW3", "USENOW3", "GENHLTH", "DIFFWALK",
        "CHECKUP1", "MEDCOST1", "CVDINFR4", "CVDCRHD4", "DIABETE4",
        "CHCKDNY2", "ADDEPEV3", "CHCCOPD3",
    ]

    for col in cols_79:
        df[col]=df[col].replace({7:np.nan, 9:np.nan})

    for col in ["EDUCA", "EMPLOY1", "_SMOKER3", "_RFBING6"]:
        df[col]=df[col].replace({9:np.nan})

    df["INCOME3"] = df["INCOME3"].replace({77:np.nan, 99:np.nan})

    for col in ["PHYSHLTH", "MENTHLTH"]:
        df[col]=df[col].replace({88: 0, 77: np.nan, 99: np.nan})

    df["CHECKUP1"] = df["CHECKUP1"].replace({8: 5})


    binary_cols = [
        "SEXVAR", "EXERANY2", "DIFFWALK", "MEDCOST1",
        "CVDINFR4", "CVDCRHD4", "CHCKDNY2", "ADDEPEV3", "CHCCOPD3",
    ]

    for col in binary_cols:
        df[col]=df[col].replace({2: 0})

    df["_RFBING6"] = df["_RFBING6"].replace({1: 0, 2: 1})

    df["_BMI5"] = (df["_BMI5"]/100).round(2)

    df["DROCDY4_"] = (df["DROCDY4_"].replace({900: np.nan}) / 100).round(2)  # lan uong ruou

    rename_dict = {
        "_AGE80": "age",
        "SEXVAR": "is_male",
        "_BMI5": "bmi",
        "EDUCA": "education",
        "EMPLOY1": "employment",
        "INCOME3": "income",
        "EXERANY2": "exercise_30d",
        "_SMOKER3": "smoking_status",
        "ECIGNOW3": "ecig_status",
        "USENOW3": "smokeless_tobacco",
        "_RFBING6": "binge_drinking",
        "DROCDY4_": "drinks_per_day",
        "GENHLTH": "general_health",
        "PHYSHLTH": "phys_bad_days",
        "MENTHLTH": "ment_bad_days",
        "DIFFWALK": "diff_walking",
        "CHECKUP1": "last_checkup",
        "MEDCOST1": "med_cost_barrier",
        "CVDINFR4": "heart_attack",
        "CVDCRHD4": "coronary_heart_disease",
        "DIABETE4": "diabetes",
        "CHCKDNY2": "kidney_disease",
        "ADDEPEV3": "depression",
        "CHCCOPD3": "copd",
    }
    #Doi ten cac cot
    df.rename(columns=rename_dict, inplace=True)

    dups=len(df)
    df.drop_duplicates(inplace=True)

    #print(f" Removed {dups-len(df)} duplicate rows")

    OUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT_CSV, index=False)

    print(f" Số ca đột quỵ: {df['stroke'].sum()} trong tổng số {len(df)} ca")
    print(df.head())


if __name__ == "__main__":
    clean_data()