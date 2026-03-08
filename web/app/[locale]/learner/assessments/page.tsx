'use client';

import {FormEvent, useState} from 'react';
import {useTranslations} from 'next-intl';

import {AuthGuard} from '@/app/components/auth-guard';
import {submitAssessment, submitAssignment} from '@/lib/api';
import {useAuthStore} from '@/store/auth-store';

export default function LearnerAssessmentsPage({params}: {params: {locale: 'zh' | 'en'}}) {
  const {token} = useAuthStore();
  const t = useTranslations('learner.assessments');
  const tAction = useTranslations('actions');
  const [assessmentId, setAssessmentId] = useState('1');
  const [assignmentId, setAssignmentId] = useState('1');
  const [answersText, setAnswersText] = useState('{"q1":"A"}');
  const [assignmentText, setAssignmentText] = useState(t('defaultAssignmentText'));
  const [result, setResult] = useState('');

  const submitA = async (event: FormEvent) => {
    event.preventDefault();
    try {
      const parsed = JSON.parse(answersText);
      const data = await submitAssessment(token as string, Number(assessmentId), parsed);
      setResult(JSON.stringify(data, null, 2));
    } catch (err) {
      setResult(err instanceof Error ? err.message : t('submitFailed'));
    }
  };

  const submitB = async (event: FormEvent) => {
    event.preventDefault();
    try {
      const data = await submitAssignment(token as string, Number(assignmentId), assignmentText);
      setResult(JSON.stringify(data, null, 2));
    } catch (err) {
      setResult(err instanceof Error ? err.message : t('submitFailed'));
    }
  };

  return (
    <AuthGuard locale={params.locale} role="learner">
      <div className="form-grid-2">
        <form className="card panel-glass p-5" onSubmit={submitA}>
          <h2 className="section-title text-[1.55rem]">{t('assessmentTitle')}</h2>
          <label className="mt-3 block text-xs text-[color:var(--text-muted)]">{t('assessmentId')}</label>
          <input className="input-base mt-1" value={assessmentId} onChange={(e) => setAssessmentId(e.target.value)} />
          <label className="mt-3 block text-xs text-[color:var(--text-muted)]">{t('answersJson')}</label>
          <textarea className="textarea-base mt-1 min-h-36" value={answersText} onChange={(e) => setAnswersText(e.target.value)} />
          <button className="btn-primary mt-3" type="submit">
            {tAction('submitAssessment')}
          </button>
        </form>

        <form className="card panel-glass p-5" onSubmit={submitB}>
          <h2 className="section-title text-[1.55rem]">{t('assignmentTitle')}</h2>
          <label className="mt-3 block text-xs text-[color:var(--text-muted)]">{t('assignmentId')}</label>
          <input className="input-base mt-1" value={assignmentId} onChange={(e) => setAssignmentId(e.target.value)} />
          <label className="mt-3 block text-xs text-[color:var(--text-muted)]">{t('assignmentContent')}</label>
          <textarea className="textarea-base mt-1 min-h-36" value={assignmentText} onChange={(e) => setAssignmentText(e.target.value)} />
          <button className="btn-primary mt-3" type="submit">
            {tAction('submitAssignment')}
          </button>
        </form>
      </div>
      {result && (
        <div className="mt-4">
          <p className="mb-2 text-xs uppercase tracking-[0.16em] text-[color:var(--text-muted)]">{t('responseTitle')}</p>
          <pre className="code-panel">{result}</pre>
        </div>
      )}
    </AuthGuard>
  );
}
