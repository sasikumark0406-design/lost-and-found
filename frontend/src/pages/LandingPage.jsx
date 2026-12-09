import { Link } from "react-router-dom";
import {
  ArrowRight,
  Camera,
  Cpu,
  LayoutDashboard,
  MapPin,
  ShieldCheck,
  Sparkles,
  Zap,
} from "lucide-react";

const FEATURES = [
  {
    icon: Camera,
    title: "Visual Evidence Intake",
    description:
      "Capture photos, timestamps, categories, and precise location metadata for every lost or found report.",
    accent: "text-blue-400 bg-blue-500/15 border-blue-500/30",
  },
  {
    icon: Cpu,
    title: "AI-Ready Architecture",
    description:
      "Built cleanly on FastAPI & React with structured item schemas ready for Part 2 vision & semantic matching.",
    accent: "text-violet-400 bg-violet-500/15 border-violet-500/30",
  },
  {
    icon: ShieldCheck,
    title: "Structured Verification Path",
    description:
      "Clear case tracking and metadata pipelines engineered to support automated ownership checks in future phases.",
    accent: "text-cyan-400 bg-cyan-500/15 border-cyan-500/30",
  },
  {
    icon: Zap,
    title: "Real-Time Case Dashboard",
    description:
      "Live API health telemetry, instant report submission, and responsive cross-device navigation.",
    accent: "text-emerald-400 bg-emerald-500/15 border-emerald-500/30",
  },
];

const STEPS = [
  {
    step: "01",
    title: "Log a Lost or Found Item",
    description:
      "Submit item details, upload a photo, and tag the exact date, time, and location where it was last seen or recovered.",
  },
  {
    step: "02",
    title: "Central Case Indexing",
    description:
      "Your report is validated by Pydantic models and indexed in our modular FastAPI backend with future match hooks.",
  },
  {
    step: "03",
    title: "AI Detective Matching (Part 2 Ready)",
    description:
      "Upcoming phases activate multimodal matching and ownership verification workflows directly on top of these records.",
  },
];

