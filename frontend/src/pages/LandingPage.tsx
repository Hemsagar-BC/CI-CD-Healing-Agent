import Navbar from "../components/landing/Navbar";
import HeroSection from "../components/landing/HeroSection";
import FeaturesSection from "../components/landing/FeaturesSection";
import HowItWorksSection from "../components/landing/HowItWorksSection";
import Footer from "../components/landing/Footer";

export default function LandingPage({ onEnterApp }: { onEnterApp: () => void }) {
  return (
    <div className="min-h-screen bg-[#0a0a0f] text-white overflow-x-hidden">
      <Navbar onGetStarted={onEnterApp} />
      <HeroSection onGetStarted={onEnterApp} />
      <FeaturesSection />
      <HowItWorksSection />
      <Footer />
    </div>
  );
}
