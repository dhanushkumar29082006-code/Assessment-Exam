-- Supabase schema for AI Internal Assessment & Smart Proctoring
-- Includes table definitions, constraints, indexes, and Row Level Security policies.
-- Requires Supabase-managed PostgreSQL because it uses auth.uid(), auth.role(), and pgcrypto.
CREATE EXTENSION IF NOT EXISTS "pgcrypto";

CREATE TABLE profiles (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  supabase_id text UNIQUE NOT NULL,
  email text UNIQUE NOT NULL,
  full_name text,
  role text NOT NULL CHECK (role IN ('ADMIN', 'FACULTY_ADMIN', 'STUDENT')),
  created_at timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX ON profiles (supabase_id);
CREATE INDEX ON profiles (email);

CREATE TABLE faculty (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  profile_id uuid NOT NULL REFERENCES profiles(id) ON DELETE CASCADE,
  employee_id text,
  created_at timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX ON faculty (profile_id);

CREATE TABLE students (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  profile_id uuid NOT NULL REFERENCES profiles(id) ON DELETE CASCADE,
  roll_number text,
  enrollment text,
  department text,
  created_at timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX ON students (profile_id);
CREATE INDEX ON students (roll_number);

CREATE TABLE subjects (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  name text NOT NULL,
  code text,
  faculty_id uuid NOT NULL REFERENCES faculty(id) ON DELETE CASCADE,
  created_at timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX ON subjects (faculty_id);
CREATE INDEX ON subjects (code);

CREATE TABLE documents (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  filename text NOT NULL,
  supabase_path text NOT NULL,
  uploaded_by uuid NOT NULL REFERENCES profiles(id) ON DELETE CASCADE,
  content text,
  content_summary text,
  created_at timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX ON documents (uploaded_by);
CREATE INDEX ON documents (filename);

CREATE TABLE exams (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  name text NOT NULL,
  subject_id uuid NOT NULL REFERENCES subjects(id) ON DELETE CASCADE,
  faculty_id uuid NOT NULL REFERENCES faculty(id) ON DELETE CASCADE,
  duration_minutes int NOT NULL CHECK (duration_minutes >= 0),
  num_questions int NOT NULL CHECK (num_questions >= 0),
  marks_per_question numeric NOT NULL CHECK (marks_per_question >= 0),
  total_marks numeric NOT NULL CHECK (total_marks >= 0),
  internal_weightage numeric NOT NULL CHECK (internal_weightage >= 0 AND internal_weightage <= 100),
  published boolean NOT NULL DEFAULT false,
  created_at timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX ON exams (subject_id);
CREATE INDEX ON exams (faculty_id);
CREATE INDEX ON exams (published);

CREATE TABLE questions (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  exam_id uuid NOT NULL REFERENCES exams(id) ON DELETE CASCADE,
  text text NOT NULL,
  option_a text NOT NULL,
  option_b text NOT NULL,
  option_c text NOT NULL,
  option_d text NOT NULL,
  correct_option text NOT NULL CHECK (correct_option IN ('A','B','C','D')),
  difficulty text NOT NULL CHECK (difficulty IN ('Easy','Intermediate','Hard')),
  question_type text NOT NULL CHECK (question_type IN ('Theory','Programming','Analytical')),
  created_at timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX ON questions (exam_id);
CREATE INDEX ON questions (difficulty);
CREATE INDEX ON questions (question_type);

CREATE TABLE exam_attempts (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  exam_id uuid NOT NULL REFERENCES exams(id) ON DELETE CASCADE,
  student_id uuid NOT NULL REFERENCES students(id) ON DELETE CASCADE,
  started_at timestamptz NOT NULL DEFAULT now(),
  submitted_at timestamptz,
  score numeric NOT NULL DEFAULT 0
);

CREATE INDEX ON exam_attempts (exam_id);
CREATE INDEX ON exam_attempts (student_id);
CREATE INDEX ON exam_attempts (submitted_at);

CREATE TABLE student_answers (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  attempt_id uuid NOT NULL REFERENCES exam_attempts(id) ON DELETE CASCADE,
  question_id uuid NOT NULL REFERENCES questions(id) ON DELETE CASCADE,
  selected_option text NOT NULL CHECK (selected_option IN ('A','B','C','D')),
  is_correct boolean,
  created_at timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX ON student_answers (attempt_id);
CREATE INDEX ON student_answers (question_id);

CREATE TABLE results (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  exam_id uuid NOT NULL REFERENCES exams(id) ON DELETE CASCADE,
  student_id uuid NOT NULL REFERENCES students(id) ON DELETE CASCADE,
  attempt_id uuid NOT NULL REFERENCES exam_attempts(id) ON DELETE CASCADE,
  score numeric NOT NULL,
  percentage numeric NOT NULL CHECK (percentage >= 0 AND percentage <= 100),
  status text NOT NULL CHECK (status IN ('pending','completed','failed')),
  created_at timestamptz NOT NULL DEFAULT now(),
  UNIQUE (attempt_id)
);

CREATE INDEX ON results (exam_id);
CREATE INDEX ON results (student_id);

CREATE TABLE internal_marks (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  student_id uuid NOT NULL REFERENCES students(id) ON DELETE CASCADE,
  exam_id uuid NOT NULL REFERENCES exams(id) ON DELETE CASCADE,
  result_id uuid REFERENCES results(id) ON DELETE CASCADE,
  exam_mark numeric NOT NULL DEFAULT 0 CHECK (exam_mark >= 0),
  attendance_mark numeric NOT NULL DEFAULT 0 CHECK (attendance_mark >= 0),
  assignment_mark numeric NOT NULL DEFAULT 0 CHECK (assignment_mark >= 0),
  internal_mark numeric NOT NULL CHECK (internal_mark >= 0),
  created_at timestamptz NOT NULL DEFAULT now()
);

CREATE UNIQUE INDEX ON internal_marks (student_id, exam_id);
CREATE INDEX ON internal_marks (exam_id);

CREATE TABLE proctoring_logs (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  student_id uuid NOT NULL REFERENCES students(id) ON DELETE CASCADE,
  exam_id uuid NOT NULL REFERENCES exams(id) ON DELETE CASCADE,
  violation_type text NOT NULL,
  severity text NOT NULL DEFAULT 'medium',
  confidence_score numeric NOT NULL DEFAULT 1 CHECK (confidence_score >= 0 AND confidence_score <= 1),
  metadata jsonb,
  extra_data jsonb,
  created_at timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX ON proctoring_logs (student_id);
CREATE INDEX ON proctoring_logs (exam_id);
CREATE INDEX ON proctoring_logs (violation_type);

CREATE TABLE screen_monitoring_logs (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  student_id uuid NOT NULL REFERENCES students(id) ON DELETE CASCADE,
  exam_id uuid NOT NULL REFERENCES exams(id) ON DELETE CASCADE,
  event_type text NOT NULL,
  extra_data jsonb,
  created_at timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX ON screen_monitoring_logs (student_id);
CREATE INDEX ON screen_monitoring_logs (exam_id);
CREATE INDEX ON screen_monitoring_logs (event_type);

CREATE TABLE analytics (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  exam_id uuid REFERENCES exams(id) ON DELETE CASCADE,
  student_id uuid REFERENCES students(id) ON DELETE CASCADE,
  metric text NOT NULL,
  metric_value numeric,
  extra_data jsonb,
  created_at timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX ON analytics (exam_id);
CREATE INDEX ON analytics (student_id);
CREATE INDEX ON analytics (metric);

ALTER TABLE profiles ENABLE ROW LEVEL SECURITY;
CREATE POLICY "Profiles self select" ON profiles FOR SELECT USING (supabase_id = auth.uid());
CREATE POLICY "Profiles self insert" ON profiles FOR INSERT WITH CHECK (supabase_id = auth.uid());
CREATE POLICY "Profiles self update" ON profiles FOR UPDATE USING (supabase_id = auth.uid()) WITH CHECK (supabase_id = auth.uid());

ALTER TABLE students ENABLE ROW LEVEL SECURITY;
CREATE POLICY "Students self select" ON students FOR SELECT USING (
  EXISTS (
    SELECT 1 FROM profiles p WHERE p.id = students.profile_id AND p.supabase_id = auth.uid()
  )
);
CREATE POLICY "Students self insert" ON students FOR INSERT WITH CHECK (
  EXISTS (
    SELECT 1 FROM profiles p WHERE p.id = students.profile_id AND p.supabase_id = auth.uid()
  )
);
CREATE POLICY "Students self update" ON students FOR UPDATE USING (
  EXISTS (
    SELECT 1 FROM profiles p WHERE p.id = students.profile_id AND p.supabase_id = auth.uid()
  )
) WITH CHECK (
  EXISTS (
    SELECT 1 FROM profiles p WHERE p.id = students.profile_id AND p.supabase_id = auth.uid()
  )
);

ALTER TABLE faculty ENABLE ROW LEVEL SECURITY;
CREATE POLICY "Faculty self select" ON faculty FOR SELECT USING (
  EXISTS (
    SELECT 1 FROM profiles p WHERE p.id = faculty.profile_id AND p.supabase_id = auth.uid()
  )
);
CREATE POLICY "Faculty self insert" ON faculty FOR INSERT WITH CHECK (
  EXISTS (
    SELECT 1 FROM profiles p WHERE p.id = faculty.profile_id AND p.supabase_id = auth.uid()
  )
);
CREATE POLICY "Faculty self update" ON faculty FOR UPDATE USING (
  EXISTS (
    SELECT 1 FROM profiles p WHERE p.id = faculty.profile_id AND p.supabase_id = auth.uid()
  )
) WITH CHECK (
  EXISTS (
    SELECT 1 FROM profiles p WHERE p.id = faculty.profile_id AND p.supabase_id = auth.uid()
  )
);

ALTER TABLE subjects ENABLE ROW LEVEL SECURITY;
CREATE POLICY "Subjects authenticated select" ON subjects FOR SELECT USING (auth.role() = 'authenticated');
CREATE POLICY "Faculty manage subjects" ON subjects FOR ALL USING (
  faculty_id IN (
    SELECT id FROM faculty WHERE profile_id = (
      SELECT id FROM profiles WHERE supabase_id = auth.uid()
    )
  )
) WITH CHECK (
  faculty_id IN (
    SELECT id FROM faculty WHERE profile_id = (
      SELECT id FROM profiles WHERE supabase_id = auth.uid()
    )
  )
);

ALTER TABLE documents ENABLE ROW LEVEL SECURITY;
CREATE POLICY "Documents own select" ON documents FOR SELECT USING (
  uploaded_by IN (
    SELECT id FROM profiles WHERE supabase_id = auth.uid()
  )
);
CREATE POLICY "Documents own insert" ON documents FOR INSERT WITH CHECK (
  uploaded_by IN (
    SELECT id FROM profiles WHERE supabase_id = auth.uid()
  )
);
CREATE POLICY "Documents own update" ON documents FOR UPDATE USING (
  uploaded_by IN (
    SELECT id FROM profiles WHERE supabase_id = auth.uid()
  )
) WITH CHECK (
  uploaded_by IN (
    SELECT id FROM profiles WHERE supabase_id = auth.uid()
  )
);

ALTER TABLE exams ENABLE ROW LEVEL SECURITY;
CREATE POLICY "Exams published select" ON exams FOR SELECT USING (published = true);
CREATE POLICY "Exams faculty owner select" ON exams FOR SELECT USING (
  faculty_id IN (
    SELECT id FROM faculty WHERE profile_id = (
      SELECT id FROM profiles WHERE supabase_id = auth.uid()
    )
  )
);
CREATE POLICY "Exams faculty insert" ON exams FOR INSERT WITH CHECK (
  faculty_id IN (
    SELECT id FROM faculty WHERE profile_id = (
      SELECT id FROM profiles WHERE supabase_id = auth.uid()
    )
  )
);

ALTER TABLE questions ENABLE ROW LEVEL SECURITY;
CREATE POLICY "Questions published exam select" ON questions FOR SELECT USING (
  exam_id IN (
    SELECT id FROM exams WHERE published = true
  )
);
CREATE POLICY "Questions exam owner select" ON questions FOR SELECT USING (
  exam_id IN (
    SELECT id FROM exams WHERE faculty_id IN (
      SELECT id FROM faculty WHERE profile_id = (
        SELECT id FROM profiles WHERE supabase_id = auth.uid()
      )
    )
  )
);

ALTER TABLE exam_attempts ENABLE ROW LEVEL SECURITY;
CREATE POLICY "Attempts student select" ON exam_attempts FOR SELECT USING (
  student_id IN (
    SELECT id FROM students WHERE profile_id = (
      SELECT id FROM profiles WHERE supabase_id = auth.uid()
    )
  )
);
CREATE POLICY "Attempts student insert" ON exam_attempts FOR INSERT WITH CHECK (
  student_id IN (
    SELECT id FROM students WHERE profile_id = (
      SELECT id FROM profiles WHERE supabase_id = auth.uid()
    )
  )
);
CREATE POLICY "Attempts student update" ON exam_attempts FOR UPDATE USING (
  student_id IN (
    SELECT id FROM students WHERE profile_id = (
      SELECT id FROM profiles WHERE supabase_id = auth.uid()
    )
  )
) WITH CHECK (
  student_id IN (
    SELECT id FROM students WHERE profile_id = (
      SELECT id FROM profiles WHERE supabase_id = auth.uid()
    )
  )
);

ALTER TABLE student_answers ENABLE ROW LEVEL SECURITY;
CREATE POLICY "Answers own attempt select" ON student_answers FOR SELECT USING (
  attempt_id IN (
    SELECT id FROM exam_attempts WHERE student_id IN (
      SELECT id FROM students WHERE profile_id = (
        SELECT id FROM profiles WHERE supabase_id = auth.uid()
      )
    )
  )
);
CREATE POLICY "Answers own attempt insert" ON student_answers FOR INSERT WITH CHECK (
  attempt_id IN (
    SELECT id FROM exam_attempts WHERE student_id IN (
      SELECT id FROM students WHERE profile_id = (
        SELECT id FROM profiles WHERE supabase_id = auth.uid()
      )
    )
  )
);

ALTER TABLE results ENABLE ROW LEVEL SECURITY;
CREATE POLICY "Results own select" ON results FOR SELECT USING (
  student_id IN (
    SELECT id FROM students WHERE profile_id = (
      SELECT id FROM profiles WHERE supabase_id = auth.uid()
    )
  )
);

ALTER TABLE internal_marks ENABLE ROW LEVEL SECURITY;
CREATE POLICY "Internal marks own select" ON internal_marks FOR SELECT USING (
  student_id IN (
    SELECT id FROM students WHERE profile_id = (
      SELECT id FROM profiles WHERE supabase_id = auth.uid()
    )
  )
);

ALTER TABLE proctoring_logs ENABLE ROW LEVEL SECURITY;
-- No public RLS policies for proctoring_logs; service role or trusted server key only.

ALTER TABLE screen_monitoring_logs ENABLE ROW LEVEL SECURITY;
-- No public RLS policies for screen_monitoring_logs; service role or trusted server key only.

ALTER TABLE analytics ENABLE ROW LEVEL SECURITY;
-- No public RLS policies for analytics; service role or trusted server key only.






