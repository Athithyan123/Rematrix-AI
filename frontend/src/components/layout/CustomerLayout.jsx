import { useState } from 'react';
import { Link, NavLink, Outlet } from 'react-router-dom';
import {
  BadgeDollarSign,
  BrainCircuit,
  Building2,
  ClipboardList,
  Cpu,
  Gauge,
  History,
  LayoutDashboard,
  LogOut,
  Menu,
  Truck,
  UploadCloud,
  User,
  X,
} from 'lucide-react';
import { BrandLogo } from '@/components/common/BrandLogo';
import { Button } from '@/components/common/Button';
import { useAuth } from '@/hooks/useAuth';
import { ROUTES } from '@/utils/constants';

const CUSTOMER_SIDEBAR_ITEMS = [
  { label: 'Dashboard', to: ROUTES.DASHBOARD, icon: LayoutDashboard, end: true },
  { label: 'Request E-Waste Pickup', to: ROUTES.CUSTOMER_PICKUP, icon: Truck },
  { label: 'Upload E-Waste Image', to: ROUTES.CUSTOMER_UPLOAD, icon: UploadCloud },
  { label: 'AI Component Analysis', to: ROUTES.CUSTOMER_ANALYSIS, icon: Cpu },
  { label: 'Reusability Assessment', to: ROUTES.CUSTOMER_REUSABILITY, icon: Gauge },
  { label: 'Recovery Value', to: ROUTES.CUSTOMER_RECOVERY_VALUE, icon: BadgeDollarSign },
  { label: 'AI Recommendations', to: ROUTES.CUSTOMER_RECOMMENDATIONS, icon: BrainCircuit },
  { label: 'Recycler Directory', to: ROUTES.CUSTOMER_RECYCLERS, icon: Building2 },
  { label: 'My Collection Requests', to: ROUTES.CUSTOMER_COLLECTIONS, icon: ClipboardList },
  { label: 'Analysis History', to: ROUTES.CUSTOMER_HISTORY, icon: History },
  { label: 'My Profile', to: ROUTES.PROFILE, icon: User },
];

export function CustomerLayout() {
  const { user, logout } = useAuth();
  const [mobileOpen, setMobileOpen] = useState(false);

  const renderNavLinks = (onNavigate) => (
    <nav className="flex-1 space-y-1 overflow-y-auto px-3 py-4" aria-label="Customer sidebar navigation">
      {CUSTOMER_SIDEBAR_ITEMS.map((item) => {
        const Icon = item.icon;
        return (
          <NavLink
            key={item.to}
            to={item.to}
            end={item.end}
            onClick={onNavigate}
            className={({ isActive }) =>
              `flex items-center gap-3 rounded-xl px-3.5 py-2.5 text-sm font-medium transition-colors ${
                isActive
                  ? 'bg-[#10B981] text-[#14532D] font-semibold shadow-sm'
                  : 'text-emerald-100/85 hover:bg-white/10 hover:text-white'
              }`
            }
          >
            <Icon className="h-4 w-4 shrink-0" />
            <span className="truncate">{item.label}</span>
          </NavLink>
        );
      })}

      <button
        type="button"
        onClick={() => {
          onNavigate?.();
          logout();
        }}
        className="mt-2 flex w-full items-center gap-3 rounded-xl px-3.5 py-2.5 text-left text-sm font-medium text-rose-200 transition-colors hover:bg-rose-500/20 hover:text-white"
      >
        <LogOut className="h-4 w-4 shrink-0" />
        <span>Logout</span>
      </button>
    </nav>
  );

  return (
    <div className="flex min-h-screen bg-[#F8FAFC] text-[#1F2937]">
      {/* Desktop Sidebar */}
      <aside className="hidden w-72 shrink-0 flex-col bg-[#14532D] text-white lg:flex">
        <div className="flex h-16 items-center border-b border-white/10 px-5">
          <Link to={ROUTES.HOME} aria-label="ReMatriX AI Home">
            <BrandLogo variant="dark" size="sm" showTagline />
          </Link>
        </div>
        {renderNavLinks()}
      </aside>

      {/* Mobile Drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-50 flex lg:hidden">
          <div
            className="fixed inset-0 bg-slate-950/50 backdrop-blur-xs"
            onClick={() => setMobileOpen(false)}
          />
          <aside className="relative z-10 flex w-72 max-w-[85vw] flex-col bg-[#14532D] text-white shadow-2xl">
            <div className="flex h-16 items-center justify-between border-b border-white/10 px-5">
              <BrandLogo variant="dark" size="sm" />
              <button
                type="button"
                aria-label="Close sidebar"
                onClick={() => setMobileOpen(false)}
                className="rounded-lg p-1.5 text-emerald-100 hover:bg-white/10"
              >
                <X className="h-5 w-5" />
              </button>
            </div>
            {renderNavLinks(() => setMobileOpen(false))}
          </aside>
        </div>
      )}

      {/* Main Content Area */}
      <div className="flex min-w-0 flex-1 flex-col">
        <header className="sticky top-0 z-30 flex h-16 items-center justify-between border-b border-slate-200 bg-white/90 px-4 backdrop-blur-md sm:px-6">
          <div className="flex items-center gap-3">
            <button
              type="button"
              aria-label="Open menu"
              onClick={() => setMobileOpen(true)}
              className="rounded-lg border border-slate-200 p-2 text-[#1F2937] hover:bg-slate-100 lg:hidden"
            >
              <Menu className="h-5 w-5" />
            </button>
            <div>
              <p className="text-sm font-bold text-[#1F2937]">Customer Recovery Portal</p>
              <p className="hidden text-xs text-slate-500 sm:block">
                Component inspection, reusability intelligence &amp; pickup coordination
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2.5">
            <Link to={ROUTES.CUSTOMER_UPLOAD} className="hidden sm:inline-block">
              <Button variant="brandOutline" size="sm" icon={UploadCloud}>
                Quick Upload
              </Button>
            </Link>
            <Link to={ROUTES.CUSTOMER_PICKUP} className="hidden md:inline-block">
              <Button variant="brand" size="sm" icon={Truck}>
                Request Pickup
              </Button>
            </Link>
            <Link
              to={ROUTES.PROFILE}
              className="flex items-center gap-2 rounded-xl border border-slate-200 bg-[#F8FAFC] px-3 py-1.5 text-xs font-semibold text-[#1F2937] hover:border-[#10B981]"
            >
              <User className="h-3.5 w-3.5 text-[#14532D]" />
              <span className="max-w-32 truncate">{user?.full_name || user?.email}</span>
            </Link>
          </div>
        </header>

        <main className="mx-auto w-full max-w-7xl flex-1 p-4 sm:p-6 lg:p-8">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
