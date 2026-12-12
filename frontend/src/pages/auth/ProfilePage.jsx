import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  ArrowLeft,
  Building2,
  CheckCircle2,
  FileText,
  KeyRound,
  LogOut,
  Mail,
  MapPin,
  Navigation,
  Phone,
  Save,
  ShieldCheck,
  User,
} from 'lucide-react';
import { useAuth } from '@/hooks/useAuth';
import { authService } from '@/services/authService';
import { BrandLogo } from '@/components/common/BrandLogo';
import { Badge } from '@/components/common/Badge';
import { Button } from '@/components/common/Button';
import { AlertBanner } from '@/components/common/AlertBanner';
import { FormField } from '@/components/auth/FormField';
import { PasswordInput } from '@/components/auth/PasswordInput';
import { COMPONENT_CATEGORIES, EWASTE_CATEGORIES, RECYCLING_SERVICES, ROLE_META, ROUTES, USER_ROLES } from '@/utils/constants';
import { formatDateTime } from '@/utils/formatters';
import { validateMobile, validatePassword, validatePasswordMatch } from '@/utils/validation';

export function ProfilePage() {
  const { user, refreshProfile, logout, roleHomeRoute } = useAuth();

  const [profileForm, setProfileForm] = useState({
    full_name: '',
    mobile_number: '',
    address: '',
    service_area: '',
    organization_name: '',
    contact_person: '',
    service_location: '',
    accepted_categories: [],
    accepted_component_categories: [],
    recycling_services: [],
  });
  const [profileMessage, setProfileMessage] = useState('');
  const [profileError, setProfileError] = useState('');
  const [savingProfile, setSavingProfile] = useState(false);

  const [pwdForm, setPwdForm] = useState({
    current_password: '',
    new_password: '',
    confirm_password: '',
  });
  const [pwdMessage, setPwdMessage] = useState('');
  const [pwdError, setPwdError] = useState('');
  const [savingPwd, setSavingPwd] = useState(false);

  const [verifyToken, setVerifyToken] = useState('');
  const [verifyStatusMsg, setVerifyStatusMsg] = useState('');
  const [verifyError, setVerifyError] = useState('');

  useEffect(() => {
    if (!user) return;
    setProfileForm({
      full_name: user.full_name || '',
      mobile_number: user.mobile_number || '',
      address: user.agent_profile?.address || user.recycler_profile?.address || '',
      service_area: user.agent_profile?.service_area || '',
      organization_name: user.recycler_profile?.organization_name || '',
      contact_person: user.recycler_profile?.contact_person || '',
      service_location: user.recycler_profile?.service_location || '',
      accepted_categories: user.recycler_profile?.accepted_categories || [],
      accepted_component_categories: user.recycler_profile?.accepted_component_categories || [],
      recycling_services: user.recycler_profile?.recycling_services || [],
    });
  }, [user]);

  const handleProfileSave = async (e) => {
    e.preventDefault();
    setProfileError('');
    setProfileMessage('');

    const mobileErr = validateMobile(profileForm.mobile_number);
    if (mobileErr) {
      setProfileError(mobileErr);
      return;
    }

    setSavingProfile(true);
    try {
      const payload = {
        full_name: profileForm.full_name,
        mobile_number: profileForm.mobile_number,
      };
      if (user.role === USER_ROLES.COLLECTING_AGENT) {
        payload.address = profileForm.address;
        payload.service_area = profileForm.service_area;
      }
      if (user.role === USER_ROLES.RECYCLER) {
        payload.organization_name = profileForm.organization_name;
        payload.contact_person = profileForm.contact_person;
        payload.address = profileForm.address;
        payload.service_location = profileForm.service_location || profileForm.address;
        payload.accepted_categories = profileForm.accepted_categories;
        payload.accepted_component_categories = profileForm.accepted_component_categories;
        payload.recycling_services = profileForm.recycling_services;
      }
      await authService.updateProfile(payload);
      await refreshProfile();
      setProfileMessage('Profile details updated in MongoDB.');
    } catch (err) {
      setProfileError(err.message || 'Unable to update profile.');
    } finally {
      setSavingProfile(false);
    }
  };

  const handlePasswordChange = async (e) => {
    e.preventDefault();
    setPwdError('');
    setPwdMessage('');

    const strengthErr = validatePassword(pwdForm.new_password);
    const matchErr = validatePasswordMatch(pwdForm.new_password, pwdForm.confirm_password);
    if (strengthErr || matchErr) {
      setPwdError(strengthErr || matchErr);
      return;
    }

    setSavingPwd(true);
    try {
      const res = await authService.changePassword(pwdForm);
      setPwdMessage(res.message || 'Password updated. Please use your new password next sign in.');
      setPwdForm({ current_password: '', new_password: '', confirm_password: '' });
    } catch (err) {
      setPwdError(err.message || 'Unable to change password.');
    } finally {
      setSavingPwd(false);
    }
  };

  const handleVerifyEmail = async (e) => {
    e.preventDefault();
    setVerifyError('');
    setVerifyStatusMsg('');
    try {
      await authService.verifyEmail(verifyToken.trim());
      await refreshProfile();
      setVerifyStatusMsg('Email ownership verified.');
      setVerifyToken('');
    } catch (err) {
      setVerifyError(err.message || 'Invalid verification token.');
    }
  };

  const toggleCategory = (category) => {
    setProfileForm((prev) => ({
      ...prev,
      accepted_categories: prev.accepted_categories.includes(category)
        ? prev.accepted_categories.filter((c) => c !== category)
        : [...prev.accepted_categories, category],
    }));
  };

  const verificationTone =
    user?.verification_status === 'VERIFIED'
      ? 'success'
      : user?.verification_status === 'REJECTED'
        ? 'danger'
        : 'warning';

  return (
    <div className="min-h-screen bg-[#F8FAFC] text-[#1F2937]">
      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto flex h-16 max-w-6xl items-center justify-between px-4 sm:px-6 lg:px-8">
          <Link to={ROUTES.HOME}>
            <BrandLogo variant="light" size="sm" />
          </Link>

          <div className="flex items-center gap-3">
            <Link to={roleHomeRoute}>
              <Button variant="brandOutline" size="sm" icon={ArrowLeft}>
                Dashboard
              </Button>
            </Link>
            <Button
              variant="outline"
              size="sm"
              className="border-slate-300 text-slate-700 hover:bg-slate-100"
              icon={LogOut}
              onClick={logout}
            >
              Logout
            </Button>
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-6xl space-y-6 px-4 py-8 sm:px-6 lg:px-8">
        {/* Profile Header Card */}
        <section className="flex flex-wrap items-center justify-between gap-4 rounded-3xl border border-slate-200 bg-white p-6 shadow-sm">
          <div className="flex items-center gap-4">
            <div className="flex h-14 w-14 items-center justify-center rounded-2xl bg-[#14532D] text-white">
              <User className="h-7 w-7" />
            </div>
            <div>
              <div className="flex flex-wrap items-center gap-2">
                <h1 className="text-xl font-bold text-[#1F2937]">{user?.full_name}</h1>
                <Badge tone="info">{ROLE_META[user?.role]?.label || user?.role}</Badge>
                <Badge tone={verificationTone}>{user?.verification_status}</Badge>
              </div>
              <p className="mt-1 text-xs text-slate-500">
                {user?.email} · Joined {formatDateTime(user?.created_at)}
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2 text-xs">
            {user?.is_email_verified ? (
              <Badge tone="success">
                <CheckCircle2 className="h-3.5 w-3.5" />
                Email Verified
              </Badge>
            ) : (
              <Badge tone="warning">Email Unverified</Badge>
            )}
          </div>
        </section>

        <div className="grid gap-6 lg:grid-cols-12">
          {/* Edit Profile & Role Details */}
          <section className="rounded-3xl border border-slate-200 bg-white p-6 shadow-sm lg:col-span-7">
            <h2 className="text-lg font-bold text-[#1F2937]">Account &amp; Role Profile</h2>
            <p className="mt-1 text-xs text-slate-500">
              Centralized identity synced with your role-specific operational profile.
            </p>

            {profileError && <AlertBanner tone="error" message={profileError} className="mt-4" />}
            {profileMessage && <AlertBanner tone="success" message={profileMessage} className="mt-4" />}

            <form onSubmit={handleProfileSave} className="mt-5 space-y-4">
              <div className="grid gap-4 sm:grid-cols-2">
                <FormField
                  id="profile-name"
                  label={user?.role === USER_ROLES.RECYCLER ? 'Contact Person' : 'Full Name'}
                  icon={User}
                  value={user?.role === USER_ROLES.RECYCLER ? profileForm.contact_person : profileForm.full_name}
                  onChange={(e) =>
                    setProfileForm({
                      ...profileForm,
                      full_name: e.target.value,
                      contact_person: e.target.value,
                    })
                  }
                />
                <FormField
                  id="profile-mobile"
                  label="Mobile Number"
                  icon={Phone}
                  value={profileForm.mobile_number}
                  onChange={(e) => setProfileForm({ ...profileForm, mobile_number: e.target.value })}
                />
              </div>

              {user?.role === USER_ROLES.COLLECTING_AGENT && (
                <>
                  <FormField
                    id="profile-service-area"
                    label="Service Area"
                    icon={Navigation}
                    value={profileForm.service_area}
                    onChange={(e) => setProfileForm({ ...profileForm, service_area: e.target.value })}
                  />
                  <FormField
                    id="profile-agent-address"
                    label="Address"
                    icon={MapPin}
                    multiline
                    rows={2}
                    value={profileForm.address}
                    onChange={(e) => setProfileForm({ ...profileForm, address: e.target.value })}
                  />
                  {user.agent_profile && (
                    <div className="rounded-xl border border-slate-200 bg-[#F8FAFC] p-3.5 text-xs">
                      <p className="font-semibold text-[#1F2937]">Submitted Identification Document</p>
                      <p className="mt-1 flex items-center gap-2 text-slate-600">
                        <FileText className="h-4 w-4 text-[#10B981]" />
                        <span>{user.agent_profile.id_document_filename}</span>
                      </p>
                    </div>
                  )}
                </>
              )}

              {user?.role === USER_ROLES.RECYCLER && (
                <>
                  <FormField
                    id="profile-org-name"
                    label="Organization Name"
                    icon={Building2}
                    value={profileForm.organization_name}
                    onChange={(e) => setProfileForm({ ...profileForm, organization_name: e.target.value })}
                  />
                  <FormField
                    id="profile-recycler-address"
                    label="Facility Address"
                    icon={MapPin}
                    multiline
                    rows={2}
                    value={profileForm.address}
                    onChange={(e) => setProfileForm({ ...profileForm, address: e.target.value })}
                  />
                  <FormField
                    id="profile-recycler-service-loc"
                    label="Service Location / Coverage Area"
                    icon={Navigation}
                    value={profileForm.service_location}
                    onChange={(e) => setProfileForm({ ...profileForm, service_location: e.target.value })}
                    placeholder="City / Region / Mail-In Coverage"
                  />
                  <div>
                    <span className="mb-2 block text-xs font-semibold text-[#1F2937]">
                      Accepted E-Waste Categories
                    </span>
                    <div className="grid gap-2 sm:grid-cols-2">
                      {EWASTE_CATEGORIES.map((category) => {
                        const checked = profileForm.accepted_categories.includes(category);
                        return (
                          <label
                            key={category}
                            className={`flex cursor-pointer items-center gap-2 rounded-xl border px-3 py-2 text-xs ${
                              checked
                                ? 'border-[#10B981] bg-emerald-50 text-[#14532D]'
                                : 'border-slate-200 bg-[#F8FAFC] text-slate-600'
                            }`}
                          >
                            <input
                              type="checkbox"
                              checked={checked}
                              onChange={() => toggleCategory(category)}
                              className="h-3.5 w-3.5 accent-[#14532D]"
                            />
                            <span>{category}</span>
                          </label>
                        );
                      })}
                    </div>
                  </div>
                  <div>
                    <span className="mb-2 block text-xs font-semibold text-[#1F2937]">
                      Accepted Component Categories
                    </span>
                    <div className="grid gap-2 sm:grid-cols-2">
                      {COMPONENT_CATEGORIES.map((comp) => {
                        const checked = profileForm.accepted_component_categories.includes(comp);
                        return (
                          <label
                            key={comp}
                            className={`flex cursor-pointer items-center gap-2 rounded-xl border px-3 py-2 text-xs ${
                              checked
                                ? 'border-[#10B981] bg-emerald-50 text-[#14532D]'
                                : 'border-slate-200 bg-[#F8FAFC] text-slate-600'
                            }`}
                          >
                            <input
                              type="checkbox"
                              checked={checked}
                              onChange={() =>
                                setProfileForm((prev) => ({
                                  ...prev,
                                  accepted_component_categories: prev.accepted_component_categories.includes(comp)
                                    ? prev.accepted_component_categories.filter((c) => c !== comp)
                                    : [...prev.accepted_component_categories, comp],
                                }))
                              }
                              className="h-3.5 w-3.5 accent-[#14532D]"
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
                        const checked = profileForm.recycling_services.includes(srv);
                        return (
                          <label
                            key={srv}
                            className={`flex cursor-pointer items-center gap-2 rounded-xl border px-3 py-2 text-xs ${
                              checked
                                ? 'border-[#10B981] bg-emerald-50 text-[#14532D]'
                                : 'border-slate-200 bg-[#F8FAFC] text-slate-600'
                            }`}
                          >
                            <input
                              type="checkbox"
                              checked={checked}
                              onChange={() =>
                                setProfileForm((prev) => ({
                                  ...prev,
                                  recycling_services: prev.recycling_services.includes(srv)
                                    ? prev.recycling_services.filter((s) => s !== srv)
                                    : [...prev.recycling_services, srv],
                                }))
                              }
                              className="h-3.5 w-3.5 accent-[#14532D]"
                            />
                            <span>{srv}</span>
                          </label>
                        );
                      })}
                    </div>
                  </div>
                  {user.recycler_profile?.business_documents?.length > 0 && (
                    <div className="rounded-xl border border-slate-200 bg-[#F8FAFC] p-3.5 text-xs">
                      <p className="font-semibold text-[#1F2937]">Uploaded Business Verification Documents</p>
                      <ul className="mt-1.5 space-y-1 text-slate-600">
                        {user.recycler_profile.business_documents.map((doc, i) => (
                          <li key={i} className="flex items-center gap-2">
                            <FileText className="h-3.5 w-3.5 text-[#10B981]" />
                            <span>{doc.filename}</span>
                          </li>
                        ))}
                      </ul>
                    </div>
                  )}
                </>
              )}

              <Button type="submit" variant="brand" icon={Save} isLoading={savingProfile}>
                Save Profile Changes
              </Button>
            </form>
          </section>

          {/* Security & Email Verification Column */}
          <div className="space-y-6 lg:col-span-5">
            {!user?.is_email_verified && (
              <section className="rounded-3xl border border-slate-200 bg-white p-6 shadow-sm">
                <div className="flex items-center gap-2">
                  <Mail className="h-4 w-4 text-[#10B981]" />
                  <h2 className="text-base font-bold text-[#1F2937]">Email Verification</h2>
                </div>
                <p className="mt-1 text-xs text-slate-500">
                  Enter the verification token sent to your email address.
                </p>

                {verifyError && <AlertBanner tone="error" message={verifyError} className="mt-3" />}
                {verifyStatusMsg && <AlertBanner tone="success" message={verifyStatusMsg} className="mt-3" />}

                <form onSubmit={handleVerifyEmail} className="mt-4 space-y-3">
                  <FormField
                    id="verify-email-token"
                    label="Verification Token"
                    icon={ShieldCheck}
                    value={verifyToken}
                    onChange={(e) => setVerifyToken(e.target.value)}
                    placeholder="Paste verification token"
                  />
                  <div className="flex flex-wrap gap-2">
                    <Button type="submit" variant="brand" size="sm">
                      Verify Email
                    </Button>
                    <Button
                      type="button"
                      variant="brandOutline"
                      size="sm"
                      onClick={async () => {
                        const res = await authService.resendVerification();
                        setVerifyStatusMsg(res.message);
                      }}
                    >
                      Resend Token
                    </Button>
                  </div>
                </form>
              </section>
            )}

            <section className="rounded-3xl border border-slate-200 bg-white p-6 shadow-sm">
              <div className="flex items-center gap-2">
                <KeyRound className="h-4 w-4 text-[#14532D]" />
                <h2 className="text-base font-bold text-[#1F2937]">Change Password</h2>
              </div>
              <p className="mt-1 text-xs text-slate-500">
                Updating your password invalidates older JWT sessions.
              </p>

              {pwdError && <AlertBanner tone="error" message={pwdError} className="mt-3" />}
              {pwdMessage && <AlertBanner tone="success" message={pwdMessage} className="mt-3" />}

              <form onSubmit={handlePasswordChange} className="mt-4 space-y-3">
                <PasswordInput
                  id="pwd-current"
                  label="Current Password"
                  value={pwdForm.current_password}
                  onChange={(e) => setPwdForm({ ...pwdForm, current_password: e.target.value })}
                />
                <PasswordInput
                  id="pwd-new"
                  label="New Password"
                  value={pwdForm.new_password}
                  onChange={(e) => setPwdForm({ ...pwdForm, new_password: e.target.value })}
                  autoComplete="new-password"
                />
                <PasswordInput
                  id="pwd-confirm"
                  label="Confirm New Password"
                  value={pwdForm.confirm_password}
                  onChange={(e) => setPwdForm({ ...pwdForm, confirm_password: e.target.value })}
                  autoComplete="new-password"
                />
                <Button type="submit" variant="brand" size="sm" isLoading={savingPwd}>
                  Update Password
                </Button>
              </form>
            </section>
          </div>
        </div>
      </main>
    </div>
  );
}
