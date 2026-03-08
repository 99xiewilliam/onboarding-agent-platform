'use client';

import {useMutation, useQuery, useQueryClient} from '@tanstack/react-query';
import {ComponentProps, FormEvent, ReactNode, isValidElement, useEffect, useMemo, useRef, useState} from 'react';
import ReactMarkdown from 'react-markdown';
import {useTranslations} from 'next-intl';
import remarkGfm from 'remark-gfm';
import rehypeHighlight from 'rehype-highlight';

import {AuthGuard} from '@/app/components/auth-guard';
import {createChatSession, deleteChatSession, listChatMessages, listChatSessions, streamChat} from '@/lib/api';
import {useAuthStore} from '@/store/auth-store';
import type {ChatMessage, ChatResponseStreamEvent, ChatSceneTemplate, ChatSession, ChatTurn, ChunkCitation} from '@/types';

function extractNodeText(node: ReactNode): string {
  if (node === null || node === undefined || typeof node === 'boolean') return '';
  if (typeof node === 'string' || typeof node === 'number') return String(node);
  if (Array.isArray(node)) return node.map(extractNodeText).join('');
  if (isValidElement(node)) return extractNodeText((node.props as {children?: ReactNode}).children);
  return '';
}

function detectCodeLanguage(node: ReactNode): string {
  if (!isValidElement(node)) return 'code';
  const className = ((node.props as {className?: string}).className ?? '') as string;
  const match = /language-([\w-]+)/.exec(className);
  return match?.[1] ?? 'code';
}

function CodePreBlock({
  children,
  onCopy,
  copied,
  copyLabel,
  copiedLabel
}: {
  children: ReactNode;
  onCopy: (value: string) => void;
  copied: boolean;
  copyLabel: string;
  copiedLabel: string;
}) {
  const codeText = extractNodeText(children).replace(/\n$/, '');
  const language = detectCodeLanguage(children);

  return (
    <div>
      <div className="mb-1 flex items-center justify-between">
        <span className="text-[11px] uppercase tracking-wide text-white/70">{language}</span>
        <button type="button" className="copy-code-btn" onClick={() => onCopy(codeText)}>
          {copied ? copiedLabel : copyLabel}
        </button>
      </div>
      <pre>{children}</pre>
    </div>
  );
}

