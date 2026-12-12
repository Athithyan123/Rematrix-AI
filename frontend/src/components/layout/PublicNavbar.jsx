import { useState } from 'react';
import { Link } from 'react-router-dom';
import { ArrowRight, LayoutDashboard, Menu, X } from 'lucide-react';
import { BrandLogo } from '@/components/common/BrandLogo';
import { Button } from '@/components/common/Button';
import { useAuth } from '@/hooks/useAuth';
import { ROUTES } from '@/utils/constants';

const NAV_LINKS = [
  { label: 'About', href: '#about' },
  { label: 'Features', href: '#features' },
  { label: 'How It Works', href: '#how-it-works' },
  { label: 'AI Technology', href: '#technology' },
  { label: 'Collection', href: '#workflow' },
  { label: 'Impact', href: '#impact' },
  { label: 'Contact', href: '#contact' },
];

export function PublicNavbar() {
  const { isAuthenticated, roleHomeRoute } = useAuth();
  const [mobileOpen, setMobileOpen] = useState(false);

  return (
    <header className="sticky top-0 z-40 border-b border-slate-200/80 bg-white/90 backdrop-blur-md">
      <div className="mx-auto flex h-18 max-w-7xl items-center justify-between px-4 sm:px-6 lg:px-8">
        <Link to={ROUTES.HOME} aria-label="ReMatriX AI Home">
          <BrandLogo variant="light" />
        </Link>

        <nav className="hidden items-center gap-7 lg:flex" aria-label="Primary sections">
          {NAV_LINKS.map((link) => (
            <a
              key={link.href}
              href={link.href}
              className="text-sm font-medium text-[#1F2937]/80 transition-colors hover:text-[#14532D]"
            >
              {link.label}
            </a>
          ))}
        </nav>

        <div className="hidden items-center gap-3 lg:flex">
          <Link to={isAuthenticated ? ROUTES.PROFILE : ROUTES.LOGIN}>
            <Button variant="brandOutline" size="sm" icon={isAuthenticated ? LayoutDashboard : undefined}>
              {isAuthenticated ? 'Profile' : 'Sign In'}
            </Button>
          </Link>
          <Link to={isAuthenticated ? roleHomeRoute : ROUTES.REGISTER}>
            <Button variant="brand" size="sm" iconRight={ArrowRight}>
              {isAuthenticated ? 'Dashboard' : 'Get Started'}
            </Button>
          </Link>
        </div>

        <button
          type="button"
          aria-label="Toggle menu"
          aria-expanded={mobileOpen}
          onClick={() => setMobileOpen((prev) => !prev)}
          className="inline-flex items-center justify-center rounded-lg border border-slate-200 p-2 text-[#1F2937] hover:bg-slate-100 lg:hidden"
        >
          {mobileOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
        </button>
      </div>

      {/* Responsive mobile drawer */}
      {mobileOpen && (
        <div className="border-t border-slate-200 bg-white px-4 py-4 shadow-lg lg:hidden">
          <nav className="flex flex-col space-y-2" aria-label="Mobile navigation">
            {NAV_LINKS.map((link) => (
              <a
                key={link.href}
                href={link.href}
                onClick={() => setMobileOpen(false)}
                className="rounded-lg px-3 py-2 text-sm font-medium text-[#1F2937] hover:bg-emerald-50 hover:text-[#14532D]"
              >
                {link.label}
              </a>
            ))}
          </nav>
          <div className="mt-4 flex flex-col gap-2 border-t border-slate-100 pt-4">
            <Link to={isAuthenticated ? ROUTES.PROFILE : ROUTES.LOGIN} onClick={() => setMobileOpen(false)}>
              <Button variant="brandOutline" className="w-full">
                {isAuthenticated ? 'Profile' : 'Sign In'}
              </Button>
            </Link>
            <Link to={isAuthenticated ? roleHomeRoute : ROUTES.REGISTER} onClick={() => setMobileOpen(false)}>
              <Button variant="brand" iconRight={ArrowRight} className="w-full">
                {isAuthenticated ? 'Dashboard' : 'Get Started'}
              </Button>
            </Link>
          </div>
        </div>
      )}
    </header>
  );
}
