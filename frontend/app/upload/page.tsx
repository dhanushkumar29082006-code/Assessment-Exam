'use client';

import { useState } from 'react';
import { NavBar } from '@/components/NavBar';
import { RoleGuard } from '@/components/RoleGuard';
import { apiFetch, checkBackendHealth } from '@/lib/api';

type UploadResponse = {
  uploaded: boolean;
  path: string;
  document_id: string | null;
  exam_id?: string | null;
  question_count?: number;
  metadata_saved?: boolean;
  metadata_error?: string | null;
};

function UploadContent() {
  const [file, setFile] = useState<File | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  async function handleSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!file) {
      setMessage('Please select a document to upload.');
      return;
    }

    setLoading(true);
    setMessage(null);

    const formData = new FormData();
    formData.append('file', file);

    try {
      await checkBackendHealth();
      const data = (await apiFetch('/api/documents/upload', {
        method: 'POST',
        body: formData,
      })) as UploadResponse;

      const base = data.exam_id
        ? `Document uploaded. Generated ${data.question_count || 0} questions and published exam ${data.exam_id}.`
        : 'Document uploaded successfully.';
      setMessage(data.metadata_saved === false && data.metadata_error ? `${base} ${data.metadata_error}` : base);
      setFile(null);
    } catch (err: any) {
      setMessage(err.message);
    } finally {
      setLoading(false);
    }
  }

  return (
    <main className="main-container mt-8">
      <section className="card max-w-2xl mx-auto">
        <h1 className="text-3xl font-semibold text-white">Upload document</h1>
        <p className="mt-3 text-slate-300">Upload exam resources and reference materials for AI-assisted processing.</p>
        <form className="mt-8 space-y-5" onSubmit={handleSubmit}>
          <label className="block text-sm text-slate-200">
            Select file
            <input
              type="file"
              accept=".pdf,.docx,.txt"
              onChange={(event) => setFile(event.target.files?.[0] ?? null)}
              className="mt-2 w-full rounded-xl border border-slate-700 bg-slate-900 px-4 py-3 text-slate-100"
            />
          </label>
          <button
            type="submit"
            disabled={loading}
            className="inline-flex items-center justify-center rounded-xl bg-cyan-500 px-5 py-3 text-sm font-semibold text-slate-950 transition hover:bg-cyan-400 disabled:opacity-60"
          >
            {loading ? 'Uploading and generating...' : 'Upload document'}
          </button>
        </form>
        {message ? <p className="mt-4 text-slate-300">{message}</p> : null}
      </section>
    </main>
  );
}

export default function UploadPage() {
  return (
    <div className="app-shell">
      <NavBar />
      <RoleGuard allowed={['FACULTY_ADMIN']}>
        <UploadContent />
      </RoleGuard>
    </div>
  );
}
