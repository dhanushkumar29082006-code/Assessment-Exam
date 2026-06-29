'use client';

import { useEffect, useState } from 'react';
import { NavBar } from '@/components/NavBar';
import { RoleGuard } from '@/components/RoleGuard';
import { apiFetch } from '@/lib/api';
import { Loading } from '@/components/Loading';

function AnalyticsContent() {
  const [data, setData] = useState<any>(null);
  const [reports, setReports] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    Promise.all([apiFetch('/api/analytics/summary'), apiFetch('/api/proctoring/reports')])
      .then(([summary, proctoring]) => {
        setData(summary);
        setReports(proctoring);
        setLoading(false);
      })
      .catch((err) => {
        setError(err.message);
        setLoading(false);
      });
  }, []);

  return (
    <main className="main-container mt-8 space-y-8">
      <section className="card">
        <h1 className="text-3xl font-semibold text-white">Analytics</h1>
        <p className="mt-3 text-slate-300">Exam performance summary and proctoring reports.</p>
        {loading ? (
          <Loading label="Loading analytics..." />
        ) : error ? (
          <p className="mt-6 text-red-400">{error}</p>
        ) : (
          <>
            <div className="mt-8 grid gap-4 sm:grid-cols-3">
              <div className="rounded-xl border border-slate-800 bg-slate-900 p-4 text-slate-300">Total Violations: <span className="text-white">{reports?.total_violations ?? 0}</span></div>
              <div className="rounded-xl border border-slate-800 bg-slate-900 p-4 text-slate-300">Student Risk Level: <span className="text-white">{reports?.student_risk_level ?? 'Low'}</span></div>
              <div className="rounded-xl border border-slate-800 bg-slate-900 p-4 text-slate-300">Exam Integrity Score: <span className="text-white">{reports?.exam_integrity_score ?? 100}</span></div>
            </div>
            <div className="mt-8 grid gap-4">
              {data?.exams?.length ? (
                data.exams.map((exam: any) => (
                  <div key={exam.exam_id} className="card border-slate-700 bg-slate-900/90">
                    <h2 className="text-xl font-semibold text-white">{exam.exam_name}</h2>
                    <div className="mt-3 grid gap-2 text-slate-300 sm:grid-cols-2">
                      <div>Max score: {exam.max_score ?? 'N/A'}</div>
                      <div>Min score: {exam.min_score ?? 'N/A'}</div>
                      <div>Average score: {exam.avg_score ?? 'N/A'}</div>
                      <div>Violations: {exam.violation_count}</div><div>Pass percentage: {exam.pass_percentage ?? 'N/A'}%</div><div>Internal mark avg: {exam.internal_mark_average ?? 'N/A'}</div>
                    </div>
                  </div>
                ))
              ) : (
                <p className="mt-6 text-slate-300">No analytics data is available yet.</p>
              )}
            </div>
          </>
        )}
      </section>
    </main>
  );
}

export default function AnalyticsPage() {
  return (
    <div className="app-shell">
      <NavBar />
      <RoleGuard allowed={['FACULTY_ADMIN']}>
        <AnalyticsContent />
      </RoleGuard>
    </div>
  );
}

