-- ============================================================================
-- MediSwitch MySQL 8.4 Database Schema
-- Single Source of Truth: docs/Projec.docx (Section 6.1 - 15 Tables)
-- Character Set: utf8mb4 (Full English + Hindi Unicode support)
-- ============================================================================

CREATE DATABASE IF NOT EXISTS mediswitch_db
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE mediswitch_db;

CREATE TABLE IF NOT EXISTS Users (
    user_id        BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    name           VARCHAR(120)    NOT NULL,
    email          VARCHAR(191)    NULL,
    mobile         VARCHAR(20)     NULL,
    password_hash  VARCHAR(255)    NOT NULL,
    role           ENUM('user', 'pharmacy', 'admin') NOT NULL DEFAULT 'user',
    is_active      TINYINT(1)      NOT NULL DEFAULT 1,
    created_at     DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (user_id),
    UNIQUE KEY uq_users_email (email),
    UNIQUE KEY uq_users_mobile (mobile),
    KEY idx_users_role (role)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS Medicines (
    medicine_id            BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    brand_name             VARCHAR(180)    NOT NULL,
    generic_name           VARCHAR(220)    NOT NULL,
    manufacturer           VARCHAR(180)    NOT NULL,
    dosage_form            VARCHAR(80)     NOT NULL COMMENT 'e.g. Tablet, Capsule, Syrup, Suspension, Injection',
    route                  VARCHAR(60)     NOT NULL COMMENT 'e.g. Oral, Topical, Intravenous',
    release_type           VARCHAR(60)     NOT NULL DEFAULT 'Immediate Release' COMMENT 'e.g. Immediate Release, Sustained Release, Extended Release, Enteric Coated',
    requires_prescription  TINYINT(1)      NOT NULL DEFAULT 0,
    common_uses            TEXT            NULL COMMENT 'General informational uses for Module C (with attribution)',
    info_source            VARCHAR(200)    NULL COMMENT 'Source attribution for general medicine info',
    created_at             DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (medicine_id),
    KEY idx_medicines_brand (brand_name),
    KEY idx_medicines_generic (generic_name),
    KEY idx_medicines_attrs (dosage_form, route, release_type)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS Ingredients (
    ingredient_id    BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    ingredient_name  VARCHAR(180)    NOT NULL,
    PRIMARY KEY (ingredient_id),
    UNIQUE KEY uq_ingredients_name (ingredient_name)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS Medicine_Ingredients (
    medicine_ingredient_id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    medicine_id            BIGINT UNSIGNED NOT NULL,
    ingredient_id          BIGINT UNSIGNED NOT NULL,
    strength               DECIMAL(10,3)   NOT NULL,
    unit                   VARCHAR(30)     NOT NULL COMMENT 'e.g. mg, mcg, ml, mg/5ml',
    PRIMARY KEY (medicine_ingredient_id),
    UNIQUE KEY uq_med_ingredient (medicine_id, ingredient_id),
    KEY idx_mi_ingredient (ingredient_id, strength, unit),
    CONSTRAINT fk_mi_medicine
        FOREIGN KEY (medicine_id) REFERENCES Medicines (medicine_id)
        ON DELETE CASCADE ON UPDATE CASCADE,
    CONSTRAINT fk_mi_ingredient
        FOREIGN KEY (ingredient_id) REFERENCES Ingredients (ingredient_id)
        ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS Medicine_Prices (
    price_id     BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    medicine_id  BIGINT UNSIGNED NOT NULL,
    pack_size    VARCHAR(100)    NOT NULL COMMENT 'e.g. Strip of 15 tablets, Bottle of 60 ml',
    unit_count   DECIMAL(10,2)   NULL COMMENT 'Reliable numeric unit count for per-unit calculation',
    pack_unit    VARCHAR(30)     NULL COMMENT 'e.g. tablet, capsule, ml',
    price        DECIMAL(10,2)   NOT NULL COMMENT 'Price in INR',
    source       VARCHAR(180)    NOT NULL COMMENT 'e.g. Jan Aushadhi Kendra Reference, Local Sample MRP',
    updated_at   DATE            NOT NULL,
    PRIMARY KEY (price_id),
    KEY idx_prices_medicine (medicine_id, updated_at),
    CONSTRAINT fk_prices_medicine
        FOREIGN KEY (medicine_id) REFERENCES Medicines (medicine_id)
        ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS First_Aid_Guides (
    guide_id             BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    title                VARCHAR(200)    NOT NULL,
    category             ENUM(
                            'burns',
                            'bleeding',
                            'choking',
                            'cardiac_arrest',
                            'stroke',
                            'seizures',
                            'poisoning',
                            'injuries'
                         ) NOT NULL,
    language             ENUM('en', 'hi') NOT NULL DEFAULT 'en',
    warning              TEXT            NOT NULL COMMENT 'Warning signs / critical red flags',
    emergency_help_note  TEXT            NOT NULL COMMENT 'When to call 112 / seek immediate emergency help',
    illustration_key     VARCHAR(80)     NULL COMMENT 'Frontend SVG/illustration identifier',
    review_date          DATE            NOT NULL,
    version              VARCHAR(20)     NOT NULL DEFAULT '1.0',
    review_status        ENUM('approved', 'draft') NOT NULL DEFAULT 'approved',
    PRIMARY KEY (guide_id),
    UNIQUE KEY uq_first_aid_cat_lang_ver (category, language, version),
    KEY idx_first_aid_category_lang (category, language)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS First_Aid_Steps (
    step_id      BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    guide_id     BIGINT UNSIGNED NOT NULL,
    sequence_no  INT UNSIGNED    NOT NULL,
    instruction  TEXT            NOT NULL,
    avoid_note   TEXT            NULL COMMENT 'Actions to avoid at this step or in general',
    PRIMARY KEY (step_id),
    UNIQUE KEY uq_guide_sequence (guide_id, sequence_no),
    CONSTRAINT fk_steps_guide
        FOREIGN KEY (guide_id) REFERENCES First_Aid_Guides (guide_id)
        ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS Prescriptions (
    prescription_id    BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    user_id            BIGINT UNSIGNED NOT NULL,
    file_reference     VARCHAR(500)    NOT NULL,
    original_filename  VARCHAR(255)    NULL,
    raw_ocr_text       LONGTEXT        NULL,
    upload_date        DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP,
    processing_status  ENUM(
                          'uploaded',
                          'preprocessed',
                          'ocr_completed',
                          'needs_review',
                          'confirmed',
                          'failed'
                       ) NOT NULL DEFAULT 'uploaded',
    PRIMARY KEY (prescription_id),
    KEY idx_prescriptions_user (user_id, upload_date),
    CONSTRAINT fk_prescriptions_user
        FOREIGN KEY (user_id) REFERENCES Users (user_id)
        ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS Prescription_Items (
    item_id              BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    prescription_id      BIGINT UNSIGNED NOT NULL,
    matched_medicine_id  BIGINT UNSIGNED NULL,
    extracted_name       VARCHAR(220)    NOT NULL,
    confirmed_name       VARCHAR(220)    NULL,
    strength             VARCHAR(80)     NULL,
    dosage_text          VARCHAR(255)    NULL,
    frequency            VARCHAR(120)    NULL,
    duration             VARCHAR(120)    NULL,
    is_uncertain         TINYINT(1)      NOT NULL DEFAULT 1,
    confidence_note      VARCHAR(255)    NULL,
    PRIMARY KEY (item_id),
    KEY idx_pi_prescription (prescription_id),
    KEY idx_pi_medicine (matched_medicine_id),
    CONSTRAINT fk_pi_prescription
        FOREIGN KEY (prescription_id) REFERENCES Prescriptions (prescription_id)
        ON DELETE CASCADE ON UPDATE CASCADE,
    CONSTRAINT fk_pi_medicine
        FOREIGN KEY (matched_medicine_id) REFERENCES Medicines (medicine_id)
        ON DELETE SET NULL ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS Pharmacies (
    pharmacy_id          BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    owner_user_id        BIGINT UNSIGNED NOT NULL,
    name                 VARCHAR(180)    NOT NULL,
    address              TEXT            NOT NULL,
    area_locality        VARCHAR(120)    NOT NULL,
    city                 VARCHAR(80)     NOT NULL DEFAULT 'Lucknow',
    latitude             DECIMAL(9,6)    NULL,
    longitude            DECIMAL(9,6)    NULL,
    contact              VARCHAR(30)     NOT NULL,
    licence_reference    VARCHAR(120)    NOT NULL,
    verification_status  ENUM('pending', 'verified', 'rejected') NOT NULL DEFAULT 'pending',
    estimated_fulfilment VARCHAR(100)    NULL DEFAULT '45-60 mins (sample estimate)',
    created_at           DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (pharmacy_id),
    UNIQUE KEY uq_pharmacy_licence (licence_reference),
    KEY idx_pharmacies_status_area (verification_status, area_locality),
    KEY idx_pharmacies_owner (owner_user_id),
    CONSTRAINT fk_pharmacies_owner
        FOREIGN KEY (owner_user_id) REFERENCES Users (user_id)
        ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS Inventory (
    inventory_id    BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    pharmacy_id     BIGINT UNSIGNED NOT NULL,
    medicine_id     BIGINT UNSIGNED NOT NULL,
    stock_quantity  INT UNSIGNED    NOT NULL DEFAULT 0,
    listed_price    DECIMAL(10,2)   NOT NULL,
    updated_at      DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (inventory_id),
    UNIQUE KEY uq_inventory_pharmacy_med (pharmacy_id, medicine_id),
    KEY idx_inventory_medicine_stock (medicine_id, stock_quantity),
    CONSTRAINT fk_inventory_pharmacy
        FOREIGN KEY (pharmacy_id) REFERENCES Pharmacies (pharmacy_id)
        ON DELETE CASCADE ON UPDATE CASCADE,
    CONSTRAINT fk_inventory_medicine
        FOREIGN KEY (medicine_id) REFERENCES Medicines (medicine_id)
        ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS Orders (
    order_id          BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    user_id           BIGINT UNSIGNED NOT NULL,
    pharmacy_id       BIGINT UNSIGNED NOT NULL,
    prescription_id   BIGINT UNSIGNED NULL,
    delivery_address  TEXT            NOT NULL,
    total_amount      DECIMAL(10,2)   NOT NULL DEFAULT 0.00,
    payment_method    ENUM('COD', 'ONLINE_DEMO') NOT NULL DEFAULT 'COD',
    payment_status    ENUM('pending', 'paid_demo', 'cod_due', 'refunded') NOT NULL DEFAULT 'cod_due',
    order_status      ENUM(
                         'requested',
                         'verification_pending',
                         'accepted',
                         'clarification_needed',
                         'packed',
                         'dispatched',
                         'delivered',
                         'rejected',
                         'cancelled'
                      ) NOT NULL DEFAULT 'requested',
    pharmacy_note     TEXT            NULL,
    created_at        DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at        DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (order_id),
    KEY idx_orders_user (user_id, created_at),
    KEY idx_orders_pharmacy_status (pharmacy_id, order_status),
    CONSTRAINT fk_orders_user
        FOREIGN KEY (user_id) REFERENCES Users (user_id)
        ON DELETE RESTRICT ON UPDATE CASCADE,
    CONSTRAINT fk_orders_pharmacy
        FOREIGN KEY (pharmacy_id) REFERENCES Pharmacies (pharmacy_id)
        ON DELETE RESTRICT ON UPDATE CASCADE,
    CONSTRAINT fk_orders_prescription
        FOREIGN KEY (prescription_id) REFERENCES Prescriptions (prescription_id)
        ON DELETE SET NULL ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS Order_Items (
    order_item_id  BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    order_id       BIGINT UNSIGNED NOT NULL,
    medicine_id    BIGINT UNSIGNED NOT NULL,
    quantity       INT UNSIGNED    NOT NULL,
    unit_price     DECIMAL(10,2)   NOT NULL,
    PRIMARY KEY (order_item_id),
    KEY idx_order_items_order (order_id),
    CONSTRAINT fk_order_items_order
        FOREIGN KEY (order_id) REFERENCES Orders (order_id)
        ON DELETE CASCADE ON UPDATE CASCADE,
    CONSTRAINT fk_order_items_medicine
        FOREIGN KEY (medicine_id) REFERENCES Medicines (medicine_id)
        ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS Deliveries (
    delivery_id         BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    order_id            BIGINT UNSIGNED NOT NULL,
    delivery_partner    VARCHAR(150)    NOT NULL DEFAULT 'Pharmacy Self-Delivery (Prototype)',
    tracking_reference  VARCHAR(100)    NULL,
    delivery_status     ENUM(
                           'pending',
                           'assigned',
                           'packed',
                           'out_for_delivery',
                           'delivered',
                           'cancelled'
                        ) NOT NULL DEFAULT 'pending',
    updated_at          DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (delivery_id),
    UNIQUE KEY uq_deliveries_order (order_id),
    CONSTRAINT fk_deliveries_order
        FOREIGN KEY (order_id) REFERENCES Orders (order_id)
        ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS Audit_Logs (
    log_id       BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    user_id      BIGINT UNSIGNED NULL,
    action       VARCHAR(120)    NOT NULL,
    record_type  VARCHAR(80)     NOT NULL,
    record_id    VARCHAR(80)     NULL,
    details      TEXT            NULL,
    timestamp    DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (log_id),
    KEY idx_audit_user_time (user_id, timestamp),
    KEY idx_audit_record (record_type, record_id),
    CONSTRAINT fk_audit_user
        FOREIGN KEY (user_id) REFERENCES Users (user_id)
        ON DELETE SET NULL ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
