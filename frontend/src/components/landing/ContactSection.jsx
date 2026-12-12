import { useState } from 'react';
import { CheckCircle2, Mail, MessageSquare, Send, ShieldCheck } from 'lucide-react';
import { Button } from '@/components/common/Button';
import { SectionWrapper } from '@/components/common/SectionWrapper';

export function ContactSection() {
  const [formState, setFormState] = useState({
    name: '',
    email: '',
    organizationType: 'Certified E-Waste Recycler',
    message: '',
  });
  const [submitted, setSubmitted] = useState(false);

  const handleSubmit = (e) => {
    e.preventDefault();
    setSubmitted(true);
  };

  return (
    <SectionWrapper
      id="contact"
      eyebrow="Partner With Us"
      title="Deploy ReMatriX AI in Your Recovery Workflow"
      subtitle="Connect with our team to pilot PCB component diagnostics, integrate collecting agents, or onboard as a certified recycling partner."
      surface="default"
    >
      <div className="grid gap-8 lg:grid-cols-12">
        <div className="space-y-5 lg:col-span-5">
          <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
            <div className="flex items-center gap-3">
              <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-emerald-50 text-[#14532D]">
                <Mail className="h-5 w-5" />
              </span>
              <div>
                <h3 className="text-sm font-bold text-[#1F2937]">Direct Partnerships</h3>
                <p className="text-xs text-slate-500">contact@rematrix.ai</p>
              </div>
            </div>
            <p className="mt-3 text-sm leading-relaxed text-slate-600">
              Ideal for electronics refurbishment hubs, university hardware labs, and regional e-waste collection
              operators seeking automated board grading.
            </p>
          </div>

          <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
            <div className="flex items-center gap-3">
              <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-emerald-50 text-[#14532D]">
                <ShieldCheck className="h-5 w-5" />
              </span>
              <div>
                <h3 className="text-sm font-bold text-[#1F2937]">Responsible Compliance</h3>
                <p className="text-xs text-slate-500">Auditable AI + Chain-of-Custody</p>
              </div>
            </div>
            <p className="mt-3 text-sm leading-relaxed text-slate-600">
              Every diagnostic report retains bounding-box evidence, SHAP/LIME rationales, and downstream recycler
              allocation logs.
            </p>
          </div>
        </div>

        <div className="rounded-3xl border border-slate-200 bg-white p-6 shadow-lg shadow-slate-200/50 sm:p-8 lg:col-span-7">
          {submitted ? (
            <div className="flex flex-col items-center justify-center py-10 text-center">
              <div className="flex h-14 w-14 items-center justify-center rounded-full bg-emerald-50 text-[#10B981]">
                <CheckCircle2 className="h-8 w-8" />
              </div>
              <h3 className="mt-4 text-xl font-bold text-[#1F2937]">Inquiry Received</h3>
              <p className="mt-2 max-w-md text-sm text-slate-600">
                Thank you, <span className="font-semibold text-[#14532D]">{formState.name}</span>. Our circular recovery
                team will follow up at <span className="font-mono text-xs">{formState.email}</span>.
              </p>
              <Button
                variant="brandOutline"
                size="sm"
                className="mt-6"
                onClick={() => {
                  setSubmitted(false);
                  setFormState({
                    name: '',
                    email: '',
                    organizationType: 'Certified E-Waste Recycler',
                    message: '',
                  });
                }}
              >
                Send Another Inquiry
              </Button>
            </div>
          ) : (
            <form onSubmit={handleSubmit} className="space-y-4">
              <div className="flex items-center gap-2 border-b border-slate-100 pb-4">
                <MessageSquare className="h-4 w-4 text-[#10B981]" />
                <h3 className="text-base font-bold text-[#1F2937]">Request Platform Access or Pilot Demo</h3>
              </div>

              <div className="grid gap-4 sm:grid-cols-2">
                <div>
                  <label htmlFor="contact-name" className="mb-1.5 block text-xs font-semibold text-[#1F2937]">
                    Full Name
                  </label>
                  <input
                    id="contact-name"
                    type="text"
                    required
                    value={formState.name}
                    onChange={(e) => setFormState({ ...formState, name: e.target.value })}
                    placeholder="Jordan Patel"
                    className="w-full rounded-xl border border-slate-200 bg-[#F8FAFC] px-3.5 py-2.5 text-sm text-[#1F2937] focus:border-[#10B981] focus:bg-white focus:outline-none"
                  />
                </div>
                <div>
                  <label htmlFor="contact-email" className="mb-1.5 block text-xs font-semibold text-[#1F2937]">
                    Work Email
                  </label>
                  <input
                    id="contact-email"
                    type="email"
                    required
                    value={formState.email}
                    onChange={(e) => setFormState({ ...formState, email: e.target.value })}
                    placeholder="team@organization.com"
                    className="w-full rounded-xl border border-slate-200 bg-[#F8FAFC] px-3.5 py-2.5 text-sm text-[#1F2937] focus:border-[#10B981] focus:bg-white focus:outline-none"
                  />
                </div>
              </div>

              <div>
                <label htmlFor="contact-role" className="mb-1.5 block text-xs font-semibold text-[#1F2937]">
                  Organization Role
                </label>
                <select
                  id="contact-role"
                  value={formState.organizationType}
                  onChange={(e) => setFormState({ ...formState, organizationType: e.target.value })}
                  className="w-full rounded-xl border border-slate-200 bg-[#F8FAFC] px-3.5 py-2.5 text-sm text-[#1F2937] focus:border-[#10B981] focus:bg-white focus:outline-none"
                >
                  <option>Certified E-Waste Recycler</option>
                  <option>E-Waste Collection Agency</option>
                  <option>Hardware Refurbishment Center</option>
                  <option>Academic / R&amp;D Sustainability Lab</option>
                </select>
              </div>

              <div>
                <label htmlFor="contact-message" className="mb-1.5 block text-xs font-semibold text-[#1F2937]">
                  Project or Batch Volume Details
                </label>
                <textarea
                  id="contact-message"
                  rows={4}
                  required
                  value={formState.message}
                  onChange={(e) => setFormState({ ...formState, message: e.target.value })}
                  placeholder="Share your target PCB types, collection workflow, or integration goals..."
                  className="w-full rounded-xl border border-slate-200 bg-[#F8FAFC] px-3.5 py-2.5 text-sm text-[#1F2937] focus:border-[#10B981] focus:bg-white focus:outline-none"
                />
              </div>

              <Button type="submit" variant="brand" size="lg" iconRight={Send} className="w-full sm:w-auto">
                Submit Partnership Inquiry
              </Button>
            </form>
          )}
        </div>
      </div>
    </SectionWrapper>
  );
}
