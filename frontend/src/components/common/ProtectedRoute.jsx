import { Navigate, Outlet, useLocation } from 'react-router-dom';
import { useAuth } from '@/hooks/useAuth';
import { LoadingSpinner } from '@/components/common/LoadingSpinner';
import { getRoleHomeRoute, ROLE_META, ROUTES, USER_ROLES } from '@/utils/constants';

/**
 * Role-aware & verification-aware frontend route guard.
 */
export function ProtectedRoute({ allowedRoles, requireVerified = false }) {
  const { user, isAuthenticated, isLoading } = useAuth();
  const location = useLocation();

  if (isLoading) {
    return <LoadingSpinner fullScreen label="Verifying authentication session..." />;
  }

  if (!isAuthenticated) {
    const preferredLogin =
      allowedRoles?.length === 1 ? ROLE_META[allowedRoles[0]]?.loginRoute : ROUTES.LOGIN;
    return <Navigate to={preferredLogin || ROUTES.LOGIN} state={{ from: location }} replace />;
  }

  if (allowedRoles && !allowedRoles.includes(user.role)) {
    return <Navigate to={getRoleHomeRoute(user)} replace />;
  }

  const requiresOperationalApproval =
    requireVerified &&
    (user.role === USER_ROLES.COLLECTING_AGENT || user.role === USER_ROLES.RECYCLER);

  if (requiresOperationalApproval && user.verification_status !== 'VERIFIED') {
    return <Navigate to={ROUTES.VERIFICATION_PENDING} replace />;
  }

  return <Outlet />;
}
