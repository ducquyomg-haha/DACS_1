

CREATE DATABASE IF NOT EXISTS stroke_warning_db
  CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

USE stroke_warning_db;

CREATE TABLE IF NOT EXISTS users (
    user_id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(50) NOT NULL UNIQUE,
    password VARCHAR(100) NOT NULL,
    full_name VARCHAR(100) NOT NULL,
    birth_year SMALLINT,
    is_male TINYINT(1) DEFAULT 1,
    security_ques varchar(150),
    security_ans varchar(100),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS health_assessments(
    assessment_id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    assessed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    age TINYINT UNSIGNED NOT NULL,
    is_male TINYINT(1),
    bmi DECIMAL(5,2),
    education TINYINT,
    employment TINYINT,
    income TINYINT,

    exercise_30d TINYINT(1),
    smoking_status TINYINT,
    ecig_status TINYINT,
    smokeless_tobacco TINYINT,
    binge_drinking TINYINT(1),
    drinks_per_day DECIMAL(5,2),

    general_health TINYINT,
    phys_bad_days TINYINT,
    ment_bad_days TINYINT,
    diff_walking TINYINT(1),
    last_checkup TINYINT,
    med_cost_barrier TINYINT(1),

    heart_attack TINYINT(1),
    coronary_heart_disease TINYINT(1),
    diabetes TINYINT,
    kidney_disease TINYINT(1),
    depression TINYINT(1),
    copd TINYINT(1),

    FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS prediction_results(
    prediction_id INT AUTO_INCREMENT PRIMARY KEY,
    assessment_id INT NOT NULL UNIQUE,
    risk_score DECIMAL(5,2) NOT NULL,
    risk_level ENUM('Low', 'Moderate', 'High') NOT NULL,
    recommendation TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (assessment_id) REFERENCES health_assessments(assessment_id) ON DELETE CASCADE
);

--
CREATE TABLE IF NOT EXISTS weekly_checkins(
    checkin_id INT AUTO_increment primary key,
    user_id int not null,
    year_week char(8) not null,
    note varchar(255) default '',
    checkin_at timestamp default current_timestamp,

    unique key uq_user_week(user_id,year_week),
    foreign key (user_id) references users(user_id) on delete cascade
    );