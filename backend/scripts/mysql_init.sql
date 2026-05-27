CREATE DATABASE IF NOT EXISTS aitestflow
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

CREATE USER IF NOT EXISTS 'aitestflow_user'@'localhost'
  IDENTIFIED BY 'AITestFlow@local2026';

CREATE USER IF NOT EXISTS 'aitestflow_user'@'127.0.0.1'
  IDENTIFIED BY 'AITestFlow@local2026';

GRANT ALL PRIVILEGES ON aitestflow.* TO 'aitestflow_user'@'localhost';
GRANT ALL PRIVILEGES ON aitestflow.* TO 'aitestflow_user'@'127.0.0.1';

FLUSH PRIVILEGES;
