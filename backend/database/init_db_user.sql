CREATE DATABASE IF NOT EXISTS mediswitch_db
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

CREATE USER IF NOT EXISTS 'mediswitch_user'@'localhost' IDENTIFIED BY 'mediswitch_pass_2026';
CREATE USER IF NOT EXISTS 'mediswitch_user'@'127.0.0.1' IDENTIFIED BY 'mediswitch_pass_2026';

GRANT ALL PRIVILEGES ON mediswitch_db.* TO 'mediswitch_user'@'localhost';
GRANT ALL PRIVILEGES ON mediswitch_db.* TO 'mediswitch_user'@'127.0.0.1';
FLUSH PRIVILEGES;
