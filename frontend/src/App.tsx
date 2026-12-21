import React, { useEffect, useRef, useState } from 'react';
import {
  BarChart3,
  CheckCircle2,
  Download,
  EyeOff,
  FileText,
  FlaskConical,
  Moon,
  Search,
  Sparkles,
  Sun,
  Target,
  Trash2,
  Upload,
  Users,
} from 'lucide-react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { api } from './services/api';

type TabId = 'parse' | 'match' | 'pool' | 'analytics' | 'benchmark';

export default function App() {
  const [tab, setTab] = useState<TabId>('parse');
  const [dark, setDark] = useState(true);
  const [privacyMode, setPrivacyMode] = useState(false);

  const [candidates, setCandidates] = useState<any[]>([]);
  const [latestParsed, setLatestParsed] = useState<any>(null);
  const [pasteText, setPasteText] = useState('');
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // Pool filters & compare
  const [search, setSearch] = useState('');
  const [minExp, setMinExp] = useState('');
  const [compareIds, setCompareIds] = useState<number[]>([]);

  // JD Matching
  const [jds, setJds] = useState<any[]>([]);
  const [jdTitle, setJdTitle] = useState('Junior Data Analyst');
  const [jdText, setJdText] = useState('');
  const [jdMinExp, setJdMinExp] = useState(0);
  const [matchResults, setMatchResults] = useState<any[]>([]);

  // Analytics & Evaluation
  const [analytics, setAnalytics] = useState<any>(null);
  const [benchmark, setBenchmark] = useState<any>(null);

  const fileRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    document.documentElement.classList.toggle('dark', dark);
  }, [dark]);

  const refreshPool = async () => {
    try {
      const res = await api.getResumes(search, '', minExp, privacyMode);
      setCandidates(res.candidates || []);
    } catch (e: any) {
      setError(e.message);
    }
  };

  const loadInitial = async () => {
    try {
      const [jdRes, anRes, evRes] = await Promise.all([
        api.getJds(),
        api.getAnalytics(),
        api.getEvaluation(),
      ]);
      const jdList = jdRes.job_descriptions || [];
      setJds(jdList);
      if (jdList.length) {
        setJdTitle(jdList[0].title);
        setJdText(jdList[0].description);
        setJdMinExp(jdList[0].min_experience_years);
      }
      setAnalytics(anRes);
      setBenchmark(evRes);
    } catch (e: any) {
      setError(e.message);
    }
  };

  useEffect(() => {
    loadInitial();
  }, []);

  useEffect(() => {
    refreshPool();
  }, [search, minExp, privacyMode]);

  const handleUpload = async (file: File) => {
    setUploading(true);
    setError(null);
    try {
      const res = await api.uploadResume(file);
      setLatestParsed(res.candidate);
      await refreshPool();
      setAnalytics(await api.getAnalytics());
    } catch (e: any) {
      setError(e.message);
    } finally {
      setUploading(false);
    }
  };

  const handleParsePaste = async () => {
    if (pasteText.trim().length < 20) {
      setError('Please paste at least 20 characters of resume text.');
      return;
    }
    setUploading(true);
    setError(null);
    try {
      const res = await api.parseText(pasteText);
      setLatestParsed(res.candidate);
      setPasteText('');
      await refreshPool();
      setAnalytics(await api.getAnalytics());
    } catch (e: any) {
      setError(e.message);
    } finally {
      setUploading(false);
    }
  };

  const handleSeedDemo = async () => {
    setUploading(true);
    setError(null);
    try {
      await api.seedDemo();
      await refreshPool();
      setAnalytics(await api.getAnalytics());
    } catch (e: any) {
      setError(e.message);
    } finally {
      setUploading(false);
    }
  };

  const runMatch = async () => {
    setError(null);
    try {
      const res = await api.matchCandidates({
        jd_title: jdTitle,
        jd_text: jdText,
        min_experience_years: jdMinExp,
        privacy_mode: privacyMode,
      });
      setMatchResults(res.rankings || []);
    } catch (e: any) {
      setError(e.message);
    }
  };

  const toggleCompare = (id: number) => {
    setCompareIds((prev) =>
      prev.includes(id) ? prev.filter((x) => x !== id) : prev.length < 3 ? [...prev, id] : prev
    );
  };

  const comparedCandidates = candidates.filter((c) => compareIds.includes(c.id));

  const tabs: { id: TabId; label: string; icon: React.ComponentType<{ className?: string }> }[] = [
    { id: 'parse', label: 'Parse & Upload', icon: Upload },
    { id: 'match', label: 'JD Matcher & Gap', icon: Target },
    { id: 'pool', label: `Candidate Pool (${candidates.length})`, icon: Users },
    { id: 'analytics', label: 'Talent Analytics', icon: BarChart3 },
    { id: 'benchmark', label: 'NLP Benchmark', icon: FlaskConical },
  ];

  return (
    <div className="min-h-screen bg-slate-50 dark:bg-slate-950 text-slate-900 dark:text-slate-100">
      {/* Header */}
      <header className="border-b border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-950 px-6 py-3.5">
        <div className="max-w-7xl mx-auto flex flex-wrap items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <div className="h-9 w-9 rounded-lg bg-indigo-600 flex items-center justify-center text-white">
              <FileText className="h-5 w-5" />
            </div>
            <div>
              <h1 className="text-base font-bold tracking-tight">TalentIQ</h1>
              <p className="text-[11px] text-slate-500 dark:text-slate-400">
                Intelligent Resume Analytics & Explainable JD Matching
              </p>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-2.5">
            <button
              onClick={() => setPrivacyMode((p) => !p)}
              className={`inline-flex items-center gap-1.5 rounded-lg border px-3 py-1.5 text-xs font-medium cursor-pointer ${
                privacyMode
                  ? 'border-emerald-500/40 bg-emerald-500/15 text-emerald-500'
                  : 'border-slate-300 dark:border-slate-700 text-slate-600 dark:text-slate-300'
              }`}
            >
              <EyeOff className="h-3.5 w-3.5" />
              {privacyMode ? 'Privacy Masking ON' : 'Privacy Masking OFF'}
            </button>
            <button
              onClick={handleSeedDemo}
              disabled={uploading}
              className="inline-flex items-center gap-1.5 rounded-lg bg-indigo-600 hover:bg-indigo-500 text-white px-3 py-1.5 text-xs font-medium cursor-pointer disabled:opacity-50"
            >
              <Sparkles className="h-3.5 w-3.5" />
              Load Demo Resumes
            </button>
            <button
              onClick={() => setDark((d) => !d)}
              aria-label="Toggle theme"
              className="p-2 rounded-lg border border-slate-300 dark:border-slate-700 hover:bg-slate-100 dark:hover:bg-slate-800 cursor-pointer"
            >
              {dark ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
            </button>
          </div>
        </div>

        {/* Nav tabs */}
        <nav className="max-w-7xl mx-auto flex flex-wrap gap-1.5 mt-4">
          {tabs.map((t) => {
            const Icon = t.icon;
            return (
              <button
                key={t.id}
                onClick={() => setTab(t.id)}
                className={`inline-flex items-center gap-2 rounded-lg px-3 py-1.5 text-xs font-medium cursor-pointer transition ${
                  tab === t.id
                    ? 'bg-indigo-600 text-white'
                    : 'text-slate-600 dark:text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-900'
                }`}
              >
                <Icon className="h-3.5 w-3.5" />
                {t.label}
              </button>
            );
          })}
        </nav>
      </header>

      <main className="max-w-7xl mx-auto p-6 space-y-6">
        {error && (
          <div className="rounded-lg border border-rose-500/30 bg-rose-500/10 p-3 text-xs text-rose-500">
            {error}
          </div>
        )}

        {/* TAB 1: PARSE & UPLOAD */}
        {tab === 'parse' && (
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900/70 p-5 space-y-4">
              <h2 className="text-sm font-semibold">Upload Resume (PDF, DOCX, TXT)</h2>
              <input
                ref={fileRef}
                type="file"
                accept=".pdf,.docx,.txt"
                className="hidden"
                onChange={(e) => {
                  const f = e.target.files?.[0];
                  if (f) handleUpload(f);
                  e.currentTarget.value = '';
                }}
              />
              <button
                onClick={() => fileRef.current?.click()}
                disabled={uploading}
                className="w-full rounded-xl border-2 border-dashed border-slate-300 dark:border-slate-700 p-8 text-center hover:border-indigo-500 transition cursor-pointer"
              >
                <Upload className="h-8 w-8 mx-auto text-indigo-500 mb-2" />
                <div className="text-xs font-medium">
                  {uploading ? 'Parsing resume...' : 'Click to upload PDF, DOCX, or TXT (Max 10 MB)'}
                </div>
              </button>

              <div className="pt-2">
                <label className="block text-xs font-medium mb-1.5">Or Paste Resume Text</label>
                <textarea
                  rows={6}
                  value={pasteText}
                  onChange={(e) => setPasteText(e.target.value)}
                  placeholder="Paste resume text here to extract skills, experience, and education..."
                  className="w-full rounded-lg border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-950 p-3 text-xs"
                />
                <button
                  onClick={handleParsePaste}
                  disabled={uploading}
                  className="mt-2 rounded-lg bg-indigo-600 hover:bg-indigo-500 text-white px-4 py-2 text-xs font-medium cursor-pointer"
                >
                  Parse Pasted Text
                </button>
              </div>
            </div>

            <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900/70 p-5">
              <h2 className="text-sm font-semibold mb-3">Extracted Candidate Profile</h2>
              {!latestParsed ? (
                <p className="text-xs text-slate-500">
                  Upload or paste a resume (or click "Load Demo Resumes") to inspect structured extraction.
                </p>
              ) : (
                <div className="space-y-3 text-xs">
                  <div className="grid grid-cols-2 gap-2">
                    <div><strong>Name:</strong> {latestParsed.name}</div>
                    <div><strong>Experience:</strong> {latestParsed.experience}</div>
                    <div><strong>Email:</strong> {latestParsed.email}</div>
                    <div><strong>Phone:</strong> {latestParsed.phone}</div>
                    <div><strong>Education:</strong> {latestParsed.education?.join(', ')}</div>
                    <div><strong>Sections:</strong> {latestParsed.sections_detected?.join(', ')}</div>
                  </div>
                  <div>
                    <strong className="block mb-1.5">Extracted Skills ({latestParsed.skills?.length}):</strong>
                    <div className="flex flex-wrap gap-1.5">
                      {latestParsed.skills?.map((s: string) => (
                        <span key={s} className="rounded-full bg-indigo-500/15 text-indigo-400 px-2.5 py-0.5 text-[11px] font-medium">
                          {s}
                        </span>
                      ))}
                    </div>
                  </div>
                </div>
              )}
            </div>
          </div>
        )}

        {/* TAB 2: JD MATCHER & SKILL GAP */}
        {tab === 'match' && (
          <div className="space-y-6">
            <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900/70 p-5 space-y-4">
              <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                <div>
                  <label className="block text-xs text-slate-500 mb-1">Preset Job Description</label>
                  <select
                    value={jdTitle}
                    onChange={(e) => {
                      const found = jds.find((j) => j.title === e.target.value);
                      if (found) {
                        setJdTitle(found.title);
                        setJdText(found.description);
                        setJdMinExp(found.min_experience_years);
                      }
                    }}
                    className="w-full rounded-lg border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-950 px-2.5 py-1.5 text-xs"
                  >
                    {jds.map((j) => (
                      <option key={j.id} value={j.title}>{j.title}</option>
                    ))}
                  </select>
                </div>
                <div>
                  <label className="block text-xs text-slate-500 mb-1">Target Role Title</label>
                  <input
                    value={jdTitle}
                    onChange={(e) => setJdTitle(e.target.value)}
                    className="w-full rounded-lg border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-950 px-2.5 py-1.5 text-xs"
                  />
                </div>
                <div>
                  <label className="block text-xs text-slate-500 mb-1">Min Experience (Years)</label>
                  <input
                    type="number"
                    min={0}
                    step={0.5}
                    value={jdMinExp}
                    onChange={(e) => setJdMinExp(Number(e.target.value))}
                    className="w-full rounded-lg border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-950 px-2.5 py-1.5 text-xs"
                  />
                </div>
              </div>
              <textarea
                rows={3}
                value={jdText}
                onChange={(e) => setJdText(e.target.value)}
                className="w-full rounded-lg border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-950 p-3 text-xs"
              />
              <div className="flex items-center justify-between">
                <span className="text-[11px] text-slate-500">
                  Explainable scoring: 55% Required Skill Coverage + 30% TF-IDF Similarity + 15% Experience Alignment (no PII used).
                </span>
                <button
                  onClick={runMatch}
                  className="rounded-lg bg-indigo-600 hover:bg-indigo-500 text-white px-4 py-2 text-xs font-medium cursor-pointer"
                >
                  Score & Rank Candidates
                </button>
              </div>
            </div>

            {matchResults.length > 0 && (
              <div className="space-y-3">
                {matchResults.map((m, idx) => (
                  <div key={m.candidate_id} className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900/70 p-4">
                    <div className="flex flex-wrap items-center justify-between gap-2 mb-2">
                      <div className="text-sm font-semibold">
                        #{idx + 1} {m.candidate_name} <span className="text-xs font-normal text-slate-500">({m.experience_years} yrs)</span>
                      </div>
                      <div className="text-lg font-bold text-indigo-500">{m.overall_score} / 100</div>
                    </div>
                    <div className="grid grid-cols-3 gap-2 text-[11px] text-slate-500 mb-3">
                      <div>Skill Coverage: <strong>{m.breakdown.skill_coverage_pct}%</strong></div>
                      <div>TF-IDF Similarity: <strong>{m.breakdown.tfidf_similarity_pct}%</strong></div>
                      <div>Experience Fit: <strong>{m.breakdown.experience_alignment_pct}%</strong></div>
                    </div>
                    <div className="flex flex-wrap gap-1.5 mb-2">
                      {m.matched_skills.map((s: string) => (
                        <span key={s} className="rounded-full bg-emerald-500/15 text-emerald-500 px-2 py-0.5 text-[11px]">✓ {s}</span>
                      ))}
                      {m.missing_skills.map((s: string) => (
                        <span key={s} className="rounded-full bg-rose-500/15 text-rose-400 px-2 py-0.5 text-[11px]">✕ {s}</span>
                      ))}
                    </div>
                    <p className="text-[11px] text-slate-500">{m.recommendations.join(' ')}</p>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}

        {/* TAB 3: CANDIDATE POOL & COMPARE */}
        {tab === 'pool' && (
          <div className="space-y-5">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div className="flex flex-wrap items-center gap-2">
                <div className="relative">
                  <Search className="h-3.5 w-3.5 absolute left-2.5 top-2.5 text-slate-400" />
                  <input
                    value={search}
                    onChange={(e) => setSearch(e.target.value)}
                    placeholder="Search name, skill, email..."
                    className="rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900 pl-8 pr-3 py-1.5 text-xs"
                  />
                </div>
                <input
                  type="number"
                  min={0}
                  step={0.5}
                  value={minExp}
                  onChange={(e) => setMinExp(e.target.value)}
                  placeholder="Min exp (yrs)"
                  className="w-32 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900 px-2.5 py-1.5 text-xs"
                />
              </div>
              <div className="flex items-center gap-2">
                <a href={api.exportUrl('csv', privacyMode)} className="inline-flex items-center gap-1 rounded-lg border border-slate-300 dark:border-slate-700 px-3 py-1.5 text-xs">
                  <Download className="h-3.5 w-3.5" /> CSV
                </a>
                <a href={api.exportUrl('json', privacyMode)} className="inline-flex items-center gap-1 rounded-lg border border-slate-300 dark:border-slate-700 px-3 py-1.5 text-xs">
                  <Download className="h-3.5 w-3.5" /> JSON
                </a>
              </div>
            </div>

            {comparedCandidates.length >= 2 && (
              <div className="rounded-xl border border-indigo-500/30 bg-indigo-500/5 p-4">
                <h3 className="text-xs font-semibold mb-2">Side-by-Side Comparison ({comparedCandidates.length} selected)</h3>
                <div className="grid grid-cols-1 md:grid-cols-3 gap-4 text-xs">
                  {comparedCandidates.map((c) => (
                    <div key={c.id} className="rounded-lg bg-white dark:bg-slate-900 p-3 border border-slate-200 dark:border-slate-800">
                      <div className="font-semibold">{c.name}</div>
                      <div className="text-slate-500 mt-1">Exp: {c.experience} · Edu: {c.education.join(', ')}</div>
                      <div className="mt-2 flex flex-wrap gap-1">
                        {c.skills.slice(0, 10).map((s: string) => (
                          <span key={s} className="rounded bg-slate-100 dark:bg-slate-800 px-1.5 py-0.5 text-[10px]">{s}</span>
                        ))}
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            )}

            <div className="overflow-x-auto rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900/70">
              <table className="w-full text-xs text-left">
                <thead className="border-b border-slate-200 dark:border-slate-800 text-slate-500">
                  <tr>
                    <th className="py-2.5 px-3">Compare</th>
                    <th className="py-2.5 px-3">Candidate</th>
                    <th className="py-2.5 px-3">Experience</th>
                    <th className="py-2.5 px-3">Education</th>
                    <th className="py-2.5 px-3">Top Skills</th>
                    <th className="py-2.5 px-3 text-right">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 dark:divide-slate-800/70">
                  {candidates.map((c) => (
                    <tr key={c.id}>
                      <td className="py-2.5 px-3">
                        <input
                          type="checkbox"
                          checked={compareIds.includes(c.id)}
                          onChange={() => toggleCompare(c.id)}
                        />
                      </td>
                      <td className="py-2.5 px-3 font-medium">
                        {c.name}
                        <div className="text-[11px] text-slate-500">{c.email}</div>
                      </td>
                      <td className="py-2.5 px-3">{c.experience}</td>
                      <td className="py-2.5 px-3">{c.education.join(', ')}</td>
                      <td className="py-2.5 px-3 max-w-xs truncate">{c.skills.join(', ')}</td>
                      <td className="py-2.5 px-3 text-right">
                        <button
                          onClick={async () => {
                            await api.deleteResume(c.id);
                            await refreshPool();
                            setAnalytics(await api.getAnalytics());
                          }}
                          className="text-rose-500 hover:text-rose-400 cursor-pointer"
                          title="Delete candidate"
                        >
                          <Trash2 className="h-4 w-4" />
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )}

        {/* TAB 4: TALENT ANALYTICS */}
        {tab === 'analytics' && analytics && (
          <div className="space-y-6">
            <div className="grid grid-cols-1 sm:grid-cols-4 gap-4">
              <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900/70 p-4">
                <div className="text-xs text-slate-500">Total Candidates</div>
                <div className="text-2xl font-bold mt-1">{analytics.total_candidates}</div>
              </div>
              <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900/70 p-4">
                <div className="text-xs text-slate-500">Avg Skills / Candidate</div>
                <div className="text-2xl font-bold mt-1">{analytics.avg_skills_per_candidate}</div>
              </div>
              <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900/70 p-4">
                <div className="text-xs text-slate-500">Avg Experience</div>
                <div className="text-2xl font-bold mt-1">{analytics.avg_experience_years} yrs</div>
              </div>
              <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900/70 p-4">
                <div className="text-xs text-slate-500">Unique Skills Observed</div>
                <div className="text-2xl font-bold mt-1">{analytics.unique_skills_count}</div>
              </div>
            </div>

            <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
              <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900/70 p-5">
                <h3 className="text-sm font-semibold mb-3">Most Common Skills</h3>
                <div className="h-64">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={analytics.top_skills} layout="vertical" margin={{ left: 20 }}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#334155" opacity={0.25} />
                      <XAxis type="number" tick={{ fontSize: 11 }} />
                      <YAxis type="category" dataKey="skill" tick={{ fontSize: 11 }} width={95} />
                      <Tooltip contentStyle={{ backgroundColor: '#0f172a', borderColor: '#1e293b', fontSize: 12 }} />
                      <Bar dataKey="count" fill="#4f46e5" radius={[0, 4, 4, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </div>

              <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900/70 p-5">
                <h3 className="text-sm font-semibold mb-3">Skill Category Mentions</h3>
                <div className="h-64">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={analytics.category_distribution}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#334155" opacity={0.25} />
                      <XAxis dataKey="category" tick={{ fontSize: 10 }} />
                      <YAxis tick={{ fontSize: 11 }} />
                      <Tooltip contentStyle={{ backgroundColor: '#0f172a', borderColor: '#1e293b', fontSize: 12 }} />
                      <Bar dataKey="mentions" fill="#10b981" radius={[4, 4, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </div>
            </div>
          </div>
        )}

        {/* TAB 5: NLP BENCHMARK */}
        {tab === 'benchmark' && benchmark && (
          <div className="space-y-6">
            <div className="grid grid-cols-1 sm:grid-cols-4 gap-4">
              <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900/70 p-4">
                <div className="text-xs text-slate-500">Skill Precision (Micro)</div>
                <div className="text-2xl font-bold mt-1 text-emerald-500">
                  {(benchmark.skill_extraction_micro.precision * 100).toFixed(1)}%
                </div>
              </div>
              <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900/70 p-4">
                <div className="text-xs text-slate-500">Skill Recall (Micro)</div>
                <div className="text-2xl font-bold mt-1 text-indigo-500">
                  {(benchmark.skill_extraction_micro.recall * 100).toFixed(1)}%
                </div>
              </div>
              <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900/70 p-4">
                <div className="text-xs text-slate-500">Skill F1-Score</div>
                <div className="text-2xl font-bold mt-1">
                  {(benchmark.skill_extraction_micro.f1 * 100).toFixed(1)}%
                </div>
              </div>
              <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900/70 p-4">
                <div className="text-xs text-slate-500">JD Top-1 Role Accuracy</div>
                <div className="text-2xl font-bold mt-1 text-emerald-500">
                  {(benchmark.jd_top1_accuracy * 100).toFixed(0)}%
                </div>
              </div>
            </div>

            <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900/70 p-5">
              <h3 className="text-sm font-semibold mb-3">Benchmark Evaluation Details ({benchmark.sample_count} labeled resumes)</h3>
              <table className="w-full text-xs text-left">
                <thead className="border-b border-slate-200 dark:border-slate-800 text-slate-500">
                  <tr>
                    <th className="py-2 pr-3">Sample ID</th>
                    <th className="py-2 px-3">Target Role</th>
                    <th className="py-2 px-3 text-right">Precision</th>
                    <th className="py-2 px-3 text-right">Recall</th>
                    <th className="py-2 px-3 text-right">F1</th>
                    <th className="py-2 pl-3 text-right">Exp (Pred / Min)</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 dark:divide-slate-800/70">
                  {benchmark.per_sample.map((s: any) => (
                    <tr key={s.id}>
                      <td className="py-2 pr-3 font-mono">{s.id}</td>
                      <td className="py-2 px-3">{s.role}</td>
                      <td className="py-2 px-3 text-right">{(s.precision * 100).toFixed(1)}%</td>
                      <td className="py-2 px-3 text-right">{(s.recall * 100).toFixed(1)}%</td>
                      <td className="py-2 px-3 text-right font-semibold">{(s.f1 * 100).toFixed(1)}%</td>
                      <td className="py-2 pl-3 text-right">{s.exp_years_pred} / {s.exp_years_expected_min} yrs</td>
                    </tr>
                  ))}
                </tbody>
              </table>
              <p className="mt-3 text-[11px] text-slate-500 flex items-center gap-1.5">
                <CheckCircle2 className="h-3.5 w-3.5 text-emerald-500" />
                {benchmark.note}
              </p>
            </div>
          </div>
        )}
      </main>
    </div>
  );
}
