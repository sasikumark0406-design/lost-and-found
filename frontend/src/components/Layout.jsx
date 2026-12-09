import { Navbar } from "./Navbar";

export function Layout({ children }) {
  return (
    <div className="min-h-screen flex flex-col grid-backdrop">
      <Navbar />
      <main className="flex-1 mx-auto w-full max-w-7xl px-4 sm:px-6 lg:px-8 py-8">
        {children}
      </main>
      <footer className="border-t border-slate-800/70 bg-[#050814]/70 py-5">
        <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8 flex flex-col sm:flex-row items-center justify-between gap-2 text-xs text-slate-500">
          <span>THE LOST &amp; FOUND DETECTIVE · Part 1 Foundation</span>
          <span>Prompt Wars Hackathon · React + FastAPI Architecture</span>
        </div>
      </footer>
    </div>
  );
}

