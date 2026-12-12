import { useState } from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import { LogIn, Mail } from 'lucide-react';
import { useAuth } from '@/hooks/useAuth';
import { AuthLayout } from '@/components/auth/AuthLayout';
import { FormField } from '@/components/auth/FormField';
import { PasswordInput } from '@/components/auth/PasswordInput';
import { Button } from '@/components/common/Button';
import { AlertBanner } from '@/components/common/AlertBanner';
import { getRoleHomeRoute, ROUTES } from '@/utils/constants';
import { validateEmail } from '@/utils/validation';

/**
 * Reusable parameterized login view shared across Customer, Collecting Agent,
 * Recycler, and Administrator login routes.
 */
export function RoleLoginView({
  expectedRole,
  portalBadge,
  title,
  subtitle,
  registerPath,
  registerLabel,
  highlights,
}) {
  const { login } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();

  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [fieldErrors, setFieldErrors] = useState({});
  const [serverError, setServerError] = useState('');
  const [isSubmitting, setIsSubmitting] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setServerError('');

    const emailErr = validateEmail(email);
    const pwdErr = password ? '' : 'Password is required.';
    if (emailErr || pwdErr) {
      setFieldErrors({ email: emailErr, password: pwdErr });
      return;
    }

    setFieldErrors({});
    setIsSubmitting(true);
    try {
      const result = await login({
        email: email.trim(),
        password,
        expected_role: expectedRole,
      });
      const defaultRoute = getRoleHomeRoute(result.user);
      const fromPath = location.state?.from?.pathname;
      const destination =
        defaultRoute === ROUTES.VERIFICATION_PENDING ? defaultRoute : fromPath || defaultRoute;
      navigate(destination, { replace: true });
    } catch (err) {
      setServerError(err.message || 'Authentication failed. Please check your credentials.');
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <AuthLayout eyebrow={portalBadge} title={title} subtitle={subtitle} highlights={highlights}>
      <div className="mb-6">
        <span className="inline-flex items-center rounded-full bg-emerald-50 px-3 py-1 text-xs font-semibold text-[#14532D] ring-1 ring-[#10B981]/30">
          {portalBadge}
        </span>
        <h2 className="mt-3 text-2xl font-bold tracking-tight text-[#1F2937]">{title}</h2>
        <p className="mt-1 text-sm text-slate-600">{subtitle}</p>
      </div>

      {serverError && (
        <AlertBanner tone="error" title="Sign-in Failed" message={serverError} className="mb-5" />
      )}

      <form onSubmit={handleSubmit} className="space-y-4" noValidate>
        <FormField
          id="login-email"
          label="Email Address"
          type="email"
          icon={Mail}
          value={email}
          onChange={(e) => setEmail(e.target.value)}
          placeholder="name@organization.com"
          error={fieldErrors.email}
          autoComplete="email"
        />

        <PasswordInput
          id="login-password"
          label="Password"
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          error={fieldErrors.password}
          autoComplete="current-password"
        />

        <div className="flex items-center justify-between text-xs">
          <Link to={ROUTES.FORGOT_PASSWORD} className="font-semibold text-[#14532D] hover:text-[#10B981]">
            Forgot password?
          </Link>
        </div>

        <Button type="submit" variant="brand" size="lg" icon={LogIn} isLoading={isSubmitting} className="w-full">
          Sign In
        </Button>
      </form>

      <div className="mt-6 flex flex-wrap items-center justify-between gap-2 border-t border-slate-100 pt-5 text-xs text-slate-600">
        {registerPath ? (
          <span>
            New to this portal?{' '}
            <Link to={registerPath} className="font-semibold text-[#14532D] hover:underline">
              {registerLabel}
            </Link>
          </span>
        ) : (
          <span>Administrator accounts are provisioned via secure CLI.</span>
        )}
        <Link to={ROUTES.LOGIN} className="font-medium text-slate-500 hover:text-[#14532D]">
          All Login Portals
        </Link>
      </div>
    </AuthLayout>
  );
}
