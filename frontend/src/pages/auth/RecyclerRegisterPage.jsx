import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { Building2, Factory, Mail, MapPin, Phone, User } from 'lucide-react';
import { useAuth } from '@/hooks/useAuth';
import { AuthLayout } from '@/components/auth/AuthLayout';
import { FormField } from '@/components/auth/FormField';
import { PasswordInput } from '@/components/auth/PasswordInput';
import { FileUploadField } from '@/components/auth/FileUploadField';
import { Button } from '@/components/common/Button';
import { AlertBanner } from '@/components/common/AlertBanner';
import { COMPONENT_CATEGORIES, EWASTE_CATEGORIES, RECYCLING_SERVICES, ROUTES } from '@/utils/constants';
import {
  validateEmail,
  validateMobile,
  validatePassword,
  validatePasswordMatch,
} from '@/utils/validation';

export function RecyclerRegisterPage() {
  const { registerRecycler } = useAuth();
  const navigate = useNavigate();

  const [form, setForm] = useState({
    organization_name: '',
    contact_person: '',
    email: '',
    mobile_number: '',
    password: '',
    confirm_password: '',
    address: '',
    service_location: '',
  });
  const [selectedCategories, setSelectedCategories] = useState([
    'Printed Circuit Boards (PCBs)',
    'ICs & Microprocessors',
  ]);
  const [selectedComponents, setSelectedComponents] = useState([
    'CPU',
    'Motherboard',
    'Circuit board',
  ]);
  const [selectedServices, setSelectedServices] = useState([
    'Component Harvesting',
    'PCB Precious Metal Recovery',
  ]);
  const [businessDocs, setBusinessDocs] = useState([]);
  const [errors, setErrors] = useState({});
  const [serverError, setServerError] = useState('');
  const [isSubmitting, setIsSubmitting] = useState(false);

  const toggleCategory = (category) => {
    setSelectedCategories((prev) =>
      prev.includes(category) ? prev.filter((item) => item !== category) : [...prev, category]
    );
  };

  const toggleItem = (setter, value) => {
    setter((prev) => (prev.includes(value) ? prev.filter((item) => item !== value) : [...prev, value]));
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setServerError('');

    const nextErrors = {
      organization_name:
        form.organization_name.trim().length < 2 ? 'Organization name is required.' : '',
      contact_person: form.contact_person.trim().length < 2 ? 'Contact person name is required.' : '',
      email: validateEmail(form.email),
      mobile_number: validateMobile(form.mobile_number),
      password: validatePassword(form.password),
      confirm_password: validatePasswordMatch(form.password, form.confirm_password),
      address: form.address.trim().length < 5 ? 'Facility address is required.' : '',
      service_location:
        form.service_location.trim().length < 2 ? 'Service location / region is required.' : '',
      accepted_categories:
        selectedCategories.length === 0 ? 'Select at least one accepted e-waste category.' : '',
      recycling_services:
        selectedServices.length === 0 ? 'Select at least one recycling service offered.' : '',
      business_documents:
        businessDocs.length === 0 ? 'Upload at least one business verification document.' : '',
    };

    if (Object.values(nextErrors).some(Boolean)) {
      setErrors(nextErrors);
      return;
    }

    setErrors({});
    setIsSubmitting(true);
    try {
      const formData = new FormData();
      formData.append('organization_name', form.organization_name.trim());
      formData.append('contact_person', form.contact_person.trim());
      formData.append('email', form.email.trim());
      formData.append('mobile_number', form.mobile_number.trim());
      formData.append('password', form.password);
      formData.append('confirm_password', form.confirm_password);
      formData.append('address', form.address.trim());
      formData.append('service_location', form.service_location.trim());
      formData.append('accepted_categories', JSON.stringify(selectedCategories));
      formData.append('accepted_component_categories', JSON.stringify(selectedComponents));
      formData.append('recycling_services', JSON.stringify(selectedServices));
      businessDocs.forEach((doc) => formData.append('business_documents', doc));

      await registerRecycler(formData);
      navigate(ROUTES.VERIFICATION_PENDING, { replace: true });
    } catch (err) {
      setServerError(err.message || 'Unable to submit recycler organization application.');
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <AuthLayout
      eyebrow="Recycler Partner Onboarding"
      title="Recycler Organization Registration"
      subtitle="Join the ReMatriX AI network to receive pre-graded electronic components and certified PCB recovery batches."
      highlights={[
        'Category-based matching for reusable chips & scrap',
        'Business license & environmental permit verification',
        'Operational portal activates upon admin approval',
      ]}
    >
      <div className="mb-6">
        <span className="inline-flex items-center rounded-full bg-emerald-50 px-3 py-1 text-xs font-semibold text-[#14532D] ring-1 ring-[#10B981]/30">
          Recycler Application
        </span>
        <h2 className="mt-3 text-2xl font-bold tracking-tight text-[#1F2937]">
          Register Recycling Facility
        </h2>
        <p className="mt-1 text-sm text-slate-600">
          Provide organization details, accepted e-waste categories, and compliance documents.
        </p>
      </div>

      {serverError && <AlertBanner tone="error" message={serverError} className="mb-4" />}

      <form onSubmit={handleSubmit} className="space-y-4" noValidate>
        <div className="grid gap-4 sm:grid-cols-2">
          <FormField
            id="recycler-org-name"
            label="Organization Name"
            icon={Building2}
            value={form.organization_name}
            onChange={(e) => setForm({ ...form, organization_name: e.target.value })}
            placeholder="EcoSilicon Recovery Ltd."
            error={errors.organization_name}
          />
          <FormField
            id="recycler-contact-person"
            label="Contact Person"
            icon={User}
            value={form.contact_person}
            onChange={(e) => setForm({ ...form, contact_person: e.target.value })}
            placeholder="Priya Nair"
            error={errors.contact_person}
          />
        </div>

        <div className="grid gap-4 sm:grid-cols-2">
          <FormField
            id="recycler-email"
            label="Business Email"
            type="email"
            icon={Mail}
            value={form.email}
            onChange={(e) => setForm({ ...form, email: e.target.value })}
            placeholder="compliance@ecosilicon.com"
            error={errors.email}
            autoComplete="email"
          />
          <FormField
            id="recycler-mobile"
            label="Mobile Number"
            type="tel"
            icon={Phone}
            value={form.mobile_number}
            onChange={(e) => setForm({ ...form, mobile_number: e.target.value })}
            placeholder="+1 555 839 1029"
            error={errors.mobile_number}
            autoComplete="tel"
          />
        </div>

        <div className="grid gap-4 sm:grid-cols-2">
          <FormField
            id="recycler-address"
            label="Facility Address"
            icon={MapPin}
            multiline
            rows={2}
            value={form.address}
            onChange={(e) => setForm({ ...form, address: e.target.value })}
            placeholder="780 Circular Industrial Park, Bldg 4"
            error={errors.address}
          />
          <FormField
            id="recycler-service-location"
            label="Service Location / Coverage Area"
            icon={MapPin}
            multiline
            rows={2}
            value={form.service_location}
            onChange={(e) => setForm({ ...form, service_location: e.target.value })}
            placeholder="Bengaluru, Chennai & Regional Pickup"
            error={errors.service_location}
          />
        </div>

        <div>
          <span className="mb-2 block text-xs font-semibold text-[#1F2937]">
            Accepted E-Waste Categories
          </span>
          <div className="grid gap-2 sm:grid-cols-2">
            {EWASTE_CATEGORIES.map((category) => {
              const checked = selectedCategories.includes(category);
              return (
                <label
                  key={category}
                  className={`flex cursor-pointer items-center gap-2.5 rounded-xl border px-3 py-2 text-xs font-medium transition-colors ${
                    checked
                      ? 'border-[#10B981] bg-emerald-50 text-[#14532D]'
                      : 'border-slate-200 bg-[#F8FAFC] text-slate-600 hover:border-slate-300'
                  }`}
                >
                  <input
                    type="checkbox"
                    checked={checked}
                    onChange={() => toggleCategory(category)}
                    className="h-4 w-4 rounded accent-[#14532D]"
                  />
                  <span>{category}</span>
                </label>
              );
            })}
          </div>
          {errors.accepted_categories && (
            <p className="mt-1 text-xs font-medium text-rose-600">{errors.accepted_categories}</p>
          )}
        </div>

        <div>
          <span className="mb-2 block text-xs font-semibold text-[#1F2937]">
            Accepted Component Categories
          </span>
          <div className="grid gap-2 sm:grid-cols-2">
            {COMPONENT_CATEGORIES.map((comp) => {
              const checked = selectedComponents.includes(comp);
              return (
                <label
                  key={comp}
                  className={`flex cursor-pointer items-center gap-2.5 rounded-xl border px-3 py-2 text-xs font-medium transition-colors ${
                    checked
                      ? 'border-[#10B981] bg-emerald-50 text-[#14532D]'
                      : 'border-slate-200 bg-[#F8FAFC] text-slate-600 hover:border-slate-300'
                  }`}
                >
                  <input
                    type="checkbox"
                    checked={checked}
                    onChange={() => toggleItem(setSelectedComponents, comp)}
                    className="h-4 w-4 rounded accent-[#14532D]"
                  />
                  <span>{comp}</span>
                </label>
              );
            })}
          </div>
        </div>

        <div>
          <span className="mb-2 block text-xs font-semibold text-[#1F2937]">
            Recycling Services Offered
          </span>
          <div className="grid gap-2 sm:grid-cols-2">
            {RECYCLING_SERVICES.map((srv) => {
              const checked = selectedServices.includes(srv);
              return (
                <label
                  key={srv}
                  className={`flex cursor-pointer items-center gap-2.5 rounded-xl border px-3 py-2 text-xs font-medium transition-colors ${
                    checked
                      ? 'border-[#10B981] bg-emerald-50 text-[#14532D]'
                      : 'border-slate-200 bg-[#F8FAFC] text-slate-600 hover:border-slate-300'
                  }`}
                >
                  <input
                    type="checkbox"
                    checked={checked}
                    onChange={() => toggleItem(setSelectedServices, srv)}
                    className="h-4 w-4 rounded accent-[#14532D]"
                  />
                  <span>{srv}</span>
                </label>
              );
            })}
          </div>
          {errors.recycling_services && (
            <p className="mt-1 text-xs font-medium text-rose-600">{errors.recycling_services}</p>
          )}
        </div>

        <div className="grid gap-4 sm:grid-cols-2">
          <PasswordInput
            id="recycler-password"
            label="Password"
            value={form.password}
            onChange={(e) => setForm({ ...form, password: e.target.value })}
            error={errors.password}
            hint="Min 8 chars, letters + numbers"
            autoComplete="new-password"
          />
          <PasswordInput
            id="recycler-confirm-password"
            label="Confirm Password"
            value={form.confirm_password}
            onChange={(e) => setForm({ ...form, confirm_password: e.target.value })}
            error={errors.confirm_password}
            autoComplete="new-password"
          />
        </div>

        <FileUploadField
          id="recycler-business-docs"
          label="Business Verification Documents (Registration Certificate, E-Waste Permit)"
          helperText="Accepted: PDF, PNG, JPG, WEBP · Multiple files supported"
          files={businessDocs}
          multiple={true}
          onChange={setBusinessDocs}
          error={errors.business_documents}
        />

        <Button type="submit" variant="brand" size="lg" icon={Factory} isLoading={isSubmitting} className="w-full">
          Submit Recycler Application
        </Button>
      </form>

      <div className="mt-6 flex flex-wrap items-center justify-between gap-2 border-t border-slate-100 pt-5 text-xs text-slate-600">
        <span>
          Already registered?{' '}
          <Link to={ROUTES.LOGIN_RECYCLER} className="font-semibold text-[#14532D] hover:underline">
            Recycler Sign In
          </Link>
        </span>
        <Link to={ROUTES.REGISTER} className="font-medium text-slate-500 hover:text-[#14532D]">
          Other Registration Roles
        </Link>
      </div>
    </AuthLayout>
  );
}