export function LandingPage() {
  return (
    <div className="space-y-20 pb-8">
      {/* Hero Section */}
      <section className="relative pt-6 sm:pt-12">
        <div className="glass-panel rounded-3xl p-8 sm:p-12 lg:p-14 relative overflow-hidden">
          <div className="absolute -top-24 -right-24 w-72 h-72 rounded-full bg-blue-600/20 blur-3xl pointer-events-none" />
          <div className="absolute -bottom-24 -left-24 w-72 h-72 rounded-full bg-violet-600/20 blur-3xl pointer-events-none" />

          <div className="relative grid grid-cols-1 lg:grid-cols-12 gap-10 items-center">
            <div className="lg:col-span-7 space-y-6">
              <span className="inline-flex items-center gap-2 rounded-full bg-blue-500/10 border border-blue-500/30 px-4 py-1.5 text-xs font-semibold text-blue-300">
                <Sparkles className="w-3.5 h-3.5 text-violet-400" />
                Prompt Wars Hackathon · Part 1 Foundation
              </span>

              <h1 className="text-4xl sm:text-5xl lg:text-6xl font-bold font-display tracking-tight text-white leading-[1.08]">
                THE LOST &amp; FOUND{" "}
                <span className="accent-gradient-text">DETECTIVE</span>
              </h1>

              <p className="text-base sm:text-lg text-slate-300 leading-relaxed max-w-2xl">
                An AI-powered Lost &amp; Found command center built to reunite people with lost
                belongings. Part 1 delivers the full-stack reporting, intake, and live case
                dashboard foundation engineered for seamless AI matching expansion.
              </p>

              <div className="flex flex-wrap items-center gap-4 pt-2">
                <Link
                  to="/dashboard"
                  className="inline-flex items-center gap-2 rounded-xl bg-gradient-to-r from-blue-600 to-violet-600 px-6 py-3.5 text-sm font-semibold text-white shadow-xl shadow-blue-600/25 hover:from-blue-500 hover:to-violet-500 transition"
                >
                  Get Started
                  <ArrowRight className="w-4 h-4" />
                </Link>
                <Link
                  to="/report-lost"
                  className="inline-flex items-center gap-2 rounded-xl bg-white/5 border border-white/15 px-5 py-3.5 text-sm font-semibold text-slate-200 hover:bg-white/10 transition"
                >
                  Report Lost Item
                </Link>
                <Link
                  to="/report-found"
                  className="inline-flex items-center gap-2 rounded-xl bg-white/5 border border-white/15 px-5 py-3.5 text-sm font-semibold text-slate-200 hover:bg-white/10 transition"
                >
                  Report Found Item
                </Link>
              </div>
            </div>

            <div className="lg:col-span-5">
              <div className="glass-card rounded-2xl p-6 space-y-4 animate-float-slow">
                <div className="flex items-center justify-between border-b border-slate-800 pb-3">
                  <span className="text-xs font-semibold uppercase tracking-wider text-slate-400">
                    Case File Preview
                  </span>
                  <span className="inline-flex items-center gap-1.5 rounded-full bg-emerald-500/15 border border-emerald-500/30 px-2.5 py-0.5 text-[11px] font-medium text-emerald-300">
                    Phase 1 Live
                  </span>
                </div>

                <div className="space-y-3">
                  <div className="rounded-xl bg-slate-900/90 border border-slate-800 p-3.5 flex items-center gap-3">
                    <div className="h-10 w-10 rounded-lg bg-blue-500/15 border border-blue-500/30 flex items-center justify-center text-blue-400">
                      <MapPin className="w-5 h-5" />
                    </div>
                    <div>
                      <p className="text-xs text-slate-400">Location &amp; Timestamp Tagging</p>
                      <p className="text-sm font-semibold text-white">Structured Intake Forms</p>
                    </div>
                  </div>

                  <div className="rounded-xl bg-slate-900/90 border border-slate-800 p-3.5 flex items-center gap-3">
                    <div className="h-10 w-10 rounded-lg bg-violet-500/15 border border-violet-500/30 flex items-center justify-center text-violet-400">
                      <LayoutDashboard className="w-5 h-5" />
                    </div>
                    <div>
                      <p className="text-xs text-slate-400">FastAPI + React Telemetry</p>
                      <p className="text-sm font-semibold text-white">Live API Health Monitoring</p>
                    </div>
                  </div>

                  <div className="rounded-xl bg-slate-900/90 border border-slate-800 p-3.5 flex items-center gap-3">
                    <div className="h-10 w-10 rounded-lg bg-cyan-500/15 border border-cyan-500/30 flex items-center justify-center text-cyan-400">
                      <Cpu className="w-5 h-5" />
                    </div>
                    <div>
                      <p className="text-xs text-slate-400">Next Phase Ready</p>
                      <p className="text-sm font-semibold text-white">
                        Part 2 AI Matching Hooks Reserved
                      </p>
                    </div>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Features */}
      <section className="space-y-8">
        <div className="text-center max-w-2xl mx-auto space-y-2">
          <p className="text-xs font-semibold uppercase tracking-[0.2em] text-blue-400">
            Platform Capabilities
          </p>
          <h2 className="text-3xl font-bold font-display text-white">
            Engineered for Precision Recovery
          </h2>
          <p className="text-sm text-slate-400">
            Every component in Part 1 lays clean, modular groundwork for upcoming AI detection.
          </p>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-5">
          {FEATURES.map((feature) => {
            const Icon = feature.icon;
            return (
              <div key={feature.title} className="glass-card rounded-2xl p-6 space-y-4">
                <div
                  className={`h-11 w-11 rounded-xl border flex items-center justify-center ${feature.accent}`}
                >
                  <Icon className="w-5 h-5" />
                </div>
                <h3 className="text-lg font-semibold text-white font-display">{feature.title}</h3>
                <p className="text-sm text-slate-400 leading-relaxed">{feature.description}</p>
              </div>
            );
          })}
        </div>
      </section>

      {/* How It Works */}
      <section className="glass-panel rounded-3xl p-8 sm:p-10 space-y-8">
        <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-4">
          <div>
            <p className="text-xs font-semibold uppercase tracking-[0.2em] text-violet-400">
              Workflow
            </p>
            <h2 className="mt-1 text-3xl font-bold font-display text-white">How It Works</h2>
          </div>
          <Link
            to="/register"
            className="inline-flex items-center gap-2 text-sm font-semibold text-blue-400 hover:text-blue-300"
          >
            Create an investigator account
            <ArrowRight className="w-4 h-4" />
          </Link>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          {STEPS.map((item) => (
            <div
              key={item.step}
              className="rounded-2xl bg-slate-900/70 border border-slate-800/90 p-6 space-y-3"
            >
              <span className="inline-block font-mono text-xs font-bold text-blue-400 bg-blue-500/10 border border-blue-500/25 rounded-lg px-2.5 py-1">
                STEP {item.step}
              </span>
              <h3 className="text-lg font-semibold text-white font-display">{item.title}</h3>
              <p className="text-sm text-slate-400 leading-relaxed">{item.description}</p>
            </div>
          ))}
        </div>
      </section>
    </div>
  );
}

