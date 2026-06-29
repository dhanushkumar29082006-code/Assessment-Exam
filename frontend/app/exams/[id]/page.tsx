'use client';

import { useEffect, useMemo, useRef, useState } from 'react';
import { useParams, useRouter } from 'next/navigation';
import { NavBar } from '@/components/NavBar';
import { RoleGuard } from '@/components/RoleGuard';
import { apiFetch } from '@/lib/api';
import { Loading } from '@/components/Loading';
import { Camera, ShieldAlert, TimerReset } from 'lucide-react';

type StudentQuestion = {
  question_id: string;
  question_text: string;
  option_a: string;
  option_b: string;
  option_c: string;
  option_d: string;
};

type Violation = {
  type: string;
  severity: string;
  time: string;
};

function ExamContent() {
  const params = useParams();
  const router = useRouter();
  const examId = String(params.id || '');
  const [exam, setExam] = useState<any>(null);
  const [questions, setQuestions] = useState<StudentQuestion[]>([]);
  const [attemptId, setAttemptId] = useState<string | null>(null);
  const [answers, setAnswers] = useState<Record<string, string>>({});
  const [current, setCurrent] = useState(0);
  const [secondsLeft, setSecondsLeft] = useState(0);
  const [violations, setViolations] = useState<Violation[]>([]);
  const [result, setResult] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [cameraStatus, setCameraStatus] = useState('Camera not started');
  const videoRef = useRef<HTMLVideoElement | null>(null);
  const submittedRef = useRef(false);
  const lastDevtoolsLog = useRef(0);
  const lastLookingAwayLog = useRef(0);
  const hadFaceRef = useRef(false);
  const fullscreenWasActiveRef = useRef(false);
  const mobileLogged = useRef(false);

  const currentQuestion = questions[current];
  const answeredCount = useMemo(() => Object.keys(answers).length, [answers]);

  async function logViolation(type: string, severity = 'medium', metadata: Record<string, any> = {}, confidenceScore = 1) {
    if (!examId || submittedRef.current) return;
    const item = { type, severity, time: new Date().toLocaleTimeString() };
    setViolations((prev) => [...prev, item]);
    try {
      await apiFetch('/api/proctoring/log', {
        method: 'POST',
        body: JSON.stringify({ exam_id: examId, attempt_id: attemptId, violation_type: type, severity, confidence_score: confidenceScore, metadata }),
      });
    } catch (err) {
      console.error('Proctoring log failed', err);
    }
  }

  useEffect(() => {
    if (!examId) return;
    Promise.all([
      apiFetch(`/api/exams/${examId}`),
      apiFetch(`/api/students/exams/${examId}/start`, { method: 'POST' }),
    ])
      .then(([examData, attemptData]) => {
        setExam(examData);
        setQuestions(examData.questions || []);
        setAttemptId(attemptData.attempt_id);
        setSecondsLeft(Math.max(Number(examData.duration_minutes || 30) * 60, 60));
        setLoading(false);
      })
      .catch((err) => {
        setError(err.message);
        setLoading(false);
      });
  }, [examId]);

  useEffect(() => {
    if (!secondsLeft || submittedRef.current || result) return;
    const timer = window.setInterval(() => {
      setSecondsLeft((value) => {
        if (value <= 1) {
          window.clearInterval(timer);
          submitExam();
          return 0;
        }
        return value - 1;
      });
    }, 1000);
    return () => window.clearInterval(timer);
  }, [secondsLeft, result]);

  useEffect(() => {
    const onVisibility = () => {
      if (document.hidden) logViolation('Tab Switch', 'high', { visibilityState: document.visibilityState }, 0.95);
    };
    const onBlur = () => logViolation('Window Blur', 'medium', { focused: document.hasFocus() }, 0.85);
    const onCopyPaste = (event: Event) => {
      event.preventDefault();
      logViolation(event.type === 'copy' ? 'Copy Attempt' : 'Paste Attempt', 'high', { event: event.type }, 0.95);
    };
    const onContext = (event: MouseEvent) => {
      event.preventDefault();
      logViolation('Right Click Attempt', 'medium', { button: event.button }, 0.9);
    };
    const onFullscreen = () => {
      if (!document.fullscreenElement) logViolation('Full Screen Exit', 'high', { fullscreen: false }, 0.95);
    };
    if (!mobileLogged.current && (navigator.maxTouchPoints > 1 || /Android|iPhone|iPad|iPod/i.test(navigator.userAgent))) {
      mobileLogged.current = true;
      logViolation('Mobile Phone Detection', 'high', { userAgent: navigator.userAgent, maxTouchPoints: navigator.maxTouchPoints, source: 'device-heuristic' }, 0.7);
    }
    const devtoolsTimer = window.setInterval(() => {
      const widthGap = window.outerWidth - window.innerWidth;
      const heightGap = window.outerHeight - window.innerHeight;
      if ((widthGap > 180 || heightGap > 180) && Date.now() - lastDevtoolsLog.current > 10000) {
        lastDevtoolsLog.current = Date.now();
        logViolation('Developer Tools Open', 'high', { widthGap, heightGap }, 0.8);
      }
      if (!document.hasFocus()) {
        logViolation('Screen Focus Loss', 'medium', { focused: false }, 0.8);
      }
      if (window.outerWidth <= 160 || window.outerHeight <= 160) {
        logViolation('Browser Minimize', 'high', { outerWidth: window.outerWidth, outerHeight: window.outerHeight }, 0.85);
      }
      if (fullscreenWasActiveRef.current && !document.fullscreenElement) {
        logViolation('Fullscreen Exit', 'high', { fullscreen: false, continuous: true }, 0.9);
      }
    }, 5000);

    document.addEventListener('visibilitychange', onVisibility);
    window.addEventListener('blur', onBlur);
    document.addEventListener('copy', onCopyPaste);
    document.addEventListener('paste', onCopyPaste);
    document.addEventListener('contextmenu', onContext);
    document.addEventListener('fullscreenchange', onFullscreen);

    return () => {
      window.clearInterval(devtoolsTimer);
      document.removeEventListener('visibilitychange', onVisibility);
      window.removeEventListener('blur', onBlur);
      document.removeEventListener('copy', onCopyPaste);
      document.removeEventListener('paste', onCopyPaste);
      document.removeEventListener('contextmenu', onContext);
      document.removeEventListener('fullscreenchange', onFullscreen);
    };
  }, [attemptId, examId]);

  useEffect(() => {
    let stream: MediaStream | null = null;
    let interval: number | null = null;

    async function startFaceMonitoring() {
      const FaceDetectorClass = (window as any).FaceDetector;
      if (!navigator.mediaDevices?.getUserMedia) {
        setCameraStatus('Camera API unavailable in this browser');
        return;
      }
      try {
        setCameraStatus('Requesting camera permission...');
        stream = await navigator.mediaDevices.getUserMedia({ video: { facingMode: 'user' }, audio: false });
        const video = videoRef.current;
        if (video) {
          video.srcObject = stream;
          video.muted = true;
          await video.play();
        }
        setCameraStatus(FaceDetectorClass ? 'Camera active - face tracking online' : 'Camera active - browser FaceDetector unavailable');
        if (!FaceDetectorClass || !video) return;
        const detector = new FaceDetectorClass({ fastMode: true });
        interval = window.setInterval(async () => {
          if (!video || submittedRef.current) return;
          try {
            const faces = await detector.detect(video);
            if (faces.length === 0) {
              logViolation(hadFaceRef.current ? 'Face Disappearance' : 'No Face Detected', 'high', { faces: 0 }, 0.92);
              return;
            }
            hadFaceRef.current = true;
            if (faces.length > 1) logViolation('Multiple Face Detection', 'high', { faces: faces.length }, 0.96);
            if (faces.length === 1 && Date.now() - lastLookingAwayLog.current > 7000) {
              const box = faces[0].boundingBox;
              const centerX = box.x + box.width / 2;
              const centerY = box.y + box.height / 2;
              let violationType = '';
              if (centerX < video.videoWidth * 0.25) violationType = 'Looking Left';
              if (centerX > video.videoWidth * 0.75) violationType = 'Looking Right';
              if (centerY > video.videoHeight * 0.85) violationType = 'Looking Down';
              if (centerY < video.videoHeight * 0.2) violationType = 'Looking Away';
              if (violationType) {
                lastLookingAwayLog.current = Date.now();
                logViolation(violationType, 'medium', { centerX, centerY, videoWidth: video.videoWidth, videoHeight: video.videoHeight }, 0.72);
              }
            }
          } catch {
            // Browser detection may fail per frame; keep other proctoring signals active.
          }
        }, 8000);
      } catch (err: any) {
        setCameraStatus(err?.name === 'NotAllowedError' ? 'Camera permission denied' : 'Camera unavailable');
        logViolation('No Face Detected', 'medium', { reason: 'camera_unavailable', error: err?.name || 'unknown' }, 0.7);
      }
    }

    startFaceMonitoring();
    return () => {
      if (interval) window.clearInterval(interval);
      stream?.getTracks().forEach((track) => track.stop());
    };
  }, [attemptId, examId]);

  async function selectAnswer(questionId: string, option: string) {
    if (!attemptId) return;
    setAnswers((prev) => ({ ...prev, [questionId]: option }));
    try {
      await apiFetch(`/api/students/exams/${examId}/answers`, {
        method: 'POST',
        body: JSON.stringify({ attempt_id: attemptId, question_id: questionId, selected_option: option }),
      });
    } catch (err: any) {
      setError(err.message);
    }
  }

  async function submitExam() {
    if (!attemptId || submittedRef.current) return;
    submittedRef.current = true;
    setSubmitting(true);
    try {
      const data = await apiFetch(`/api/students/exams/${examId}/submit`, {
        method: 'POST',
        body: JSON.stringify({ attempt_id: attemptId }),
      });
      setResult(data);
    } catch (err: any) {
      submittedRef.current = false;
      setError(err.message);
    } finally {
      setSubmitting(false);
    }
  }

  const minutes = Math.floor(secondsLeft / 60);
  const seconds = String(secondsLeft % 60).padStart(2, '0');

  if (loading) return <Loading label="Loading exam..." />;
  if (error) return <main className="main-container mt-8"><section className="card"><p className="text-red-400">{error}</p></section></main>;

  if (result) {
    return (
      <main className="main-container mt-8">
        <section className="card max-w-3xl mx-auto">
          <h1 className="text-3xl font-semibold text-white">Exam submitted</h1>
          <div className="mt-6 grid gap-4 text-slate-300 sm:grid-cols-2">
            <div>Score: {result.score}</div>
            <div>Percentage: {result.percentage}%</div>
            <div>Correct: {result.correct}</div>
            <div>Wrong: {result.wrong}</div>
            <div>Internal Marks: {result.internal_mark}</div>
            <div>Rank: {result.rank ?? 'N/A'}</div>
            <div>Exam Marks: {result.exam_mark ?? 0}</div>
            <div>Attendance: {result.attendance_mark ?? 0}</div>
            <div>Assignment: {result.assignment_mark ?? 0}</div>
            <div>Warnings: {violations.length}</div>
          </div>
          <button onClick={() => router.push('/student')} className="mt-6 rounded-xl bg-cyan-500 px-5 py-3 text-sm font-semibold text-slate-950">Back to exams</button>
        </section>
      </main>
    );
  }

  return (
    <main className="main-container mt-8">
      <section className="grid gap-6 lg:grid-cols-[1fr_280px]">
        <div className="card">
          <div className="flex flex-wrap items-center justify-between gap-4">
            <div>
              <h1 className="text-3xl font-semibold text-white">{exam?.name}</h1>
              <p className="mt-2 text-slate-300">Question {current + 1} of {questions.length}</p>
            </div>
            <div className="rounded-xl border border-slate-700 px-4 py-2 text-cyan-300">{minutes}:{seconds}</div>
          </div>

          {currentQuestion ? (
            <div className="mt-8">
              <h2 className="text-xl font-semibold text-white">Question {current + 1}</h2>
              <p className="mt-3 text-lg text-slate-100">{currentQuestion.question_text}</p>
              <div className="mt-6 space-y-3">
                {(['A', 'B', 'C', 'D'] as const).map((option) => {
                  const label = currentQuestion[`option_${option.toLowerCase()}` as keyof StudentQuestion] as string;
                  return (
                    <label key={option} className="flex cursor-pointer items-center gap-3 rounded-xl border border-slate-700 bg-slate-900 px-4 py-3 text-slate-100 transition hover:border-cyan-500">
                      <input type="radio" name={currentQuestion.question_id} checked={answers[currentQuestion.question_id] === option} onChange={() => selectAnswer(currentQuestion.question_id, option)} />
                      <span>{option}. {label}</span>
                    </label>
                  );
                })}
              </div>
              <div className="mt-8 flex flex-wrap justify-between gap-3">
                <button disabled={current === 0} onClick={() => setCurrent((value) => Math.max(value - 1, 0))} className="rounded-xl bg-slate-800 px-5 py-3 text-sm text-slate-100 disabled:opacity-40">Previous</button>
                <button disabled={current >= questions.length - 1} onClick={() => setCurrent((value) => Math.min(value + 1, questions.length - 1))} className="rounded-xl bg-slate-800 px-5 py-3 text-sm text-slate-100 disabled:opacity-40">Next</button>
                <button disabled={submitting} onClick={submitExam} className="rounded-xl bg-cyan-500 px-5 py-3 text-sm font-semibold text-slate-950 disabled:opacity-60">{submitting ? 'Submitting...' : 'Submit Exam'}</button>
              </div>
            </div>
          ) : (
            <p className="mt-8 text-slate-300">No questions are available for this exam.</p>
          )}
        </div>

        <aside className="card space-y-5">
          <div className="rounded-xl border border-cyan-300/20 bg-slate-950/70 p-3">
            <div className="mb-3 flex items-center gap-2 text-sm font-semibold text-cyan-200"><Camera size={16} /> Live Camera</div>
            <video ref={videoRef} className="aspect-video w-full rounded-lg bg-slate-950 object-cover ring-1 ring-slate-700" playsInline muted />
            <div className="mt-2 text-xs text-slate-400">{cameraStatus}</div>
          </div>
          <h2 className="flex items-center gap-2 text-lg font-semibold text-white"><TimerReset size={18} /> Navigation</h2>
          <div className="mt-4 grid grid-cols-5 gap-2">
            {questions.map((question, index) => (
              <button key={question.question_id} onClick={() => setCurrent(index)} className={`rounded-lg px-3 py-2 text-sm ${index === current ? 'bg-cyan-500 text-slate-950' : answers[question.question_id] ? 'bg-slate-700 text-white' : 'bg-slate-900 text-slate-300'}`}>
                {index + 1}
              </button>
            ))}
          </div>
          <div className="mt-6 text-sm text-slate-300">Answered: {answeredCount}/{questions.length}</div>
          <div className="mt-6 rounded-xl border border-slate-800 bg-slate-950 p-4">
            <div className="flex items-center gap-2 font-semibold text-white"><ShieldAlert size={16} /> Warnings: {violations.length}</div>
            <div className="mt-3 space-y-2 text-sm text-slate-300">
              {violations.slice(-5).map((violation, index) => (
                <div key={`${violation.time}-${index}`}>{violation.type} - {violation.time}</div>
              ))}
              {!violations.length ? <div>No violations logged.</div> : null}
            </div>
          </div>
        </aside>
      </section>
    </main>
  );
}

export default function ExamDetailPage() {
  return (
    <div className="app-shell">
      <NavBar />
      <RoleGuard allowed={['STUDENT']}>
        <ExamContent />
      </RoleGuard>
    </div>
  );
}






