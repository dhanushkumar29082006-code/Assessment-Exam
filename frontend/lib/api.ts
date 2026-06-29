import { supabase, supabaseInitError } from './supabaseClient';

export const BACKEND_URL = (process.env.NEXT_PUBLIC_BACKEND_URL || 'http://127.0.0.1:8000').replace(/\/$/, '');
if (!process.env.NEXT_PUBLIC_BACKEND_URL) {
  console.warn('NEXT_PUBLIC_BACKEND_URL is missing. Falling back to http://127.0.0.1:8000');
}
if (supabaseInitError) {
  console.error(`Supabase runtime config issue: ${supabaseInitError}`);
}


export type UserRole = 'STUDENT' | 'FACULTY_ADMIN' | 'ADMIN';

export async function getCurrentUserRole(): Promise<UserRole | null> {
  const demoUser = getDemoUser();
  if (demoUser?.role) return demoUser.role;

  if (!supabase) return null;
  const { data } = await supabase.auth.getSession();
  const user = data.session?.user;
  if (!user) return null;

  const metadataRole = (user.user_metadata?.role || user.app_metadata?.role) as UserRole | undefined;
  if (metadataRole === 'STUDENT' || metadataRole === 'FACULTY_ADMIN' || metadataRole === 'ADMIN') return metadataRole;

  const { data: profile, error } = await supabase
    .from('profiles')
    .select('role')
    .eq('supabase_id', user.id)
    .maybeSingle();

  if (error) {
    console.error('Could not load Supabase profile.role', error);
    return null;
  }

  return profile?.role === 'STUDENT' || profile?.role === 'FACULTY_ADMIN' || profile?.role === 'ADMIN' ? profile.role : null;
}
export type DemoUser = {
  sub: string;
  email: string;
  name: string;
  role: 'STUDENT' | 'FACULTY_ADMIN' | 'ADMIN';
  student_number?: number;
};

export function getDemoToken() {
  if (typeof window === 'undefined') return null;
  return window.localStorage.getItem('demo_access_token');
}

export function getDemoUser(): DemoUser | null {
  if (typeof window === 'undefined') return null;
  const raw = window.localStorage.getItem('demo_user');
  if (!raw) return null;
  try {
    return JSON.parse(raw) as DemoUser;
  } catch {
    return null;
  }
}

export function saveDemoSession(accessToken: string, user: DemoUser) {
  window.localStorage.setItem('demo_access_token', accessToken);
  window.localStorage.setItem('demo_user', JSON.stringify(user));
  document.cookie = `athena_role=${user.role}; path=/; max-age=86400; SameSite=Lax`;
  window.dispatchEvent(new Event('demo-session-change'));
}

export function clearDemoSession() {
  window.localStorage.removeItem('demo_access_token');
  window.localStorage.removeItem('demo_user');
  document.cookie = 'athena_role=; path=/; max-age=0; SameSite=Lax';
  window.dispatchEvent(new Event('demo-session-change'));
}

export function backendPath(path: string) {
  return `${BACKEND_URL}${path.startsWith('/') ? path : `/${path}`}`;
}

async function parseErrorBody(response: Response) {
  const text = await response.text();
  if (!text) return '';

  try {
    const parsed = JSON.parse(text);
    return parsed.detail ? String(parsed.detail) : text;
  } catch {
    return text;
  }
}

export async function checkBackendHealth() {
  const url = backendPath('/health');
  console.log(`API request: GET ${url}`);

  try {
    const response = await fetch(url);
    console.log(`API response: ${response.status} ${url}`);

    if (!response.ok) {
      console.error(`Backend health check failed: ${url} returned ${response.status}`);
      throw new Error(`Backend health check failed (${response.status})`);
    }
    return true;
  } catch (error) {
    console.error(`Backend health check could not fetch ${url}`, error);
    throw new Error(`Could not reach backend at ${url}. Is FastAPI running?`);
  }
}

export async function apiFetch(path: string, options: RequestInit = {}) {
  let token = getDemoToken();
  if (!token && supabase) {
    const { data } = await supabase.auth.getSession();
    token = data.session?.access_token ?? null;
  }

  const headers = new Headers(options.headers || {});

  if (!(options.body instanceof FormData)) {
    headers.set('Content-Type', 'application/json');
  }
  if (token) {
    headers.set('Authorization', `Bearer ${token}`);
  }

  const url = backendPath(path);
  console.log(`API request: ${options.method || 'GET'} ${url}`);
  let response: Response;

  try {
    response = await fetch(url, {
      ...options,
      headers,
    });
  } catch (error) {
    console.error(`API request could not fetch ${url}`, error);
    throw new Error(`Could not fetch ${url}`);
  }

  console.log(`API response: ${response.status} ${url}`);

  if (!response.ok) {
    const body = await parseErrorBody(response);
    console.error(`API request failed: ${url} returned ${response.status}`, body);
    throw new Error(`API request failed (${response.status}) for ${url}: ${body || response.statusText}`);
  }

  return response.json();
}




