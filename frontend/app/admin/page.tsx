'use client';

import { useEffect, useState } from 'react';
import { AlertTriangle, CheckCircle2, Database, KeyRound, ServerCog } from 'lucide-react';
import { NavBar } from '@/components/NavBar';
import { RoleGuard } from '@/components/RoleGuard';
import { Loading } from '@/components/Loading';
import { apiFetch } from '@/lib/api';

function AdminContent() {
  const [status, setStatus] = useState<any>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    apiFetch('/api/system/status')
      .then((data) => setStatus(data))
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false));
  }, []);

  return (
    <main className="main-container space-y-8">
      <section className="glass-panel rounded-2xl p-6">
        <p className="text-sm font-semibold uppercase tracking-[0.28em] text-cyan-300">Admin Control Plane</p>
        <h1 className="mt-3 text-3xl font-black text-white sm:text-4xl">System health and environment readiness</h1>
        <p className="mt-3 max-w-3xl text-slate-300">Admin-only diagnostics for Athena AI runtime configuration, local demo mode, and backend integration state.</p>
      </section>

      {loading ? <Loading label="Loading system status..." /> : error ? <section className="card text-red-300">{error}</section> : (
        <>
          <section className="grid gap-4 md:grid-cols-3">
            <div className="metric-tile"><ServerCog className="mb-3 text-cyan-300" /><div className="text-sm text-slate-400">Runtime</div><div className="text-xl font-black text-white">{status?.status}</div></div>
            <div className="metric-tile"><Database className="mb-3 text-violet-300" /><div className="text-sm text-slate-400">Database</div><div className="text-xl font-black text-white">{status?.database_configured ? 'Configured' : 'Demo fallback'}</div></div>
            <div className="metric-tile"><KeyRound className="mb-3 text-emerald-300" /><div className="text-sm text-slate-400">OpenAI</div><div className="text-xl font-black text-white">{status?.openai_configured ? 'Configured' : 'Local fallback'}</div></div>
          </section>

          <section className="card">
            <div className="flex items-center gap-3"><AlertTriangle className="text-amber-300" /><h2 className="text-2xl font-bold text-white">Startup Validation</h2></div>
            <div className="mt-5 space-y-3">
              {status?.warnings?.length ? status.warnings.map((warning: string) => (
                <div key={warning} className="rounded-xl border border-amber-300/20 bg-amber-400/10 px-4 py-3 text-amber-100">{warning}</div>
              )) : <div className="flex items-center gap-2 rounded-xl border border-emerald-300/20 bg-emerald-400/10 px-4 py-3 text-emerald-100"><CheckCircle2 size={18} /> All required integrations are configured.</div>}
            </div>
          </section>
        </>
      )}
    </main>
  );
}

export default function AdminPage() {
  return (
    <div className="app-shell">
      <NavBar />
      <RoleGuard allowed={['ADMIN']}>
        <AdminContent />
      </RoleGuard>
    </div>
  );
}
