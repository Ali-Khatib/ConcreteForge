export default function HeroCard() {
  return (
    <section className="hero-cover flex min-h-[92vh] items-center justify-center pb-24 pt-8">
      <div className="max-w-5xl text-center">
        <p className="hero-kicker text-xs font-semibold uppercase tracking-[0.28em] text-emerald-700/80">
          Sustainable Concrete Decision Support
        </p>
        <h1 className="hero-title mt-4 text-6xl font-black leading-[0.95] sm:text-7xl lg:text-8xl">
          <span className="hero-title-main">EcoMixAI</span>
        </h1>
        <h2 className="mt-5 text-xl font-semibold text-emerald-900/80 sm:text-2xl">
          AI-Powered Sustainable Concrete Mix Optimization
        </h2>
        <p className="mt-3 text-sm font-semibold uppercase tracking-[0.16em] text-emerald-800/80">
          By Omar Nemer and Tarek Badran
        </p>
        <div className="hero-description mx-auto mt-8 max-w-3xl text-left">
          <p className="text-lg leading-8 text-slate-600">
            Define your strength, carbon, and budget constraints to get transparent
            AI-recommended mixes with clear trade-offs in performance, emissions, and cost.
          </p>
        </div>
      </div>
    </section>
  );
}
