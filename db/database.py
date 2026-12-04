from datetime import date, timedelta
import mysql.connector
from mysql.connector import Error

DB_CONFIG = {
    "host": "localhost",
    "port": 3306,
    "user": "root",
    "password": "yourpassword",
    "database": "stroke_warning_db",
}

RISK_LEVEL_MAP = {
    "THAP": "Low",
    "TRUNG_BINH": "Moderate",
    "CAO": "High",
}


def get_connection():
    try:
        return mysql.connector.connect(**DB_CONFIG)
    except Error as e:
        raise RuntimeError(f"Không thể kết nối MySQL: {e}") from e


def register_user(
    username: str,
    password: str,
    full_name: str,
    birth_year: int,
    is_male: int,
    security_ques: str,
    security_ans: str,
) -> tuple[bool, str]:
    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute(
            """
            INSERT INTO users (username, password, full_name, birth_year, is_male, security_ques, security_ans)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            """,
            (
                username.strip(),
                password,
                full_name.strip(),
                birth_year,
                is_male,
                security_ques.strip(),
                security_ans.strip().lower(),
            ),
        )
        conn.commit()
        return True, "Đăng ký tài khoản thành công!"
    except mysql.connector.IntegrityError:
        return False, "Tên đăng nhập đã tồn tại, vui lòng chọn tên khác."
    except Error as e:
        return False, f"Lỗi khi đăng ký tài khoản: {e}"
    finally:
        cur.close()
        conn.close()


def login_user(username: str, password: str) -> dict | None:
    conn = get_connection()
    cur = conn.cursor(dictionary=True)
    try:
        cur.execute(
            "SELECT * FROM users WHERE username = %s AND password = %s",
            (username.strip(), password),
        )
        return cur.fetchone()
    finally:
        cur.close()
        conn.close()


def get_security_question(username: str) -> str | None:
    conn = get_connection()
    cur = conn.cursor(dictionary=True)
    try:
        cur.execute(
            "SELECT security_ques FROM users WHERE username = %s",
            (username.strip(),),
        )
        row = cur.fetchone()
        return row["security_ques"] if row else None
    finally:
        cur.close()
        conn.close()


def reset_password(username: str, security_ans: str, new_password: str) -> tuple[bool, str]:
    conn = get_connection()
    cur = conn.cursor(dictionary=True)
    try:
        cur.execute(
            "SELECT user_id, security_ans FROM users WHERE username = %s",
            (username.strip(),),
        )
        row = cur.fetchone()
        if not row:
            return False, "Không tìm thấy tên đăng nhập này."
        saved_ans = (row["security_ans"] or "").strip().lower()
        if saved_ans != security_ans.strip().lower():
            return False, "Câu trả lời bảo mật không chính xác!"

        cur.execute(
            "UPDATE users SET password = %s WHERE user_id = %s",
            (new_password, row["user_id"]),
        )
        conn.commit()
        return True, "Đặt lại mật khẩu thành công!"
    finally:
        cur.close()
        conn.close()


def save_assessment_and_prediction(
    user_id: int,
    features: dict,
    risk_score: float,
    risk_level: str,
    recommendation: str,
) -> int:
    cols = [
        "age", "is_male", "bmi", "education", "employment", "income",
        "exercise_30d", "smoking_status", "ecig_status", "smokeless_tobacco",
        "binge_drinking", "drinks_per_day", "general_health", "phys_bad_days",
        "ment_bad_days", "diff_walking", "last_checkup", "med_cost_barrier",
        "heart_attack", "coronary_heart_disease", "diabetes",
        "kidney_disease", "depression", "copd",
    ]
    placeholders = ", ".join(["%s"] * (len(cols) + 1))
    col_names = ", ".join(["user_id"] + cols)
    values = [user_id] + [features.get(c) for c in cols]
    db_risk_level = RISK_LEVEL_MAP.get(risk_level, risk_level)

    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute(
            f"INSERT INTO health_assessments ({col_names}) VALUES ({placeholders})",
            values,
        )
        assessment_id = cur.lastrowid

        cur.execute(
            """
            INSERT INTO prediction_results (assessment_id, risk_score, risk_level, recommendation)
            VALUES (%s, %s, %s, %s)
            """,
            (assessment_id, round(risk_score, 2), db_risk_level, recommendation),
        )
        conn.commit()
        return assessment_id
    except Exception:
        conn.rollback()
        raise
    finally:
        cur.close()
        conn.close()


def get_latest_assessment(user_id: int) -> dict | None:
    conn = get_connection()
    cur = conn.cursor(dictionary=True)
    try:
        cur.execute(
            """
            SELECT * FROM health_assessments
            WHERE user_id = %s
            ORDER BY assessed_at DESC, assessment_id DESC
            LIMIT 1
            """,
            (user_id,),
        )
        return cur.fetchone()
    finally:
        cur.close()
        conn.close()


def get_user_history(user_id: int) -> list[dict]:
    conn = get_connection()
    cur = conn.cursor(dictionary=True)
    try:
        cur.execute(
            """
            SELECT a.assessment_id, a.assessed_at, a.age, a.bmi,
                   a.ment_bad_days, a.exercise_30d,
                   p.risk_score, p.risk_level, p.recommendation
            FROM health_assessments a
            JOIN prediction_results p ON a.assessment_id = p.assessment_id
            WHERE a.user_id = %s
            ORDER BY a.assessed_at ASC, a.assessment_id ASC
            """,
            (user_id,),
        )
        return cur.fetchall()
    finally:
        cur.close()
        conn.close()


def delete_assessment(assessment_id: int, user_id: int) -> None:
    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute(
            "DELETE FROM health_assessments WHERE assessment_id = %s AND user_id = %s",
            (assessment_id, user_id),
        )
        conn.commit()
    finally:
        cur.close()
        conn.close()


def _iso_week_str(d: date) -> str:
    iso = d.isocalendar()
    return f"{iso.year}-W{iso.week:02d}"


def checkin_this_week(user_id: int, note: str = "") -> tuple[bool, str]:
    week_str = _iso_week_str(date.today())
    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute(
            "INSERT INTO weekly_checkins (user_id, year_week, note) VALUES (%s, %s, %s)",
            (user_id, week_str, note.strip()),
        )
        conn.commit()
        return True, f"Điểm danh tuần {week_str} thành công!"
    except mysql.connector.IntegrityError:
        return False, f"Bạn đã điểm danh tuần {week_str} rồi!"
    finally:
        cur.close()
        conn.close()


def get_weekly_streak(user_id: int) -> dict:
    conn = get_connection()
    cur = conn.cursor(dictionary=True)
    try:
        cur.execute(
            "SELECT year_week, note, checkin_at FROM weekly_checkins WHERE user_id = %s ORDER BY year_week DESC",
            (user_id,),
        )
        rows = cur.fetchall()
    finally:
        cur.close()
        conn.close()

    checked_weeks = {r["year_week"] for r in rows}
    today = date.today()
    this_week = _iso_week_str(today)
    checked_this_week = this_week in checked_weeks

    streak = 0
    cursor_day = today if checked_this_week else today - timedelta(weeks=1)
    while _iso_week_str(cursor_day) in checked_weeks:
        streak += 1
        cursor_day -= timedelta(weeks=1)

    return {
        "this_week": this_week,
        "checked_this_week": checked_this_week,
        "current_streak": streak,
        "total_checkins": len(rows),
        "history": rows,
    }


if __name__ == "__main__":
    try:
        conn = get_connection()
        print("Kết nối MySQL thành công! Database:", conn.database)
        conn.close()
    except Exception as e:
        print("Lỗi kết nối MySQL:", e)
