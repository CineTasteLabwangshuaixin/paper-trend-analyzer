-- 科研论文采集与学术趋势分析系统
-- 项目标识 p05_papers
-- 阶段一初步库表。MySQL 只保存页面要查的结果，原始 .bin 和 JSONL 放在 HDFS。
-- 目标环境：课程 Docker 中的 MySQL 8.4，字符集 utf8mb4。

CREATE DATABASE IF NOT EXISTS p05_papers_db
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_0900_ai_ci;

USE p05_papers_db;

CREATE TABLE IF NOT EXISTS project_info (
  project_id VARCHAR(32) PRIMARY KEY,
  project_name VARCHAR(128) NOT NULL,
  data_source VARCHAR(255) NOT NULL,
  license_note VARCHAR(255) NOT NULL,
  snapshot_object_key VARCHAR(512) NOT NULL,
  created_on DATE NOT NULL
) CHARACTER SET utf8mb4;

CREATE TABLE IF NOT EXISTS collection_log (
  log_id BIGINT PRIMARY KEY AUTO_INCREMENT,
  bucket VARCHAR(64) NOT NULL,
  object_key VARCHAR(512) NOT NULL,
  object_url VARCHAR(1024) NOT NULL,
  range_header VARCHAR(64) NOT NULL,
  http_status INT NOT NULL,
  content_range VARCHAR(128) NULL,
  bytes_received BIGINT NOT NULL,
  sha256 CHAR(64) NOT NULL,
  parsed_rows INT NOT NULL,
  incomplete_tail_rows INT NOT NULL,
  unique_works INT NOT NULL,
  requested_at DATETIME NOT NULL,
  note VARCHAR(255) NOT NULL
) CHARACTER SET utf8mb4;

CREATE TABLE IF NOT EXISTS works (
  work_id VARCHAR(128) PRIMARY KEY,
  doi VARCHAR(255) NULL,
  title TEXT NOT NULL,
  publication_date DATE NOT NULL,
  publication_year SMALLINT NOT NULL,
  updated_date DATETIME NULL,
  work_type VARCHAR(64) NULL,
  language VARCHAR(16) NULL,
  field_id VARCHAR(16) NULL,
  field_name VARCHAR(128) NULL,
  cited_by_count INT NULL,
  authorship_count INT NULL,
  has_abstract TINYINT NOT NULL DEFAULT 0,
  referenced_works_count INT NULL,
  snapshot_object_key VARCHAR(512) NOT NULL,
  collected_at DATETIME NOT NULL,
  KEY idx_works_year (publication_year),
  KEY idx_works_field (field_id),
  KEY idx_works_doi (doi)
) CHARACTER SET utf8mb4;

CREATE TABLE IF NOT EXISTS work_authorships (
  authorship_id BIGINT PRIMARY KEY AUTO_INCREMENT,
  work_id VARCHAR(128) NOT NULL,
  author_position INT NOT NULL,
  author_id VARCHAR(128) NULL,
  author_name VARCHAR(255) NULL,
  institution_id VARCHAR(128) NULL,
  institution_name VARCHAR(512) NULL,
  KEY idx_authorship_work (work_id),
  KEY idx_authorship_institution (institution_id)
) CHARACTER SET utf8mb4;

CREATE TABLE IF NOT EXISTS batch_year_stats (
  publication_year SMALLINT PRIMARY KEY,
  record_count BIGINT NOT NULL,
  generated_at DATETIME NOT NULL
) CHARACTER SET utf8mb4;

CREATE TABLE IF NOT EXISTS batch_field_stats (
  field_id VARCHAR(16) PRIMARY KEY,
  field_name VARCHAR(128) NOT NULL,
  record_count BIGINT NOT NULL,
  generated_at DATETIME NOT NULL
) CHARACTER SET utf8mb4;

CREATE TABLE IF NOT EXISTS batch_year_field_stats (
  publication_year SMALLINT NOT NULL,
  field_id VARCHAR(16) NOT NULL,
  field_name VARCHAR(128) NOT NULL,
  record_count BIGINT NOT NULL,
  generated_at DATETIME NOT NULL,
  PRIMARY KEY (publication_year, field_id)
) CHARACTER SET utf8mb4;

CREATE TABLE IF NOT EXISTS field_missing (
  field_name VARCHAR(64) PRIMARY KEY,
  total_records BIGINT NOT NULL,
  missing_count BIGINT NOT NULL,
  missing_rate DECIMAL(8, 4) NOT NULL,
  generated_at DATETIME NOT NULL
) CHARACTER SET utf8mb4;

CREATE TABLE IF NOT EXISTS realtime_statistics (
  run_id VARCHAR(64) NOT NULL,
  window_start DATETIME NOT NULL,
  window_end DATETIME NOT NULL,
  field_name VARCHAR(128) NOT NULL,
  record_count BIGINT NOT NULL,
  replay_label VARCHAR(64) NOT NULL DEFAULT '历史快照回放',
  PRIMARY KEY (run_id, window_start, field_name)
) CHARACTER SET utf8mb4;

CREATE TABLE IF NOT EXISTS model_metrics (
  model_name VARCHAR(64) PRIMARY KEY,
  trained_at DATETIME NULL,
  macro_f1 DECIMAL(8, 4) NULL,
  accuracy DECIMAL(8, 4) NULL,
  recall_json JSON NULL,
  confusion_json JSON NULL,
  notes VARCHAR(512) NOT NULL
) CHARACTER SET utf8mb4;

CREATE TABLE IF NOT EXISTS model_predictions (
  work_id VARCHAR(128) NOT NULL,
  model_name VARCHAR(64) NOT NULL,
  predicted_field_id VARCHAR(16) NOT NULL,
  predicted_field_name VARCHAR(128) NOT NULL,
  predicted_at DATETIME NOT NULL,
  PRIMARY KEY (work_id, model_name)
) CHARACTER SET utf8mb4;

INSERT INTO project_info (
  project_id, project_name, data_source, license_note, snapshot_object_key, created_on
) VALUES (
  'p05_papers',
  '科研论文采集与学术趋势分析系统',
  'OpenAlex Public Snapshot，works JSONL gzip',
  'OpenAlex 元数据为 CC0。本项目不下载论文全文或 PDF。',
  'data/jsonl/works/updated_date=2026-10-01/part_0000.gz',
  '2026-12-07'
) ON DUPLICATE KEY UPDATE
  project_name = VALUES(project_name),
  data_source = VALUES(data_source),
  license_note = VALUES(license_note),
  snapshot_object_key = VALUES(snapshot_object_key);
