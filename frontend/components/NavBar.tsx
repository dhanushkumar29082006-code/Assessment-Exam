'use client';

import Link from 'next/link';
import { useState, useEffect } from 'react';
import { BrainCircuit, BarChart3, ClipboardList, FileUp, GraduationCap, LogOut, ShieldCheck, UserRoundCheck, Settings } from 'lucide-react';
import { supabase } from '@/lib/supabaseClient';
import { clearDemoSession, getCurrentUserRole, getDemoUser, type DemoUser, type UserRole } from '@/lib/api';
import { useRouter } from 'next/navigation';

const adminLinks = [
  { href: '/admin', label: 'System', icon: Settings },
];

const facultyLinks = [
  { href: '/dashboard', label: 'Dashboard', icon: BrainCircuit },
  { href: '/faculty', label: 'Question Banks', icon: ClipboardList },
  { href: '/upload', label: 'Upload Notes', icon: FileUp },
  { href: '/analytics', label: 'Analytics', icon: BarChart3 },
];

const studentLinks = [
  { href: '/dashboard', label: 'Dashboard', icon: BrainCircuit },
  { href: '/student', label: 'Available Exams', icon: GraduationCap },
];

export function NavBar() {
  const router = useRouter();
  const [session, setSession] = useState<any>(null);
  const [demoUser, setDemoUser] = useState<DemoUser | null>(null);
  const [role, setRole] = useState<UserRole | null>(null);

  useEffect(() => {
    const syncSession = async () => {
      const demo = getDemoUser();
      setDemoUser(demo);
      setRole(await getCurrentUserRole());
      if (supabase) {
        const { data } = await supabase.auth.getSession();
        setSession(data.session);
      }
    };
    syncSession();
    window.addEventListener('demo-session-change', syncSession);
    return () => window.removeEventListener('demo-session-change', syncSession);
  }, []);

  async function signOut() {
    clearDemoSession();
    if (supabase) await supabase.auth.signOut();
    setSession(null);
    setDemoUser(null);
    setRole(null);
    router.push('/login');
  }

  const links = role === 'ADMIN' ? adminLinks : role === 'FACULTY_ADMIN' ? facultyLinks : role === 'STUDENT' ? studentLinks : [];
  const RoleIcon = role === 'ADMIN' ? Settings : role === 'FACULTY_ADMIN' ? ShieldCheck : UserRoundCheck;

  return (
    <header className="sticky top-0 z-40 border-b border-cyan-400/10 bg-slate-950/78 backdrop-blur-xl">
      <div className="main-container flex flex-wrap items-center justify-between gap-4 py-2">
        <Link href="/" className="flex items-center gap-3 text-slate-100">
          <span className="grid h-10 w-10 place-items-center rounded-xl bg-cyan-400/12 text-cyan-300 ring-1 ring-cyan-300/25"><BrainCircuit size={22} /></span>
          <span><span className="block text-lg font-black tracking-wide text-white">ATHENA AI</span><span className="block text-xs text-cyan-200/70">Assessment Intelligence</span></span>
        </Link>
        <nav className="flex flex-wrap items-center gap-2 text-sm text-slate-300">
          {links.map((link) => {
            const Icon = link.icon;
            return <Link key={link.href} href={link.href} className="inline-flex items-center gap-2 rounded-xl px-3 py-2 transition hover:bg-cyan-400/10 hover:text-white"><Icon size={16} />{link.label}</Link>;
          })}
        </nav>
        {session || demoUser ? (
          <div className="flex items-center gap-3">
            <div className="hidden items-center gap-2 rounded-full border border-slate-700/70 bg-slate-900/70 px-3 py-1.5 text-xs text-slate-300 sm:flex"><RoleIcon size={14} className="text-cyan-300" /><span>{demoUser?.name || session?.user?.email}</span></div>
            <button onClick={signOut} className="ghost-button" aria-label="Sign out"><LogOut size={16} />Sign out</button>
          </div>
        ) : <Link href="/login" className="ghost-button">Sign in</Link>}
      </div>
    </header>
  );
}
