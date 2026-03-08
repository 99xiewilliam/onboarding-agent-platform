'use client';

import {useMutation, useQuery, useQueryClient} from '@tanstack/react-query';
import {useTranslations} from 'next-intl';
import {useEffect, useMemo, useState} from 'react';

import {AuthGuard} from '@/app/components/auth-guard';
import {deleteDocument, ingestDocument, listDocuments, listTrashedDocuments, purgeDocument, restoreDocument, uploadDocument} from '@/lib/api';
import {useAuthStore} from '@/store/auth-store';

const statusKeyMap: Record<string, string> = {
  uploaded: 'uploaded',
  ingesting: 'ingesting',
  ingested: 'ingested',
  cancelled: 'cancelled',
  failed: 'failed'
};

export default function AdminDocumentsPage({params}: {params: {locale: 'zh' | 'en'}}) {
  const {token} = useAuthStore();
  const t = useTranslations('admin.documents');
  const tAction = useTranslations('actions');
  const tStatus = useTranslations('status');
  const queryClient = useQueryClient();
  const [selected, setSelected] = useState<File | null>(null);
  const [error, setError] = useState('');
  const [progressMap, setProgressMap] = useState<Record<number, number>>({});
  const [deletingId, setDeletingId] = useState<number | null>(null);

  const docsQuery = useQuery({
    queryKey: ['documents'],
    queryFn: () => listDocuments(token as string),
    enabled: Boolean(token),
    refetchInterval: (query) => {
      const docs = (query.state.data ?? []) as Array<{ingest_status: string}>;
      return docs.some((item) => item.ingest_status === 'ingesting') ? 1200 : false;
    }
  });

  const trashQuery = useQuery({
    queryKey: ['documents-trash'],
    queryFn: () => listTrashedDocuments(token as string),
    enabled: Boolean(token)
  });

  const uploadMutation = useMutation({
    mutationFn: (file: File) => uploadDocument(token as string, file),
    onSuccess: async () => {
      setSelected(null);
      setError('');
      await queryClient.invalidateQueries({queryKey: ['documents']});
    },
    onError: (err) => setError(err instanceof Error ? err.message : t('uploadError'))
  });

  const ingestMutation = useMutation({
    mutationFn: (documentId: number) => ingestDocument(token as string, documentId),
    onSuccess: async () => {
      await queryClient.invalidateQueries({queryKey: ['documents']});
    }
  });

  const deleteMutation = useMutation({
    mutationFn: (documentId: number) => deleteDocument(token as string, documentId),
    onSuccess: async () => {
      setDeletingId(null);
      await Promise.all([
        queryClient.invalidateQueries({queryKey: ['documents']}),
        queryClient.invalidateQueries({queryKey: ['documents-trash']})
      ]);
    },
    onError: () => setDeletingId(null)
  });

  const restoreMutation = useMutation({
    mutationFn: (documentId: number) => restoreDocument(token as string, documentId),
    onSuccess: async () => {
      await Promise.all([
        queryClient.invalidateQueries({queryKey: ['documents']}),
        queryClient.invalidateQueries({queryKey: ['documents-trash']})
      ]);
    }
  });

  const purgeMutation = useMutation({
    mutationFn: (documentId: number) => purgeDocument(token as string, documentId),
    onSuccess: async () => {
      await queryClient.invalidateQueries({queryKey: ['documents-trash']});
    }
  });

  useEffect(() => {
    const docs = docsQuery.data ?? [];
    setProgressMap((prev) => {
      const next = {...prev};
      for (const doc of docs) {
        if (doc.ingest_status === 'ingested') {
          next[doc.id] = 100;
        }
        if (doc.ingest_status === 'failed' || doc.ingest_status === 'cancelled') {
          delete next[doc.id];
        }
      }
      return next;
    });
  }, [docsQuery.data]);

  const ingestingIds = useMemo(
    () => (docsQuery.data ?? []).filter((doc) => doc.ingest_status === 'ingesting').map((doc) => doc.id),
    [docsQuery.data]
  );

  useEffect(() => {
    if (ingestingIds.length === 0) return;
    const timer = window.setInterval(() => {
      setProgressMap((prev) => {
        const next = {...prev};
        for (const id of ingestingIds) {
          const current = next[id] ?? 8;
          next[id] = Math.min(92, current + Math.random() * 8 + 1.8);
        }
        return next;
      });
    }, 700);
    return () => window.clearInterval(timer);
  }, [ingestingIds]);

  const formatTime = (value?: string | null) => {
    if (!value) return '--';
    return new Date(value).toLocaleString(params.locale === 'zh' ? 'zh-CN' : 'en-US', {
      month: '2-digit',
      day: '2-digit',
      hour: '2-digit',
      minute: '2-digit'
    });
  };

  const handleDelete = (documentId: number, isIngesting: boolean) => {
    const message = isIngesting ? t('confirmDeleteIngesting') : t('confirmDelete');
    if (!window.confirm(message)) return;
    setDeletingId(documentId);
    deleteMutation.mutate(documentId);
  };

  const handlePurge = (documentId: number) => {
    if (!window.confirm(t('confirmPurge'))) return;
    purgeMutation.mutate(documentId);
  };

  return (
    <AuthGuard locale={params.locale} role="admin">
      <div className="space-y-5">
        <div className="card panel-glass p-5">
          <h2 className="section-title">{t('title')}</h2>
          <p className="section-subtitle">{t('subtitle')}</p>

          <div className="dropzone mt-4">
            <div className="flex flex-wrap items-center gap-3">
              <input id="document-upload" className="sr-only" type="file" onChange={(e) => setSelected(e.target.files?.[0] ?? null)} />
              <label htmlFor="document-upload" className="btn-secondary cursor-pointer">
                {tAction('chooseFile')}
              </label>
              <span className="text-sm text-[color:var(--text-secondary)]">{selected?.name ?? t('noFileChosen')}</span>
              <button
                type="button"
                disabled={!selected || uploadMutation.isPending}
                className="btn-primary"
                onClick={() => selected && uploadMutation.mutate(selected)}
              >
                {tAction('upload')}
              </button>
            </div>
            {error && <p className="mt-2 text-sm text-red-600">{error}</p>}
          </div>
        </div>

        <div className="card overflow-hidden">
          <table className="w-full text-sm">
            <thead className="bg-white/65 text-left backdrop-blur">
              <tr>
                <th className="px-4 py-3">{t('table.file')}</th>
                <th className="px-4 py-3">{t('table.type')}</th>
                <th className="px-4 py-3">{t('table.status')}</th>
                <th className="px-4 py-3">{t('table.action')}</th>
              </tr>
            </thead>
            <tbody>
              {(docsQuery.data ?? []).map((doc) => (
                <tr key={doc.id} className="border-t border-[color:var(--line-subtle)] align-top">
                  <td className="px-4 py-3">{doc.file_name}</td>
                  <td className="px-4 py-3 uppercase text-[color:var(--text-secondary)]">{doc.file_type.replace('.', '')}</td>
                  <td className="px-4 py-3">
                    <div className="status-chip">
                      {statusKeyMap[doc.ingest_status] ? tStatus(statusKeyMap[doc.ingest_status]) : doc.ingest_status}
                    </div>
                    {deletingId === doc.id && doc.ingest_status === 'ingesting' && (
                      <p className="mt-2 text-xs text-[color:var(--brand-600)]">{t('deletingIngestingHint')}</p>
                    )}
                    {doc.ingest_status === 'ingesting' && (
                      <div className="mt-2 w-40">
                        <div className="progress-track">
                          <span className="progress-bar progress-bar-anim" style={{width: `${Math.round(progressMap[doc.id] ?? 8)}%`}} />
                        </div>
                        <p className="mt-1 text-[11px] text-[color:var(--text-muted)]">
                          {t('ingestingProgress', {value: String(Math.round(progressMap[doc.id] ?? 8))})}
                        </p>
                      </div>
                    )}
                    {doc.ingest_status === 'ingested' && (
                      <div className="mt-2 w-40">
                        <div className="progress-track">
                          <span className="progress-bar progress-bar-done" style={{width: '100%'}} />
                        </div>
                      </div>
                    )}
                  </td>
                  <td className="px-4 py-3">
                    <div className="flex flex-wrap gap-2">
                      <button
                        type="button"
                        className="btn-secondary !rounded-xl !px-3 !py-1.5 !text-xs"
                        disabled={doc.ingest_status === 'ingesting'}
                        onClick={() => ingestMutation.mutate(doc.id)}
                      >
                        {tAction('ingest')}
                      </button>
                      <button
                        type="button"
                        className="btn-danger !rounded-xl !px-3 !py-1.5 !text-xs"
                        disabled={deletingId === doc.id}
                        onClick={() => handleDelete(doc.id, doc.ingest_status === 'ingesting')}
                      >
                        {tAction('deleteDocument')}
                      </button>
                    </div>
                  </td>
                </tr>
              ))}
              {docsQuery.data?.length === 0 && (
                <tr>
                  <td className="px-4 py-6" colSpan={4}>
                    <div className="empty-state">{t('empty')}</div>
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>

        <details className="card panel-solid p-4" open>
          <summary className="cursor-pointer text-base font-semibold">{t('trashTitle')}</summary>
          <div className="mt-3 overflow-hidden rounded-xl border border-[color:var(--line-subtle)]">
            <table className="w-full text-sm">
              <thead className="bg-white/65 text-left">
                <tr>
                  <th className="px-4 py-2">{t('table.file')}</th>
                  <th className="px-4 py-2">{t('deletedAt')}</th>
                  <th className="px-4 py-2">{t('table.action')}</th>
                </tr>
              </thead>
              <tbody>
                {(trashQuery.data ?? []).map((doc) => (
                  <tr key={doc.id} className="border-t border-[color:var(--line-subtle)]">
                    <td className="px-4 py-2">{doc.file_name}</td>
                    <td className="px-4 py-2 text-[color:var(--text-secondary)]">{formatTime(doc.deleted_at)}</td>
                    <td className="px-4 py-2">
                      <div className="flex flex-wrap gap-2">
                        <button
                          type="button"
                          className="btn-secondary !rounded-xl !px-3 !py-1.5 !text-xs"
                          onClick={() => restoreMutation.mutate(doc.id)}
                        >
                          {tAction('restore')}
                        </button>
                        <button
                          type="button"
                          className="btn-danger !rounded-xl !px-3 !py-1.5 !text-xs"
                          onClick={() => handlePurge(doc.id)}
                        >
                          {tAction('purge')}
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
                {trashQuery.data?.length === 0 && (
                  <tr>
                    <td className="px-4 py-4" colSpan={3}>
                      <div className="empty-state text-xs">{t('trashEmpty')}</div>
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        </details>
      </div>
    </AuthGuard>
  );
}
