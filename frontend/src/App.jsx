import { lazy, Suspense } from 'react';
import { Navigate, Route, Routes } from 'react-router-dom';
import { AppLayout } from '@/components/layout/AppLayout';
import { CustomerLayout } from '@/components/layout/CustomerLayout';
import { ApiFeedbackOverlay } from '@/components/common/ApiFeedbackOverlay';
import { LoadingSpinner } from '@/components/common/LoadingSpinner';
import { ProtectedRoute } from '@/components/common/ProtectedRoute';
import { ROUTES, USER_ROLES } from '@/utils/constants';

const LandingPage = lazy(() => import('@/pages/LandingPage').then((module) => ({ default: module.LandingPage })));
const DashboardPage = lazy(() => import('@/pages/DashboardPage').then((module) => ({ default: module.DashboardPage })));
const LoginPage = lazy(() => import('@/pages/LoginPage').then((module) => ({ default: module.LoginPage })));
const RegisterPage = lazy(() => import('@/pages/RegisterPage').then((module) => ({ default: module.RegisterPage })));
const CustomerLoginPage = lazy(() => import('@/pages/auth/CustomerLoginPage').then((module) => ({ default: module.CustomerLoginPage })));
const CustomerRegisterPage = lazy(() => import('@/pages/auth/CustomerRegisterPage').then((module) => ({ default: module.CustomerRegisterPage })));
const AgentLoginPage = lazy(() => import('@/pages/auth/AgentLoginPage').then((module) => ({ default: module.AgentLoginPage })));
const AgentRegisterPage = lazy(() => import('@/pages/auth/AgentRegisterPage').then((module) => ({ default: module.AgentRegisterPage })));
const RecyclerLoginPage = lazy(() => import('@/pages/auth/RecyclerLoginPage').then((module) => ({ default: module.RecyclerLoginPage })));
const RecyclerRegisterPage = lazy(() => import('@/pages/auth/RecyclerRegisterPage').then((module) => ({ default: module.RecyclerRegisterPage })));
const AdminLoginPage = lazy(() => import('@/pages/auth/AdminLoginPage').then((module) => ({ default: module.AdminLoginPage })));
const ForgotPasswordPage = lazy(() => import('@/pages/auth/ForgotPasswordPage').then((module) => ({ default: module.ForgotPasswordPage })));
const ProfilePage = lazy(() => import('@/pages/auth/ProfilePage').then((module) => ({ default: module.ProfilePage })));
const VerificationPendingPage = lazy(() => import('@/pages/auth/VerificationPendingPage').then((module) => ({ default: module.VerificationPendingPage })));
const PickupRequestPage = lazy(() => import('@/pages/customer/PickupRequestPage').then((module) => ({ default: module.PickupRequestPage })));
const UploadImagePage = lazy(() => import('@/pages/customer/UploadImagePage').then((module) => ({ default: module.UploadImagePage })));
const CustomerAnalysisPage = lazy(() => import('@/pages/customer/CustomerAnalysisPage').then((module) => ({ default: module.CustomerAnalysisPage })));
const CustomerReusabilityPage = lazy(() => import('@/pages/customer/CustomerReusabilityPage').then((module) => ({ default: module.CustomerReusabilityPage })));
const CustomerRecoveryValuePage = lazy(() => import('@/pages/customer/CustomerRecoveryValuePage').then((module) => ({ default: module.CustomerRecoveryValuePage })));
const CustomerRecommendationsPage = lazy(() => import('@/pages/customer/CustomerRecommendationsPage').then((module) => ({ default: module.CustomerRecommendationsPage })));
const RecyclerDirectoryPage = lazy(() => import('@/pages/customer/RecyclerDirectoryPage').then((module) => ({ default: module.RecyclerDirectoryPage })));
const MyCollectionsPage = lazy(() => import('@/pages/customer/MyCollectionsPage').then((module) => ({ default: module.MyCollectionsPage })));
const AnalysisHistoryPage = lazy(() => import('@/pages/customer/AnalysisHistoryPage').then((module) => ({ default: module.AnalysisHistoryPage })));
const AgentDashboardPage = lazy(() => import('@/pages/portals/AgentDashboardPage').then((module) => ({ default: module.AgentDashboardPage })));
const RecyclerDashboardPage = lazy(() => import('@/pages/portals/RecyclerDashboardPage').then((module) => ({ default: module.RecyclerDashboardPage })));
const AdminDashboardPage = lazy(() => import('@/pages/portals/AdminDashboardPage').then((module) => ({ default: module.AdminDashboardPage })));

export default function App() {
  return (
    <>
      <ApiFeedbackOverlay />
      <Suspense fallback={<LoadingSpinner fullScreen label="Loading ReMatriX AI..." />}>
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

      {/* Verified partner operational portals */}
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

      </Route>

      {/* The administrator has a standalone portal and backend role-protected APIs. */}
      <Route element={<ProtectedRoute allowedRoles={[USER_ROLES.ADMINISTRATOR]} />}>
        <Route path={ROUTES.DASHBOARD_ADMIN} element={<AdminDashboardPage />} />
      </Route>

      <Route path="*" element={<Navigate to={ROUTES.HOME} replace />} />
        </Routes>
      </Suspense>
    </>
  );
}
