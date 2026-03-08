'use client';

import {useRouter} from 'next/navigation';
import {useTranslations} from 'next-intl';
import {FormEvent, useState} from 'react';

import {fetchMe, login} from '@/lib/api';
import {useAuthStore} from '@/store/auth-store';

export default function LoginPage({params}: {params: {locale: 'zh' | 'en'}}) {
  const t = useTranslations('login');
  const router = useRouter();
  const {setAuth} = useAuthStore();

  const [username, setUsername] = useState('admin');
  const [password, setPassword] = useState('admin123');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  const onSubmit = async (event: FormEvent) => {
    event.preventDefault();
    setLoading(true);
    setError('');
    try {
      const auth = await login(username, password);
      const user = await fetchMe(auth.access_token);
      setAuth(auth.access_token, user);
      const target = user.role === 'admin' ? 'admin/documents' : 'learner/chat';
      router.push(`/${params.locale}/${target}`);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Login failed');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="mx-auto mt-10 w-full max-w-xl card panel-glass p-8">
      <p className="mb-2 text-xs uppercase tracking-[0.22em] text-[color:var(--text-muted)]">Onboarding Agent</p>
      <h2 className="section-title text-[2.1rem]">{t('title')}</h2>
      <p className="mb-8 mt-2 text-sm text-[color:var(--text-secondary)]">{t('subtitle')}</p>

      <form className="space-y-4" onSubmit={onSubmit}>
        <label className="block text-sm">
          {t('username')}
          <input className="input-base mt-2" value={username} onChange={(e) => setUsername(e.target.value)} />
        </label>

        <label className="block text-sm">
          {t('password')}
          <input type="password" className="input-base mt-2" value={password} onChange={(e) => setPassword(e.target.value)} />
        </label>

        {error && <p className="text-sm text-red-600">{error}</p>}

        <button disabled={loading} type="submit" className="btn-primary w-full !rounded-xl py-2.5 text-base">
          {loading ? '...' : t('action')}
        </button>
      </form>

      <p className="mt-5 text-xs text-[color:var(--text-muted)]">admin/admin123 · learner/learner123</p>
    </div>
  );
}
