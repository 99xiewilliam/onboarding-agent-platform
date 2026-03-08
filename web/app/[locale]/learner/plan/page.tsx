'use client';

import {useQuery} from '@tanstack/react-query';
import {useTranslations} from 'next-intl';

import {AuthGuard} from '@/app/components/auth-guard';
import {learnerPlan} from '@/lib/api';
import {useAuthStore} from '@/store/auth-store';

export default function LearnerPlanPage({params}: {params: {locale: 'zh' | 'en'}}) {
  const {token} = useAuthStore();
  const t = useTranslations('learner.plan');

  const planQuery = useQuery({
    queryKey: ['learner-plan'],
    queryFn: () => learnerPlan(token as string),
    enabled: Boolean(token)
  });

  const data = planQuery.data;

  return (
    <AuthGuard locale={params.locale} role="learner">
      <div className="space-y-5">
        <section className="card panel-glass p-5">
          <h2 className="section-title text-[1.7rem]">{data?.plan?.name ?? t('noPlanTitle')}</h2>
          <p className="section-subtitle">{data?.plan?.description ?? t('noPlanDesc')}</p>
        </section>

        <section className="card p-5">
          <h3 className="text-lg font-semibold">{t('tasksTitle')}</h3>
          <ul className="mt-3 space-y-2 text-sm">
            {(data?.tasks ?? []).map((task: any) => (
              <li key={task.id} className="panel-solid rounded-xl px-3 py-2">
                {t('taskLine', {phase: String(task.phase_index), type: task.task_type, title: task.title})}
              </li>
            ))}
            {(data?.tasks ?? []).length === 0 && <li className="empty-state">{t('noTasks')}</li>}
          </ul>
        </section>
      </div>
    </AuthGuard>
  );
}
