'use client';

import {useQuery} from '@tanstack/react-query';
import {useTranslations} from 'next-intl';

import {AuthGuard} from '@/app/components/auth-guard';
import {reportProgress} from '@/lib/api';
import {useAuthStore} from '@/store/auth-store';

export default function AdminReportsPage({params}: {params: {locale: 'zh' | 'en'}}) {
  const {token} = useAuthStore();
  const t = useTranslations('admin.reports');

  const reportQuery = useQuery({
    queryKey: ['report'],
    queryFn: () => reportProgress(token as string),
    enabled: Boolean(token)
  });

  const snapshot = reportQuery.data;

  return (
    <AuthGuard locale={params.locale} role="admin">
      <div className="mb-4">
        <h2 className="section-title">{t('title')}</h2>
        <p className="section-subtitle">{t('subtitle')}</p>
      </div>
      <div className="grid gap-4 md:grid-cols-3">
        <article className="card panel-glass p-5">
          <p className="text-xs uppercase text-[color:var(--text-muted)]">{t('cards.totalEvents')}</p>
          <h2 className="mt-2 text-3xl font-semibold">{snapshot?.total_events ?? 0}</h2>
        </article>
        <article className="card panel-glass p-5">
          <p className="text-xs uppercase text-[color:var(--text-muted)]">{t('cards.completedTasks')}</p>
          <h2 className="mt-2 text-3xl font-semibold">{snapshot?.completed_tasks ?? 0}</h2>
        </article>
        <article className="card panel-glass p-5">
          <p className="text-xs uppercase text-[color:var(--text-muted)]">{t('cards.avgAssessment')}</p>
          <h2 className="mt-2 text-3xl font-semibold">{snapshot?.avg_assessment_score ?? 0}</h2>
        </article>
      </div>
    </AuthGuard>
  );
}
