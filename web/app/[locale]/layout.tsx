import {NextIntlClientProvider} from 'next-intl';
import {getMessages, setRequestLocale} from 'next-intl/server';
import {notFound} from 'next/navigation';

import {AppShell} from '@/app/components/app-shell';
import {QueryProvider} from '@/app/providers/query-provider';
import {routing} from '@/i18n/routing';

export default async function LocaleLayout({children, params}: {children: React.ReactNode; params: {locale: string}}) {
  const {locale} = params;
  if (!routing.locales.includes(locale as 'zh' | 'en')) {
    notFound();
  }

  setRequestLocale(locale);
  const messages = await getMessages();

  return (
    <NextIntlClientProvider messages={messages} locale={locale}>
      <QueryProvider>
        <AppShell locale={locale as 'zh' | 'en'}>{children}</AppShell>
      </QueryProvider>
    </NextIntlClientProvider>
  );
}
