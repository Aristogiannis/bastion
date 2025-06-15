"use client";

import { usePortfolios, useDeletePortfolio } from "@/hooks/use-portfolios";
import { PortfolioCard } from "@/components/portfolio/portfolio-card";
import { CreatePortfolioDialog } from "@/components/portfolio/create-portfolio-dialog";
import { Skeleton } from "@/components/ui/skeleton";
import { Briefcase } from "lucide-react";
import { useToast } from "@/hooks/use-toast";

export default function PortfoliosPage() {
  const { data: portfolios, isLoading, error } = usePortfolios();
  const deletePortfolio = useDeletePortfolio();
  const { toast } = useToast();

  function handleDelete(id: string) {
    const portfolio = portfolios?.find((p) => p.id === id);
    deletePortfolio.mutate(id, {
      onSuccess: () => {
        toast({
          title: "Portfolio deleted",
          description: `"${portfolio?.name}" has been removed.`,
        });
      },
      onError: () => {
        toast({
          title: "Error",
          description: "Failed to delete portfolio.",
          variant: "destructive",
        });
      },
    });
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Portfolios</h1>
          <p className="text-muted-foreground">
            Manage and track your investment portfolios.
          </p>
        </div>
        <CreatePortfolioDialog />
      </div>

      {isLoading && (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {Array.from({ length: 3 }).map((_, i) => (
            <Skeleton key={i} className="h-[180px]" />
          ))}
        </div>
      )}

      {error && (
        <div className="rounded-md bg-destructive/10 p-4 text-sm text-destructive">
          Failed to load portfolios. Please try again.
        </div>
      )}

      {portfolios && portfolios.length === 0 && (
        <div className="flex flex-col items-center justify-center rounded-lg border border-dashed p-12 text-center">
          <Briefcase className="h-12 w-12 text-muted-foreground/50" />
          <h3 className="mt-4 text-lg font-semibold">No portfolios yet</h3>
          <p className="mt-2 text-sm text-muted-foreground">
            Create your first portfolio to start tracking investments.
          </p>
          <div className="mt-6">
            <CreatePortfolioDialog />
          </div>
        </div>
      )}

      {portfolios && portfolios.length > 0 && (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {portfolios.map((portfolio) => (
            <PortfolioCard
              key={portfolio.id}
              portfolio={portfolio}
              onDelete={handleDelete}
            />
          ))}
        </div>
      )}
    </div>
  );
}
