export function Loading({ label = 'Loading...' }: { label?: string }) {
  return (
    <div className="card mx-auto mt-8 max-w-xl text-center text-slate-300">
      <p className="font-medium">{label}</p>
    </div>
  );
}
