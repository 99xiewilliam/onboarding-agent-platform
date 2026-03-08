import {redirect} from 'next/navigation';

export default async function LocaleHome({params}: {params: {locale: string}}) {
  redirect(`/${params.locale}/login`);
}
