'use client';

import {useMutation, useQuery, useQueryClient} from '@tanstack/react-query';
import {useTranslations} from 'next-intl';
import {useMemo, useState} from 'react';

import {AuthGuard} from '@/app/components/auth-guard';
import {
  generatePlan,
  generatePlanFromDocuments,
  getPlanEvidence,
  listDocuments,
  listPlans,
  publishPlan,
  updatePlan
} from '@/lib/api';
import {useAuthStore} from '@/store/auth-store';
import type {LearningPlan, PlanEvidenceResponse} from '@/types';

export default function AdminPlansPage({params}: {params: {locale: 'zh' | 'en'}}) {
  const {token} = useAuthStore();
  const t = useTranslations('admin.plans');
  const tAction = useTranslations('actions');
  const tStatus = useTranslations('status');
  const queryClient = useQueryClient();

  const plansQuery = useQuery({
    queryKey: ['plans'],
    queryFn: () => listPlans(token as string),
    enabled: Boolean(token)
  });

  const documentsQuery = useQuery({
    queryKey: ['documents-options'],
    queryFn: () => listDocuments(token as string),
    enabled: Boolean(token)
  });

  const [editing, setEditing] = useState<LearningPlan | null>(null);
  const [selectedDocs, setSelectedDocs] = useState<number[]>([]);
  const [profile, setProfile] = useState({role: 'Engineer', level: 'L1', department: 'Engineering'});
  const [evidence, setEvidence] = useState<PlanEvidenceResponse | null>(null);
  const [metaSummary, setMetaSummary] = useState<{coverage_ratio: number; confidence: number; summary: string} | null>(null);

  const generateMutation = useMutation({
    mutationFn: () => generatePlan(token as string, t('defaultName'), params.locale),
    onSuccess: async () => {
      await queryClient.invalidateQueries({queryKey: ['plans']});
    }
  });

  const generateFromDocsMutation = useMutation({
    mutationFn: () =>
      generatePlanFromDocuments(token as string, {
        title: t('defaultName'),
        language: params.locale,
        employee_profile: profile,
        document_scope: selectedDocs.length ? {document_ids: selectedDocs} : undefined
      }),
    onSuccess: async (result) => {
      setMetaSummary({
        coverage_ratio: result.plan_meta.coverage_ratio,
        confidence: result.plan_meta.confidence,
        summary: result.plan_meta.summary
      });
      await queryClient.invalidateQueries({queryKey: ['plans']});
    }
  });

  const publishMutation = useMutation({
    mutationFn: (planId: number) => publishPlan(token as string, planId),
    onSuccess: async () => {
      await queryClient.invalidateQueries({queryKey: ['plans']});
    }
  });

  const saveMutation = useMutation({
    mutationFn: (plan: LearningPlan) =>
      updatePlan(token as string, plan.id, {
        name: plan.name,
        description: plan.description,
        language: plan.language,
        tasks: plan.tasks
      }),
    onSuccess: async () => {
      setEditing(null);
      await queryClient.invalidateQueries({queryKey: ['plans']});
    }
  });

  const evidenceMutation = useMutation({
    mutationFn: (planId: number) => getPlanEvidence(token as string, planId),
    onSuccess: (result) => setEvidence(result)
  });

  const plans = useMemo(() => plansQuery.data ?? [], [plansQuery.data]);
  const docs = useMemo(() => documentsQuery.data ?? [], [documentsQuery.data]);
  const modeLabel = (mode?: string) => {
    if (mode === 'ai_doc_driven') return t('modeDocDriven');
    if (mode === 'template') return t('modeTemplate');
    return t('modeManual');
  };

  return (
    <AuthGuard locale={params.locale} role="admin">
      <div className="space-y-5">
        <div className="card panel-glass p-5">
          <h2 className="section-title">{t('title')}</h2>
          <p className="section-subtitle">{t('subtitle')}</p>
          <button type="button" className="btn-primary mt-4" onClick={() => generateMutation.mutate()}>
            {tAction('generatePlan')}
          </button>
        </div>

        <div className="card panel-solid p-5">
          <h3 className="text-lg font-semibold">{t('docDrivenTitle')}</h3>
          <p className="section-subtitle">{t('docDrivenSubtitle')}</p>

          <div className="mt-4 grid gap-3 md:grid-cols-3">
            <input
              className="input-base"
              value={profile.role}
              placeholder={t('profileRole')}
              onChange={(e) => setProfile((prev) => ({...prev, role: e.target.value}))}
            />
            <input
              className="input-base"
              value={profile.level}
              placeholder={t('profileLevel')}
              onChange={(e) => setProfile((prev) => ({...prev, level: e.target.value}))}
            />
            <input
              className="input-base"
              value={profile.department}
              placeholder={t('profileDepartment')}
              onChange={(e) => setProfile((prev) => ({...prev, department: e.target.value}))}
            />
          </div>

          <div className="mt-4 rounded-xl border border-[color:var(--line-subtle)] bg-white/70 p-3">
            <p className="text-sm font-semibold">{t('documentScope')}</p>
            <div className="mt-2 grid max-h-48 gap-2 overflow-y-auto pr-2">
              {docs.map((doc) => (
                <label key={doc.id} className="flex items-center gap-2 text-sm">
                  <input
                    type="checkbox"
                    checked={selectedDocs.includes(doc.id)}
                    onChange={(e) => {
                      if (e.target.checked) {
                        setSelectedDocs((prev) => [...prev, doc.id]);
                        return;
                      }
                      setSelectedDocs((prev) => prev.filter((id) => id !== doc.id));
                    }}
                  />
                  <span className="truncate">{doc.file_name}</span>
                </label>
              ))}
              {docs.length === 0 && <p className="text-xs text-[color:var(--text-muted)]">{t('noDocuments')}</p>}
            </div>
          </div>

          <button className="btn-primary mt-4" onClick={() => generateFromDocsMutation.mutate()} disabled={generateFromDocsMutation.isPending}>
            {tAction('generateFromDocuments')}
          </button>

          {metaSummary && (
            <div className="mt-3 rounded-xl border border-[color:var(--line-subtle)] bg-white/85 p-3 text-sm">
              <p>{t('metaSummary', {summary: metaSummary.summary})}</p>
              <p className="text-[color:var(--text-secondary)]">
                {t('metaCoverage', {value: Math.round(metaSummary.coverage_ratio * 100)})} ·{' '}
                {t('metaConfidence', {value: Math.round(metaSummary.confidence * 100)})}
              </p>
            </div>
          )}
        </div>

        <div className="grid gap-4">
          {plans.map((plan) => (
            <article key={plan.id} className="card card-hover p-5">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div>
                  <h3 className="text-lg font-semibold">{plan.name}</h3>
                  <p className="text-sm text-[color:var(--text-secondary)]">
                    {t('statusLabel')}: {tStatus(plan.status === 'published' ? 'published' : 'draft')}
                  </p>
                  <p className="text-xs text-[color:var(--text-muted)]">
                    {t('generationModeLabel')}: {modeLabel(plan.generation_mode)} · {t('reviewStatusLabel')}:{' '}
                    {tStatus(plan.review_status ?? 'approved')}
                  </p>
                </div>
                <div className="flex gap-2">
                  <button className="btn-secondary !rounded-xl !px-3 !py-1.5 !text-sm" onClick={() => setEditing(plan)}>
                    {tAction('edit')}
                  </button>
                  <button className="btn-secondary !rounded-xl !px-3 !py-1.5 !text-sm" onClick={() => evidenceMutation.mutate(plan.id)}>
                    {t('viewEvidence')}
                  </button>
                  <button className="btn-primary !rounded-xl !px-3 !py-1.5 !text-sm" onClick={() => publishMutation.mutate(plan.id)}>
                    {tAction('publish')}
                  </button>
                </div>
              </div>
              <p className="mt-2 text-sm text-[color:var(--text-secondary)]">{plan.description}</p>
              <ul className="mt-3 list-disc space-y-1 pl-5 text-sm text-[color:var(--text-primary)]">
                {plan.tasks.slice(0, 5).map((task) => (
                  <li key={task.id ?? `${task.phase_index}-${task.order_index}`}>{task.title}</li>
                ))}
              </ul>
            </article>
          ))}
          {plans.length === 0 && <p className="empty-state">{t('empty')}</p>}
        </div>

        {editing && (
          <div className="card panel-solid p-5">
            <h3 className="text-lg font-semibold">{t('editTitle')}</h3>
            <input className="input-base mt-3" value={editing.name} onChange={(e) => setEditing({...editing, name: e.target.value})} />
            <textarea
              className="textarea-base mt-3"
              value={editing.description}
              onChange={(e) => setEditing({...editing, description: e.target.value})}
            />
            <button className="btn-primary mt-3" onClick={() => saveMutation.mutate(editing)}>
              {tAction('save')}
            </button>
          </div>
        )}

        {evidence && (
          <div className="card panel-solid p-5">
            <h3 className="text-lg font-semibold">{t('evidenceTitle')}</h3>
            <div className="mt-3 space-y-3">
              {evidence.items.map((item) => (
                <details key={item.task_id} className="chat-citation" open>
                  <summary>{item.task_title}</summary>
                  <div className="chat-citation-content space-y-2">
                    {item.citations.map((citation) => (
                      <div key={`${item.task_id}-${citation.chunk_id}`}>
                        <p className="text-xs font-semibold">
                          {citation.file_name} · chunk:{citation.chunk_id}
                          {citation.source_page ? ` · p${citation.source_page}` : ''}
                        </p>
                        <p className="text-xs text-[color:var(--text-secondary)]">{citation.snippet}</p>
                      </div>
                    ))}
                    {item.citations.length === 0 && <p className="text-xs text-[color:var(--text-muted)]">{t('noEvidence')}</p>}
                  </div>
                </details>
              ))}
            </div>
          </div>
        )}
      </div>
    </AuthGuard>
  );
}
