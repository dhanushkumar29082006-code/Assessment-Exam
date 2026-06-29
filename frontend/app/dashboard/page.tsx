'use client';

import { useEffect, useState } from 'react';
import Link from 'next/link';
import { Loading } from '@/components/Loading';
import { NavBar } from '@/components/NavBar';
import { getCurrentUserRole, getDemoUser, type DemoUser, type UserRole } from '@/lib/api';

const adminItems = [
  ['System Health', '/admin'],
];
const facultyItems = [
  ['Upload Document', '/upload'],
  ['Generate Questions', '/upload'],
  ['Manage Subjects', '/faculty'],
  ['Manage Exams', '/faculty'],
  ['Student Results', '/analytics'],
  ['Internal Marks', '/analytics'],
  ['Analytics Dashboard', '/analytics'],
  ['Proctoring Reports', '/analytics'],
];

const studentItems = [
  ['Available Exams', '/student'],
  ['Take Exam', '/student'],
  ['My Results', '/student'],
  ['Internal Marks', '/student'],
  ['Exam History', '/student'],
];

export default function DashboardPage() {
  const [demoUser, setDemoUser] = useState<DemoUser | null>(null);
  const [role, setRole] = useState<UserRole | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    setDemoUser(getDemoUser());
    getCurrentUserRole().then((nextRole) => {
      setRole(nextRole);
      setLoading(false);
    });
  }, []);

  if (loading) {
    return (
      <div className="app-shell">
        <NavBar />
        <Loading label="Loading dashboard..." />
      </div>
    );
  }

  const items = role === 'ADMIN' ? adminItems : role === 'FACULTY_ADMIN' ? facultyItems : role === 'STUDENT' ? studentItems : [];

  return (
    <div className="app-shell">
      <NavBar />
      <main className="main-container mt-8">
        <section className="card">
          <h1 className="text-3xl font-semibold text-white">Dashboard</h1>
          <p className="mt-3 text-slate-300">{role === 'ADMIN' ? 'System administration workspace.' : role === 'FACULTY_ADMIN' ? 'Faculty administration workspace.' : role === 'STUDENT' ? 'Student assessment workspace.' : 'Sign in to continue.'}</p>
          {role ? (
            <div className="mt-8 space-y-4 rounded-3xl border border-slate-800 bg-slate-950/80 p-6">
              <div className="text-sm text-slate-400">Signed in as</div>
              <div className="text-lg font-medium text-slate-100">{demoUser?.name || role}</div>
              <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
                {items.map(([label, href]) => (
                  <Link key={label} href={href} className="rounded-2xl bg-slate-800 px-5 py-4 text-left text-slate-100 transition hover:bg-slate-700">
                    <div className="font-semibold">{label}</div>
                  </Link>
                ))}
              </div>
            </div>
          ) : (
            <div className="mt-8 rounded-3xl border border-slate-800 bg-slate-950/80 p-6 text-slate-300">
              You are not signed in. <Link href="/login" className="text-cyan-300 underline">Sign in</Link> to continue.
            </div>
          )}
        </section>
      </main>
    </div>
  );
}

