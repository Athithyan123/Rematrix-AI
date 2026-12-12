import { RoleLoginView } from '@/components/auth/RoleLoginView';
import { ROUTES, USER_ROLES } from '@/utils/constants';

export function CustomerLoginPage() {
  return (
    <RoleLoginView
      expectedRole={USER_ROLES.CUSTOMER}
      portalBadge="Customer Portal"
      title="Customer Sign In"
      subtitle="Submit retired electronics, inspect AI reusability assessments, and schedule pickups."
      registerPath={ROUTES.REGISTER_CUSTOMER}
      registerLabel="Create customer account"
      highlights={[
        'Instant PCB component reusability valuation',
        'Schedule verified collecting agent pickups',
        'Track circular economy and sustainability impact',
      ]}
    />
  );
}
