import React, { useEffect, useState } from 'react';
import {
  BarChart3,
  Briefcase,
  ChevronLeft,
  ChevronRight,
  Compass,
  Database,
  FileCheck2,
  FileSpreadsheet,
  FileText,
  GitCompare,
  Layers,
  LayoutDashboard,
  Menu,
  Moon,
  ShieldCheck,
  Sparkles,
  Sun,
  X,
} from 'lucide-react';
import { api } from './services/api';
import { JdStudioPage, MatchAnalysisPage, OverviewPage, ResumeIntelligencePage } from './pages/CorePages';
import { CandidateComparisonPage, QualityLabPage, RecruitmentAnalyticsPage, SkillGapPage } from './pages/AnalyticsPages';
import { CareerExplorerPage, EvaluationAndPrivacyPage, ReportsAndAiPage, SqlStudioPage } from './pages/LabPages';

type NavId =
  | 'overview'
  | 'resumes'
  | 'jds'
  | 'match'
  | 'gaps'
  | 'quality'
  | 'compare'
  | 'analytics'
  | 'sql'
  | 'careers'
  | 'reports'
  | 'settings';

const NAV_ITEMS: { id: NavId; label: string; icon: React.ComponentType<{ className?: string }> }[] = [
  { id: 'overview', label: 'Overview', icon: LayoutDashboard },
  { id: 'resumes', label: 'Resume Intelligence', icon: FileText },
  { id: 'jds', label: 'JD Studio', icon: Briefcase },
  { id: 'match', label: 'Match Analysis', icon: Sparkles },
  { id: 'gaps', label: 'Skill Gap Intelligence', icon: Layers },
  { id: 'quality', label: 'Resume Quality Lab', icon: FileCheck2 },
  { id: 'compare', label: 'Candidate Comparison', icon: GitCompare },
  { id: 'analytics', label: 'Recruitment Analytics', icon: BarChart3 },
  { id: 'sql', label: 'SQL Studio', icon: Database },
  { id: 'careers', label: 'Career Explorer', icon: Compass },
  { id: 'reports', label: 'Reports & AI', icon: FileSpreadsheet },
  { id: 'settings', label: 'Evaluation & Privacy', icon: ShieldCheck },
];

