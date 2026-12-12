import { Link, NavLink } from 'react-router-dom';
import { Activity, Cpu, LogIn, LogOut, User } from 'lucide-react';
import { useAuth } from '@/hooks/useAuth';
import { Badge } from '@/components/common/Badge';
import { Button } from '@/components/common/Button';
import { ROUTES } from '@/utils/constants';

export function TopNavbar({ apiStatus = 'checking' }) {
  const { user, isAuthenticated, logout } = useAuth();

  const statusTone = apiStatus === 'online' ? 'success' : apiStatus === 'offline' ? 'danger' : 'info';
  const statusLabel =
    apiStatus === 'online' ? 'API Connected' : apiStatus === 'offline' ? 'API Offline' : 'Checking API';

  return (
    <header className="sticky top-0 z-20 flex h-16 items-center justify-between border-b border-slate-800 bg-slate-950/85 px-4 backdrop-blur-md sm:px-6">
      <div className="flex items-center gap-3">
        <Link to={ROUTES.HOME} className="flex items-center gap-2 lg:hidden">
          <Cpu className="h-5 w-5 text-emerald-400" />
          <span className="text-sm font-bold text-slate-100">ReMatriX AI</span>
        </Link>

        <div className="hidden items-center gap-1.5 lg:flex">
          <Badge tone={statusTone}>
            <Activity className="h-3 w-3" />
            {statusLabel}
          </Badge>
        </div>
      </div>

      <div className="flex items-center gap-2 sm:hidden">
        <NavLink to={ROUTES.ANALYZER} className="rounded-md px-2 py-1 text-xs text-slate-300 hover:bg-slate-800">
          Analyze
        </NavLink>
        <NavLink to={ROUTES.RECOVERY} className="rounded-md px-2 py-1 text-xs text-slate-300 hover:bg-slate-800">
          Recovery
        </NavLink>
      </div>

      <div className="flex items-center gap-3">
        {isAuthenticated ? (
          <>
            <Link
              to={ROUTES.PROFILE}
              className="hidden items-center gap-2 rounded-lg border border-slate-800 bg-slate-900 px-3 py-1.5 text-xs text-slate-300 transition-colors hover:border-emerald-500/40 hover:text-white sm:flex"
            >
              <User className="h-3.5 w-3.5 text-emerald-400" />
              <span className="font-medium">{user?.full_name || user?.email}</span>
            </Link>
            <Button variant="outline" size="sm" icon={LogOut} onClick={logout}>
              Logout
            </Button>
          </>
        ) : (
          <Link to={ROUTES.LOGIN}>
            <Button variant="secondary" size="sm" icon={LogIn}>
              Sign In
            </Button>
          </Link>
        )}
      </div>
    </header>
  );
}
