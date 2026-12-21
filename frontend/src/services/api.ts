const BASE = import.meta.env.VITE_API_BASE_URL || '';

async function req<T = any>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE}${path}`, init);
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail || `HTTP ${res.status}`);
  }
  return res.json();
}

export const api = {
  health: () => req('/api/health'),
  seedDemo: () => req('/api/resumes/seed-demo', { method: 'POST' }),
  listResumes: (params: { search?: string; skill?: string; min_exp?: string; privacy_mode?: boolean }) => {
    const q = new URLSearchParams();
    if (params.search) q.set('search', params.search);
    if (params.skill) q.set('skill', params.skill);
    if (params.min_exp) q.set('min_exp', params.min_exp);
    if (params.privacy_mode) q.set('privacy_mode', 'true');
    return req(`/api/resumes?${q.toString()}`);
  },
  getResume: (id: number, privacy = false) => req(`/api/resumes/${id}?privacy_mode=${privacy}`),
  uploadResume: (file: File) => {
    const fd = new FormData();
    fd.append('file', file);
    return req('/api/resumes/upload', { method: 'POST', body: fd });
  },
  batchUpload: (files: File[]) => {
    const fd = new FormData();
    files.forEach((f) => fd.append('files', f));
    return req('/api/resumes/batch-upload', { method: 'POST', body: fd });
  },
  parseText: (text: string, filename = 'pasted_resume.txt') =>
    req('/api/resumes/parse-text', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ text, filename }),
    }),
  updateResume: (id: number, updates: Record<string, any>) =>
    req(`/api/resumes/${id}`, {
      method: 'PATCH',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(updates),
    }),
  deleteResume: (id: number) => req(`/api/resumes/${id}`, { method: 'DELETE' }),
  purgeResumes: () => req('/api/resumes', { method: 'DELETE' }),

  listJds: () => req('/api/jds'),
  createJd: (title: string, description: string, min_experience_years = 0) =>
    req('/api/jds', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ title, description, min_experience_years }),
    }),
  analyzeJd: (title: string, description: string, min_experience_years = 0) =>
    req('/api/jds/analyze', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ title, description, min_experience_years }),
    }),
  deleteJd: (id: number) => req(`/api/jds/${id}`, { method: 'DELETE' }),

  match: (payload: {
    jd_title: string;
    jd_text: string;
    min_experience_years: number;
    candidate_ids?: number[];
    privacy_mode: boolean;
    weights?: Record<string, number>;
  }) =>
    req('/api/match', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    }),
  skillGap: (payload: { candidate_id: number; jd_title: string; jd_text: string; min_experience_years: number }) =>
    req('/api/skill-gap', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    }),
  quality: (id: number, privacy = false) => req(`/api/quality/${id}?privacy_mode=${privacy}`),
  compareQuality: (candidate_id_a: number, candidate_id_b: number) =>
    req('/api/quality/compare', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ candidate_id_a, candidate_id_b }),
    }),
  analytics: () => req('/api/analytics'),
  evaluation: () => req('/api/evaluation'),
  careers: () => req('/api/careers'),
  exploreCareers: (candidate_id: number | null, custom_skills: string[] = []) =>
    req('/api/careers/explore', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ candidate_id, custom_skills }),
    }),
  sqlExamples: () => req('/api/sql/examples'),
  sqlExecute: (query: string, limit = 200) =>
    req('/api/sql/execute', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ query, limit }),
    }),
  aiAsk: (payload: {
    question: string;
    candidate_id?: number | null;
    jd_title?: string;
    jd_text?: string;
    min_experience_years?: number;
    allow_external_ai?: boolean;
  }) =>
    req('/api/ai/ask', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    }),
  downloadMatchReport: async (payload: {
    jd_title: string;
    jd_text: string;
    min_experience_years: number;
    privacy_mode: boolean;
    format: 'csv' | 'excel' | 'pdf' | 'json';
  }) => {
    const res = await fetch(`${BASE}/api/export/match-report`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });
    if (!res.ok) throw new Error(`Export failed (${res.status})`);
    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    const ext = payload.format === 'excel' ? 'xlsx' : payload.format;
    a.download = `talentiq_match_report.${ext}`;
    a.click();
    URL.revokeObjectURL(url);
  },
  exportUrl: (fmt: 'csv' | 'json', privacy: boolean) => `${BASE}/api/export/${fmt}?privacy_mode=${privacy}`,
};
