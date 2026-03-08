'use client';

import {useRouter} from 'next/navigation';
import {useEffect} from 'react';

import {useAuthStore} from '@/store/auth-store';

export function AuthGuard({children, locale, role}: {children: React.ReactNode; locale: 'zh' | 'en'; role?: 'admin' | 'learner'}) {
  const router = useRouter();
  const {token, user} = useAuthStore();

  useEffect(() => {
    if (!token || !user) {
      router.replace(`/${locale}/login`);
      return;
    }
    if (role && user.role !== role) {
      const home = user.role === 'admin' ? 'admin/documents' : 'learner/chat';
      router.replace(`/${locale}/${home}`);
    }
  }, [token, user, role, locale, router]);

  if (!token || !user || (role && user.role !== role)) {
    return <div className="card p-6 text-sm text-ink/60">Authorizing...</div>;
  }

  return <>{children}</>;
}
