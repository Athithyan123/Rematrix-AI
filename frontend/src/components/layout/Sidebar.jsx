import { Link, NavLink } from 'react-router-dom';
import {
  ExternalLink,
  Factory,
  LayoutDashboard,
  Microscope,
  Recycle,
  ScanLine,
  ShieldCheck,
  Truck,
  UserCheck,
} from 'lucide-react';
import { BrandLogo } from '@/components/common/BrandLogo';
import { useAuth } from '@/hooks/useAuth';
import { ROUTES, USER_ROLES } from '@/utils/constants';

const BASE_NAV_ITEMS = [
  { label: 'Overview', to: ROUTES.DASHBOARD, icon: LayoutDashboard },
  { label: 'PCB Analyzer', to: ROUTES.ANALYZER, icon: ScanLine },
  { label: 'Components & XAI', to: ROUTES.COMPONENTS, icon: Microscope },
  { label: 'Recovery Optimizer', to: ROUTES.RECOVERY, icon: Recycle },
];

export function Sidebar() {
  const { user } = useAuth();

  const roleNavItems = [];
  if (user?.role === USER_ROLES.COLLECTING_AGENT) {
    roleNavItems.push({ label: 'Agent Operations', to: ROUTES.DASHBOARD_AGENT, icon: Truck });
  } else if (user?.role === USER_ROLES.RECYCLER) {
    roleNavItems.push({ label: 'Recycler Portal', to: ROUTES.DASHBOARD_RECYCLER, icon: Factory });
  } else if (user?.role === USER_ROLES.ADMINISTRATOR) {
    roleNavItems.push({ label: 'Admin Verifications', to: ROUTES.DASHBOARD_ADMIN, icon: ShieldCheck });
  }

  const navItems = [
    ...BASE_NAV_ITEMS,
    ...roleNavItems,
    ...(user ? [{ label: 'My Profile', to: ROUTES.PROFILE, icon: UserCheck }] : []),
  ];

  return (
    <aside className="hidden w-64 shrink-0 flex-col border-r border-slate-800 bg-slate-950/90 lg:flex">
      <div className="flex h-16 items-center border-b border-slate-800 px-5">
        <Link to={ROUTES.HOME} aria-label="Return to ReMatriX AI homepage">
          <BrandLogo variant="dark" size="sm" showTagline />
        </Link>
      </div>

      <nav className="flex-1 space-y-1 p-4" aria-label="Main navigation">
        {navItems.map((item) => {
          const Icon = item.icon;
          return (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.to === ROUTES.DASHBOARD}
              className={({ isActive }) =>
                `flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium transition-colors ${
                  isActive
                    ? 'bg-emerald-500/15 text-emerald-300 ring-1 ring-emerald-500/30'
                    : 'text-slate-400 hover:bg-slate-900 hover:text-slate-100'
                }`
              }
            >
              <Icon className="h-4 w-4 shrink-0" />
              <span>{item.label}</span>
            </NavLink>
          );
        })}
      </nav>

      <div className="m-4 rounded-xl border border-slate-800 bg-slate-900/70 p-3.5 text-xs">
        <div className="flex items-center gap-2 font-semibold text-slate-200">
          <ShieldCheck className="h-4 w-4 text-emerald-400" />
          <span>Modular AI Pipeline</span>
        </div>
        <p className="mt-1.5 leading-relaxed text-slate-400">
          YOLO + OpenCV detection, PyTorch defect scoring, Scikit-learn reusability & SHAP/LIME XAI.
        </p>
        <Link
          to={ROUTES.HOME}
          className="mt-3 inline-flex items-center gap-1.5 text-[11px] font-medium text-emerald-400 hover:text-emerald-300"
        >
          <span>Back to Public Site</span>
          <ExternalLink className="h-3 w-3" />
        </Link>
      </div>
    </aside>
  );
}
