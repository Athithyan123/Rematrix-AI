import { RoleLoginView } from '@/components/auth/RoleLoginView';
import { USER_ROLES } from '@/utils/constants';

export function AdminLoginPage() {
  return (
    <RoleLoginView
      expectedRole={USER_ROLES.ADMINISTRATOR}
      portalBadge="Administrator Console"
      title="Administrator Sign In"
      subtitle="Review collecting agent and recycler verification documents and govern platform RBAC."
      registerPath={null}
      highlights={[
        'Approve or reject agent & recycler credentials',
        'Audit centralized authentication & verification status',
        'Role-restricted governance controls',
      ]}
    />
  );
}
