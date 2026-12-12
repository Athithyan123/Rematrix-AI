import { Link } from 'react-router-dom';
import { ArrowRight, Factory, Truck, UserPlus } from 'lucide-react';
import { AuthLayout } from '@/components/auth/AuthLayout';
import { ROUTES } from '@/utils/constants';

const REGISTER_TRACKS = [
  {
    title: 'Customer Registration',
    description: 'For individuals, repair labs, and businesses recycling electronics and assessing PCB components.',
    to: ROUTES.REGISTER_CUSTOMER,
    badge: 'Instant Activation',
    icon: UserPlus,
  },
  {
    title: 'Collecting Agent Registration',
    description: 'For field collection personnel submitting service area coverage and ID verification documents.',
    to: ROUTES.REGISTER_AGENT,
    badge: 'Admin Verification Required',
    icon: Truck,
  },
  {
    title: 'Recycler Registration',
    description: 'For certified recycling facilities specifying accepted e-waste streams and business verification docs.',
    to: ROUTES.REGISTER_RECYCLER,
    badge: 'Admin Verification Required',
    icon: Factory,
  },
];

export function RegisterPage() {
  return (
    <AuthLayout
      eyebrow="Partner & Customer Onboarding"
      title="Join the ReMatriX AI Ecosystem"
      subtitle="Register as a Customer, Collecting Agent, or Certified Recycler. Operational partners undergo document verification before accessing dispatch tools."
    >
      <div className="mb-6">
        <h2 className="text-2xl font-bold tracking-tight text-[#1F2937]">Choose Registration Track</h2>
        <p className="mt-1 text-sm text-slate-600">Select the account type that matches your role.</p>
      </div>

      <div className="space-y-4">
        {REGISTER_TRACKS.map((track) => {
          const Icon = track.icon;
          return (
            <Link
              key={track.title}
              to={track.to}
              className="group flex items-start justify-between gap-4 rounded-2xl border border-slate-200 bg-[#F8FAFC] p-5 transition-all hover:border-[#10B981] hover:bg-white hover:shadow-md"
            >
              <div className="flex items-start gap-4">
                <div className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-[#14532D] text-white">
                  <Icon className="h-5 w-5" />
                </div>
                <div>
                  <span className="inline-block rounded-full bg-emerald-50 px-2.5 py-0.5 text-[11px] font-semibold text-[#14532D] ring-1 ring-[#10B981]/30">
                    {track.badge}
                  </span>
                  <h3 className="mt-2 text-base font-bold text-[#1F2937] group-hover:text-[#14532D]">
                    {track.title}
                  </h3>
                  <p className="mt-1 text-xs leading-relaxed text-slate-600">{track.description}</p>
                </div>
              </div>
              <ArrowRight className="mt-1 h-5 w-5 shrink-0 text-slate-400 transition-transform group-hover:translate-x-1 group-hover:text-[#10B981]" />
            </Link>
          );
        })}
      </div>

      <div className="mt-6 border-t border-slate-100 pt-5 text-xs text-slate-500">
        Already registered?{' '}
        <Link to={ROUTES.LOGIN} className="font-semibold text-[#14532D] hover:underline">
          Sign in to your portal
        </Link>
      </div>
    </AuthLayout>
  );
}