export default function LearnerChatPage({params}: {params: {locale: 'zh' | 'en'}}) {
  const {token, user} = useAuthStore();
  const t = useTranslations('learner.chat');
  const tAction = useTranslations('actions');
  const tStatus = useTranslations('status');
  const queryClient = useQueryClient();

  const [message, setMessage] = useState('');
  const [activeSessionId, setActiveSessionId] = useState<number | undefined>(undefined);
  const [running, setRunning] = useState(false);
  const [suggestion, setSuggestion] = useState('');
  const [turns, setTurns] = useState<ChatTurn[]>([]);
  const [streamError, setStreamError] = useState('');
  const [copiedCodeId, setCopiedCodeId] = useState('');
  const [sceneTemplateId, setSceneTemplateId] = useState<ChatSceneTemplate['id']>('general');
  const abortRef = useRef<AbortController | null>(null);
  const chatPanelRef = useRef<HTMLDivElement | null>(null);

  const sceneTemplates = useMemo<ChatSceneTemplate[]>(
    () => [
      {
        id: 'general',
        labelKey: 'templates.general',
        promptPrefix: params.locale === 'zh' ? '[场景: 通用问答]' : '[Scene: General Coaching]'
      },
      {
        id: 'code_style',
        labelKey: 'templates.codeStyle',
        promptPrefix: params.locale === 'zh' ? '[场景: 代码规范]' : '[Scene: Coding Standards]'
      },
      {
        id: 'git_flow',
        labelKey: 'templates.gitFlow',
        promptPrefix: params.locale === 'zh' ? '[场景: 提交流程]' : '[Scene: Git Submission Flow]'
      },
      {
        id: 'security',
        labelKey: 'templates.security',
        promptPrefix: params.locale === 'zh' ? '[场景: 安全规范]' : '[Scene: Security Practices]'
      },
      {
        id: 'architecture',
        labelKey: 'templates.architecture',
        promptPrefix: params.locale === 'zh' ? '[场景: 架构理解]' : '[Scene: Architecture Understanding]'
      }
    ],
    [params.locale]
  );

  useEffect(() => {
    const key = `chat-template-${user?.id ?? 'anon'}-${params.locale}`;
    const stored = window.localStorage.getItem(key) as ChatSceneTemplate['id'] | null;
    if (stored && sceneTemplates.some((item) => item.id === stored)) {
      setSceneTemplateId(stored);
    }
  }, [params.locale, sceneTemplates, user?.id]);

  useEffect(() => {
    const key = `chat-template-${user?.id ?? 'anon'}-${params.locale}`;
    window.localStorage.setItem(key, sceneTemplateId);
  }, [params.locale, sceneTemplateId, user?.id]);

  const sessionsQuery = useQuery<ChatSession[]>({
    queryKey: ['chat-sessions'],
    queryFn: () => listChatSessions(token as string),
    enabled: Boolean(token)
  });

  const messagesQuery = useQuery<ChatMessage[]>({
    queryKey: ['chat-messages', activeSessionId],
    queryFn: () => listChatMessages(token as string, activeSessionId as number),
    enabled: Boolean(token && activeSessionId)
  });

  useEffect(() => {
    const sessions = sessionsQuery.data ?? [];
    if (!activeSessionId && sessions.length > 0) {
      setActiveSessionId(sessions[0].id);
    }
  }, [sessionsQuery.data, activeSessionId]);

  useEffect(() => {
    if (!messagesQuery.data) return;
    const mapped: ChatTurn[] = messagesQuery.data.map((item) => ({
      role: item.role,
      content: item.content,
      citations: item.citations ?? []
    }));
    setTurns(mapped);
    setSuggestion('');
    setStreamError('');
  }, [messagesQuery.data]);

  useEffect(() => {
    return () => {
      abortRef.current?.abort();
    };
  }, []);

  useEffect(() => {
    if (!chatPanelRef.current) return;
    chatPanelRef.current.scrollTo({top: chatPanelRef.current.scrollHeight, behavior: 'smooth'});
  }, [turns, running]);

  const createSessionMutation = useMutation({
    mutationFn: () => createChatSession(token as string),
    onSuccess: async (session) => {
      abortRef.current?.abort();
      setRunning(false);
      setActiveSessionId(session.id);
      setTurns([]);
      setSuggestion('');
      setStreamError('');
      await queryClient.invalidateQueries({queryKey: ['chat-sessions']});
    }
  });

  const disabled = !message.trim() || running || !token;

  const submit = async (event: FormEvent) => {
    event.preventDefault();
    if (disabled) return;

    const rawContent = message.trim();
    const selectedTemplate = sceneTemplates.find((item) => item.id === sceneTemplateId) ?? sceneTemplates[0];
    const composedContent =
      params.locale === 'zh'
        ? `${selectedTemplate.promptPrefix}\n用户问题: ${rawContent}`
        : `${selectedTemplate.promptPrefix}\nUser question: ${rawContent}`;

    setMessage('');
    setSuggestion('');
    setStreamError('');

    let currentSessionId = activeSessionId;
    if (!currentSessionId) {
      const created = await createChatSession(token as string);
      currentSessionId = created.id;
      setActiveSessionId(created.id);
      await queryClient.invalidateQueries({queryKey: ['chat-sessions']});
    }

    setTurns((prev) => [...prev, {role: 'user', content: rawContent}, {role: 'assistant', content: '', citations: []}]);

    setRunning(true);
    abortRef.current?.abort();
    const controller = new AbortController();
    abortRef.current = controller;

    try {
      await streamChat(
        token as string,
        {message: composedContent, display_message: rawContent, session_id: currentSessionId, language: params.locale},
        (evt: ChatResponseStreamEvent) => {
          if (evt.type === 'meta') {
            setActiveSessionId(evt.session_id);
            return;
          }

          if (evt.type === 'citation') {
            setTurns((prev) => {
              const next = [...prev];
              const idx = next.length - 1;
              if (idx >= 0) {
                next[idx] = {...next[idx], citations: evt.citations as ChunkCitation[]};
              }
              return next;
            });
            return;
          }

          if (evt.type === 'token') {
            setTurns((prev) => {
              const next = [...prev];
              const idx = next.length - 1;
              if (idx >= 0) {
                next[idx] = {...next[idx], content: `${next[idx].content}${evt.content}`};
              }
              return next;
            });
            return;
          }

          if (evt.type === 'suggestion') {
            setSuggestion(evt.content);
            return;
          }

          if (evt.type === 'error') {
            setStreamError(evt.content);
          }
        },
        controller.signal
      );

      await queryClient.invalidateQueries({queryKey: ['chat-sessions']});
      await queryClient.invalidateQueries({queryKey: ['chat-messages', currentSessionId]});
    } catch (error) {
      if ((error as Error).name !== 'AbortError') {
        setStreamError((error as Error).message || t('streamError'));
      }
    } finally {
      setRunning(false);
      abortRef.current = null;
    }
  };

  const activeSessions = sessionsQuery.data ?? [];
  const formatTime = (value: string) =>
    new Date(value).toLocaleString(params.locale === 'zh' ? 'zh-CN' : 'en-US', {
      month: '2-digit',
      day: '2-digit',
      hour: '2-digit',
      minute: '2-digit'
    });

  const switchSession = async (sessionId: number) => {
    abortRef.current?.abort();
    setRunning(false);
    setActiveSessionId(sessionId);
    setSuggestion('');
    setStreamError('');
    setTurns([]);
    await queryClient.invalidateQueries({queryKey: ['chat-messages', sessionId]});
  };

  const onDeleteSession = async (sessionId: number) => {
    if (!token) return;
    if (!window.confirm(t('deleteSessionConfirm'))) return;
    const deletingActive = activeSessionId === sessionId;

    if (deletingActive) {
      abortRef.current?.abort();
      setRunning(false);
      setSuggestion('');
      setStreamError('');
      setTurns([]);
      setActiveSessionId(undefined);
    }

    await deleteChatSession(token, sessionId);
    await queryClient.invalidateQueries({queryKey: ['chat-sessions']});
    const sessions = await queryClient.fetchQuery({
      queryKey: ['chat-sessions'],
      queryFn: () => listChatSessions(token)
    });
    if (deletingActive && sessions.length > 0) {
      setActiveSessionId(sessions[0].id);
    }
  };

  const copyCode = async (value: string, id: string) => {
    try {
      await navigator.clipboard.writeText(value);
      setCopiedCodeId(id);
      window.setTimeout(() => setCopiedCodeId(''), 1200);
    } catch {
      setStreamError(t('copyFailed'));
    }
  };

  return (
    <AuthGuard locale={params.locale} role="learner">
      <div className="grid gap-4 xl:grid-cols-[290px_1fr]">
        <aside className="card panel-glass p-4">
          <div className="mb-3 flex items-center justify-between gap-2">
            <h2 className="text-sm font-semibold uppercase tracking-[0.16em] text-[color:var(--text-muted)]">{t('sessionsTitle')}</h2>
            <button
              type="button"
              className="fancy-new-chat-btn"
              onClick={() => createSessionMutation.mutate()}
              disabled={createSessionMutation.isPending || running}
            >
              {tAction('newChat')}
            </button>
          </div>

          <div className="session-list space-y-2">
            {activeSessions.map((session) => {
              const isActive = session.id === activeSessionId;
              return (
                <div key={session.id} className={`session-item ${isActive ? 'session-item-active' : ''}`}>
                  <button type="button" className="session-item-main" onClick={() => switchSession(session.id)}>
                    <p className="truncate text-sm font-semibold">{session.title || t('untitled')}</p>
                    <p className="mt-1 truncate text-xs text-[color:var(--text-secondary)]">{session.last_message_preview || t('historyEmpty')}</p>
                    <p className="mt-1 text-[11px] text-[color:var(--text-muted)]">{formatTime(session.created_at)}</p>
                  </button>
                  <button
                    type="button"
                    className="session-delete-btn"
                    onClick={() => onDeleteSession(session.id)}
                    disabled={running}
                    aria-label={tAction('delete')}
                    title={tAction('delete')}
                  >
                    ×
                  </button>
                </div>
              );
            })}
            {activeSessions.length === 0 && <p className="empty-state text-xs">{t('historyEmpty')}</p>}
          </div>

          {running && <p className="mt-3 text-xs text-[color:var(--brand-600)]">{tStatus('streaming')}</p>}
          {suggestion && <p className="mt-3 rounded-xl bg-white/70 p-3 text-xs text-[color:var(--text-secondary)]">{suggestion}</p>}
          {streamError && <p className="mt-3 rounded-xl bg-red-50 p-3 text-xs text-red-700">{streamError}</p>}
        </aside>

        <section className="card panel-glass chat-surface flex min-h-[70vh] flex-col overflow-hidden">
          <div ref={chatPanelRef} className="chat-scroll flex-1 min-h-0 space-y-4 overflow-y-auto px-5 py-5">
            {messagesQuery.isFetching && turns.length === 0 && <p className="text-sm text-[color:var(--text-muted)]">{t('loadingHistory')}</p>}
            {messagesQuery.isError && turns.length === 0 && <p className="text-sm text-red-600">{t('streamError')}</p>}
            {turns.map((turn, idx) => (
              <article
                key={idx}
                className={`chat-turn rounded-2xl p-4 ${turn.role === 'user' ? 'chat-turn-user border border-[#e28a6f] bg-[#f16f48] text-white' : 'chat-turn-assistant border border-[color:var(--line-subtle)] bg-white/76'}`}
              >
                {turn.role === 'assistant' ? (
                  <div className="md-content">
                    <ReactMarkdown
                      remarkPlugins={[remarkGfm]}
                      rehypePlugins={[rehypeHighlight]}
                      components={{
                        a(props: ComponentProps<'a'>) {
                          const href = props.href ?? '';
                          const isExternal = href.startsWith('http://') || href.startsWith('https://');
                          return (
                            <a
                              {...props}
                              className="md-link"
                              target={isExternal ? '_blank' : undefined}
                              rel={isExternal ? 'noopener noreferrer' : undefined}
                            />
                          );
                        },
                        pre(props) {
                          const codeText = extractNodeText(props.children).replace(/\n$/, '');
                          const id = `${idx}-${codeText.slice(0, 24)}`;
                          return (
                            <CodePreBlock
                              onCopy={(value) => copyCode(value, id)}
                              copied={copiedCodeId === id}
                              copyLabel={tAction('copy')}
                              copiedLabel={t('copied')}
                            >
                              {props.children}
                            </CodePreBlock>
                          );
                        }
                      }}
                    >
                      {turn.content || '...'}
                    </ReactMarkdown>
                  </div>
                ) : (
                  <p className="whitespace-pre-wrap text-sm leading-6">{turn.content}</p>
                )}

                {turn.citations && turn.citations.length > 0 && (
                  <div className="mt-3 grid gap-2">
                    {turn.citations.map((cite) => (
                      <details key={cite.chunk_id} className="chat-citation">
                        <summary>{t('citationPrefix', {file: cite.file_name, chunkId: String(cite.chunk_id)})}</summary>
                        <div className="chat-citation-content">
                          {cite.title ? `${cite.title} · ` : ''}
                          {cite.source_page ? t('citationSourcePage', {page: String(cite.source_page)}) : t('citationNoPage')}
                          {(cite.symbol_name || cite.start_line || cite.end_line) && (
                            <span>
                              {' · '}
                              {cite.symbol_name ? `${cite.symbol_name}` : t('citationCodeSymbolUnknown')}
                              {cite.start_line ? `:${cite.start_line}` : ''}
                              {cite.end_line && cite.end_line !== cite.start_line ? `-${cite.end_line}` : ''}
                            </span>
                          )}
                        </div>
                      </details>
                    ))}
                  </div>
                )}
              </article>
            ))}
          </div>

          <form onSubmit={submit} className="fancy-composer">
            <div className="fancy-composer-grid">
              <div className="composer-select-wrap">
                <label className="composer-select-label mb-1 block text-xs text-[color:var(--text-muted)]">{t('inputMode')}</label>
                <select
                  className="select-base"
                  value={sceneTemplateId}
                  onChange={(event) => setSceneTemplateId(event.target.value as ChatSceneTemplate['id'])}
                >
                  {sceneTemplates.map((template) => (
                    <option key={template.id} value={template.id}>
                      {t(template.labelKey)}
                    </option>
                  ))}
                </select>
              </div>
              <textarea
                className="fancy-chat-input"
                placeholder={t('sendPlaceholder')}
                value={message}
                rows={2}
                onChange={(e) => setMessage(e.target.value)}
                onKeyDown={(event) => {
                  if (event.key === 'Enter' && !event.shiftKey) {
                    event.preventDefault();
                    if (!disabled) {
                      void submit(event as unknown as FormEvent);
                    }
                  }
                }}
              />
              <button disabled={disabled} type="submit" className="fancy-send-btn">
                {running && <span className="sending-spinner" aria-hidden="true" />}
                {running ? tStatus('sending') : tAction('send')}
              </button>
            </div>
          </form>
        </section>
      </div>
    </AuthGuard>
  );
}
