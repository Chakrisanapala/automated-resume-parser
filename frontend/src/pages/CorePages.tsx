import React, { useEffect, useState } from 'react';
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { CheckCircle2, FileUp, Pencil, Sparkles, Trash2 } from 'lucide-react';
import { api } from '../services/api';
import { Badge, Card, DisclaimerBanner, EmptyState, ErrorBanner, KpiTile } from '../components/Ui';

export function OverviewPage({
  analytics,
  jds,
  onSeed,
  onNavigate,
}: {
  analytics: any;
  jds: any[];
  onSeed: () => Promise<void>;
  onNavigate: (tab: string) => void;
}) {
  const [seeding, setSeeding] = useState(false);
  return (
    <div className="space-y-5">
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <KpiTile label="Resumes Processed" value={analytics?.total_candidates ?? 0} sub={`${analytics?.parsing_success_rate_pct ?? 100}% parse success`} />
        <KpiTile label="Job Descriptions" value={jds.length} sub="Mandatory vs preferred parsed" />
        <KpiTile label="Avg Skills / Resume" value={analytics?.avg_skills_per_candidate ?? 0} sub={`${analytics?.unique_skills_count ?? 0} unique taxonomy skills`} />
        <KpiTile label="Avg Processing Latency" value={`${analytics?.avg_processing_ms ?? 0} ms`} sub={`Avg exp: ${analytics?.avg_experience_years ?? 0} yrs`} />
      </div>

      {analytics?.population_note && <DisclaimerBanner text={analytics.population_note} />}

      {(!analytics || analytics.total_candidates === 0) ? (
        <EmptyState
          title="No resumes loaded yet"
          detail="Upload PDF/DOCX/TXT resumes in Resume Intelligence or load the 6 anonymized synthetic demo resumes to explore TalentIQ."
          action={
            <div className="flex flex-wrap justify-center gap-2">
              <button
                onClick={async () => { setSeeding(true); try { await onSeed(); } finally { setSeeding(false); } }}
                disabled={seeding}
                className="rounded-lg bg-sky-600 text-white px-4 py-2 text-xs font-medium cursor-pointer disabled:opacity-50"
              >
                {seeding ? 'Loading Demo Pool...' : 'Seed 6 Anonymized Demo Resumes'}
              </button>
              <button onClick={() => onNavigate('resumes')} className="rounded-lg border border-slate-300 dark:border-slate-700 px-4 py-2 text-xs cursor-pointer">
                Upload Resume
              </button>
            </div>
          }
        />
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
          <Card title="Most Frequent Candidate Skills" subtitle="Normalized across 10-domain skill taxonomy">
            <div className="h-72">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={(analytics.top_skills || []).slice(0, 10)} layout="vertical" margin={{ left: 20, right: 16 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#334155" opacity={0.25} />
                  <XAxis type="number" tick={{ fontSize: 11 }} />
                  <YAxis type="category" dataKey="skill" width={105} tick={{ fontSize: 11 }} />
                  <Tooltip />
                  <Bar dataKey="count" fill="#0284c7" radius={[0, 4, 4, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </Card>

          <Card title="Skill Supply vs JD Demand Gaps" subtitle="Uploaded resumes vs saved job descriptions">
            <div className="h-72">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={(analytics.skill_supply_demand_gaps || []).slice(0, 8)} margin={{ left: 0, right: 12 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#334155" opacity={0.25} />
                  <XAxis dataKey="skill" tick={{ fontSize: 10 }} />
                  <YAxis tick={{ fontSize: 11 }} />
                  <Tooltip />
                  <Bar dataKey="jd_demand" name="JD Demand" fill="#f59e0b" radius={[4, 4, 0, 0]} />
                  <Bar dataKey="candidate_supply" name="Candidate Supply" fill="#10b981" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </Card>
        </div>
      )}
    </div>
  );
}

export function ResumeIntelligencePage({
  candidates,
  privacyMode,
  onRefresh,
  onSeed,
}: {
  candidates: any[];
  privacyMode: boolean;
  onRefresh: () => Promise<void>;
  onSeed: () => Promise<void>;
}) {
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const [detail, setDetail] = useState<any>(null);
  const [pasteText, setPasteText] = useState('');
  const [search, setSearch] = useState('');
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const [editMode, setEditMode] = useState(false);
  const [editExp, setEditExp] = useState('0');
  const [editSkills, setEditSkills] = useState('');

  useEffect(() => {
    if (candidates.length > 0 && !selectedId) setSelectedId(candidates[0].id);
  }, [candidates, selectedId]);

  useEffect(() => {
    if (!selectedId) { setDetail(null); return; }
    api.getResume(selectedId, privacyMode).then((d) => {
      setDetail(d);
      setEditExp(String(d.experience_years ?? 0));
      setEditSkills((d.skills || []).join(', '));
    }).catch((e) => setErr(e.message));
  }, [selectedId, privacyMode]);

  const handleFiles = async (files: FileList | null) => {
    if (!files || files.length === 0) return;
    setBusy(true); setErr(null);
    try {
      if (files.length === 1) {
        const res = await api.uploadResume(files[0]);
        setSelectedId(res.candidate.id);
      } else {
        await api.batchUpload(Array.from(files).slice(0, 10));
      }
      await onRefresh();
    } catch (e: any) {
      setErr(e.message);
    } finally {
      setBusy(false);
    }
  };

  const filtered = candidates.filter((c) => {
    const q = search.trim().toLowerCase();
    if (!q) return true;
    return (
      String(c.name).toLowerCase().includes(q) ||
      (c.skills || []).some((s: string) => s.toLowerCase().includes(q))
    );
  });

  return (
    <div className="space-y-5">
      <ErrorBanner message={err} />
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
        <Card title="Upload or Paste Resumes" subtitle="Supports single & batch .pdf, .docx, .txt (max 10 MB)">
          <label className="block rounded-xl border-2 border-dashed border-slate-300 dark:border-slate-700 p-5 text-center cursor-pointer hover:border-sky-500 transition-colors">
            <FileUp className="h-6 w-6 mx-auto text-sky-500 mb-2" />
            <div className="text-xs font-medium">{busy ? 'Parsing...' : 'Drop or click to upload PDF / DOCX / TXT'}</div>
            <div className="text-[11px] text-slate-500 mt-0.5">Select multiple files for batch ingestion</div>
            <input type="file" multiple accept=".pdf,.docx,.txt" className="hidden" onChange={(e) => handleFiles(e.target.files)} />
          </label>
          <textarea
            rows={4}
            value={pasteText}
            onChange={(e) => setPasteText(e.target.value)}
            placeholder="Or paste raw resume text here..."
            className="mt-3 w-full rounded-lg border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-950 p-2.5 text-xs font-mono"
          />
          <div className="mt-2 flex flex-wrap gap-2">
            <button
              disabled={busy || pasteText.trim().length < 20}
              onClick={async () => {
                setBusy(true); setErr(null);
                try {
                  const res = await api.parseText(pasteText);
                  setSelectedId(res.candidate.id);
                  setPasteText('');
                  await onRefresh();
                } catch (e: any) { setErr(e.message); } finally { setBusy(false); }
              }}
              className="rounded-lg bg-sky-600 text-white px-3 py-1.5 text-xs font-medium cursor-pointer disabled:opacity-50"
            >
              Parse Pasted Text
            </button>
            <button onClick={onSeed} className="rounded-lg border border-slate-300 dark:border-slate-700 px-3 py-1.5 text-xs cursor-pointer">
              Seed Demo Pool
            </button>
          </div>
        </Card>

        <Card title={`Parsed Candidates (${filtered.length})`} className="lg:col-span-2" right={
          <input
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Filter by name or skill..."
            className="rounded-lg border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-950 px-2.5 py-1 text-xs"
          />
        }>
          <div className="overflow-x-auto max-h-64">
            <table className="w-full text-xs text-left">
              <thead className="border-b border-slate-200 dark:border-slate-800 text-slate-500">
                <tr>
                  <th className="py-2 pr-3">Candidate</th>
                  <th className="py-2 pr-3">Experience</th>
                  <th className="py-2 pr-3">Skills</th>
                  <th className="py-2 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-slate-800/70">
                {filtered.map((c) => (
                  <tr
                    key={c.id}
                    onClick={() => setSelectedId(c.id)}
                    className={`cursor-pointer ${selectedId === c.id ? 'bg-sky-500/10' : 'hover:bg-slate-50 dark:hover:bg-slate-800/40'}`}
                  >
                    <td className="py-2 pr-3 font-medium">{c.name} <span className="text-[10px] text-slate-400">({c.filename})</span></td>
                    <td className="py-2 pr-3 font-mono">{c.experience}</td>
                    <td className="py-2 pr-3">{(c.skills || []).length}</td>
                    <td className="py-2 text-right">
                      <button
                        onClick={async (e) => {
                          e.stopPropagation();
                          await api.deleteResume(c.id);
                          if (selectedId === c.id) setSelectedId(null);
                          await onRefresh();
                        }}
                        className="p-1 text-rose-500 hover:bg-rose-500/10 rounded cursor-pointer"
                        title="Delete candidate"
                      >
                        <Trash2 className="h-3.5 w-3.5" />
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>
      </div>

      {detail && (
        <Card
          title={`Extraction Evidence & Review — ${detail.name}`}
          subtitle={`${detail.email} · ${detail.phone} · ${detail.linkedin} · ${detail.github}`}
          right={
            <button onClick={() => setEditMode((v) => !v)} className="inline-flex items-center gap-1 rounded-lg border border-slate-300 dark:border-slate-700 px-2.5 py-1 text-xs cursor-pointer">
              <Pencil className="h-3 w-3" /> {editMode ? 'Cancel Edit' : 'Review & Edit'}
            </button>
          }
        >
          {editMode && (
            <div className="mb-4 p-3 rounded-lg bg-slate-50 dark:bg-slate-950 border border-slate-200 dark:border-slate-800 space-y-2">
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <div>
                  <label className="text-[11px] text-slate-500">Experience (years)</label>
                  <input value={editExp} onChange={(e) => setEditExp(e.target.value)} className="w-full mt-1 rounded border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900 px-2.5 py-1 text-xs font-mono" />
                </div>
                <div>
                  <label className="text-[11px] text-slate-500">Verified Skills (comma-separated)</label>
                  <input value={editSkills} onChange={(e) => setEditSkills(e.target.value)} className="w-full mt-1 rounded border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900 px-2.5 py-1 text-xs" />
                </div>
              </div>
              <button
                onClick={async () => {
                  await api.updateResume(detail.id, {
                    experience_years: Number(editExp) || 0,
                    skills: editSkills.split(',').map((s) => s.trim()).filter(Boolean),
                  });
                  setEditMode(false);
                  await onRefresh();
                  setDetail(await api.getResume(detail.id, privacyMode));
                }}
                className="rounded-lg bg-emerald-600 text-white px-3 py-1.5 text-xs font-medium cursor-pointer"
              >
                Save Corrections
              </button>
            </div>
          )}

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <div className="text-xs font-semibold mb-2">Extracted Skills by Taxonomy Domain</div>
              <div className="space-y-2">
                {Object.entries(detail.skills_by_category || {}).map(([cat, sks]: [string, any]) => (
                  <div key={cat}>
                    <div className="text-[11px] text-slate-500 mb-1">{cat}</div>
                    <div className="flex flex-wrap gap-1.5">
                      {sks.map((s: string) => <Badge key={s} tone="sky">{s}</Badge>)}
                    </div>
                  </div>
                ))}
              </div>
            </div>
            <div>
              <div className="text-xs font-semibold mb-2">Education & Sections Detected</div>
              <div className="flex flex-wrap gap-1.5 mb-3">
                {(detail.education || []).map((ed: string) => <Badge key={ed} tone="emerald">{ed}</Badge>)}
              </div>
              <div className="text-xs font-semibold mb-1">Raw Extracted Text Preview</div>
              <pre className="text-[11px] font-mono bg-slate-50 dark:bg-slate-950 border border-slate-200 dark:border-slate-800 rounded-lg p-2.5 max-h-48 overflow-y-auto whitespace-pre-wrap">
                {detail.raw_text}
              </pre>
            </div>
          </div>
        </Card>
      )}
    </div>
  );
}

export function JdStudioPage({ jds, onRefresh }: { jds: any[]; onRefresh: () => Promise<void> }) {
  const [title, setTitle] = useState('');
  const [minExp, setMinExp] = useState('1');
  const [desc, setDesc] = useState('');
  const [preview, setPreview] = useState<any>(null);
  const [err, setErr] = useState<string | null>(null);

  return (
    <div className="space-y-5">
      <ErrorBanner message={err} />
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        <Card title="Create or Analyze Job Description" subtitle="Separates mandatory vs preferred skills automatically">
          <div className="space-y-3">
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-2">
              <input value={title} onChange={(e) => setTitle(e.target.value)} placeholder="Job Title (e.g. Data Analyst)" className="sm:col-span-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-950 px-3 py-1.5 text-xs" />
              <input type="number" step="0.5" min="0" value={minExp} onChange={(e) => setMinExp(e.target.value)} placeholder="Min Yrs" className="rounded-lg border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-950 px-3 py-1.5 text-xs font-mono" />
            </div>
            <textarea rows={6} value={desc} onChange={(e) => setDesc(e.target.value)} placeholder="Paste JD with Required: ... and Preferred: ... sections" className="w-full rounded-lg border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-950 p-2.5 text-xs" />
            <div className="flex flex-wrap gap-2">
              <button
                onClick={async () => {
                  setErr(null);
                  try {
                    setPreview(await api.analyzeJd(title || 'Custom Role', desc, Number(minExp) || 0));
                  } catch (e: any) { setErr(e.message); }
                }}
                className="rounded-lg border border-slate-300 dark:border-slate-700 px-3 py-1.5 text-xs cursor-pointer"
              >
                Preview Extraction
              </button>
              <button
                onClick={async () => {
                  setErr(null);
                  try {
                    await api.createJd(title, desc, Number(minExp) || 0);
                    setTitle(''); setDesc('');
                    await onRefresh();
                  } catch (e: any) { setErr(e.message); }
                }}
                className="rounded-lg bg-sky-600 text-white px-3 py-1.5 text-xs font-medium cursor-pointer"
              >
                Save Job Description
              </button>
            </div>
          </div>

          {preview && (
            <div className="mt-4 pt-3 border-t border-slate-200 dark:border-slate-800 space-y-2 text-xs">
              <div><strong>Mandatory:</strong> {(preview.required_skills || []).map((s: string) => <Badge key={s} tone="sky">{s}</Badge>)}</div>
              <div><strong>Preferred:</strong> {(preview.preferred_skills || []).map((s: string) => <Badge key={s} tone="amber">{s}</Badge>)}</div>
              <div className="text-slate-500">Min Exp: {preview.min_experience_years} yrs · Type: {preview.employment_type} · Location: {preview.location}</div>
            </div>
          )}
        </Card>

        <Card title={`Saved Job Descriptions (${jds.length})`}>
          <div className="space-y-3 max-h-[460px] overflow-y-auto">
            {jds.map((jd) => (
              <div key={jd.id} className="rounded-lg border border-slate-200 dark:border-slate-800 p-3">
                <div className="flex items-center justify-between gap-2">
                  <div className="text-xs font-semibold">{jd.title} <span className="font-mono text-slate-500">({jd.min_experience_years}+ yrs)</span></div>
                  <button onClick={async () => { await api.deleteJd(jd.id); await onRefresh(); }} className="text-rose-500 hover:bg-rose-500/10 p-1 rounded cursor-pointer"><Trash2 className="h-3.5 w-3.5" /></button>
                </div>
                <p className="text-[11px] text-slate-500 mt-1 line-clamp-2">{jd.description}</p>
                {jd.structured && (
                  <div className="mt-2 flex flex-wrap gap-1">
                    {(jd.structured.required_skills || []).slice(0, 8).map((s: string) => <Badge key={s} tone="sky">{s}</Badge>)}
                    {(jd.structured.preferred_skills || []).slice(0, 4).map((s: string) => <Badge key={s} tone="amber">{s}</Badge>)}
                  </div>
                )}
              </div>
            ))}
          </div>
        </Card>
      </div>
    </div>
  );
}

export function MatchAnalysisPage({ jds, privacyMode }: { jds: any[]; privacyMode: boolean }) {
  const [jdIdx, setJdIdx] = useState(0);
  const [wSkills, setWSkills] = useState(50);
  const [wSem, setWSem] = useState(25);
  const [wExp, setWExp] = useState(15);
  const [wEdu, setWEdu] = useState(10);
  const [data, setData] = useState<any>(null);
  const [err, setErr] = useState<string | null>(null);

  const activeJd = jds[jdIdx];

  const runMatch = async () => {
    if (!activeJd) return;
    setErr(null);
    try {
      const res = await api.match({
        jd_title: activeJd.title,
        jd_text: activeJd.description,
        min_experience_years: activeJd.min_experience_years,
        privacy_mode: privacyMode,
        weights: { skills: wSkills, semantic: wSem, experience: wExp, education_projects: wEdu },
      });
      setData(res);
    } catch (e: any) {
      setErr(e.message);
    }
  };

  useEffect(() => {
    if (activeJd) runMatch();
  }, [jdIdx, privacyMode, jds.length]);

  return (
    <div className="space-y-5">
      <ErrorBanner message={err} />
      <DisclaimerBanner text="Alignment scores measure document-to-job relevance using skills, TF-IDF/BM25 similarity, and experience (excluding all PII/protected attributes). They do not predict employability or automate hiring decisions." />

      <Card title="Configurable Explainable Matching Controls">
        <div className="grid grid-cols-1 md:grid-cols-5 gap-3 items-end">
          <div className="md:col-span-2">
            <label className="text-[11px] text-slate-500">Target Job Description</label>
            <select value={jdIdx} onChange={(e) => setJdIdx(Number(e.target.value))} className="w-full mt-1 rounded-lg border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-950 px-2.5 py-1.5 text-xs">
              {jds.map((j, i) => <option key={j.id} value={i}>{j.title}</option>)}
            </select>
          </div>
          <div>
            <label className="text-[11px] text-slate-500">Skills Weight ({wSkills})</label>
            <input type="range" min="10" max="80" value={wSkills} onChange={(e) => setWSkills(Number(e.target.value))} className="w-full" />
          </div>
          <div>
            <label className="text-[11px] text-slate-500">Semantic Weight ({wSem})</label>
            <input type="range" min="5" max="60" value={wSem} onChange={(e) => setWSem(Number(e.target.value))} className="w-full" />
          </div>
          <button onClick={runMatch} className="rounded-lg bg-sky-600 text-white px-3 py-1.5 text-xs font-medium cursor-pointer flex items-center justify-center gap-1.5">
            <Sparkles className="h-3.5 w-3.5" /> Recompute
          </button>
        </div>
      </Card>

      {data && (
        <div className="space-y-4">
          {(data.rankings || []).map((r: any, idx: number) => (
            <Card
              key={`${r.candidate_id}-${idx}`}
              title={`#${idx + 1} ${r.candidate_name}`}
              subtitle={`Keyword Only: ${r.method_comparison.keyword_only_pct}% · TF-IDF: ${r.method_comparison.tfidf_only_pct}% · BM25: ${r.method_comparison.bm25_only_pct}%`}
              right={<span className="text-xl font-bold font-mono text-sky-500">{r.overall_score}/100</span>}
            >
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs">
                <div className="space-y-2">
                  <div>
                    <span className="font-semibold text-emerald-500">Matched Skills ({r.matched_skills.length}): </span>
                    <div className="flex flex-wrap gap-1 mt-1">{r.matched_skills.map((s: string) => <Badge key={s} tone="emerald">{s}</Badge>)}</div>
                  </div>
                  <div>
                    <span className="font-semibold text-rose-500">Missing Skills ({r.missing_skills.length}): </span>
                    <div className="flex flex-wrap gap-1 mt-1">{r.missing_skills.map((s: string) => <Badge key={s} tone="rose">{s}</Badge>)}</div>
                  </div>
                </div>
                <div className="space-y-1">
                  <div className="font-semibold">Requirement-Level Evidence</div>
                  <div className="max-h-36 overflow-y-auto space-y-1">
                    {(r.requirement_explanations || []).slice(0, 6).map((req: any) => (
                      <div key={req.requirement} className="flex items-start gap-2 text-[11px]">
                        <CheckCircle2 className={`h-3.5 w-3.5 shrink-0 mt-0.5 ${req.status === 'Matched' ? 'text-emerald-500' : 'text-slate-400'}`} />
                        <span><strong>{req.requirement}</strong> ({req.type}): {req.evidence}</span>
                      </div>
                    ))}
                  </div>
                </div>
              </div>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}
