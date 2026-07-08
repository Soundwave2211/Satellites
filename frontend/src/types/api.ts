export type AnalysisResult = {
  product?: string;
  model_version?: string;
  satellite_type?: string;
  overall_health_score?: number;
  health_score_reason?: string;
  mission_health_summary?: string;
  error_detected?: boolean;
  detected_faults?: string[];
  detected_errors?: string[];
  affected_subsystems?: string[];
  affected_subsystem?: string;
  likely_error_type?: string;
  severity?: string;
  confidence?: number;
  uncertainty?: string;
  risk_level?: string;
  reason?: string;
  evidence?: string;
  supporting_evidence?: string[];
  explanation?: string;
  possible_causes?: string[];
  recommended_checks?: string[];
  recommended_corrective_actions?: string[];
  recommendations?: {
    priority?: string;
    immediate_checks?: string[];
    possible_causes?: string[];
    engineering_actions?: string[];
  };
  rul?: {
    enabled?: boolean;
    estimate?: string;
    risk_trend?: string;
    reason?: string;
  };
  time_until_serious_failure?: {
    estimate?: string;
    supported?: boolean;
    reason?: string;
  };
  telemetry_readiness?: {
    detected_format?: string;
    timestamp_found?: boolean;
    telemetry_values_found?: boolean;
    anomaly_labels_found?: boolean;
    subsystem_columns_found?: boolean;
    battery_columns_found?: boolean;
    communication_columns_found?: boolean;
    adcs_columns_found?: boolean;
    rul_labels_found?: boolean;
    usable_telemetry_columns?: string[];
    missing_important_columns?: string[];
    can_detect_anomalies?: boolean;
    can_classify_fault_type?: boolean;
    can_identify_subsystem?: boolean;
    can_estimate_time_to_serious_failure?: boolean;
    diagnosable_faults?: string[];
    limitations?: string[];
  };
  channels_checked?: string[];
  channels_not_checked?: string[];
  analysis_id?: number;
  error_rows?: Record<string, unknown>[];
  anomalous_rows?: Record<string, unknown>[];
  only_error_rows_count?: number;
  timeline?: Array<{ index: number; timestamp: string; score: number }>;
  feature_evidence?: Array<{ feature: string; direction: string; importance: number }>;
  model_outputs?: Record<string, Record<string, unknown>>;
  file_detection?: {
    filename?: string;
    kind?: string;
    source?: string;
    data_type?: string;
    confidence?: number;
    notes?: string[];
  };
  schema_mapping?: Record<string, unknown>;
  model_notes?: Record<string, unknown>;
};

export type SourceStatus = {
  source_id: string;
  display_name: string;
  simple_type: string;
  status: string;
  rows: number;
  columns: number;
  processed_file_count: number;
  raw_file_count: number;
  quality_score?: number | null;
  last_processed?: string | null;
};

export type HealthStatus = {
  status: string;
  service: string;
  models_saved: boolean;
};
