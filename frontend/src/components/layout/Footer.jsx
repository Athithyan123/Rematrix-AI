import { Link } from 'react-router-dom';
import { ArrowUpRight, Leaf, Mail, MapPin, ShieldCheck } from 'lucide-react';
import { BrandLogo } from '@/components/common/BrandLogo';
import { ROUTES } from '@/utils/constants';

export function Footer() {
  return (
    <footer className="border-t border-[#10B981]/20 bg-[#14532D] text-white">
      <div className="mx-auto max-w-7xl px-4 py-14 sm:px-6 lg:px-8">
        <div className="grid gap-10 md:grid-cols-2 lg:grid-cols-4">
          <div className="space-y-4">
            <BrandLogo variant="dark" showTagline />
            <p className="text-sm leading-relaxed text-emerald-100/80">
              AI-powered electronic component identification, explainable reusability assessment, and circular recovery
              orchestration for sustainable e-waste management.
            </p>
            <div className="inline-flex items-center gap-2 rounded-full border border-[#10B981]/30 bg-[#10B981]/10 px-3 py-1 text-xs font-medium text-emerald-200">
              <Leaf className="h-3.5 w-3.5 text-[#10B981]" />
              <span>Circular Electronics Initiative</span>
            </div>
          </div>

          <div>
            <h4 className="text-xs font-semibold uppercase tracking-wider text-emerald-300">Platform Sections</h4>
            <ul className="mt-4 space-y-2.5 text-sm text-emerald-100/80">
              <li>
                <a href="#about" className="transition-colors hover:text-white">
                  About ReMatriX AI
                </a>
              </li>
              <li>
                <a href="#objectives" className="transition-colors hover:text-white">
                  Project Objectives
                </a>
              </li>
              <li>
                <a href="#features" className="transition-colors hover:text-white">
                  Core Features
                </a>
              </li>
              <li>
                <a href="#technology" className="transition-colors hover:text-white">
                  AI Technology Stack
                </a>
              </li>
              <li>
                <a href="#workflow" className="transition-colors hover:text-white">
                  Collection Workflow
                </a>
              </li>
            </ul>
          </div>

          <div>
            <h4 className="text-xs font-semibold uppercase tracking-wider text-emerald-300">AI Workbench</h4>
            <ul className="mt-4 space-y-2.5 text-sm text-emerald-100/80">
              <li>
                <Link to={ROUTES.DASHBOARD} className="inline-flex items-center gap-1 hover:text-white">
                  Recovery Dashboard <ArrowUpRight className="h-3.5 w-3.5" />
                </Link>
              </li>
              <li>
                <Link to={ROUTES.ANALYZER} className="inline-flex items-center gap-1 hover:text-white">
                  PCB Image Analyzer <ArrowUpRight className="h-3.5 w-3.5" />
                </Link>
              </li>
              <li>
                <Link to={ROUTES.COMPONENTS} className="inline-flex items-center gap-1 hover:text-white">
                  SHAP &amp; LIME Diagnostics <ArrowUpRight className="h-3.5 w-3.5" />
                </Link>
              </li>
              <li>
                <Link to={ROUTES.RECOVERY} className="inline-flex items-center gap-1 hover:text-white">
                  Recovery Optimizer <ArrowUpRight className="h-3.5 w-3.5" />
                </Link>
              </li>
            </ul>
          </div>

          <div>
            <h4 className="text-xs font-semibold uppercase tracking-wider text-emerald-300">Connect &amp; Trust</h4>
            <ul className="mt-4 space-y-3 text-sm text-emerald-100/80">
              <li className="flex items-start gap-2.5">
                <Mail className="mt-0.5 h-4 w-4 shrink-0 text-[#10B981]" />
                <span>contact@rematrix.ai</span>
              </li>
              <li className="flex items-start gap-2.5">
                <MapPin className="mt-0.5 h-4 w-4 shrink-0 text-[#10B981]" />
                <span>Green Electronics &amp; Circular Systems Lab</span>
              </li>
              <li className="flex items-start gap-2.5">
                <ShieldCheck className="mt-0.5 h-4 w-4 shrink-0 text-[#10B981]" />
                <span>Explainable AI · Responsible E-Waste Routing</span>
              </li>
            </ul>
          </div>
        </div>

        <div className="mt-12 flex flex-col items-center justify-between gap-4 border-t border-white/10 pt-8 text-xs text-emerald-200/75 sm:flex-row">
          <p>&copy; {new Date().getFullYear()} ReMatriX AI. All rights reserved.</p>
          <p>Engineered for sustainable semiconductor recovery and circular electronics.</p>
        </div>
      </div>
    </footer>
  );
}