export default function App() {
  const [nav, setNav] = useState<NavId>('overview');
  const [collapsed, setCollapsed] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);
  const [dark, setDark] = useState(true);
  const [privacyMode, setPrivacyMode] = useState(false);
  const [candidates, setCandidates] = useState<any[]>([]);
  const [jds, setJds] = useState<any[]>([]);
  const [analytics, setAnalytics] = useState<any>(null);

  useEffect(() => {
    document.documentElement.classList.toggle('dark', dark);
  }, [dark]);

  const refreshAll = async () => {
    const [r, j, a] = await Promise.all([
      api.listResumes({ privacy_mode: privacyMode }),
      api.listJds(),
      api.analytics(),
    ]);
    setCandidates(r.candidates || []);
    setJds(j.job_descriptions || []);
    setAnalytics(a);
  };

  useEffect(() => {
    refreshAll().catch(() => {});
  }, [privacyMode]);

  const handleSeed = async () => {
    await api.seedDemo();
    await refreshAll();
  };

  return (
    <div className="min-h-screen flex overflow-x-hidden bg-slate-50 dark:bg-slate-950 text-slate-900 dark:text-slate-100">
      {mobileOpen && <div className="fixed inset-0 z-30 bg-black/50 md:hidden" onClick={() => setMobileOpen(false)} />}

      <aside
        className={`${collapsed ? 'md:w-16' : 'md:w-60'} ${
          mobileOpen ? 'fixed inset-y-0 left-0 z-40 flex w-60' : 'hidden md:flex'
        } shrink-0 border-r border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-950 flex-col transition-all`}
      >
        <div className="h-14 px-3 flex items-center justify-between border-b border-slate-200 dark:border-slate-800">
          {(!collapsed || mobileOpen) && (
            <div className="truncate">
              <div className="text-sm font-bold tracking-tight">TalentIQ v3.0</div>
              <div className="text-[10px] text-slate-500">Recruitment Intelligence</div>
            </div>
          )}
          <button onClick={() => setCollapsed((c) => !c)} className="hidden md:inline-flex p-1.5 rounded-lg hover:bg-slate-100 dark:hover:bg-slate-800 cursor-pointer">
            {collapsed ? <ChevronRight className="h-4 w-4" /> : <ChevronLeft className="h-4 w-4" />}
          </button>
          <button onClick={() => setMobileOpen(false)} className="md:hidden p-1.5 rounded-lg hover:bg-slate-100 dark:hover:bg-slate-800 cursor-pointer" aria-label="Close navigation">
            <X className="h-4 w-4" />
          </button>
        </div>

        <nav className="flex-1 overflow-y-auto py-3 px-2 space-y-0.5">
          {NAV_ITEMS.map((it) => {
            const Icon = it.icon;
            return (
              <button
                key={it.id}
                onClick={() => { setNav(it.id); setMobileOpen(false); }}
                title={collapsed ? it.label : undefined}
                className={`w-full flex items-center gap-2.5 px-2.5 py-2 rounded-lg text-xs font-medium cursor-pointer ${
                  nav === it.id
                    ? 'bg-sky-500/15 text-sky-600 dark:text-sky-400'
                    : 'text-slate-600 dark:text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-900'
                }`}
              >
                <Icon className="h-4 w-4 shrink-0" />
                {(!collapsed || mobileOpen) && <span className="truncate">{it.label}</span>}
              </button>
            );
          })}
        </nav>

        <div className="p-3 border-t border-slate-200 dark:border-slate-800 space-y-2">
          <button onClick={() => setPrivacyMode((p) => !p)} className={`w-full flex items-center justify-center gap-1.5 rounded-lg border py-1.5 text-[11px] cursor-pointer ${privacyMode ? 'border-emerald-500/40 bg-emerald-500/10 text-emerald-500' : 'border-slate-200 dark:border-slate-800'}`}>
            <ShieldCheck className="h-3.5 w-3.5" />
            {(!collapsed || mobileOpen) && <span>PII Mask: {privacyMode ? 'ON' : 'OFF'}</span>}
          </button>
          <button onClick={() => setDark((d) => !d)} className="w-full flex items-center justify-center gap-2 rounded-lg border border-slate-200 dark:border-slate-800 py-1.5 text-xs cursor-pointer">
            {dark ? <Sun className="h-3.5 w-3.5" /> : <Moon className="h-3.5 w-3.5" />}
            {(!collapsed || mobileOpen) && <span>{dark ? 'Light Theme' : 'Dark Theme'}</span>}
          </button>
        </div>
      </aside>

      <div className="flex-1 flex flex-col min-w-0">
        <header className="border-b border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-950 px-3 sm:px-5 py-3 flex items-center justify-between gap-3">
          <div className="flex items-center gap-2 min-w-0">
            <button onClick={() => setMobileOpen(true)} className="md:hidden p-1.5 rounded-lg border border-slate-200 dark:border-slate-800 cursor-pointer" aria-label="Open navigation">
              <Menu className="h-4 w-4" />
            </button>
            <h1 className="text-sm font-semibold truncate">{NAV_ITEMS.find((i) => i.id === nav)?.label}</h1>
          </div>
          <div className="text-[11px] font-mono text-slate-500">
            {candidates.length} Resumes · {jds.length} JDs
          </div>
        </header>

        <main className="flex-1 p-3 sm:p-5 lg:p-6 overflow-y-auto overflow-x-hidden">
          {nav === 'overview' && <OverviewPage analytics={analytics} jds={jds} onSeed={handleSeed} onNavigate={(t) => setNav(t as NavId)} />}
          {nav === 'resumes' && <ResumeIntelligencePage candidates={candidates} privacyMode={privacyMode} onRefresh={refreshAll} onSeed={handleSeed} />}
          {nav === 'jds' && <JdStudioPage jds={jds} onRefresh={refreshAll} />}
          {nav === 'match' && <MatchAnalysisPage jds={jds} privacyMode={privacyMode} />}
          {nav === 'gaps' && <SkillGapPage candidates={candidates} jds={jds} />}
          {nav === 'quality' && <QualityLabPage candidates={candidates} privacyMode={privacyMode} />}
          {nav === 'compare' && <CandidateComparisonPage jds={jds} privacyMode={privacyMode} />}
          {nav === 'analytics' && <RecruitmentAnalyticsPage analytics={analytics} />}
          {nav === 'sql' && <SqlStudioPage />}
          {nav === 'careers' && <CareerExplorerPage candidates={candidates} />}
          {nav === 'reports' && <ReportsAndAiPage candidates={candidates} jds={jds} privacyMode={privacyMode} />}
          {nav === 'settings' && <EvaluationAndPrivacyPage privacyMode={privacyMode} onTogglePrivacy={() => setPrivacyMode((p) => !p)} onRefresh={refreshAll} />}
        </main>
      </div>
    </div>
  );
}
