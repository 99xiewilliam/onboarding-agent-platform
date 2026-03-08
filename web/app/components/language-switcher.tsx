'use client';

import clsx from 'clsx';
import {usePathname, useRouter} from 'next/navigation';
import {useTranslations} from 'next-intl';
import {useEffect, useState, useTransition} from 'react';

function setLocaleCookie(locale: 'zh' | 'en') {
  document.cookie = `NEXT_LOCALE=${locale}; Path=/; Max-Age=31536000; SameSite=Lax`;
}

export function LanguageSwitcher({locale}: {locale: 'zh' | 'en'}) {
  const router = useRouter();
  const pathname = usePathname();
  const tCommon = useTranslations('common');
  const [isPending, startTransition] = useTransition();
  const [isSwitching, setIsSwitching] = useState(false);

  useEffect(() => {
    if (!isPending) {
      setIsSwitching(false);
      document.body.classList.remove('locale-switching');
      document.body.classList.remove('page-switching');
    }
    return () => {
      document.body.classList.remove('locale-switching');
      document.body.classList.remove('page-switching');
    };
  }, [isPending, pathname]);

  const switchTo = (nextLocale: 'zh' | 'en') => {
    if (nextLocale === locale) return;
    const segments = pathname.split('/').filter(Boolean);
    setLocaleCookie(nextLocale);
    setIsSwitching(true);
    document.body.classList.add('locale-switching');
    document.body.classList.add('page-switching');
    if (segments.length === 0) {
      startTransition(() => {
        router.prefetch(`/${nextLocale}`);
        router.push(`/${nextLocale}`);
      });
      return;
    }
    segments[0] = nextLocale;
    const target = `/${segments.join('/')}`;
    startTransition(() => {
      router.prefetch(target);
      router.push(target);
    });
  };

  return (
    <div className="locale-switch" role="group" aria-label={tCommon('language')} aria-busy={isSwitching}>
      <span className={clsx('locale-pill', locale === 'zh' ? 'left-0.5' : 'left-[calc(50%-2px)]')} aria-hidden="true" />
      <button
        type="button"
        className={clsx('locale-btn', locale === 'zh' && 'locale-btn-active')}
        onClick={() => switchTo('zh')}
        aria-pressed={locale === 'zh'}
        disabled={isPending}
      >
        中文
      </button>
      <button
        type="button"
        className={clsx('locale-btn', locale === 'en' && 'locale-btn-active')}
        onClick={() => switchTo('en')}
        aria-pressed={locale === 'en'}
        disabled={isPending}
      >
        EN
      </button>
    </div>
  );
}
