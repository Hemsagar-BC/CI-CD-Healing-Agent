import { motion } from "framer-motion";
import { useRef } from "react";

interface Feature {
  icon: React.ReactNode;
  title: string;
  description: string;
  tag: string;
}

const features: Feature[] = [
  {
    icon: (
      <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
        <path d="M15 22v-4a4.8 4.8 0 0 0-1-3.5c3 0 6-2 6-5.5.08-1.25-.27-2.48-1-3.5.28-1.15.28-2.35 0-3.5 0 0-1 0-3 1.5-2.64-.5-5.36-.5-8 0C6 2 5 2 5 2c-.3 1.15-.3 2.35 0 3.5A5.403 5.403 0 0 0 4 9c0 3.5 3 5.5 6 5.5-.39.49-.68 1.05-.85 1.65-.17.6-.22 1.23-.15 1.85v4" />
        <path d="M9 18c-4.51 2-5-2-7-2" />
      </svg>
    ),
    title: "Repo Cloning & Analysis",
    description:
      "Automatically clones your GitHub repository, maps the file structure, detects test frameworks, and identifies entry points.",
    tag: "Discovery",
  },
  {
    icon: (
      <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
        <path d="m7.5 4.27 9 5.15" />
        <path d="M21 8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.73l7 4a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16Z" />
        <path d="m3.3 7 8.7 5 8.7-5" />
        <path d="M12 22V12" />
      </svg>
    ),
    title: "Sandboxed Test Execution",
    description:
      "Runs tests in isolated Docker containers — no risk to your system. Captures stdout, stderr, and exit codes for precise failure extraction.",
    tag: "Execution",
  },
  {
    icon: (
      <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
        <path d="M12 20h9" />
        <path d="M16.5 3.5a2.12 2.12 0 0 1 3 3L7 19l-4 1 1-4Z" />
      </svg>
    ),
    title: "Bug Classification",
    description:
      "AI classifies failures into LINTING, SYNTAX, LOGIC, TYPE_ERROR, IMPORT, or INDENTATION for targeted fix generation.",
    tag: "Intelligence",
  },
  {
    icon: (
      <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
        <path d="M14.7 6.3a1 1 0 0 0 0 1.4l1.6 1.6a1 1 0 0 0 1.4 0l3.77-3.77a6 6 0 0 1-7.94 7.94l-6.91 6.91a2.12 2.12 0 0 1-3-3l6.91-6.91a6 6 0 0 1 7.94-7.94l-3.76 3.76Z" />
      </svg>
    ),
    title: "Auto-Fix Generation",
    description:
      "Generates targeted code patches using LLMs, validates each fix in the sandbox, and retries with context if the first attempt fails.",
    tag: "Repair",
  },
  {
    icon: (
      <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
        <circle cx="12" cy="12" r="3" />
        <line x1="3" y1="12" x2="9" y2="12" />
        <line x1="15" y1="12" x2="21" y2="12" />
        <path d="M12 3v6" />
        <path d="M12 15v6" />
      </svg>
    ),
    title: "Git Automation",
    description:
      "Creates branches with strict naming rules, commits with [AI-AGENT] prefix, and pushes fixes — all without human intervention.",
    tag: "Git Ops",
  },
  {
    icon: (
      <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
        <rect width="18" height="18" x="3" y="3" rx="2" />
        <path d="M3 9h18" />
        <path d="M9 21V9" />
      </svg>
    ),
    title: "Live Dashboard",
    description:
      "Real-time React dashboard with score metrics, patch grids, logs, and timeline — powered by Zustand, Recharts, and Framer Motion.",
    tag: "Monitoring",
  },
];

const cardVariants = {
  hidden: { opacity: 0, y: 30 },
  visible: (i: number) => ({
    opacity: 1,
    y: 0,
    transition: { duration: 0.5, delay: i * 0.1, ease: "easeOut" },
  }),
};

export default function FeaturesSection() {
  const ref = useRef<HTMLDivElement>(null);

  return (
    <section id="features" className="relative py-28 sm:py-36 overflow-hidden">
      {/* Section glow */}
      <div className="pointer-events-none absolute left-1/2 top-0 -translate-x-1/2 w-[600px] h-[2px] bg-gradient-to-r from-transparent via-emerald-500/30 to-transparent" />

      <div ref={ref} className="mx-auto max-w-7xl px-6">
        {/* Section header */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          whileInView={{ opacity: 1, y: 0 }}
          viewport={{ once: true, margin: "-100px" }}
          transition={{ duration: 0.6 }}
          className="text-center mb-16"
        >
          <span className="inline-block text-[10px] font-black uppercase tracking-[0.25em] text-emerald-400 font-mono mb-4">
            Core Capabilities
          </span>
          <h2 className="text-3xl sm:text-4xl md:text-5xl font-black text-white leading-tight">
            Everything happens{" "}
            <span className="bg-gradient-to-r from-emerald-400 to-cyan-400 bg-clip-text text-transparent">
              automatically
            </span>
          </h2>
          <p className="mt-4 max-w-xl mx-auto text-sm text-gray-500 leading-relaxed">
            Six specialized AI agents work in concert through a LangGraph orchestration pipeline — from clone to commit.
          </p>
        </motion.div>

        {/* Feature cards */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
          {features.map((feature, i) => (
            <motion.div
              key={feature.title}
              custom={i}
              variants={cardVariants}
              initial="hidden"
              whileInView="visible"
              viewport={{ once: true, margin: "-60px" }}
              className="group relative rounded-xl border border-gray-800/60 bg-[#0d0d14] p-6 hover:border-emerald-500/30 transition-all duration-300"
            >
              {/* Hover glow */}
              <div className="pointer-events-none absolute -inset-px rounded-xl bg-gradient-to-b from-emerald-500/[0.06] to-transparent opacity-0 group-hover:opacity-100 transition-opacity duration-500" />

              <div className="relative z-10">
                {/* Icon */}
                <div className="mb-4 flex h-11 w-11 items-center justify-center rounded-lg border border-gray-700/60 bg-[#0f0f1a] text-emerald-400 group-hover:border-emerald-500/30 group-hover:bg-emerald-500/[0.06] transition-all duration-300">
                  {feature.icon}
                </div>

                {/* Tag */}
                <span className="mb-3 inline-block text-[9px] font-black uppercase tracking-[0.2em] text-gray-600 font-mono">
                  {feature.tag}
                </span>

                {/* Title */}
                <h3 className="text-sm font-bold text-white mb-2 group-hover:text-emerald-300 transition-colors">
                  {feature.title}
                </h3>

                {/* Description */}
                <p className="text-xs text-gray-500 leading-relaxed">
                  {feature.description}
                </p>
              </div>
            </motion.div>
          ))}
        </div>
      </div>
    </section>
  );
}
