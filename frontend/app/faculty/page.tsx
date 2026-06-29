'use client';

import { useEffect, useMemo, useState } from 'react';
import { Activity, BookOpenCheck, CheckCircle2, FileQuestion, FileUp, Pencil, Radio, RefreshCw, Send, Trash2, WandSparkles } from 'lucide-react';
import { NavBar } from '@/components/NavBar';
import { RoleGuard } from '@/components/RoleGuard';
import { apiFetch, checkBackendHealth } from '@/lib/api';
import { Loading } from '@/components/Loading';

type Question = {
  id: string;
  text: string;
  option_a: string;
  option_b: string;
  option_c: string;
  option_d: string;
  correct_option?: string;
  difficulty?: string;
};

type QuestionBank = {
  exam_id: string;
  exam_name: string;
  subject_name: string;
  created_at?: string;
  published: boolean;
  question_count: number;
  questions: Question[];
};

function FacultyContent() {
  const [banks, setBanks] = useState<QuestionBank[]>([]);
  const [selectedBankId, setSelectedBankId] = useState<string | null>(null);
  const [reports, setReports] = useState<any>(null);
  const [analytics, setAnalytics] = useState<any>(null);
  const [file, setFile] = useState<File | null>(null);
  const [subject, setSubject] = useState('Internal Assessment');
  const [uploading, setUploading] = useState(false);
  const [loading, setLoading] = useState(true);
  const [message, setMessage] = useState<string | null>(null);
  const [examForm, setExamForm] = useState({
    name: '',
    subject_name: 'Internal Assessment',
    easy: 4,
    medium: 4,
    hard: 2,
    duration_minutes: 30,
    marks_per_question: 1,
    internal_weightage: 40,
  });

  const selectedBank = useMemo(() => banks.find((bank) => bank.exam_id === selectedBankId) || banks[0], [banks, selectedBankId]);
  const activeExams = banks.filter((bank) => bank.published);

  async function refreshData() {
    setLoading(true);
    try {
      const [bankData, analyticsData, reportData] = await Promise.all([
        apiFetch('/api/faculty/question-banks'),
        apiFetch('/api/analytics/summary'),
        apiFetch('/api/proctoring/reports'),
      ]);
      setBanks(Array.isArray(bankData) ? bankData : []);
      setAnalytics(analyticsData);
      setReports(reportData);
    } catch (error: any) {
      setMessage(error.message);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    refreshData();
  }, []);

  async function uploadNotes(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!file) {
      setMessage('Select a PDF, DOCX, or TXT document first.');
      return;
    }
    setUploading(true);
    setMessage('Checking backend health...');
    const formData = new FormData();
    formData.append('file', file);
    try {
      await checkBackendHealth();
      setMessage('Uploading notes and generating AI questions...');
      const data = await apiFetch('/api/documents/upload', { method: 'POST', body: formData });
      setMessage(`Generated ${data.question_count || 0} questions from ${file.name}. Exam ${data.published ? 'published' : 'created'} successfully.`);
      setFile(null);
      await refreshData();
    } catch (error: any) {
      setMessage(error.message);
    } finally {
      setUploading(false);
    }
  }

  async function createExam(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const num_questions = Number(examForm.easy) + Number(examForm.medium) + Number(examForm.hard);
    try {
      const data = await apiFetch('/api/exams/', {
        method: 'POST',
        body: JSON.stringify({
          name: examForm.name,
          subject_name: examForm.subject_name,
          duration_minutes: Number(examForm.duration_minutes),
          num_questions,
          marks_per_question: Number(examForm.marks_per_question),
          total_marks: num_questions * Number(examForm.marks_per_question),
          internal_weightage: Number(examForm.internal_weightage),
        }),
      });
      setMessage(`Exam shell created: ${data.exam_id}`);
      setExamForm({ ...examForm, name: '' });
      await refreshData();
    } catch (error: any) {
      setMessage(error.message);
    }
  }

  async function publishExam(examId: string) {
    try {
      await apiFetch(`/api/exams/${examId}/publish`, { method: 'POST' });
      setMessage('Exam published. Students can now see it.');
      await refreshData();
    } catch (error: any) {
      setMessage(error.message);
    }
  }

  async function deleteQuestion(questionId: string) {
    try {
      await apiFetch(`/api/faculty/questions/${questionId}`, { method: 'DELETE' });
      setMessage('Question deleted from bank.');
      await refreshData();
    } catch (error: any) {
      setMessage(error.message);
    }
  }

  async function updateQuestion(question: Question) {
    const nextText = window.prompt('Edit question text', question.text);
    if (!nextText || nextText === question.text) return;
    try {
      await apiFetch(`/api/faculty/questions/${question.id}`, {
        method: 'PUT',
        body: JSON.stringify({ text: nextText }),
      });
      setMessage('Question updated.');
      await refreshData();
    } catch (error: any) {
      setMessage(error.message);
    }
  }

  return (
    <main className="main-container space-y-8">
      <section className="glass-panel rounded-2xl p-6 scanline">
        <div className="flex flex-wrap items-center justify-between gap-5">
          <div>
            <p className="text-sm font-semibold uppercase tracking-[0.28em] text-cyan-300">Faculty Command Center</p>
            <h1 className="mt-3 text-3xl font-black text-white sm:text-4xl">ATHENA AI assessment pipeline</h1>
            <p className="mt-3 max-w-3xl text-slate-300">Upload notes, generate MCQs, publish exams, and monitor integrity from one role-protected workspace.</p>
          </div>
          <div className="grid grid-cols-3 gap-3 text-center">
            <div className="metric-tile"><div className="text-2xl font-black text-cyan-200">{banks.length}</div><div className="text-xs text-slate-400">Banks</div></div>
            <div className="metric-tile"><div className="text-2xl font-black text-violet-200">{activeExams.length}</div><div className="text-xs text-slate-400">Live</div></div>
            <div className="metric-tile"><div className="text-2xl font-black text-rose-200">{reports?.total_violations ?? 0}</div><div className="text-xs text-slate-400">Flags</div></div>
          </div>
        </div>
      </section>

      {message ? <div className="rounded-xl border border-cyan-300/20 bg-cyan-950/30 px-4 py-3 text-sm text-cyan-100">{message}</div> : null}

      <section className="grid gap-6 lg:grid-cols-[1.05fr_0.95fr]">
        <form onSubmit={uploadNotes} className="card">
          <div className="flex items-center gap-3">
            <FileUp className="text-cyan-300" />
            <div>
              <h2 className="text-2xl font-bold text-white">Upload Lecture Notes</h2>
              <p className="text-sm text-slate-400">PDF, DOCX, and TXT are extracted before AI generation.</p>
            </div>
          </div>
          <div className="mt-6 grid gap-4 sm:grid-cols-2">
            <label className="text-sm text-slate-300">Subject selector
              <select value={subject} onChange={(event) => setSubject(event.target.value)} className="field mt-2">
                <option>Internal Assessment</option>
                <option>Web Technology</option>
                <option>Artificial Intelligence</option>
                <option>Database Systems</option>
              </select>
            </label>
            <label className="text-sm text-slate-300">Processing mode
              <div className="field mt-2 flex items-center gap-2 text-cyan-200"><WandSparkles size={16} /> AI MCQ generation</div>
            </label>
          </div>
          <label className="mt-5 flex min-h-40 cursor-pointer flex-col items-center justify-center rounded-2xl border border-dashed border-cyan-300/35 bg-cyan-400/5 px-5 py-8 text-center transition hover:bg-cyan-400/10">
            <FileQuestion className="text-cyan-300" size={34} />
            <span className="mt-3 font-semibold text-white">{file ? file.name : 'Drag and drop notes or choose a file'}</span>
            <span className="mt-1 text-sm text-slate-400">Subject: {subject}</span>
            <input type="file" accept=".pdf,.docx,.txt" className="sr-only" onChange={(event) => setFile(event.target.files?.[0] ?? null)} />
          </label>
          <div className="mt-5 flex items-center justify-between gap-4">
            <div className="h-2 flex-1 overflow-hidden rounded-full bg-slate-800">
              <div className={`h-full rounded-full bg-cyan-300 transition-all ${uploading ? 'w-3/4 animate-pulse' : file ? 'w-1/3' : 'w-0'}`} />
            </div>
            <button className="neon-button" disabled={uploading} type="submit">
              <Send size={16} /> {uploading ? 'Processing...' : 'Upload Notes'}
            </button>
          </div>
        </form>

        <form onSubmit={createExam} className="card">
          <div className="flex items-center gap-3">
            <BookOpenCheck className="text-violet-300" />
            <h2 className="text-2xl font-bold text-white">Publish New Exam</h2>
          </div>
          <div className="mt-6 grid gap-3">
            <input className="field" placeholder="Exam title" value={examForm.name} onChange={(event) => setExamForm({ ...examForm, name: event.target.value })} required />
            <input className="field" placeholder="Subject" value={examForm.subject_name} onChange={(event) => setExamForm({ ...examForm, subject_name: event.target.value })} required />
            <div className="grid gap-3 sm:grid-cols-3">
              <input className="field" type="number" min={0} value={examForm.easy} onChange={(event) => setExamForm({ ...examForm, easy: Number(event.target.value) })} aria-label="Easy questions" />
              <input className="field" type="number" min={0} value={examForm.medium} onChange={(event) => setExamForm({ ...examForm, medium: Number(event.target.value) })} aria-label="Medium questions" />
              <input className="field" type="number" min={0} value={examForm.hard} onChange={(event) => setExamForm({ ...examForm, hard: Number(event.target.value) })} aria-label="Hard questions" />
            </div>
            <div className="grid gap-3 sm:grid-cols-2">
              <input className="field" type="number" min={1} value={examForm.duration_minutes} onChange={(event) => setExamForm({ ...examForm, duration_minutes: Number(event.target.value) })} aria-label="Duration" />
              <input className="field" type="number" min={0} max={100} value={examForm.internal_weightage} onChange={(event) => setExamForm({ ...examForm, internal_weightage: Number(event.target.value) })} aria-label="Internal weightage" />
            </div>
            <button className="neon-button" type="submit"><CheckCircle2 size={16} /> Create Exam Shell</button>
          </div>
        </form>
      </section>

      {loading ? <Loading label="Loading faculty workflow..." /> : (
        <section className="grid gap-6 xl:grid-cols-[0.9fr_1.1fr]">
          <div className="card">
            <div className="flex items-center justify-between gap-3">
              <h2 className="text-2xl font-bold text-white">Generated Question Banks</h2>
              <button onClick={refreshData} className="ghost-button" type="button"><RefreshCw size={16} /> Refresh</button>
            </div>
            <div className="mt-5 space-y-3">
              {banks.length ? banks.map((bank) => (
                <button key={bank.exam_id} onClick={() => setSelectedBankId(bank.exam_id)} className={`w-full rounded-xl border p-4 text-left transition ${selectedBank?.exam_id === bank.exam_id ? 'border-cyan-300/60 bg-cyan-400/10' : 'border-slate-700/70 bg-slate-900/60 hover:border-cyan-300/30'}`}>
                  <div className="flex items-center justify-between gap-3">
                    <div>
                      <div className="font-semibold text-white">{bank.exam_name}</div>
                      <div className="mt-1 text-sm text-slate-400">{bank.subject_name} - {bank.created_at ? new Date(bank.created_at).toLocaleDateString() : 'runtime bank'}</div>
                    </div>
                    <span className="rounded-full bg-slate-800 px-3 py-1 text-xs text-cyan-200">{bank.question_count} MCQs</span>
                  </div>
                </button>
              )) : <p className="text-slate-400">No generated question banks yet. Upload notes to create one.</p>}
            </div>
          </div>

          <div className="card">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <h2 className="text-2xl font-bold text-white">Question Preview</h2>
              {selectedBank ? <button className="neon-button" onClick={() => publishExam(selectedBank.exam_id)} type="button"><Radio size={16} /> {selectedBank.published ? 'Published' : 'Publish Selected'}</button> : null}
            </div>
            <div className="mt-5 max-h-[520px] space-y-4 overflow-auto pr-2">
              {selectedBank?.questions?.length ? selectedBank.questions.map((question, index) => (
                <div key={question.id} className="rounded-xl border border-slate-700/70 bg-slate-950/45 p-4">
                  <div className="flex flex-wrap items-start justify-between gap-3">
                    <div>
                      <div className="text-xs uppercase tracking-[0.2em] text-cyan-300">Question {index + 1} - {question.difficulty || 'Easy'}</div>
                      <p className="mt-2 font-semibold text-white">{question.text}</p>
                    </div>
                    <div className="flex gap-2">
                      <button className="ghost-button px-3 py-2" type="button" onClick={() => updateQuestion(question)} aria-label="Edit question"><Pencil size={15} /></button>
                      <button className="ghost-button px-3 py-2" type="button" onClick={() => deleteQuestion(question.id)} aria-label="Delete question"><Trash2 size={15} /></button>
                    </div>
                  </div>
                  <div className="mt-3 grid gap-2 text-sm text-slate-300 sm:grid-cols-2">
                    <span>A. {question.option_a}</span><span>B. {question.option_b}</span><span>C. {question.option_c}</span><span>D. {question.option_d}</span>
                  </div>
                  <div className="mt-3 text-xs text-emerald-300">Faculty answer key: {question.correct_option || 'A'}</div>
                </div>
              )) : <p className="text-slate-400">Select a generated bank to review questions.</p>}
            </div>
          </div>
        </section>
      )}

      <section className="grid gap-6 lg:grid-cols-2">
        <div className="card">
          <h2 className="text-2xl font-bold text-white">Active Examinations</h2>
          <div className="mt-5 space-y-3">
            {activeExams.length ? activeExams.map((exam) => (
              <div key={exam.exam_id} className="rounded-xl border border-slate-700/70 bg-slate-900/60 p-4">
                <div className="flex items-center justify-between gap-3">
                  <div><div className="font-semibold text-white">{exam.exam_name}</div><div className="text-sm text-slate-400">{exam.question_count} questions - Live monitoring ready</div></div>
                  <span className="rounded-full bg-emerald-400/15 px-3 py-1 text-xs text-emerald-200">Published</span>
                </div>
              </div>
            )) : <p className="text-slate-400">No published exams yet.</p>}
          </div>
        </div>

        <div className="card">
          <div className="flex items-center gap-3"><Activity className="text-rose-300" /><h2 className="text-2xl font-bold text-white">Student Performance & Proctor Logs</h2></div>
          <div className="mt-5 grid gap-3 sm:grid-cols-3">
            <div className="metric-tile"><div className="text-xl font-black text-white">{analytics?.exams?.length ?? 0}</div><div className="text-xs text-slate-400">Exam datasets</div></div>
            <div className="metric-tile"><div className="text-xl font-black text-white">{reports?.exam_integrity_score ?? 100}</div><div className="text-xs text-slate-400">Integrity score</div></div>
            <div className="metric-tile"><div className="text-xl font-black text-white">{reports?.student_risk_level ?? 'Low'}</div><div className="text-xs text-slate-400">Risk level</div></div>
          </div>
          <div className="mt-5 space-y-2 text-sm text-slate-300">
            {(reports?.violations || []).slice(0, 5).map((log: any) => (
              <div key={log.id || `${log.student_id}-${log.timestamp}`} className="flex justify-between rounded-lg bg-slate-950/55 px-3 py-2">
                <span>{log.violation_type}</span><span className="text-rose-200">{log.severity}</span>
              </div>
            ))}
            {!reports?.violations?.length ? <p>No proctoring violations recorded.</p> : null}
          </div>
        </div>
      </section>
    </main>
  );
}

export default function FacultyPage() {
  return (
    <div className="app-shell">
      <NavBar />
      <RoleGuard allowed={['FACULTY_ADMIN']}>
        <FacultyContent />
      </RoleGuard>
    </div>
  );
}
