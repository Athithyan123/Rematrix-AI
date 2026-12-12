import { Link } from 'react-router-dom';
import { ArrowLeft, CheckCircle2, ShieldCheck } from 'lucide-react';
import { BrandLogo } from '@/components/common/BrandLogo';
import { ROUTES } from '@/utils/constants';

const PORTAL_SHORTCUTS = [
  { label: 'Customer', loginTo: ROUTES.LOGIN_CUSTOMER, registerTo: ROUTES.REGISTER_CUSTOMER },
  { label: 'Agent', loginTo: ROUTES.LOGIN_AGENT, registerTo: ROUTES.REGISTER_AGENT },
  { label: 'Recycler', loginTo: ROUTES.LOGIN_RECYCLER, registerTo: ROUTES.REGISTER_RECYCLER },
  { label: 'Admin', loginTo: ROUTES.LOGIN_ADMIN, registerTo: null },
];

export function AuthLayout({
  eyebrow,
  title,
  subtitle,
  highlights = [
    'Centralized JWT + role-based security',
    'Encrypted bcrypt password protection',
    'Verified agent & recycler onboarding',
  ],
  children,
}) {
  return (
    <div className="min-h-screen bg-[#F8FAFC] text-[#1F2937]">
      <header className="border-b border-slate-200 bg-white/90 backdrop-blur-md">
        <div className="mx-auto flex h-16 max-w-7xl items-center justify-between px-4 sm:px-6 lg:px-8">
          <Link to={ROUTES.HOME}>
            <BrandLogo variant="light" size="sm" />
          </Link>

          <div className="flex items-center gap-4 text-xs font-semibold">
            <Link
              to={ROUTES.HOME}
              className="inline-flex items-center gap-1.5 text-slate-600 transition-colors hover:text-[#14532D]"
            >
              <ArrowLeft className="h-3.5 w-3.5" />
              <span>Back to Website</span>
            </Link>
          </div>
        </div>
      </header>

      <main className="mx-auto grid max-w-7xl gap-10 px-4 py-10 sm:px-6 lg:grid-cols-12 lg:items-start lg:px-8 lg:py-14">
        {/* Left Informational Sustainability Panel */}
        <aside className="rounded-3xl bg-[#14532D] p-7 text-white shadow-xl shadow-[#14532D]/15 sm:p-9 lg:col-span-5">
          {eyebrow && (
            <span className="inline-flex items-center gap-1.5 rounded-full border border-[#10B981]/40 bg-[#10B981]/15 px-3 py-1 text-xs font-semibold text-emerald-200">
              <ShieldCheck className="h-3.5 w-3.5 text-[#10B981]" />
              {eyebrow}
            </span>
          )}

          <h1 className="mt-5 text-2xl font-extrabold tracking-tight sm:text-3xl">{title}</h1>
          <p className="mt-3 text-sm leading-relaxed text-emerald-100/85">{subtitle}</p>

          <ul className="mt-7 space-y-3 border-t border-white/15 pt-6 text-sm">
            {highlights.map((item) => (
              <li key={item} className="flex items-start gap-2.5 text-emerald-100">
                <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-[#10B981]" />
                <span>{item}</span>
              </li>
            ))}
          </ul>

          <div className="mt-8 rounded-2xl border border-white/15 bg-[#0f3d21] p-4">
            <p className="text-[11px] font-semibold uppercase tracking-wider text-emerald-300">
              Switch Role Portal
            </p>
            <div className="mt-3 grid grid-cols-2 gap-2 text-xs">
              {PORTAL_SHORTCUTS.map((portal) => (
                <Link
                  key={portal.label}
                  to={portal.loginTo}
                  className="rounded-lg border border-white/10 bg-white/5 px-3 py-2 text-center font-medium text-emerald-100 transition-colors hover:border-[#10B981] hover:bg-[#10B981]/20 hover:text-white"
                >
                  {portal.label} Login
                </Link>
              ))}
            </div>
          </div>
        </aside>

        {/* Right Form Card */}
        <section className="rounded-3xl border border-slate-200/90 bg-white p-6 shadow-lg shadow-slate-200/60 sm:p-9 lg:col-span-7">
          {children}
        </section>
      </main>
    </div>
  );
}
