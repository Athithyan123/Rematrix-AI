import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { Mail, MapPin, Navigation, Phone, Truck, User } from 'lucide-react';
import { useAuth } from '@/hooks/useAuth';
import { AuthLayout } from '@/components/auth/AuthLayout';
import { FormField } from '@/components/auth/FormField';
import { PasswordInput } from '@/components/auth/PasswordInput';
import { FileUploadField } from '@/components/auth/FileUploadField';
import { Button } from '@/components/common/Button';
import { AlertBanner } from '@/components/common/AlertBanner';
import { ROUTES } from '@/utils/constants';
import {
  validateEmail,
  validateMobile,
  validatePassword,
  validatePasswordMatch,
} from '@/utils/validation';

export function AgentRegisterPage() {
  const { registerAgent } = useAuth();
  const navigate = useNavigate();

  const [form, setForm] = useState({
    full_name: '',
    email: '',
    mobile_number: '',
    password: '',
    confirm_password: '',
    address: '',
    service_area: '',
  });
  const [idDocs, setIdDocs] = useState([]);
  const [errors, setErrors] = useState({});
  const [serverError, setServerError] = useState('');
  const [isSubmitting, setIsSubmitting] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setServerError('');

    const nextErrors = {
      full_name: form.full_name.trim().length < 2 ? 'Full name is required.' : '',
      email: validateEmail(form.email),
      mobile_number: validateMobile(form.mobile_number),
      password: validatePassword(form.password),
      confirm_password: validatePasswordMatch(form.password, form.confirm_password),
      address: form.address.trim().length < 5 ? 'Please enter your complete street address.' : '',
      service_area: form.service_area.trim().length < 2 ? 'Service area is required.' : '',
      identification_document: idDocs.length === 0 ? 'Please upload your identification document.' : '',
    };

    if (Object.values(nextErrors).some(Boolean)) {
      setErrors(nextErrors);
      return;
    }

    setErrors({});
    setIsSubmitting(true);
    try {
      const formData = new FormData();
      formData.append('full_name', form.full_name.trim());
      formData.append('email', form.email.trim());
      formData.append('mobile_number', form.mobile_number.trim());
      formData.append('password', form.password);
      formData.append('confirm_password', form.confirm_password);
      formData.append('address', form.address.trim());
      formData.append('service_area', form.service_area.trim());
      formData.append('identification_document', idDocs[0]);

      await registerAgent(formData);
      navigate(ROUTES.VERIFICATION_PENDING, { replace: true });
    } catch (err) {
      setServerError(err.message || 'Unable to submit collecting agent application.');
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <AuthLayout
      eyebrow="Field Collection Onboarding"
      title="Collecting Agent Registration"
      subtitle="Apply to become a verified ReMatriX AI e-waste pickup agent. Identity verification is required before operational dispatch."
      highlights={[
        'Secure storage for government/agent ID proof',
        'Dedicated service-area route management',
        'Operational dashboard unlocked upon admin verification',
      ]}
    >
      <div className="mb-6">
        <span className="inline-flex items-center rounded-full bg-emerald-50 px-3 py-1 text-xs font-semibold text-[#14532D] ring-1 ring-[#10B981]/30">
          Collecting Agent Application
        </span>
        <h2 className="mt-3 text-2xl font-bold tracking-tight text-[#1F2937]">Register as a Collecting Agent</h2>
        <p className="mt-1 text-sm text-slate-600">All fields and identification document are required for verification.</p>
      </div>

      {serverError && <AlertBanner tone="error" message={serverError} className="mb-4" />}

      <form onSubmit={handleSubmit} className="space-y-4" noValidate>
        <div className="grid gap-4 sm:grid-cols-2">
          <FormField
            id="agent-full-name"
            label="Full Name"
            icon={User}
            value={form.full_name}
            onChange={(e) => setForm({ ...form, full_name: e.target.value })}
            placeholder="Samira Chen"
            error={errors.full_name}
            autoComplete="name"
          />
          <FormField
            id="agent-mobile"
            label="Mobile Number"
            type="tel"
            icon={Phone}
            value={form.mobile_number}
            onChange={(e) => setForm({ ...form, mobile_number: e.target.value })}
            placeholder="+1 555 241 8840"
            error={errors.mobile_number}
            autoComplete="tel"
          />
        </div>

        <div className="grid gap-4 sm:grid-cols-2">
          <FormField
            id="agent-email"
            label="Email Address"
            type="email"
            icon={Mail}
            value={form.email}
            onChange={(e) => setForm({ ...form, email: e.target.value })}
            placeholder="agent@logistics.org"
            error={errors.email}
            autoComplete="email"
          />
          <FormField
            id="agent-service-area"
            label="Service Area / Zone"
            icon={Navigation}
            value={form.service_area}
            onChange={(e) => setForm({ ...form, service_area: e.target.value })}
            placeholder="e.g., Metro North & Tech Park"
            error={errors.service_area}
          />
        </div>

        <FormField
          id="agent-address"
          label="Address"
          icon={MapPin}
          multiline
          rows={2}
          value={form.address}
          onChange={(e) => setForm({ ...form, address: e.target.value })}
          placeholder="420 Greenway Ave, Suite 12, Metro City"
          error={errors.address}
        />

        <div className="grid gap-4 sm:grid-cols-2">
          <PasswordInput
            id="agent-password"
            label="Password"
            value={form.password}
            onChange={(e) => setForm({ ...form, password: e.target.value })}
            error={errors.password}
            hint="Min 8 chars, letters + numbers"
            autoComplete="new-password"
          />
          <PasswordInput
            id="agent-confirm-password"
            label="Confirm Password"
            value={form.confirm_password}
            onChange={(e) => setForm({ ...form, confirm_password: e.target.value })}
            error={errors.confirm_password}
            autoComplete="new-password"
          />
        </div>

        <FileUploadField
          id="agent-id-document"
          label="Identification Document (Gov ID / Driver License / Badge)"
          helperText="Accepted: PDF, PNG, JPG, WEBP up to 20 MB"
          files={idDocs}
          multiple={false}
          onChange={setIdDocs}
          error={errors.identification_document}
        />

        <Button type="submit" variant="brand" size="lg" icon={Truck} isLoading={isSubmitting} className="w-full">
          Submit Collecting Agent Application
        </Button>
      </form>

      <div className="mt-6 flex flex-wrap items-center justify-between gap-2 border-t border-slate-100 pt-5 text-xs text-slate-600">
        <span>
          Already registered?{' '}
          <Link to={ROUTES.LOGIN_AGENT} className="font-semibold text-[#14532D] hover:underline">
            Collecting Agent Sign In
          </Link>
        </span>
        <Link to={ROUTES.REGISTER} className="font-medium text-slate-500 hover:text-[#14532D]">
          Other Registration Roles
        </Link>
      </div>
    </AuthLayout>
  );
}
