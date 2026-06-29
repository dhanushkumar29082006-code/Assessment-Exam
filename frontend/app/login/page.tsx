'use client';

import { useState } from 'react';
import { useRouter } from 'next/navigation';
import { NavBar } from '@/components/NavBar';
import { apiFetch, checkBackendHealth, saveDemoSession, type DemoUser } from '@/lib/api';

type LoginRole = 'STUDENT' | 'FACULTY' | 'ADMIN';

const studentOptions = Array.from({ length: 41 }, (_, index) => {
  const number = index + 1;
  return {
    number,
    username: `student${String(number).padStart(2, '0')}`,
    label: `Student ${String(number).padStart(2, '0')}`,
  };
});

export default function LoginPage() {
  const router = useRouter();
  const [role, setRole] = useState<LoginRole>('STUDENT');
  const [studentUsername, setStudentUsername] = useState('student01');
  const [facultyUsername, setFacultyUsername] = useState('faculty');
  const [adminUsername, setAdminUsername] = useState('admin');
  const [password, setPassword] = useState('student123');
  const [message, setMessage] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  function switchRole(nextRole: LoginRole) {
    setRole(nextRole);
    setPassword(nextRole === 'STUDENT' ? 'student123' : nextRole === 'FACULTY' ? 'faculty123' : 'admin123');
    setMessage(null);
  }

  async function handleSignIn(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setLoading(true);
    setMessage(null);

    const username = role === 'STUDENT' ? studentUsername : role === 'FACULTY' ? facultyUsername : adminUsername;

    try {
      await checkBackendHealth();
      const data = (await apiFetch('/api/auth/login', {
        method: 'POST',
        body: JSON.stringify({ role, username, password }),
      })) as { access_token: string; user: DemoUser };
      saveDemoSession(data.access_token, data.user);
      router.push(data.user.role === 'ADMIN' ? '/admin' : data.user.role === 'FACULTY_ADMIN' ? '/faculty' : '/student');
    } catch (error: any) {
      setMessage(error.message);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="app-shell">
      <NavBar />
      <main className="main-container mt-8">
        <section className="card mx-auto max-w-2xl">
          <h1 className="text-3xl font-semibold text-white">Sign in</h1>
          <p className="mt-3 text-slate-300">Choose the portal for your exam account.</p>

          <div className="mt-8 grid grid-cols-3 gap-3 rounded-2xl bg-slate-950/80 p-2">
            {(['STUDENT', 'FACULTY', 'ADMIN'] as const).map((item) => (
              <button
                key={item}
                type="button"
                onClick={() => switchRole(item)}
                className={`rounded-xl px-4 py-3 text-sm font-semibold transition ${role === item ? 'bg-cyan-500 text-slate-950' : 'text-slate-300 hover:bg-slate-800'}`}
              >
                {item === 'STUDENT' ? 'Student' : item === 'FACULTY' ? 'Faculty' : 'Admin'}
              </button>
            ))}
          </div>

          <form className="mt-8 space-y-5" onSubmit={handleSignIn}>
            {role === 'STUDENT' ? (
              <label className="block text-sm text-slate-200">
                Student account
                <select value={studentUsername} onChange={(event) => setStudentUsername(event.target.value)} className="field mt-2">
                  {studentOptions.map((student) => (
                    <option key={student.username} value={student.username}>{student.label} ({student.username})</option>
                  ))}
                </select>
              </label>
            ) : role === 'FACULTY' ? (
              <label className="block text-sm text-slate-200">
                Faculty username
                <input type="text" value={facultyUsername} onChange={(event) => setFacultyUsername(event.target.value)} className="field mt-2" required />
              </label>
            ) : (
              <label className="block text-sm text-slate-200">
                Admin username
                <input type="text" value={adminUsername} onChange={(event) => setAdminUsername(event.target.value)} className="field mt-2" required />
              </label>
            )}

            <label className="block text-sm text-slate-200">
              Password
              <input type="password" value={password} onChange={(event) => setPassword(event.target.value)} className="field mt-2" required />
            </label>

            <button type="submit" disabled={loading} className="neon-button w-full">
              {loading ? 'Signing in...' : `Sign in as ${role === 'STUDENT' ? 'student' : role === 'FACULTY' ? 'faculty' : 'admin'}`}
            </button>
          </form>

          {message ? <p className="mt-4 text-sm text-red-300">{message}</p> : null}

          <div className="mt-6 rounded-xl border border-slate-800 bg-slate-950/70 p-4 text-sm text-slate-400">
            Student password: <span className="text-slate-200">student123</span><br />
            Faculty login: <span className="text-slate-200">faculty</span> / <span className="text-slate-200">faculty123</span><br />
            Admin login: <span className="text-slate-200">admin</span> / <span className="text-slate-200">admin123</span>
          </div>
        </section>
      </main>
    </div>
  );
}
