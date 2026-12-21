import React, { useEffect, useState } from 'react';
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { api } from '../services/api';
import { Badge, Card, DisclaimerBanner, ErrorBanner, KpiTile } from '../components/Ui';

export function SkillGapPage({ candidates, jds }: { candidates: any[]; jds: any[] }) {
  const [cid, setCid] = useState<number>(candidates[0]?.id || 0);
  const [jdIdx, setJdIdx] = useState(0);
  const [data, setData] = useState<any>(null);
  const [err, setErr] = useState<string | null>(null);

  useEffect(() => {
    if (candidates.length > 0 && !cid) setCid(candidates[0].id);
  }, [candidates, cid]);

  const run = async () => {
    if (!cid || !jds[jdIdx]) return;
    setErr(null);
    try {
      setData(await api.skillGap({
        candidate_id: cid,
        jd_title: jds[jdIdx].title,
        jd_text: jds[jdIdx].description,
        min_experience_years: jds[jdIdx].min_experience_years,
      }));
    } catch (e: any) { setErr(e.message); }
  };

  useEffect(() => { run(); }, [cid, jdIdx, jds.length]);

  return (
    <div className="space-y-5">
      <ErrorBanner message={err} />
      <Card title="Skill Gap Intelligence & Learning Roadmap">
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
          <select value={cid} onChange={(e) => setCid(Number(e.target.value))} className="rounded-lg border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-950 px-3 py-1.5 text-xs">
            {candidates.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
          </select>
          <select value={jdIdx} onChange={(e) => setJdIdx(Number(e.target.value))} className="rounded-lg border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-950 px-3 py-1.5 text-xs">
            {jds.map((j, i) => <option key={j.id} value={i}>{j.title}</option>)}
          </select>
        </div>
      </Card>

      {data && (
        <>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <Card title={`Existing Relevant (${data.existing_relevant_skills.length})`}>
              <div className="flex flex-wrap gap-1.5">{data.existing_relevant_skills.map((s: string) => <Badge key={s} tone="emerald">{s}</Badge>)}</div>
            </Card>
            <Card title={`Missing Mandatory (${data.missing_mandatory_skills.length})`}>
              <div className="flex flex-wrap gap-1.5">{data.missing_mandatory_skills.map((s: string) => <Badge key={s} tone="rose">{s}</Badge>)}</div>
            </Card>
            <Card title={`Transferable Bridges (${data.transferable_skills.length})`}>
              <div className="space-y-1.5 text-xs">
                {data.transferable_skills.map((t: any) => (
                  <div key={t.target_skill}><strong>{t.target_skill}</strong> ← {t.candidate_has}</div>
                ))}
              </div>
            </Card>
          </div>

          <Card title="Ordered Learning Roadmap" subtitle={`Estimated effort: ${data.estimated_total_hours} hours`}>
            <div className="overflow-x-auto">
              <table className="w-full text-xs text-left">
                <thead className="border-b border-slate-200 dark:border-slate-800 text-slate-500">
                  <tr>
                    <th className="py-2 pr-3">Step</th>
                    <th className="py-2 pr-3">Skill</th>
                    <th className="py-2 pr-3">Priority</th>
                    <th className="py-2 pr-3">Hours</th>
                    <th className="py-2 pr-3">Practice Activity</th>
                    <th className="py-2">Project Idea</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                  {data.learning_roadmap.map((r: any) => (
                    <tr key={r.step}>
                      <td className="py-2 pr-3 font-mono">{r.step}</td>
                      <td className="py-2 pr-3 font-semibold">{r.skill}</td>
                      <td className="py-2 pr-3"><Badge tone={r.priority.includes('High') ? 'rose' : 'amber'}>{r.priority}</Badge></td>
                      <td className="py-2 pr-3 font-mono">{r.estimated_hours}h</td>
                      <td className="py-2 pr-3">{r.practice_activity}</td>
                      <td className="py-2 text-slate-500">{r.project_idea}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </Card>
          <DisclaimerBanner text={data.assumptions_disclaimer} />
        </>
      )}
    </div>
  );
}

export function QualityLabPage({ candidates, privacyMode }: { candidates: any[]; privacyMode: boolean }) {
  const [cid, setCid] = useState<number>(candidates[0]?.id || 0);
  const [cidB, setCidB] = useState<number>(candidates[1]?.id || candidates[0]?.id || 0);
  const [q, setQ] = useState<any>(null);
  const [cmp, setCmp] = useState<any>(null);

  useEffect(() => {
    if (candidates.length > 0 && !cid) {
      setCid(candidates[0].id);
      setCidB(candidates[1]?.id || candidates[0].id);
    }
  }, [candidates, cid]);

  useEffect(() => {
    if (cid) api.quality(cid, privacyMode).then(setQ).catch(() => {});
  }, [cid, privacyMode]);

  return (
    <div className="space-y-5">
      <Card title="TalentIQ Document Quality & ATS Compatibility Lab">
        <div className="flex flex-wrap items-center gap-3">
          <select value={cid} onChange={(e) => setCid(Number(e.target.value))} className="rounded-lg border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-950 px-3 py-1.5 text-xs">
            {candidates.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
          </select>
          <span className="text-xs text-slate-500">Compare vs Version B:</span>
          <select value={cidB} onChange={(e) => setCidB(Number(e.target.value))} className="rounded-lg border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-950 px-3 py-1.5 text-xs">
            {candidates.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
          </select>
          <button onClick={() => cid && cidB && api.compareQuality(cid, cidB).then(setCmp)} className="rounded-lg bg-sky-600 text-white px-3 py-1.5 text-xs font-medium cursor-pointer">
            Compare Versions
          </button>
        </div>
      </Card>

      {q && (
        <>
          <DisclaimerBanner text={q.disclaimer} />
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
            <KpiTile label="Overall Quality Score" value={`${q.overall_quality_score}/100`} tone={q.overall_quality_score >= 70 ? 'good' : 'warn'} />
            <KpiTile label="Section Completeness" value={`${q.components.section_completeness_25}/25`} sub={q.present_sections.join(', ') || 'None'} />
            <KpiTile label="Quantified Impact" value={`${q.components.quantified_impact_20}/20`} sub={`${q.quantified_examples.length} metric bullets`} />
            <KpiTile label="Action Verbs" value={`${q.components.action_verbs_15}/15`} sub={`${q.action_verbs_found.length} strong verbs`} />
          </div>

          <Card title="Actionable Recommendations with Source Evidence">
            <div className="space-y-3">
              {q.recommendations.map((rec: any, i: number) => (
                <div key={i} className="rounded-lg border border-slate-200 dark:border-slate-800 p-3 text-xs">
                  <div className="font-semibold text-amber-500">{rec.area}: {rec.issue}</div>
                  <div className="text-slate-500 mt-0.5">Evidence: {rec.evidence}</div>
                  <div className="mt-1">Recommendation: {rec.action}</div>
                </div>
              ))}
            </div>
          </Card>
        </>
      )}

      {cmp && (
        <Card title="Version Comparison Summary">
          <div className="text-xs">
            Version A ({cmp.version_a.candidate_name}): <strong>{cmp.version_a.overall_quality_score}/100</strong> vs Version B ({cmp.version_b.candidate_name}): <strong>{cmp.version_b.overall_quality_score}/100</strong> (Delta: <span className="font-mono">{cmp.score_delta >= 0 ? `+${cmp.score_delta}` : cmp.score_delta}</span>)
          </div>
        </Card>
      )}
    </div>
  );
}

export function CandidateComparisonPage({ jds, privacyMode }: { jds: any[]; privacyMode: boolean }) {
  const [jdIdx, setJdIdx] = useState(0);
  const [data, setData] = useState<any>(null);

  useEffect(() => {
    if (!jds[jdIdx]) return;
    api.match({
      jd_title: jds[jdIdx].title,
      jd_text: jds[jdIdx].description,
      min_experience_years: jds[jdIdx].min_experience_years,
      privacy_mode: privacyMode,
    }).then(setData).catch(() => {});
  }, [jdIdx, privacyMode, jds.length]);

  const activeJd = jds[jdIdx];

  return (
    <div className="space-y-5">
      <Card
        title="Side-by-Side Candidate Comparison Matrix"
        right={
          <div className="flex flex-wrap gap-2">
            <select value={jdIdx} onChange={(e) => setJdIdx(Number(e.target.value))} className="rounded-lg border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-950 px-2.5 py-1 text-xs">
              {jds.map((j, i) => <option key={j.id} value={i}>{j.title}</option>)}
            </select>
            {activeJd && (
              <>
                <button onClick={() => api.downloadMatchReport({ jd_title: activeJd.title, jd_text: activeJd.description, min_experience_years: activeJd.min_experience_years, privacy_mode: privacyMode, format: 'csv' })} className="rounded border border-slate-300 dark:border-slate-700 px-2.5 py-1 text-xs cursor-pointer">CSV</button>
                <button onClick={() => api.downloadMatchReport({ jd_title: activeJd.title, jd_text: activeJd.description, min_experience_years: activeJd.min_experience_years, privacy_mode: privacyMode, format: 'excel' })} className="rounded border border-slate-300 dark:border-slate-700 px-2.5 py-1 text-xs cursor-pointer">Excel</button>
                <button onClick={() => api.downloadMatchReport({ jd_title: activeJd.title, jd_text: activeJd.description, min_experience_years: activeJd.min_experience_years, privacy_mode: privacyMode, format: 'pdf' })} className="rounded border border-slate-300 dark:border-slate-700 px-2.5 py-1 text-xs cursor-pointer">PDF</button>
              </>
            )}
          </div>
        }
      >
        <div className="overflow-x-auto">
          <table className="w-full text-xs text-left">
            <thead className="border-b border-slate-200 dark:border-slate-800 text-slate-500">
              <tr>
                <th className="py-2 pr-3">Candidate</th>
                <th className="py-2 pr-3">Alignment</th>
                <th className="py-2 pr-3">Required Skills %</th>
                <th className="py-2 pr-3">Semantic %</th>
                <th className="py-2 pr-3">Matched</th>
                <th className="py-2">Missing</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
              {(data?.rankings || []).map((r: any) => (
                <tr key={r.candidate_id}>
                  <td className="py-2 pr-3 font-medium">{r.candidate_name}</td>
                  <td className="py-2 pr-3 font-mono font-bold text-sky-500">{r.overall_score}</td>
                  <td className="py-2 pr-3 font-mono">{r.breakdown.required_skill_coverage_pct}%</td>
                  <td className="py-2 pr-3 font-mono">{r.breakdown.semantic_relevance_pct}%</td>
                  <td className="py-2 pr-3">{r.matched_skills.slice(0, 5).join(', ')}</td>
                  <td className="py-2 text-rose-500">{r.missing_skills.slice(0, 4).join(', ') || 'None'}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>
    </div>
  );
}

export function RecruitmentAnalyticsPage({ analytics }: { analytics: any }) {
  if (!analytics) return null;
  return (
    <div className="space-y-5">
      {analytics.population_note && <DisclaimerBanner text={analytics.population_note} />}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        <Card title="Skill Category Mentions">
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={analytics.category_distribution || []} layout="vertical" margin={{ left: 30, right: 16 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#334155" opacity={0.25} />
                <XAxis type="number" tick={{ fontSize: 11 }} />
                <YAxis type="category" dataKey="category" width={135} tick={{ fontSize: 11 }} />
                <Tooltip />
                <Bar dataKey="mentions" fill="#10b981" radius={[0, 4, 4, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </Card>

        <Card title="Experience Distribution">
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={analytics.experience_distribution || []}>
                <CartesianGrid strokeDasharray="3 3" stroke="#334155" opacity={0.25} />
                <XAxis dataKey="band" tick={{ fontSize: 11 }} />
                <YAxis tick={{ fontSize: 11 }} />
                <Tooltip />
                <Bar dataKey="candidates" fill="#6366f1" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </Card>
      </div>
    </div>
  );
}
