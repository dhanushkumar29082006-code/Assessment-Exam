import Link from 'next/link';
import { NavBar } from '@/components/NavBar';

export default function HomePage() {
  return (
    <div className="app-shell">
      <NavBar />
      <main className="main-container mt-8 space-y-10">
        <section className="card">
          <div className="max-w-3xl">
            <p className="text-sm uppercase tracking-[0.3em] text-cyan-300">AI exam and proctoring platform</p>
            <h1 className="mt-6 text-4xl font-semibold text-white sm:text-5xl">Secure internal assessment with AI-assisted proctoring.</h1>
            <p className="mt-6 leading-8 text-slate-300">
              A ready-to-use dashboard for students, faculty, and administrators with exam delivery, question generation, file uploads, and analytics.
            </p>
            <div className="mt-8 flex flex-wrap gap-4">
              <Link href="/login" className="rounded-xl bg-cyan-500 px-6 py-3 text-sm font-semibold text-slate-950 transition hover:bg-cyan-400">
                Get started
              </Link>
              <Link href="/dashboard" className="rounded-xl border border-slate-700 px-6 py-3 text-sm text-slate-100 transition hover:bg-slate-800">
                View dashboard
              </Link>
            </div>
          </div>
        </section>

        <section className="grid gap-6 lg:grid-cols-3">
          <div className="card">
            <h2 className="text-xl font-semibold text-white">Student exam flows</h2>
            <p className="mt-3 text-slate-300">
              Students can access published exams, start assessments, submit answers, and review proctoring status.
            </p>
          </div>
          <div className="card">
            <h2 className="text-xl font-semibold text-white">Faculty controls</h2>
            <p className="mt-3 text-slate-300">
              Faculty can create exams, deploy questions, upload resources, and monitor internal marks.
            </p>
          </div>
          <div className="card">
            <h2 className="text-xl font-semibold text-white">Analytics & insights</h2>
            <p className="mt-3 text-slate-300">
              Review class performance metrics, question statistics, and flagged proctoring events from a single panel.
            </p>
          </div>
        </section>
      </main>
    </div>
  );
}
