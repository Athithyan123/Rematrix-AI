import {
  BadgeDollarSign,
  Boxes,
  BrainCircuit,
  Cpu,
  Factory,
  Gauge,
  ScanLine,
  Truck,
} from 'lucide-react';
import { FeatureCard } from '@/components/common/FeatureCard';
import { SectionWrapper } from '@/components/common/SectionWrapper';

const FEATURES = [
  {
    icon: ScanLine,
    tag: 'Intake & Classification',
    title: 'E-Waste Identification',
    description:
      'Categorizes incoming discarded devices and PCB assemblies—from motherboards and SMPS units to IoT boards—into structured recovery streams.',
    highlight: 'Automated device & board taxonomy',
  },
  {
    icon: Cpu,
    tag: 'Computer Vision',
    title: 'Component Detection',
    description:
      'Uses OpenCV glare reduction and Ultralytics YOLO localization to isolate microcontrollers, MOSFETs, capacitors, inductors, and connectors.',
    highlight: 'Multi-class bounding box localization',
  },
  {
    icon: Gauge,
    tag: 'ML Grading',
    title: 'Reusability Assessment',
    description:
      'Combines PyTorch surface defect inference with Scikit-learn scoring to classify components into Direct Reuse, Refurbish, or Material Recycle.',
    highlight: '0–100 probabilistic viability score',
  },
  {
    icon: BadgeDollarSign,
    tag: 'Economic Engine',
    title: 'Recovery Value Estimation',
    description:
      'Estimates net salvage value per component against desoldering time and thermal risk to prioritize high-ROI extraction sequences.',
    highlight: 'Value-per-minute prioritization',
  },
  {
    icon: BrainCircuit,
    tag: 'Explainable AI',
    title: 'Explainable AI Recommendations',
    description:
      'Delivers transparent SHAP and LIME feature attribution plots explaining pin integrity, oxidation, and burn factors behind every grade.',
    highlight: 'Auditable technician rationale',
  },
  {
    icon: Boxes,
    tag: 'Circular Intake',
    title: 'E-Waste Collection',
    description:
      'Provides structured intake workflows for campuses, repair centers, and enterprises to schedule pickups and log board inventory.',
    highlight: 'Batch QR & chain-of-custody logs',
  },
  {
    icon: Truck,
    tag: 'Field Operations',
    title: 'Collecting Agent Management',
    description:
      'Coordinates field collection agents with route assignments, pickup verification, capacity tracking, and real-time handoff status.',
    highlight: 'Streamlined pickup orchestration',
  },
  {
    icon: Factory,
    tag: 'Partner Network',
    title: 'Recycler Matching',
    description:
      'Matches salvaged components and non-reusable precious-metal boards with specialized refurbishers and certified e-waste recyclers.',
    highlight: 'Automated material & grade routing',
  },
];

export function FeaturesSection() {
  return (
    <SectionWrapper
      id="features"
      eyebrow="Platform Capabilities"
      title="A Complete Intelligence Suite for E-Waste Recovery"
      subtitle="From high-resolution PCB component recognition to reverse-logistics coordination, every workflow operates on one unified platform."
      surface="softGreen"
    >
      <div className="grid gap-6 sm:grid-cols-2 lg:grid-cols-4">
        {FEATURES.map((feature) => (
          <FeatureCard key={feature.title} {...feature} />
        ))}
      </div>
    </SectionWrapper>
  );
}
