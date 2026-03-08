'use client';

import clsx from 'clsx';
import Link from 'next/link';
import {usePathname, useRouter} from 'next/navigation';
import {useTranslations} from 'next-intl';
import {useEffect} from 'react';

import {LanguageSwitcher} from '@/app/components/language-switcher';
import {useAuthStore} from '@/store/auth-store';

const links = [
  {href: '/admin/documents', key: 'adminDocuments', role: 'admin'},
  {href: '/admin/plans', key: 'adminPlans', role: 'admin'},
  {href: '/admin/reports', key: 'adminReports', role: 'admin'},
  {href: '/learner/chat', key: 'learnerChat', role: 'learner'},
  {href: '/learner/plan', key: 'learnerPlan', role: 'learner'},
  {href: '/learner/assessments', key: 'learnerAssessments', role: 'learner'}
] as const;

export function AppShell({children, locale}: {children: React.ReactNode; locale: 'zh' | 'en'}) {
  const pathname = usePathname();
  const router = useRouter();
  const tNav = useTranslations('nav');
  const tCommon = useTranslations('common');
  const {clearAuth, user} = useAuthStore();

  useEffect(() => {
    document.body.classList.remove('page-switching');
  }, [pathname]);

  if (pathname?.startsWith(`/${locale}/login`)) {
    return <div className="mx-auto w-full max-w-7xl px-5 py-10 sm:px-6">{children}</div>;
  }

  const beginPageTransition = () => {
    document.body.classList.add('page-switching');
  };

  const logout = () => {
    beginPageTransition();
    clearAuth();
    router.push(`/${locale}/login`);
  };

  const visibleLinks = links.filter((item) => !user?.role || item.role === user.role);

  return (
    <div className="min-h-screen pb-6">
      <header className="sticky top-0 z-30 border-b border-white/30 bg-white/45 backdrop-blur-2xl">
        <div className="mx-auto flex w-full max-w-7xl items-center justify-between gap-4 px-5 py-4 sm:px-6">
          <div>
            <p className="text-[11px] uppercase tracking-[0.24em] text-ink/55">Onboarding Agent</p>
            <h1 className="text-[1.72rem] font-semibold tracking-tight text-[color:var(--text-primary)]">
              {user?.full_name ?? 'Platform User'}
            </h1>
          </div>

          <div className="flex items-center gap-2 sm:gap-3">
            <LanguageSwitcher locale={locale} />
            <button className="btn-secondary" onClick={logout} type="button">
              {tCommon('logout')}
            </button>
          </div>
        </div>
      </header>

      <main className="mx-auto grid w-full max-w-7xl gap-6 px-5 py-6 sm:px-6 lg:grid-cols-[250px_1fr]">
        <aside className="card panel-glass h-fit p-3">
          <nav className="flex flex-col gap-2">
            {visibleLinks.map((link) => {
              const target = `/${locale}${link.href}`;
              const active = pathname === target;
              return (
                <Link
                  key={link.href}
                  href={target}
                  onClick={beginPageTransition}
                  className={clsx('nav-link', active && 'nav-link-active')}
                >
                  {tNav(link.key)}
                </Link>
              );
            })}
          </nav>
        </aside>

        <section key={pathname} className="page-transition">
          {children}
        </section>
      </main>
      <div className="page-progress" aria-hidden="true" />
      <div className="locale-transition-overlay" aria-hidden="true" />
    </div>
  );
}
