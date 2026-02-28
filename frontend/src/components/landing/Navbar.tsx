import { motion } from "framer-motion";

const navLinks = ["Features", "How it Works", "Dashboard"];

export default function Navbar({ onGetStarted }: { onGetStarted: () => void }) {
  const scrollTo = (id: string) => {
    document.getElementById(id.toLowerCase().replace(/ /g, "-"))?.scrollIntoView({ behavior: "smooth" });
  };

  return (
    <motion.nav
      initial={{ y: -40, opacity: 0 }}
      animate={{ y: 0, opacity: 1 }}
      transition={{ duration: 0.6, ease: "easeOut" }}
      className="fixed top-0 left-0 right-0 z-50 border-b border-gray-800/40 bg-[#0a0a0f]/80 backdrop-blur-xl"
    >
      <div className="mx-auto flex max-w-7xl items-center justify-between px-6 py-4">
        {/* Logo */}
        <div className="flex items-center gap-3">
          <div className="flex h-9 w-9 items-center justify-center rounded-lg border border-emerald-500/30 bg-emerald-500/10">
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="#10b981" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
              <path d="M12 20V10" />
              <path d="M18 20V4" />
              <path d="M6 20v-4" />
            </svg>
          </div>
          <span className="text-sm font-black uppercase tracking-[0.15em] text-white font-mono">
            CI/CD Healer
          </span>
        </div>

        {/* Nav Links */}
        <div className="hidden md:flex items-center gap-8">
          {navLinks.map((link) => (
            <button
              key={link}
              onClick={() => scrollTo(link)}
              className="text-[11px] font-bold uppercase tracking-widest text-gray-500 hover:text-emerald-400 transition-colors font-mono"
            >
              {link}
            </button>
          ))}
        </div>

        {/* CTA */}
        <button
          onClick={onGetStarted}
          className="rounded-lg border border-emerald-500/30 bg-emerald-500/10 px-5 py-2 text-[11px] font-black uppercase tracking-widest text-emerald-400 font-mono hover:bg-emerald-500/20 transition-all"
        >
          Launch App
        </button>
      </div>
    </motion.nav>
  );
}
