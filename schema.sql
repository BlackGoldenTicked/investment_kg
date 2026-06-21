-- Investment KG schema (formal investor graph; candidate pool removed)

DROP TABLE IF EXISTS investors;
DROP TABLE IF EXISTS resources;
DROP TABLE IF EXISTS edges;
DROP TABLE IF EXISTS extraction_runs;
DROP TABLE IF EXISTS investor_profile_completeness;
DROP TABLE IF EXISTS investor_followup_tasks;
DROP TABLE IF EXISTS investor_source_resources;
DROP TABLE IF EXISTS investor_performance_claims;
DROP TABLE IF EXISTS investor_principles;
DROP TABLE IF EXISTS performance_periods;
DROP TABLE IF EXISTS kg_nodes;
DROP TABLE IF EXISTS kg_edges;
DROP TABLE IF EXISTS delivery_manifest;
DROP TABLE IF EXISTS data_quality_report;

CREATE TABLE investors (
  id TEXT PRIMARY KEY,
  name_zh TEXT,
  name_en TEXT,
  category TEXT,
  region TEXT,
  birth_death TEXT,
  primary_org TEXT,
  roles TEXT,
  style_tags TEXT,
  record_summary TEXT,
  life_summary TEXT,
  notable_cases TEXT,
  key_relationships TEXT,
  quote_or_principle TEXT,
  confidence TEXT,
  source_urls TEXT
);

CREATE TABLE resources (
  id TEXT PRIMARY KEY,
  person_id TEXT,
  type TEXT,
  title TEXT,
  publisher_or_platform TEXT,
  year_or_status TEXT,
  url TEXT,
  note TEXT
);

CREATE TABLE edges (
  source_id TEXT,
  relation TEXT,
  target_id TEXT,
  target_label TEXT,
  start_year TEXT,
  end_year TEXT,
  evidence_url TEXT,
  note TEXT
);

CREATE TABLE extraction_runs (
  run_id TEXT PRIMARY KEY,
  date TEXT,
  source TEXT,
  method TEXT,
  new_rows INTEGER,
  output_file TEXT,
  notes TEXT
);

CREATE TABLE investor_profile_completeness (
  person_id TEXT PRIMARY KEY,
  name_en TEXT,
  category TEXT,
  confidence TEXT,
  resource_count INTEGER,
  edge_count INTEGER,
  source_url_count INTEGER,
  has_life_summary TEXT,
  has_record_summary TEXT,
  has_style_tags TEXT,
  has_quote_or_principle TEXT,
  has_official_resource TEXT,
  has_book TEXT,
  has_interview TEXT,
  has_video TEXT,
  has_blog TEXT,
  has_paper TEXT,
  has_performance_resource TEXT,
  completeness_score INTEGER,
  coverage_tier TEXT,
  missing_items TEXT
);

CREATE TABLE investor_followup_tasks (
  person_id TEXT PRIMARY KEY,
  name_en TEXT,
  category TEXT,
  confidence TEXT,
  coverage_tier TEXT,
  priority TEXT,
  next_action TEXT,
  task_note TEXT,
  missing_items TEXT
);

CREATE TABLE investor_source_resources (
  id TEXT PRIMARY KEY,
  person_id TEXT,
  type TEXT,
  title TEXT,
  publisher_or_platform TEXT,
  year_or_status TEXT,
  url TEXT,
  note TEXT
);

CREATE TABLE investor_performance_claims (
  id TEXT PRIMARY KEY,
  person_id TEXT,
  name_en TEXT,
  category TEXT,
  claim_type TEXT,
  claim_text TEXT,
  metric_status TEXT,
  evidence_strength TEXT,
  source_urls TEXT,
  notes TEXT
);

CREATE TABLE investor_principles (
  id TEXT PRIMARY KEY,
  person_id TEXT,
  name_en TEXT,
  category TEXT,
  principle_text TEXT,
  principle_type TEXT,
  source_status TEXT,
  notes TEXT
);

CREATE TABLE performance_periods (
  id TEXT PRIMARY KEY,
  person_id TEXT,
  name_en TEXT,
  category TEXT,
  period_type TEXT,
  period_label TEXT,
  start_year TEXT,
  end_year TEXT,
  metric_text TEXT,
  benchmark_or_context TEXT,
  source_urls TEXT,
  confidence TEXT,
  notes TEXT
);

CREATE TABLE kg_nodes (
  id TEXT PRIMARY KEY,
  node_type TEXT,
  label TEXT,
  name TEXT,
  category TEXT,
  status TEXT,
  confidence TEXT,
  source_table TEXT,
  source_id TEXT
);

CREATE TABLE kg_edges (
  id TEXT PRIMARY KEY,
  source_id TEXT,
  relation TEXT,
  target_id TEXT,
  evidence_url TEXT,
  source_table TEXT,
  note TEXT
);

CREATE TABLE delivery_manifest (
  file_name TEXT PRIMARY KEY,
  artifact_type TEXT,
  row_count INTEGER,
  primary_key TEXT,
  description TEXT
);

CREATE TABLE data_quality_report (
  check_id TEXT PRIMARY KEY,
  check_name TEXT,
  status TEXT,
  observed_value TEXT,
  expected_value TEXT,
  severity TEXT,
  notes TEXT
);
