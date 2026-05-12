CREATE TABLE IF NOT EXISTS users (
    id INT PRIMARY KEY AUTO_INCREMENT,
    full_name VARCHAR(120) NOT NULL,
    email VARCHAR(255) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS family_members (
    id INT PRIMARY KEY AUTO_INCREMENT,
    user_id INT NOT NULL,
    name VARCHAR(120) NOT NULL,
    age INT NULL,
    gender VARCHAR(30) NULL,
    relation VARCHAR(80) NULL,
    medical_notes TEXT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_family_members_user
        FOREIGN KEY (user_id) REFERENCES users(id)
        ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS documents (
    id INT PRIMARY KEY AUTO_INCREMENT,
    member_id INT NOT NULL,
    file_name VARCHAR(255) NOT NULL,
    file_path VARCHAR(500) NOT NULL,
    file_type VARCHAR(20) NOT NULL,
    title VARCHAR(255) NULL,
    document_type VARCHAR(50) NOT NULL DEFAULT 'prescription',
    is_active TINYINT(1) NOT NULL DEFAULT 1,
    uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_documents_member
        FOREIGN KEY (member_id) REFERENCES family_members(id)
        ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS document_analysis (
    id INT PRIMARY KEY AUTO_INCREMENT,
    document_id INT NOT NULL UNIQUE,
    extracted_text LONGTEXT NULL,
    summary TEXT NULL,
    medicines_detected LONGTEXT NULL,
    dosage_lines LONGTEXT NULL,
    possible_risks LONGTEXT NULL,
    precautions LONGTEXT NULL,
    doctor_name VARCHAR(255) NULL,
    disease VARCHAR(255) NULL,
    tests_recommended LONGTEXT NULL,
    visit_date TIMESTAMP NULL DEFAULT NULL,
    next_visit_date DATE NULL,
    method_used VARCHAR(30) NOT NULL DEFAULT 'free_ocr',
    enhanced_at TIMESTAMP NULL DEFAULT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_document_analysis_document
        FOREIGN KEY (document_id) REFERENCES documents(id)
        ON DELETE CASCADE
);

SET @add_method_used = (
    SELECT IF(
        EXISTS(
            SELECT 1
            FROM information_schema.COLUMNS
            WHERE TABLE_SCHEMA = DATABASE()
              AND TABLE_NAME = 'document_analysis'
              AND COLUMN_NAME = 'method_used'
        ),
        'SELECT 1',
        'ALTER TABLE document_analysis ADD COLUMN method_used VARCHAR(30) NOT NULL DEFAULT ''free_ocr'''
    )
);
PREPARE stmt_add_method_used FROM @add_method_used;
EXECUTE stmt_add_method_used;
DEALLOCATE PREPARE stmt_add_method_used;

SET @add_enhanced_at = (
    SELECT IF(
        EXISTS(
            SELECT 1
            FROM information_schema.COLUMNS
            WHERE TABLE_SCHEMA = DATABASE()
              AND TABLE_NAME = 'document_analysis'
              AND COLUMN_NAME = 'enhanced_at'
        ),
        'SELECT 1',
        'ALTER TABLE document_analysis ADD COLUMN enhanced_at TIMESTAMP NULL DEFAULT NULL'
    )
);
PREPARE stmt_add_enhanced_at FROM @add_enhanced_at;
EXECUTE stmt_add_enhanced_at;
DEALLOCATE PREPARE stmt_add_enhanced_at;

SET @add_doctor_name = (
    SELECT IF(
        EXISTS(
            SELECT 1 FROM information_schema.COLUMNS
            WHERE TABLE_SCHEMA = DATABASE()
              AND TABLE_NAME = 'document_analysis'
              AND COLUMN_NAME = 'doctor_name'
        ),
        'SELECT 1',
        'ALTER TABLE document_analysis ADD COLUMN doctor_name VARCHAR(255) NULL'
    )
);
PREPARE stmt_add_doctor_name FROM @add_doctor_name;
EXECUTE stmt_add_doctor_name;
DEALLOCATE PREPARE stmt_add_doctor_name;

SET @add_disease = (
    SELECT IF(
        EXISTS(
            SELECT 1 FROM information_schema.COLUMNS
            WHERE TABLE_SCHEMA = DATABASE()
              AND TABLE_NAME = 'document_analysis'
              AND COLUMN_NAME = 'disease'
        ),
        'SELECT 1',
        'ALTER TABLE document_analysis ADD COLUMN disease VARCHAR(255) NULL'
    )
);
PREPARE stmt_add_disease FROM @add_disease;
EXECUTE stmt_add_disease;
DEALLOCATE PREPARE stmt_add_disease;

SET @add_tests_recommended = (
    SELECT IF(
        EXISTS(
            SELECT 1 FROM information_schema.COLUMNS
            WHERE TABLE_SCHEMA = DATABASE()
              AND TABLE_NAME = 'document_analysis'
              AND COLUMN_NAME = 'tests_recommended'
        ),
        'SELECT 1',
        'ALTER TABLE document_analysis ADD COLUMN tests_recommended LONGTEXT NULL'
    )
);
PREPARE stmt_add_tests_recommended FROM @add_tests_recommended;
EXECUTE stmt_add_tests_recommended;
DEALLOCATE PREPARE stmt_add_tests_recommended;

SET @add_visit_date = (
    SELECT IF(
        EXISTS(
            SELECT 1 FROM information_schema.COLUMNS
            WHERE TABLE_SCHEMA = DATABASE()
              AND TABLE_NAME = 'document_analysis'
              AND COLUMN_NAME = 'visit_date'
        ),
        'SELECT 1',
        'ALTER TABLE document_analysis ADD COLUMN visit_date TIMESTAMP NULL DEFAULT NULL'
    )
);
PREPARE stmt_add_visit_date FROM @add_visit_date;
EXECUTE stmt_add_visit_date;
DEALLOCATE PREPARE stmt_add_visit_date;

SET @add_next_visit_date = (
    SELECT IF(
        EXISTS(
            SELECT 1 FROM information_schema.COLUMNS
            WHERE TABLE_SCHEMA = DATABASE()
              AND TABLE_NAME = 'document_analysis'
              AND COLUMN_NAME = 'next_visit_date'
        ),
        'SELECT 1',
        'ALTER TABLE document_analysis ADD COLUMN next_visit_date DATE NULL'
    )
);
PREPARE stmt_add_next_visit_date FROM @add_next_visit_date;
EXECUTE stmt_add_next_visit_date;
DEALLOCATE PREPARE stmt_add_next_visit_date;

SET @add_document_title = (
    SELECT IF(
        EXISTS(
            SELECT 1
            FROM information_schema.COLUMNS
            WHERE TABLE_SCHEMA = DATABASE()
              AND TABLE_NAME = 'documents'
              AND COLUMN_NAME = 'title'
        ),
        'SELECT 1',
        'ALTER TABLE documents ADD COLUMN title VARCHAR(255) NULL'
    )
);
PREPARE stmt_add_document_title FROM @add_document_title;
EXECUTE stmt_add_document_title;
DEALLOCATE PREPARE stmt_add_document_title;

SET @add_document_is_active = (
    SELECT IF(
        EXISTS(
            SELECT 1
            FROM information_schema.COLUMNS
            WHERE TABLE_SCHEMA = DATABASE()
              AND TABLE_NAME = 'documents'
              AND COLUMN_NAME = 'is_active'
        ),
        'SELECT 1',
        'ALTER TABLE documents ADD COLUMN is_active TINYINT(1) NOT NULL DEFAULT 1'
    )
);
PREPARE stmt_add_document_is_active FROM @add_document_is_active;
EXECUTE stmt_add_document_is_active;
DEALLOCATE PREPARE stmt_add_document_is_active;

SET @add_document_type = (
    SELECT IF(
        EXISTS(
            SELECT 1
            FROM information_schema.COLUMNS
            WHERE TABLE_SCHEMA = DATABASE()
              AND TABLE_NAME = 'documents'
              AND COLUMN_NAME = 'document_type'
        ),
        'SELECT 1',
        'ALTER TABLE documents ADD COLUMN document_type VARCHAR(50) NOT NULL DEFAULT ''prescription'''
    )
);
PREPARE stmt_add_document_type FROM @add_document_type;
EXECUTE stmt_add_document_type;
DEALLOCATE PREPARE stmt_add_document_type;
