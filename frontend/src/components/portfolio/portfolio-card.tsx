"use client";

import Link from "next/link";
import { ArrowDown, ArrowUp, MoreHorizontal, Trash2 } from "lucide-react";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import { Badge } from "@/components/ui/badge";
import { cn } from "@/lib/utils";
import { formatCurrency, formatPercent } from "@/lib/format";
import type { PortfolioSummary } from "@/types/api";

interface PortfolioCardProps {
  portfolio: PortfolioSummary;
  onDelete?: (id: string) => void;
}

export function PortfolioCard({ portfolio, onDelete }: PortfolioCardProps) {
  const isPositive = portfolio.total_gain_loss >= 0;

  return (
    <Card className="transition-colors hover:border-primary/50">
      <CardHeader className="flex flex-row items-start justify-between pb-2">
        <div className="space-y-1">
          <Link href={`/dashboard/portfolios/${portfolio.id}`}>
            <CardTitle className="text-base hover:text-primary">
              {portfolio.name}
            </CardTitle>
          </Link>
          {portfolio.description && (
            <CardDescription className="line-clamp-1">
              {portfolio.description}
            </CardDescription>
          )}
        </div>
        <DropdownMenu>
          <DropdownMenuTrigger asChild>
            <Button variant="ghost" size="icon" className="h-8 w-8">
              <MoreHorizontal className="h-4 w-4" />
            </Button>
          </DropdownMenuTrigger>
          <DropdownMenuContent align="end">
            <DropdownMenuItem
              className="text-destructive"
              onClick={() => onDelete?.(portfolio.id)}
            >
              <Trash2 className="mr-2 h-4 w-4" />
              Delete
            </DropdownMenuItem>
          </DropdownMenuContent>
        </DropdownMenu>
      </CardHeader>
      <CardContent>
        <div className="space-y-3">
          {/* Total value */}
          <div>
            <p className="text-2xl font-bold font-mono-tabular">
              {formatCurrency(portfolio.total_value)}
            </p>
            <div className="mt-1 flex items-center gap-2">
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
                {formatCurrency(Math.abs(portfolio.total_gain_loss))}
              </span>
              <Badge
                variant={isPositive ? "default" : "destructive"}
                className="text-xs"
              >
                {formatPercent(portfolio.total_gain_loss_percent)}
              </Badge>
            </div>
          </div>

          {/* Stats row */}
          <div className="flex items-center justify-between text-sm text-muted-foreground">
            <span>
              Cost: {formatCurrency(portfolio.total_cost)}
            </span>
            <span>
              {portfolio.holdings_count}{" "}
              {portfolio.holdings_count === 1 ? "holding" : "holdings"}
            </span>
          </div>
        </div>
      </CardContent>
    </Card>
  );
}
