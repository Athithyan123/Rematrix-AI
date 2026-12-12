import { PublicNavbar } from '@/components/layout/PublicNavbar';
import { Footer } from '@/components/layout/Footer';
import { HeroSection } from '@/components/landing/HeroSection';
import { AboutSection } from '@/components/landing/AboutSection';
import { ObjectivesSection } from '@/components/landing/ObjectivesSection';
import { FeaturesSection } from '@/components/landing/FeaturesSection';
import { HowItWorksSection } from '@/components/landing/HowItWorksSection';
import { TechnologySection } from '@/components/landing/TechnologySection';
import { CollectionWorkflowSection } from '@/components/landing/CollectionWorkflowSection';
import { ImpactSection } from '@/components/landing/ImpactSection';
import { ContactSection } from '@/components/landing/ContactSection';

export function LandingPage() {
  return (
    <div className="min-h-screen bg-[#F8FAFC] text-[#1F2937]">
      <PublicNavbar />
      <main>
        <HeroSection />
        <AboutSection />
        <ObjectivesSection />
        <FeaturesSection />
        <HowItWorksSection />
        <TechnologySection />
        <CollectionWorkflowSection />
        <ImpactSection />
        <ContactSection />
      </main>
      <Footer />
    </div>
  );
}
