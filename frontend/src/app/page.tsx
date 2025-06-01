import { Button } from "@/components/ui/button";
import {
  BarChart3,
  LineChart,
  Shield,
  Terminal,
  TrendingUp,
  Zap,
} from "lucide-react";
import Link from "next/link";

export default function Home() {
  return (
    <div className="flex min-h-screen flex-col">
      {/* Header */}
      <header className="border-b border-border/40 bg-background/95 backdrop-blur supports-[backdrop-filter]:bg-background/60">
        <div className="container mx-auto flex h-14 items-center justify-between px-4">
          <div className="flex items-center gap-2">
            <Shield className="h-6 w-6 text-primary" />
            <span className="text-lg font-bold">Bastion</span>
          </div>
          <nav className="flex items-center gap-4">
            <Link href="/login">
              <Button variant="ghost" size="sm">
                Sign In
              </Button>
            </Link>
            <Link href="/register">
              <Button size="sm">Get Started</Button>
            </Link>
          </nav>
        </div>
      </header>

      {/* Hero */}
      <main className="flex-1">
        <section className="container mx-auto px-4 py-24 text-center">
          <div className="mx-auto max-w-3xl space-y-6">
            <h1 className="text-4xl font-bold tracking-tight sm:text-5xl md:text-6xl">
              Portfolio Intelligence,{" "}
              <span className="text-primary">Reinvented</span>
            </h1>
            <p className="mx-auto max-w-xl text-lg text-muted-foreground">
              Real-time market data, risk analytics, AI-powered insights, and a
              Bloomberg-inspired terminal — all in one platform.
            </p>
            <div className="flex items-center justify-center gap-4">
              <Link href="/register">
                <Button size="lg" className="gap-2">
                  <Zap className="h-4 w-4" />
                  Start Free
                </Button>
              </Link>
              <Link href="/login">
                <Button variant="outline" size="lg" className="gap-2">
                  <Terminal className="h-4 w-4" />
                  Terminal Mode
                </Button>
              </Link>
            </div>
          </div>
        </section>

        {/* Features */}
        <section className="border-t bg-muted/50 py-20">
          <div className="container mx-auto px-4">
            <div className="grid gap-8 md:grid-cols-3">
              <FeatureCard
                icon={<TrendingUp className="h-8 w-8 text-primary" />}
                title="Real-Time Streaming"
                description="Live price feeds via WebSocket with sub-second latency. Track your portfolio value as the market moves."
              />
              <FeatureCard
                icon={<BarChart3 className="h-8 w-8 text-primary" />}
                title="Risk Analytics"
                description="Value at Risk, Sharpe ratio, correlation matrices, and Monte Carlo simulations for your portfolio."
              />
              <FeatureCard
                icon={<LineChart className="h-8 w-8 text-primary" />}
                title="Backtesting Engine"
                description="Replay historical performance day-by-day. Fork alternate allocations and compare outcomes."
              />
            </div>
          </div>
        </section>
      </main>

      {/* Footer */}
      <footer className="border-t py-6">
        <div className="container mx-auto px-4 text-center text-sm text-muted-foreground">
          Built with Next.js, FastAPI, PostgreSQL, and Redis.
        </div>
      </footer>
    </div>
  );
}

function FeatureCard({
  icon,
  title,
  description,
}: {
  icon: React.ReactNode;
  title: string;
  description: string;
}) {
  return (
    <div className="rounded-lg border bg-card p-6 shadow-sm">
      <div className="mb-4">{icon}</div>
      <h3 className="mb-2 text-lg font-semibold">{title}</h3>
      <p className="text-sm text-muted-foreground">{description}</p>
    </div>
  );
}
