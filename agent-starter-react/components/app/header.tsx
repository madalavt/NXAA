'use client';

interface HeaderProps {
  companyName?: string;
  logo?: string;
  logoDark?: string;
}

export function Header({ companyName = 'NXT', logo, logoDark }: HeaderProps) {
  return (
    <header className="fixed top-0 left-0 z-50 w-full bg-black px-4 py-4 flex items-center justify-center">
      <div className="absolute left-4 flex items-center gap-4">
        {logo && (
          <img 
            src={logo} 
            alt={`${companyName} Logo`} 
            className="h-12 w-auto block dark:hidden" 
          />
        )}
        {logoDark && (
          <img 
            src={logoDark} 
            alt={`${companyName} Logo`} 
            className="h-12 w-auto hidden dark:block" 
          />
        )}
      </div>
      <h1 className="text-white text-4xl font-bold tracking-tight">NXAA</h1>
    </header>
  );
}
