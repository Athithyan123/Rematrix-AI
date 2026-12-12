import { Link } from 'react-router-dom';
import { Clock, LogOut, ShieldAlert, User } from 'lucide-react';
import { useAuth } from '@/hooks/useAuth';
import { AuthLayout } from '@/components/auth/AuthLayout';
import { Badge } from '@/components/common/Badge';
import { Button } from '@/components/common/Button';
import { ROLE_META, ROUTES } from '@/utils/constants';

export function VerificationPendingPage() {
  const { user, logout, refreshProfile } = useAuth();

  const isRejected = user?.verification_status === 'REJECTED';
  const roleLabel = ROLE_META[user?.role]?.label || 'Partner';

  return (
    <AuthLayout
      eyebrow="Verification Gate"
      title="Operational Dashboard Verification"
      subtitle="To protect e-waste chain-of-custody, only verified Collecting Agents and Recyclers can enter operational dashboards."
      highlights={[
        'Submitted ID & business documents under review',
        'Profile settings remain accessible while pending',
        'Instant dashboard unlock upon administrator approval',
      ]}
    >
      <div className="space-y-5">
        <div className="flex items-center justify-between">
          <Badge tone={isRejected ? 'danger' : 'warning'}>
            {isRejected ? <ShieldAlert className="h-3.5 w-3.5" /> : <Clock className="h-3.5 w-3.5" />}
            {user?.verification_status || 'PENDING_VERIFICATION'}
          </Badge>
          <span className="text-xs font-semibold text-slate-500">{roleLabel} Account</span>
        </div>

        <h2 className="text-2xl font-bold text-[#1F2937]">
          {isRejected ? 'Verification Declined' : 'Your Account Is Under Review'}
        </h2>

        <p className="text-sm leading-relaxed text-slate-600">
          {isRejected
            ? 'An administrator marked your submitted verification documents as requiring correction. Review your profile details or contact support.'
            : `Thank you for registering as a ${roleLabel}, ${user?.full_name || ''}. An administrator is reviewing your submitted identification/business verification documents. Once approved, your operational dashboard will unlock automatically.`}
        </p>

        <div className="rounded-2xl border border-slate-200 bg-[#F8FAFC] p-4 text-xs text-slate-600">
          <p className="font-semibold text-[#1F2937]">Account Summary</p>
          <p className="mt-1">Email: {user?.email}</p>
          <p>Role: {roleLabel}</p>
          <p>Status: {user?.verification_status}</p>
        </div>

        <div className="flex flex-wrap gap-3 pt-2">
          <Button variant="brand" onClick={refreshProfile}>
            Refresh Verification Status
          </Button>
          <Link to={ROUTES.PROFILE}>
            <Button variant="brandOutline" icon={User}>
              View My Profile
            </Button>
          </Link>
          <Button variant="outline" className="border-slate-300 text-slate-700 hover:bg-slate-100" icon={LogOut} onClick={logout}>
            Logout
          </Button>
        </div>
      </div>
    </AuthLayout>
  );
}
