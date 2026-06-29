'use client';

import { useEffect, useMemo, useState } from 'react';
import Link from 'next/link';
import { Award, CalendarClock, ClipboardCheck, GraduationCap, PlayCircle, ShieldCheck } from 'lucide-react';
import { NavBar } from '@/components/NavBar';
import { RoleGuard } from '@/components/RoleGuard';
import { apiFetch } from '@/lib/api';
import { Loading } from '@/components/Loading';

function StudentContent() {
  const [exams, setExams] = useState<any[]>([]);
  const [results, setResults] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    Promise.all([apiFetch('/api/students/exams/active'), apiFetch('/api/students/results')])
      .then(([examData, resultData]) => {
        setExams(Array.isArray(examData) ? examData : []);
        setResults(Array.isArray(resultData) ? resultData : []);
        setLoading(false);
      })
      .catch((err) => {
        setError(err.message);
        setLoading(false);
      });
  }, []);

  const average = useMemo(() => {
    if (!results.length) return 0;
    return Math.round(results.reduce((sum, item) => sum + Number(item.percentage || 0), 0) / results.length);
  }, [results]);

  return (
    <main className="main-container space-y-8">
      <section className="glass-panel rounded-2xl p-6">
        <div className="flex flex-wrap items-center justify-between gap-5">
          <div>
            <p className="text-sm font-semibold uppercase tracking-[0.28em] text-cyan-300">Student Examination Console</p>
            <h1 className="mt-3 text-3xl font-black text-white sm:text-4xl">Available exams and internal marks</h1>
            <p className="mt-3 max-w-3xl text-slate-300">Only published exams assigned to students appear here. Faculty tools are hidden and blocked for this role.</p>
          </div>
          <div className="grid grid-cols-3 gap-3 text-center">
            <div className="metric-tile"><div className="text-2xl font-black text-cyan-200">{exams.length}</div><div className="text-xs text-slate-400">Active</div></div>
            <div className="metric-tile"><div className="text-2xl font-black text-violet-200">{results.length}</div><div className="text-xs text-slate-400">Results</div></div>
            <div className="metric-tile"><div className="text-2xl font-black text-emerald-200">{average}%</div><div className="text-xs text-slate-400">Average</div></div>
          </div>
        </div>
      </section>

      {loading ? (
        <Loading label="Loading active exams..." />
      ) : error ? (
        <section className="card"><p className="text-red-400">{error}</p></section>
      ) : (
        <section className="grid gap-6 lg:grid-cols-[1fr_0.85fr]">
          <div className="card">
            <div className="flex items-center gap-3">
              <GraduationCap className="text-cyan-300" />
              <h2 className="text-2xl font-bold text-white">Available Exams</h2>
            </div>
            <div className="mt-6 grid gap-4">
              {exams.length ? exams.map((exam) => (
                <Link key={exam.id} href={`/exams/${exam.id}`} className="rounded-2xl border border-cyan-300/15 bg-slate-950/55 p-5 transition hover:border-cyan-300/55 hover:bg-cyan-400/10">
                  <div className="flex flex-wrap items-center justify-between gap-4">
                    <div>
                      <h3 className="text-xl font-bold text-white">{exam.name}</h3>
                      <div className="mt-3 flex flex-wrap gap-3 text-sm text-slate-300">
                        <span className="inline-flex items-center gap-2"><CalendarClock size={15} /> {exam.duration_minutes} min</span>
                        <span className="inline-flex items-center gap-2"><ClipboardCheck size={15} /> {exam.num_questions} questions</span>
                        <span className="inline-flex items-center gap-2"><ShieldCheck size={15} /> Smart proctoring</span>
                      </div>
                    </div>
                    <span className="neon-button"><PlayCircle size={16} /> Take Exam</span>
                  </div>
                </Link>
              )) : (
                <div className="rounded-2xl border border-slate-700/70 bg-slate-950/45 p-8 text-center text-slate-300">No active exams available right now.</div>
              )}
            </div>
          </div>

          <div className="card">
            <div className="flex items-center gap-3"><Award className="text-violet-300" /><h2 className="text-2xl font-bold text-white">My Results</h2></div>
            <div className="mt-6 space-y-4">
              {results.length ? results.map((result) => (
                <div key={result.result_id || result.id} className="rounded-2xl border border-slate-700/70 bg-slate-950/50 p-4">
                  <div className="flex flex-wrap items-center justify-between gap-3">
                    <h3 className="font-bold text-white">{result.exam_name}</h3>
                    <span className="rounded-full bg-emerald-400/15 px-3 py-1 text-xs text-emerald-200">{result.status}</span>
                  </div>
                  <div className="mt-4 grid grid-cols-2 gap-3 text-sm text-slate-300">
                    <div>Score <span className="block text-lg font-bold text-white">{result.score}/{result.total_score ?? 'N/A'}</span></div>
                    <div>Percentage <span className="block text-lg font-bold text-cyan-200">{result.percentage}%</span></div>
                    <div>Internal Marks <span className="block text-lg font-bold text-violet-200">{result.internal_mark}</span></div>
                    <div>Rank <span className="block text-lg font-bold text-emerald-200">{result.rank ?? 'N/A'}</span></div>
                    <div>Date <span className="block text-sm text-slate-200">{result.created_at ? new Date(result.created_at).toLocaleDateString() : 'N/A'}</span></div>
                    <div className="col-span-2 text-xs text-slate-400">Exam {result.exam_mark ?? 0} + Attendance {result.attendance_mark ?? 0} + Assignment {result.assignment_mark ?? 0}</div>
                  </div>
                </div>
              )) : <p className="text-slate-300">No results yet. Completed exams will appear here automatically.</p>}
            </div>
          </div>
        </section>
      )}
    </main>
  );
}

export default function StudentPage() {
  return (
    <div className="app-shell">
      <NavBar />
      <RoleGuard allowed={['STUDENT']}>
        <StudentContent />
      </RoleGuard>
    </div>
  );
}

