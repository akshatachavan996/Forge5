export interface HealthStatus {
  status: "ok" | "degraded" | string;
  service: string;
  database: string;
  db_path: string;
  repository: string;
  source_path: string;
  base_commit: string;
  repository_pinned: boolean;
  repository_error?: string | null;
  cmake_available: boolean;
  timestamp: string;
}

export interface TaskSummary {
  id: string;
  folder: string;
  slug: string;
  title: string;
  standard: string;
  description: string;
  feature_test_target: string;
  header: string;
  source: string;
  base_commit: string;
  package_complete: boolean;
  missing_files: string[];
  patch_path: string;
  patch_bytes: number;
  patch_validated: boolean | null;
  changed_files: string[];
  tests_passed: number | null;
  tests_failed: number | null;
  expected_tests: number;
  test_log_path: string | null;
  build_status: string;
  ctest_status: string;
  status: string;
  fail_to_pass: string[];
  pass_to_pass: string[];
  last_persisted_at: string | null;
}

export interface TaskSnapshotRecord {
  id: number;
  run_id: number | null;
  status: string;
  patch_validated: boolean | null;
  build_status: string;
  ctest_status: string;
  tests_passed: number | null;
  tests_failed: number | null;
  updated_at: string;
}

export interface TaskDetail extends TaskSummary {
  instruction_md: string;
  package_status_md: string;
  task_toml: string;
  dockerfile: string;
  patch_preview: string;
  recent_snapshots: TaskSnapshotRecord[];
}

export interface PipelineRun {
  id: number;
  stage: string;
  command: string;
  status: "running" | "passed" | "failed" | string;
  exit_code: number | null;
  started_at: string;
  finished_at: string | null;
  duration_ms: number | null;
  summary: Record<string, unknown>;
  logs: string;
  error_message: string | null;
  task_snapshots: Array<{
    id: number;
    task_id: string;
    folder: string;
    status: string;
    package_complete: boolean;
    patch_bytes: number;
    patch_validated: boolean | null;
    tests_passed: number | null;
    tests_failed: number | null;
    build_status: string;
    ctest_status: string;
    updated_at: string;
  }>;
}

export interface ArtifactItem {
  name: string;
  path: string;
  size_bytes: number;
  modified_at: string;
  url: string;
}

export interface ValidationStatus {
  repository_verified: boolean;
  patch_validation: {
    status: string;
    validated_at: string | null;
    passed_count: number;
    total_count: number;
  };
  isolated_builds: {
    status: string;
    platform: string | null;
    validated_at: string | null;
    passed_count: number;
    total_count: number;
  };
  harbor: string;
  docker: string;
}

export interface DashboardData {
  health: HealthStatus;
  metrics: {
    tasks_packaged: number;
    tasks_total: number;
    patches_validated: number;
    tests_passed: number;
    tests_failed: number;
    total_patch_bytes: number;
    total_runs: number;
  };
  repository_analysis: {
    base_commit?: string;
    generated_at?: string;
    counts?: {
      headers: number;
      sources: number;
      test_code_files: number;
      api_symbols: number;
    };
  } | null;
  feature_inventory: {
    generated_at?: string;
    counts?: Record<string, number>;
  } | null;
  novelty_screening: {
    generated_at?: string;
    scanned_file_count?: number;
    candidates?: Array<{
      id: string;
      name: string;
      status: string;
      match_count: number;
    }>;
  } | null;
  validation_status: ValidationStatus;
  tasks: TaskSummary[];
  recent_runs: PipelineRun[];
  artifacts: ArtifactItem[];
}
