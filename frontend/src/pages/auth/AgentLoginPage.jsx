import { RoleLoginView } from '@/components/auth/RoleLoginView';
import { ROUTES, USER_ROLES } from '@/utils/constants';

export function AgentLoginPage() {
  return (
    <RoleLoginView
      expectedRole={USER_ROLES.COLLECTING_AGENT}
      portalBadge="Collecting Agent Portal"
      title="Collecting Agent Sign In"
      subtitle="Access assigned e-waste collection routes, pickup handoffs, and field verification logs."
      registerPath={ROUTES.REGISTER_AGENT}
      registerLabel="Apply as collecting agent"
      highlights={[
        'Operational dashboard enabled after ID verification',
        'Manage service-area pickup dispatches',
        'Chain-of-custody batch logging for PCBs',
      ]}
    />
  );
}
