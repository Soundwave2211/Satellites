import { useMutation, useQuery } from '@tanstack/react-query';
import { api } from './client';
import type { AnalysisResult, HealthStatus, SourceStatus } from '../types/api';
import { getLocalUserId } from '../utils/storage';

export function useHealth() {
  return useQuery({
    queryKey: ['health'],
    queryFn: async () => (await api.get<HealthStatus>('/health')).data
  });
}

export function useSources() {
  return useQuery({
    queryKey: ['sources'],
    queryFn: async () => (await api.get<SourceStatus[]>('/api/sources')).data
  });
}

export function useTrainModels() {
  return useMutation({
    mutationFn: async () =>
      (
        await api.post(
          '/api/training/local/start-background',
          {},
          {
            headers: { 'X-User-ID': getLocalUserId() }
          }
        )
      ).data
  });
}

export async function analyseTelemetry(file: File, satelliteType: string): Promise<AnalysisResult> {
  const body = new FormData();
  body.append('file', file);
  body.append('satellite_type', satelliteType);
  return (await api.post<AnalysisResult>('/predict', body, { headers: { 'X-User-ID': getLocalUserId() } })).data;
}

export async function downloadReport(file: File, satelliteType: string, format: 'json' | 'csv' | 'pdf') {
  const body = new FormData();
  body.append('file', file);
  body.append('satellite_type', satelliteType);
  const response = await api.post(`/reports/${format}`, body, { responseType: 'blob' });
  const url = URL.createObjectURL(response.data);
  const link = document.createElement('a');
  link.href = url;
  link.download = `satlog-doctor-report.${format}`;
  link.click();
  URL.revokeObjectURL(url);
}

export async function downloadStoredReport(analysisId: number, format: 'json' | 'csv' | 'pdf') {
  const report = (await api.post(`/api/reports/${analysisId}/${format}`)).data;
  const response = await api.get(`/api/reports/${report.id}/download`, { responseType: 'blob' });
  const url = URL.createObjectURL(response.data);
  const link = document.createElement('a');
  link.href = url;
  link.download = `satlog-doctor-analysis-${analysisId}.${format}`;
  link.click();
  URL.revokeObjectURL(url);
}
