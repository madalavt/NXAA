import { headers } from 'next/headers';
import { getAppConfig } from '@/lib/utils';
import { Header } from '@/components/app/header';

interface LayoutProps {
  children: React.ReactNode;
}

export default async function Layout({ children }: LayoutProps) {
  const hdrs = await headers();
  const { companyName, logo, logoDark } = await getAppConfig(hdrs);

  return (
    <>
      <Header companyName={companyName} logo={logo} logoDark={logoDark} />
      <main className="pt-20">
        {children}
      </main>
    </>
  );
}
