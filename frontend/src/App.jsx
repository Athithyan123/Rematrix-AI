import { Navigate, Route, Routes } from 'react-router-dom';
import { AppLayout } from '@/components/layout/AppLayout';
import { CustomerLayout } from '@/components/layout/CustomerLayout';
import { ApiFeedbackOverlay } from '@/components/common/ApiFeedbackOverlay';
import { ProtectedRoute } from '@/components/common/ProtectedRoute';
import { LandingPage } from '@/pages/LandingPage';
import { DashboardPage } from '@/pages/DashboardPage';
import { LoginPage } from '@/pages/LoginPage';
import { RegisterPage } from '@/pages/RegisterPage';
import { CustomerLoginPage } from '@/pages/auth/CustomerLoginPage';
import { CustomerRegisterPage } from '@/pages/auth/CustomerRegisterPage';
import { AgentLoginPage } from '@/pages/auth/AgentLoginPage';
import { AgentRegisterPage } from '@/pages/auth/AgentRegisterPage';
import { RecyclerLoginPage } from '@/pages/auth/RecyclerLoginPage';
import { RecyclerRegisterPage } from '@/pages/auth/RecyclerRegisterPage';
import { AdminLoginPage } from '@/pages/auth/AdminLoginPage';
import { ForgotPasswordPage } from '@/pages/auth/ForgotPasswordPage';
import { ProfilePage } from '@/pages/auth/ProfilePage';
import { VerificationPendingPage } from '@/pages/auth/VerificationPendingPage';
import { PickupRequestPage } from '@/pages/customer/PickupRequestPage';
import { UploadImagePage } from '@/pages/customer/UploadImagePage';
import { CustomerAnalysisPage } from '@/pages/customer/CustomerAnalysisPage';
import { CustomerReusabilityPage } from '@/pages/customer/CustomerReusabilityPage';
import { CustomerRecoveryValuePage } from '@/pages/customer/CustomerRecoveryValuePage';
import { CustomerRecommendationsPage } from '@/pages/customer/CustomerRecommendationsPage';
import { RecyclerDirectoryPage } from '@/pages/customer/RecyclerDirectoryPage';
import { MyCollectionsPage } from '@/pages/customer/MyCollectionsPage';
import { AnalysisHistoryPage } from '@/pages/customer/AnalysisHistoryPage';
import { AgentDashboardPage } from '@/pages/portals/AgentDashboardPage';
import { RecyclerDashboardPage } from '@/pages/portals/RecyclerDashboardPage';
import { AdminDashboardPage } from '@/pages/portals/AdminDashboardPage';
import { ROUTES, USER_ROLES } from '@/utils/constants';

export default function App() {
  return (
    <>
      <ApiFeedbackOverlay />
      <Routes>
      {/* Public SaaS landing website */}
      <Route path={ROUTES.HOME} element={<LandingPage />} />

      {/* Centralized & role-specific authentication routes */}
      <Route path={ROUTES.LOGIN} element={<LoginPage />} />
      <Route path={ROUTES.LOGIN_CUSTOMER} element={<CustomerLoginPage />} />
      <Route path={ROUTES.LOGIN_AGENT} element={<AgentLoginPage />} />
      <Route path={ROUTES.LOGIN_RECYCLER} element={<RecyclerLoginPage />} />
      <Route path={ROUTES.LOGIN_ADMIN} element={<AdminLoginPage />} />

      <Route path={ROUTES.REGISTER} element={<RegisterPage />} />
      <Route path={ROUTES.REGISTER_CUSTOMER} element={<CustomerRegisterPage />} />
      <Route path={ROUTES.REGISTER_AGENT} element={<AgentRegisterPage />} />
      <Route path={ROUTES.REGISTER_RECYCLER} element={<RecyclerRegisterPage />} />

      <Route path={ROUTES.FORGOT_PASSWORD} element={<ForgotPasswordPage />} />

      {/* Any authenticated user can inspect profile or verification gate */}
      <Route element={<ProtectedRoute />}>
        <Route path={ROUTES.PROFILE} element={<ProfilePage />} />
        <Route path={ROUTES.VERIFICATION_PENDING} element={<VerificationPendingPage />} />
      </Route>

      {/* Customer-only dashboard and 12-item sidebar workflow */}
      <Route element={<ProtectedRoute allowedRoles={[USER_ROLES.CUSTOMER]} />}>
        <Route element={<CustomerLayout />}>
          <Route path={ROUTES.DASHBOARD} element={<DashboardPage />} />
          <Route path={ROUTES.CUSTOMER_PICKUP} element={<PickupRequestPage />} />
          <Route path={ROUTES.CUSTOMER_UPLOAD} element={<UploadImagePage />} />
          <Route path={ROUTES.CUSTOMER_ANALYSIS} element={<CustomerAnalysisPage />} />
          <Route path={ROUTES.CUSTOMER_REUSABILITY} element={<CustomerReusabilityPage />} />
          <Route path={ROUTES.CUSTOMER_RECOVERY_VALUE} element={<CustomerRecoveryValuePage />} />
          <Route path={ROUTES.CUSTOMER_RECOMMENDATIONS} element={<CustomerRecommendationsPage />} />
          <Route path={ROUTES.CUSTOMER_RECYCLERS} element={<RecyclerDirectoryPage />} />
          <Route path={ROUTES.CUSTOMER_COLLECTIONS} element={<MyCollectionsPage />} />
          <Route path={ROUTES.CUSTOMER_HISTORY} element={<AnalysisHistoryPage />} />

          {/* Route aliases keeping earlier links working seamlessly */}
          <Route path={ROUTES.ANALYZER} element={<UploadImagePage />} />
          <Route path={ROUTES.COMPONENTS} element={<CustomerReusabilityPage />} />
          <Route path={ROUTES.RECOVERY} element={<CustomerRecoveryValuePage />} />
        </Route>
      </Route>

      {/* Verified Partner & Administrator operational portals */}
      <Route element={<AppLayout />}>
        <Route
          element={
            <ProtectedRoute allowedRoles={[USER_ROLES.COLLECTING_AGENT]} requireVerified={true} />
          }
        >
          <Route path={ROUTES.DASHBOARD_AGENT} element={<AgentDashboardPage />} />
        </Route>

        <Route
          element={
            <ProtectedRoute allowedRoles={[USER_ROLES.RECYCLER]} requireVerified={true} />
          }
        >
          <Route path={ROUTES.DASHBOARD_RECYCLER} element={<RecyclerDashboardPage />} />
        </Route>

        <Route element={<ProtectedRoute allowedRoles={[USER_ROLES.ADMINISTRATOR]} />}>
          <Route path={ROUTES.DASHBOARD_ADMIN} element={<AdminDashboardPage />} />
        </Route>
      </Route>

      <Route path="*" element={<Navigate to={ROUTES.HOME} replace />} />
    </Routes>
    </>
  );
}
