import { createClient } from '@supabase/supabase-js';

const supabaseUrl = process.env.NEXT_PUBLIC_SUPABASE_URL ?? '';
const supabaseAnonKey = process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY ?? '';

const missingSupabaseEnvVars: string[] = [];
if (!supabaseUrl) missingSupabaseEnvVars.push('NEXT_PUBLIC_SUPABASE_URL');
if (!supabaseAnonKey) missingSupabaseEnvVars.push('NEXT_PUBLIC_SUPABASE_ANON_KEY');

export const supabaseInitError =
  missingSupabaseEnvVars.length > 0
    ? `Missing required Supabase environment variable(s): ${missingSupabaseEnvVars.join(', ')}.`
    : null;

if (supabaseInitError) {
  console.error(supabaseInitError);
}

export const supabase =
  supabaseUrl && supabaseAnonKey ? createClient(supabaseUrl, supabaseAnonKey) : null;

export async function signInWithEmailOtp(email: string) {
  if (!supabase) {
    throw new Error(supabaseInitError || 'Supabase client is not initialized.');
  }

  const emailRedirectTo = typeof window !== 'undefined' ? window.location.origin : 'http://localhost:3000';
  const { error } = await supabase.auth.signInWithOtp({
    email,
    options: { emailRedirectTo },
  });

  if (error) {
    console.error(`Supabase signInWithOtp failed for redirect ${emailRedirectTo}`, error);
    throw error;
  }
}
