import { RoleLoginView } from '@/components/auth/RoleLoginView';
import { ROUTES, USER_ROLES } from '@/utils/constants';

export function RecyclerLoginPage() {
  return (
    <RoleLoginView
      expectedRole={USER_ROLES.RECYCLER}
      portalBadge="Recycler Portal"
      title="Recycler Organization Sign In"
      subtitle="View matched high-value reusable components and certified material recovery batches."
      registerPath={ROUTES.REGISTER_RECYCLER}
      registerLabel="Register recycling organization"
      highlights={[
        'Operational access restricted to verified recyclers',
        'Automated matching by accepted e-waste categories',
        'Transparent SHAP & LIME quality reports per batch',
      ]}
    />
  );
}
