import { Link } from 'react-router-dom';
import { ArrowRight, Factory, ShieldCheck, Truck, User } from 'lucide-react';
import { AuthLayout } from '@/components/auth/AuthLayout';
import { ROUTES } from '@/utils/constants';

const LOGIN_PORTALS = [
  {
    title: 'Customer Login',
    description: 'Upload PCB scans, inspect reusability scores, and request pickups.',
    to: ROUTES.LOGIN_CUSTOMER,
    registerTo: ROUTES.REGISTER_CUSTOMER,
    icon: User,
  },
  {
    title: 'Collecting Agent Login',
    description: 'Manage assigned pickups, routes, and collection manifests.',
    to: ROUTES.LOGIN_AGENT,
    registerTo: ROUTES.REGISTER_AGENT,
    icon: Truck,
  },
  {
    title: 'Recycler Login',
    description: 'Receive verified component batches matched to accepted categories.',
    to: ROUTES.LOGIN_RECYCLER,
    registerTo: ROUTES.REGISTER_RECYCLER,
    icon: Factory,
  },
  {
    title: 'Administrator Login',
    description: 'Verify partner documents, manage RBAC, and oversee operations.',
    to: ROUTES.LOGIN_ADMIN,
    registerTo: null,
    icon: ShieldCheck,
  },
];

export function LoginPage() {
  return (
    <AuthLayout
      eyebrow="Role-Based Access Control"
      title="Select Your ReMatriX AI Portal"
      subtitle="One centralized authentication platform powering dedicated workspaces for Customers, Collecting Agents, Recyclers, and Administrators."
    >
      <div className="mb-6">
        <h2 className="text-2xl font-bold tracking-tight text-[#1F2937]">Sign In by Role</h2>
        <p className="mt-1 text-sm text-slate-600">Choose your designated account portal to continue.</p>
      </div>

      <div className="grid gap-4 sm:grid-cols-2">
        {LOGIN_PORTALS.map((portal) => {
          const Icon = portal.icon;
          return (
            <div
              key={portal.title}
              className="flex flex-col justify-between rounded-2xl border border-slate-200 bg-[#F8FAFC] p-5 transition-all hover:border-[#10B981] hover:bg-white hover:shadow-md"
            >
              <div>
                <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-[#14532D] text-white">
                  <Icon className="h-5 w-5" />
                </div>
                <h3 className="mt-4 text-base font-bold text-[#1F2937]">{portal.title}</h3>
                <p className="mt-1.5 text-xs leading-relaxed text-slate-600">{portal.description}</p>
              </div>

              <div className="mt-5 flex items-center justify-between border-t border-slate-200/70 pt-3 text-xs">
                <Link
                  to={portal.to}
                  className="inline-flex items-center gap-1 font-bold text-[#14532D] hover:text-[#10B981]"
                >
                  <span>Sign In</span>
                  <ArrowRight className="h-3.5 w-3.5" />
                </Link>
                {portal.registerTo && (
                  <Link to={portal.registerTo} className="font-medium text-slate-500 hover:text-[#14532D]">
                    Register
                  </Link>
                )}
              </div>
            </div>
          );
        })}
      </div>

      <div className="mt-6 flex items-center justify-between border-t border-slate-100 pt-5 text-xs text-slate-500">
        <Link to={ROUTES.FORGOT_PASSWORD} className="font-semibold text-[#14532D] hover:underline">
          Forgot password?
        </Link>
        <Link to={ROUTES.REGISTER} className="font-semibold text-[#14532D] hover:underline">
          Create a new account
        </Link>
      </div>
    </AuthLayout>
  );
}
