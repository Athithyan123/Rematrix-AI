import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { Mail, Phone, User, UserPlus } from 'lucide-react';
import { useAuth } from '@/hooks/useAuth';
import { AuthLayout } from '@/components/auth/AuthLayout';
import { FormField } from '@/components/auth/FormField';
import { PasswordInput } from '@/components/auth/PasswordInput';
import { Button } from '@/components/common/Button';
import { AlertBanner } from '@/components/common/AlertBanner';
import { ROUTES } from '@/utils/constants';
import {
  validateEmail,
  validateMobile,
  validatePassword,
  validatePasswordMatch,
} from '@/utils/validation';

export function CustomerRegisterPage() {
  const { registerCustomer } = useAuth();
  const navigate = useNavigate();

  const [form, setForm] = useState({
    full_name: '',
    email: '',
    mobile_number: '',
    password: '',
    confirm_password: '',
  });
  const [errors, setErrors] = useState({});
  const [serverError, setServerError] = useState('');
  const [isSubmitting, setIsSubmitting] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setServerError('');

    const nextErrors = {
      full_name: form.full_name.trim().length < 2 ? 'Full name must be at least 2 characters.' : '',
      email: validateEmail(form.email),
      mobile_number: validateMobile(form.mobile_number),
      password: validatePassword(form.password),
      confirm_password: validatePasswordMatch(form.password, form.confirm_password),
    };

    if (Object.values(nextErrors).some(Boolean)) {
      setErrors(nextErrors);
      return;
    }

    setErrors({});
    setIsSubmitting(true);
    try {
      await registerCustomer({
        full_name: form.full_name.trim(),
        email: form.email.trim(),
        mobile_number: form.mobile_number.trim(),
        password: form.password,
        confirm_password: form.confirm_password,
      });
      navigate(ROUTES.DASHBOARD, { replace: true });
    } catch (err) {
      setServerError(err.message || 'Unable to register customer account.');
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <AuthLayout
      eyebrow="Customer Onboarding"
      title="Create a Customer Account"
      subtitle="Upload retired PCBs, inspect AI component reusability scores, and connect with verified collecting agents."
    >
      <div className="mb-6">
        <span className="inline-flex items-center rounded-full bg-emerald-50 px-3 py-1 text-xs font-semibold text-[#14532D] ring-1 ring-[#10B981]/30">
          Customer Registration
        </span>
        <h2 className="mt-3 text-2xl font-bold tracking-tight text-[#1F2937]">Get Started as a Customer</h2>
        <p className="mt-1 text-sm text-slate-600">Instant access to PCB inspection and recovery valuation.</p>
      </div>

      {serverError && <AlertBanner tone="error" message={serverError} className="mb-4" />}

      <form onSubmit={handleSubmit} className="space-y-4" noValidate>
        <FormField
          id="customer-full-name"
          label="Full Name"
          icon={User}
          value={form.full_name}
          onChange={(e) => setForm({ ...form, full_name: e.target.value })}
          placeholder="Alex Rivera"
          error={errors.full_name}
          autoComplete="name"
        />

        <div className="grid gap-4 sm:grid-cols-2">
          <FormField
            id="customer-email"
            label="Email Address"
            type="email"
            icon={Mail}
            value={form.email}
            onChange={(e) => setForm({ ...form, email: e.target.value })}
            placeholder="alex@example.com"
            error={errors.email}
            autoComplete="email"
          />
          <FormField
            id="customer-mobile"
            label="Mobile Number"
            type="tel"
            icon={Phone}
            value={form.mobile_number}
            onChange={(e) => setForm({ ...form, mobile_number: e.target.value })}
            placeholder="+1 555 019 2834"
            error={errors.mobile_number}
            autoComplete="tel"
          />
        </div>

        <div className="grid gap-4 sm:grid-cols-2">
          <PasswordInput
            id="customer-password"
            label="Password"
            value={form.password}
            onChange={(e) => setForm({ ...form, password: e.target.value })}
            error={errors.password}
            hint="Min 8 chars, letters + numbers"
            autoComplete="new-password"
          />
          <PasswordInput
            id="customer-confirm-password"
            label="Confirm Password"
            value={form.confirm_password}
            onChange={(e) => setForm({ ...form, confirm_password: e.target.value })}
            error={errors.confirm_password}
            autoComplete="new-password"
          />
        </div>

        <Button type="submit" variant="brand" size="lg" icon={UserPlus} isLoading={isSubmitting} className="w-full">
          Create Customer Account
        </Button>
      </form>

      <div className="mt-6 flex flex-wrap items-center justify-between gap-2 border-t border-slate-100 pt-5 text-xs text-slate-600">
        <span>
          Already have a customer account?{' '}
          <Link to={ROUTES.LOGIN_CUSTOMER} className="font-semibold text-[#14532D] hover:underline">
            Customer Sign In
          </Link>
        </span>
        <Link to={ROUTES.REGISTER} className="font-medium text-slate-500 hover:text-[#14532D]">
          Other Registration Roles
        </Link>
      </div>
    </AuthLayout>
  );
}
