import { useState } from 'react';
import { Link } from 'react-router-dom';
import { KeyRound, Mail, Send } from 'lucide-react';
import { authService } from '@/services/authService';
import { AuthLayout } from '@/components/auth/AuthLayout';
import { FormField } from '@/components/auth/FormField';
import { PasswordInput } from '@/components/auth/PasswordInput';
import { Button } from '@/components/common/Button';
import { AlertBanner } from '@/components/common/AlertBanner';
import { ROUTES } from '@/utils/constants';
import { validateEmail, validatePassword, validatePasswordMatch } from '@/utils/validation';

export function ForgotPasswordPage() {
  const [step, setStep] = useState('request'); // 'request' | 'reset' | 'done'
  const [email, setEmail] = useState('');
  const [token, setToken] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [errors, setErrors] = useState({});
  const [serverError, setServerError] = useState('');
  const [infoMessage, setInfoMessage] = useState('');
  const [isSubmitting, setIsSubmitting] = useState(false);

  const handleRequestSubmit = async (e) => {
    e.preventDefault();
    setServerError('');
    const emailErr = validateEmail(email);
    if (emailErr) {
      setErrors({ email: emailErr });
      return;
    }
    setErrors({});
    setIsSubmitting(true);
    try {
      const res = await authService.forgotPassword(email.trim());
      setInfoMessage(res.message);
      setStep('reset');
    } catch (err) {
      setServerError(err.message || 'Unable to process password reset request.');
    } finally {
      setIsSubmitting(false);
    }
  };

  const handleResetSubmit = async (e) => {
    e.preventDefault();
    setServerError('');
    const nextErrors = {
      token: token.trim().length < 12 ? 'Please enter the reset token from your email.' : '',
      newPassword: validatePassword(newPassword),
      confirmPassword: validatePasswordMatch(newPassword, confirmPassword),
    };

    if (Object.values(nextErrors).some(Boolean)) {
      setErrors(nextErrors);
      return;
    }

    setErrors({});
    setIsSubmitting(true);
    try {
      const res = await authService.resetPassword({
        token: token.trim(),
        new_password: newPassword,
        confirm_password: confirmPassword,
      });
      setInfoMessage(res.message);
      setStep('done');
    } catch (err) {
      setServerError(err.message || 'Invalid or expired reset token.');
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <AuthLayout
      eyebrow="Account Recovery"
      title="Reset Your Password"
      subtitle="Request a single-use cryptographic reset token and restore access across any ReMatriX AI role portal."
      highlights={[
        'Time-limited SHA-256 hashed reset tokens',
        'Automatic revocation of prior JWT sessions',
        'Strong bcrypt password enforcement',
      ]}
    >
      <div className="mb-6">
        <span className="inline-flex items-center rounded-full bg-emerald-50 px-3 py-1 text-xs font-semibold text-[#14532D] ring-1 ring-[#10B981]/30">
          Password Recovery Workflow
        </span>
        <h2 className="mt-3 text-2xl font-bold tracking-tight text-[#1F2937]">
          {step === 'request'
            ? 'Forgot your password?'
            : step === 'reset'
              ? 'Enter Reset Token & New Password'
              : 'Password Reset Complete'}
        </h2>
      </div>

      {serverError && <AlertBanner tone="error" message={serverError} className="mb-4" />}
      {infoMessage && <AlertBanner tone="success" message={infoMessage} className="mb-4" />}

      {step === 'request' && (
        <form onSubmit={handleRequestSubmit} className="space-y-4" noValidate>
          <FormField
            id="forgot-email"
            label="Registered Email Address"
            type="email"
            icon={Mail}
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            placeholder="account@organization.com"
            error={errors.email}
            autoComplete="email"
          />
          <Button type="submit" variant="brand" size="lg" icon={Send} isLoading={isSubmitting} className="w-full">
            Send Password Reset Token
          </Button>
          <div className="text-right">
            <button
              type="button"
              onClick={() => setStep('reset')}
              className="text-xs font-semibold text-[#14532D] hover:underline"
            >
              Already have a reset token?
            </button>
          </div>
        </form>
      )}

      {step === 'reset' && (
        <form onSubmit={handleResetSubmit} className="space-y-4" noValidate>
          <FormField
            id="reset-token"
            label="Password Reset Token"
            icon={KeyRound}
            value={token}
            onChange={(e) => setToken(e.target.value)}
            placeholder="Paste reset token"
            error={errors.token}
          />
          <PasswordInput
            id="reset-new-password"
            label="New Password"
            value={newPassword}
            onChange={(e) => setNewPassword(e.target.value)}
            error={errors.newPassword}
            hint="Minimum 8 characters with letters and at least one number"
            autoComplete="new-password"
          />
          <PasswordInput
            id="reset-confirm-password"
            label="Confirm New Password"
            value={confirmPassword}
            onChange={(e) => setConfirmPassword(e.target.value)}
            error={errors.confirmPassword}
            autoComplete="new-password"
          />
          <Button type="submit" variant="brand" size="lg" isLoading={isSubmitting} className="w-full">
            Reset Password
          </Button>
        </form>
      )}

      {step === 'done' && (
        <div className="space-y-4">
          <p className="text-sm text-slate-600">
            Your password has been updated and older sessions were invalidated. Please sign in using your role portal.
          </p>
          <Link to={ROUTES.LOGIN}>
            <Button variant="brand" size="lg" className="w-full">
              Go to Sign In Portals
            </Button>
          </Link>
        </div>
      )}

      <div className="mt-6 border-t border-slate-100 pt-5 text-xs text-slate-500">
        Remembered your credentials?{' '}
        <Link to={ROUTES.LOGIN} className="font-semibold text-[#14532D] hover:underline">
          Return to Login
        </Link>
      </div>
    </AuthLayout>
  );
}
