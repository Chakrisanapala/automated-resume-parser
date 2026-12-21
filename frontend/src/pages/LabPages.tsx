import React, { useEffect, useState } from 'react';
import { Play, ShieldCheck, Trash2 } from 'lucide-react';
import { api } from '../services/api';
import { Badge, Card, DisclaimerBanner, ErrorBanner, KpiTile } from '../components/Ui';

export function SqlStudioPage() {
  const [examples, setExamples] = useState<any[]>([]);
  const [query, setQuery] = useState('');
  const [res, setRes] = useState<any>(null);
  const [err, setErr] = useState<string | null>(null);

  useEffect(() => {
    api.sqlExamples().then((d) => {
      const qs = d.queries || [];
      setExamples(qs);
      if (qs.length > 0) setQuery(qs[0].sql);
    }).catch(() => {});
  }, []);

  const runSql = async (sqlToRun = query) => {
    setErr(null);
    try {
      setRes(await api.sqlExecute(sqlToRun));
    } catch (e: any) { setErr(e.message); }
  };

  return (
    <div className="space-y-5">
      <DisclaimerBanner text="Read-only DuckDB sandbox with external access disabled. Queries execute against 'candidates_masked', 'candidate_skills', 'job_descriptions', 'job_requirements', 'match_evaluations', and 'processing_events' (raw PII is blocked)." />
      <ErrorBanner message={err} />
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
        <Card title="Saved Analytical Queries">
          <div className="space-y-2 max-h-96 overflow-y-auto">
            {examples.map((ex) => (
              <button
                key={ex.id}
                onClick={() => { setQuery(ex.sql); runSql(ex.sql); }}
                className="w-full text-left rounded-lg border border-slate-200 dark:border-slate-800 p-2.5 hover:border-sky-500 cursor-pointer"
              >
                <div className="text-xs font-semibold">{ex.title}</div>
                <div className="text-[11px] text-slate-500 mt-0.5">{ex.description}</div>
              </button>
            ))}
          </div>
        </Card>

        <Card title="SQL Query Editor" className="lg:col-span-2" right={
          <button onClick={() => runSql()} className="inline-flex items-center gap-1.5 rounded-lg bg-sky-600 text-white px-3 py-1.5 text-xs font-medium cursor-pointer">
            <Play className="h-3.5 w-3.5" /> Execute
          </button>
        }>
          <textarea rows={7} value={query} onChange={(e) => setQuery(e.target.value)} className="w-full rounded-lg border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-950 p-3 text-xs font-mono" />
          {res && (
            <div className="mt-4">
              <div className="text-[11px] text-slate-500 mb-2">{res.row_count} rows · {res.elapsed_ms} ms</div>
              <div className="overflow-x-auto max-h-64">
                <table className="w-full text-xs text-left">
                  <thead className="border-b border-slate-200 dark:border-slate-800 text-slate-500">
                    <tr>{res.columns.map((c: string) => <th key={c} className="py-1.5 pr-3 font-mono">{c}</th>)}</tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                    {res.rows.map((row: any, i: number) => (
                      <tr key={i}>{res.columns.map((c: string) => <td key={c} className="py-1.5 pr-3 font-mono">{String(row[c] ?? '')}</td>)}</tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}
        </Card>
      </div>
    </div>
  );
}

export function CareerExplorerPage({ candidates }: { candidates: any[] }) {
  const [cid, setCid] = useState<number | null>(candidates[0]?.id || null);
  const [data, setData] = useState<any>(null);

  useEffect(() => {
    if (candidates.length > 0 && !cid) setCid(candidates[0].id);
  }, [candidates, cid]);

  useEffect(() => {
    api.exploreCareers(cid).then(setData).catch(() => {});
  }, [cid]);

  return (
    <div className="space-y-5">
      <DisclaimerBanner text="Educational career exploration comparing documented candidate skills against 8 role profiles. Not an authoritative prediction of career suitability." />
      <Card title="Explore Role Alignment" right={
        <select value={cid ?? ''} onChange={(e) => setCid(e.target.value ? Number(e.target.value) : null)} className="rounded-lg border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-950 px-3 py-1.5 text-xs">
          {candidates.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
        </select>
      }>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {(data?.explorations || []).map((r: any) => (
            <div key={r.role} className="rounded-xl border border-slate-200 dark:border-slate-800 p-4">
              <div className="flex items-center justify-between">
                <div className="text-sm font-semibold">{r.role}</div>
                <span className="font-mono text-sm font-bold text-sky-500">{r.required_coverage_pct}%</span>
              </div>
              <p className="text-[11px] text-slate-500 mt-1">{r.summary}</p>
              <div className="mt-2 flex flex-wrap gap-1">
                {r.matched_required.map((s: string) => <Badge key={s} tone="emerald">{s}</Badge>)}
                {r.missing_required.map((s: string) => <Badge key={s} tone="rose">{s}</Badge>)}
              </div>
            </div>
          ))}
        </div>
      </Card>
    </div>
  );
}

export function ReportsAndAiPage({ candidates, jds, privacyMode }: { candidates: any[]; jds: any[]; privacyMode: boolean }) {
  const [cid, setCid] = useState<number>(candidates[0]?.id || 0);
  const [jdIdx, setJdIdx] = useState(0);
  const [question, setQuestion] = useState('Explain the alignment score, priority skill gaps, and 3 practice interview topics.');
  const [consent, setConsent] = useState(false);
  const [aiRes, setAiRes] = useState<any>(null);
  const activeJd = jds[jdIdx];

  useEffect(() => {
    if (candidates.length > 0 && !cid) setCid(candidates[0].id);
  }, [candidates, cid]);

  return (
    <div className="space-y-5">
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        <Card title="Export Center" subtitle="All exports respect the global Privacy Mode (PII Masking) setting">
          <div className="flex flex-wrap gap-2">
            <a href={api.exportUrl('csv', privacyMode)} className="rounded-lg border border-slate-300 dark:border-slate-700 px-3 py-1.5 text-xs">Candidates CSV</a>
            <a href={api.exportUrl('json', privacyMode)} className="rounded-lg border border-slate-300 dark:border-slate-700 px-3 py-1.5 text-xs">Candidates JSON</a>
            {activeJd && (
              <>
                <button onClick={() => api.downloadMatchReport({ jd_title: activeJd.title, jd_text: activeJd.description, min_experience_years: activeJd.min_experience_years, privacy_mode: privacyMode, format: 'excel' })} className="rounded-lg bg-emerald-600 text-white px-3 py-1.5 text-xs cursor-pointer">Match Excel (.xlsx)</button>
                <button onClick={() => api.downloadMatchReport({ jd_title: activeJd.title, jd_text: activeJd.description, min_experience_years: activeJd.min_experience_years, privacy_mode: privacyMode, format: 'pdf' })} className="rounded-lg bg-sky-600 text-white px-3 py-1.5 text-xs cursor-pointer">Match PDF Report</button>
              </>
            )}
          </div>
        </Card>

        <Card title="Grounded AI Career Assistant" subtitle="Works 100% locally without an API key; external Gemini requires explicit consent">
          <div className="space-y-2.5">
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
              <select value={cid} onChange={(e) => setCid(Number(e.target.value))} className="rounded-lg border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-950 px-2.5 py-1.5 text-xs">
                {candidates.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
              </select>
              <select value={jdIdx} onChange={(e) => setJdIdx(Number(e.target.value))} className="rounded-lg border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-950 px-2.5 py-1.5 text-xs">
                {jds.map((j, i) => <option key={j.id} value={i}>{j.title}</option>)}
              </select>
            </div>
            <textarea rows={3} value={question} onChange={(e) => setQuestion(e.target.value)} className="w-full rounded-lg border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-950 p-2.5 text-xs" />
            <label className="flex items-center gap-2 text-[11px] text-slate-500">
              <input type="checkbox" checked={consent} onChange={(e) => setConsent(e.target.checked)} />
              Allow sending PII-masked metrics to external Gemini API (if configured)
            </label>
            <button
              onClick={() => api.aiAsk({
                question,
                candidate_id: cid || null,
                jd_title: activeJd?.title || 'Data Analyst',
                jd_text: activeJd?.description || '',
                min_experience_years: activeJd?.min_experience_years || 0,
                allow_external_ai: consent,
              }).then(setAiRes)}
              className="rounded-lg bg-sky-600 text-white px-3 py-1.5 text-xs font-medium cursor-pointer"
            >
              Ask Assistant
            </button>
          </div>
          {aiRes && (
            <div className="mt-3 rounded-lg border border-slate-200 dark:border-slate-800 p-3 text-xs space-y-1.5">
              <div className="flex items-center justify-between text-[11px] text-slate-500">
                <span>Mode: <strong>{aiRes.mode}</strong></span>
                <span>{aiRes.privacy_note}</span>
              </div>
              <p className="whitespace-pre-wrap leading-relaxed">{aiRes.answer}</p>
            </div>
          )}
        </Card>
      </div>
    </div>
  );
}

export function EvaluationAndPrivacyPage({
  privacyMode,
  onTogglePrivacy,
  onRefresh,
}: {
  privacyMode: boolean;
  onTogglePrivacy: () => void;
  onRefresh: () => Promise<void>;
}) {
  const [evalData, setEvalData] = useState<any>(null);

  useEffect(() => {
    api.evaluation().then(setEvalData).catch(() => {});
  }, []);

  return (
    <div className="space-y-5">
      {evalData && (
        <>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
            <KpiTile label="Skill Micro-F1" value={evalData.skill_extraction_micro.f1} sub={`P=${evalData.skill_extraction_micro.precision} · R=${evalData.skill_extraction_micro.recall}`} tone="good" />
            <KpiTile label="Hybrid Top-1 Accuracy" value={`${(evalData.method_top1_comparison.hybrid_explainable * 100).toFixed(0)}%`} sub={`Keyword: ${(evalData.method_top1_comparison.keyword_baseline * 100).toFixed(0)}% · TF-IDF: ${(evalData.method_top1_comparison.tfidf_baseline * 100).toFixed(0)}%`} />
            <KpiTile label="PII Invariance Delta" value={evalData.pii_invariance_check.max_score_delta} sub={evalData.pii_invariance_check.passed ? 'Passed (0.00 score change)' : 'Check failed'} tone="good" />
            <KpiTile label="Labeled Fixtures" value={evalData.sample_count} sub="Anonymized synthetic test set" />
          </div>
          <DisclaimerBanner text={evalData.note} />
        </>
      )}

      <Card title="Responsible AI & Privacy Controls">
        <div className="flex flex-wrap items-center gap-3">
          <button onClick={onTogglePrivacy} className="inline-flex items-center gap-2 rounded-lg border border-slate-300 dark:border-slate-700 px-3 py-1.5 text-xs cursor-pointer">
            <ShieldCheck className="h-4 w-4 text-emerald-500" />
            Global Privacy Mode (PII Masking): <strong>{privacyMode ? 'ON' : 'OFF'}</strong>
          </button>
          <button
            onClick={async () => { await api.purgeResumes(); await onRefresh(); }}
            className="inline-flex items-center gap-2 rounded-lg bg-rose-600 text-white px-3 py-1.5 text-xs cursor-pointer"
          >
            <Trash2 className="h-3.5 w-3.5" /> Purge All Stored Candidate Resumes
          </button>
        </div>
      </Card>
    </div>
  );
}
