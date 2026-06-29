'use client';

import { useEffect, useState } from 'react';
import { useRouter } from 'next/navigation';
import { getCurrentUserRole, type UserRole } from '@/lib/api';
import { Loading } from '@/components/Loading';

export function RoleGuard({ allowed, children }: { allowed: UserRole[]; children: React.ReactNode }) {
  const router = useRouter();
  const allowedKey = allowed.join('|');
  const [allowedRole, setAllowedRole] = useState<boolean | null>(null);

  useEffect(() => {
    let active = true;
    getCurrentUserRole().then((role) => {
      if (!active) return;
      if (!role) {
        router.replace('/login');
        setAllowedRole(false);
        return;
      }
      if (!allowed.includes(role)) {
        router.replace(role === 'ADMIN' ? '/admin' : role === 'FACULTY_ADMIN' ? '/faculty' : '/student');
        setAllowedRole(false);
        return;
      }
      setAllowedRole(true);
    });
    return () => {
      active = false;
    };
  }, [allowedKey, router]);

  if (allowedRole !== true) {
    return <Loading label="Checking access..." />;
  }

  return <>{children}</>;
}


