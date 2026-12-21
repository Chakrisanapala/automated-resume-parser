const BASE = import.meta.env.VITE_API_BASE_URL || '';

async function req<T>(url: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE}${url}`, init);
  if (!res.ok) {
    let msg = `HTTP ${res.status}`;
    try {
      const err = await res.json();
      msg = err.detail || msg;
    } catch {
      // ignore
    }
    throw new Error(msg);
  }
  return res.json() as Promise<T>;
}

export const api = {
  uploadResume: async (file: File) => {
    const fd = new FormData();
    fd.append('file', file);
    return req<any>('/api/resumes/upload', { method: 'POST', body: fd });
  },
  parseText: (text: string, filename = 'pasted_resume.txt') =>
    req<any>('/api/resumes/parse-text', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ text, filename }),
    }),
  seedDemo: () => req<any>('/api/resumes/seed-demo', { method: 'POST' }),
  getResumes: (search = '', skill = '', minExp = '', privacy = false) => {
    const p = new URLSearchParams();
    if (search) p.set('search', search);
    if (skill) p.set('skill', skill);
    if (minExp) p.set('min_exp', minExp);
    if (privacy) p.set('privacy_mode', 'true');
    const qs = p.toString();
    return req<any>(`/api/resumes${qs ? `?${qs}` : ''}`);
  },
  deleteResume: (id: number) => req<any>(`/api/resumes/${id}`, { method: 'DELETE' }),
  getJds: () => req<any>('/api/jds'),
  matchCandidates: (payload: {
    jd_title: string;
    jd_text: string;
    min_experience_years: number;
    privacy_mode: boolean;
  }) =>
    req<any>('/api/match', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    }),
  getAnalytics: () => req<any>('/api/analytics'),
  getEvaluation: () => req<any>('/api/evaluation'),
  exportUrl: (fmt: 'csv' | 'json', privacy: boolean) =>
    `${BASE}/api/export/${fmt}?privacy_mode=${privacy ? 'true' : 'false'}`,
};
