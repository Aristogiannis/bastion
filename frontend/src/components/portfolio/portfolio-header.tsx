"use client";

import { ArrowDown, ArrowUp, Pencil } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { cn } from "@/lib/utils";
import { formatCurrency, formatPercent } from "@/lib/format";
import type { PerformanceResponse, Portfolio } from "@/types/api";

interface PortfolioHeaderProps {
  portfolio: Portfolio | undefined;
  performance: PerformanceResponse | undefined;
  isLoading: boolean;
}

export function PortfolioHeader({
  portfolio,
  performance,
  isLoading,
}: PortfolioHeaderProps) {
  if (isLoading) {
    return (
      <div className="space-y-2">
        <Skeleton className="h-8 w-48" />
        <Skeleton className="h-10 w-32" />
        <Skeleton className="h-4 w-64" />
      </div>
    );
  }

  if (!portfolio) return null;

  const isPositive = (performance?.total_gain_loss ?? 0) >= 0;

  return (
    <div className="flex items-start justify-between">
      <div className="space-y-1">
        <h1 className="text-2xl font-bold tracking-tight">
          {portfolio.name}
        </h1>
        {performance && (
          <>
            <p className="text-3xl font-bold font-mono-tabular">
              {formatCurrency(performance.total_value)}
            </p>
            <div className="flex items-center gap-3">
              <span
                className={cn(
                  "flex items-center gap-1 text-sm font-medium",
                  isPositive ? "price-gain" : "price-loss"
                )}
              >
                {isPositive ? (
                  <ArrowUp className="h-3 w-3" />
                ) : (
                  <ArrowDown className="h-3 w-3" />
                )}
                {formatCurrency(Math.abs(performance.total_gain_loss))}
              </span>
              <Badge
                variant={isPositive ? "default" : "destructive"}
                className="text-xs"
              >
                {formatPercent(performance.total_gain_loss_percent)}
              </Badge>
              {performance.day_change !== 0 && (
                <span
                  className={cn(
                    "text-xs",
                    performance.day_change >= 0 ? "price-gain" : "price-loss"
                  )}
                >
                  Today: {formatCurrency(performance.day_change)} (
                  {formatPercent(performance.day_change_percent)})
                </span>
              )}
            </div>
          </>
        )}
        {portfolio.description && (
          <p className="text-sm text-muted-foreground">
            {portfolio.description}
          </p>
        )}
      </div>
      <Button variant="outline" size="sm" className="gap-2">
        <Pencil className="h-3 w-3" />
        Edit
      </Button>
    </div>
  );
}
