import { motion } from "framer-motion";

const steps = [
  {
    num: "01",
    title: "Paste Repo URL",
    description: "Drop any GitHub repository URL into the dashboard input.",
    accent: "from-emerald-500 to-emerald-400",
  },
  {
    num: "02",
    title: "Agents Analyze",
    description: "Multi-agent system clones, discovers tests, and executes them in a sandbox.",
    accent: "from-cyan-500 to-cyan-400",
  },
  {
    num: "03",
    title: "Classify & Fix",
    description: "Bugs are categorized. AI generates targeted patches and validates each fix.",
    accent: "from-violet-500 to-violet-400",
  },
  {
    num: "04",
    title: "Commit & Verify",
    description: "Fixes are committed with [AI-AGENT] prefix, pushed, and CI/CD is verified.",
    accent: "from-amber-500 to-amber-400",
  },
];

export default function HowItWorksSection() {
  return (
    <section id="how-it-works" className="relative py-28 sm:py-36 overflow-hidden">
      {/* Divider line */}
      <div className="pointer-events-none absolute left-1/2 top-0 -translate-x-1/2 w-[600px] h-[2px] bg-gradient-to-r from-transparent via-gray-800 to-transparent" />

      <div className="mx-auto max-w-6xl px-6">
        {/* Header */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          whileInView={{ opacity: 1, y: 0 }}
          viewport={{ once: true, margin: "-100px" }}
          transition={{ duration: 0.6 }}
          className="text-center mb-20"
        >
          <span className="inline-block text-[10px] font-black uppercase tracking-[0.25em] text-emerald-400 font-mono mb-4">
            Workflow
          </span>
          <h2 className="text-3xl sm:text-4xl md:text-5xl font-black text-white leading-tight">
            How it{" "}
            <span className="bg-gradient-to-r from-emerald-400 to-cyan-400 bg-clip-text text-transparent">
              works
            </span>
          </h2>
        </motion.div>

        {/* Steps */}
        <div className="relative">
          {/* Connector line */}
          <div className="absolute left-6 top-0 bottom-0 w-[1px] bg-gradient-to-b from-emerald-500/30 via-gray-800/50 to-transparent hidden md:block md:left-1/2 md:-translate-x-px" />

          <div className="space-y-12 md:space-y-0">
            {steps.map((step, i) => (
              <motion.div
                key={step.num}
                initial={{ opacity: 0, x: i % 2 === 0 ? -40 : 40 }}
                whileInView={{ opacity: 1, x: 0 }}
                viewport={{ once: true, margin: "-80px" }}
                transition={{ duration: 0.6, delay: i * 0.1 }}
                className={`relative md:flex items-center md:mb-16 ${
                  i % 2 === 0 ? "md:flex-row" : "md:flex-row-reverse"
                }`}
              >
                {/* Step content */}
                <div className={`md:w-1/2 ${i % 2 === 0 ? "md:pr-16 md:text-right" : "md:pl-16"}`}>
                  <div className={`inline-block ${i % 2 === 0 ? "md:ml-auto" : ""}`}>
                    <span
                      className={`text-5xl font-black font-mono bg-gradient-to-br ${step.accent} bg-clip-text text-transparent opacity-30`}
                    >
                      {step.num}
                    </span>
                    <h3 className="mt-2 text-lg font-bold text-white">{step.title}</h3>
                    <p className="mt-2 max-w-xs text-sm text-gray-500 leading-relaxed">
                      {step.description}
                    </p>
                  </div>
                </div>

                {/* Center dot */}
                <div className="hidden md:flex absolute left-1/2 -translate-x-1/2 items-center justify-center">
                  <div className="h-4 w-4 rounded-full border-2 border-emerald-500/50 bg-[#0a0a0f]">
                    <div className="h-full w-full rounded-full bg-emerald-500/20" />
                  </div>
                </div>

                {/* Spacer for the other half */}
                <div className="hidden md:block md:w-1/2" />
              </motion.div>
            ))}
          </div>
        </div>
      </div>
    </section>
  );
}
