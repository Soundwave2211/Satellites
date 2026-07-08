import type { AnalysisResult } from '../types/api';

const KEY = 'satlog-doctor-history';
const USER_KEY = 'satlog-doctor-user-id';

export type StoredAnalysis = {
  id: string;
  createdAt: string;
  filename: string;
  satelliteType: string;
  result: AnalysisResult;
};

export function readHistory(): StoredAnalysis[] {
  try {
    return JSON.parse(localStorage.getItem(KEY) || '[]');
  } catch {
    return [];
  }
}

export function saveAnalysis(record: StoredAnalysis) {
  const next = [record, ...readHistory()].slice(0, 30);
  localStorage.setItem(KEY, JSON.stringify(next));
}

export function getLocalUserId(): string {
  let existing = localStorage.getItem(USER_KEY);
  if (!existing) {
    const random = typeof crypto !== 'undefined' && 'randomUUID' in crypto ? crypto.randomUUID() : `${Date.now()}-${Math.random()}`;
    existing = `browser-${random}`;
    localStorage.setItem(USER_KEY, existing);
  }
  return existing;
}
