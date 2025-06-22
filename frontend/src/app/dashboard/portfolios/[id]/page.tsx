"use client";

import { useState } from "react";
import { useParams } from "next/navigation";
import { Plus } from "lucide-react";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import {
  usePortfolio,
  useHoldings,
  usePerformance,
} from "@/hooks/use-portfolios";
import { useTransactions } from "@/hooks/use-transactions";
import { PortfolioHeader } from "@/components/portfolio/portfolio-header";
import { HoldingsTable } from "@/components/portfolio/holdings-table";
import { TransactionForm } from "@/components/portfolio/transaction-form";
import { TransactionHistory } from "@/components/portfolio/transaction-history";

export default function PortfolioDetailPage() {
  const params = useParams();
  const id = params.id as string;
  const [txFormOpen, setTxFormOpen] = useState(false);

  const { data: portfolio, isLoading: portfolioLoading } = usePortfolio(id);
  const { data: performance, isLoading: perfLoading } = usePerformance(id);
  const { data: holdings, isLoading: holdingsLoading } = useHoldings(id);
  const { data: txData, isLoading: txLoading } = useTransactions(id);

  return (
    <div className="space-y-6">
      <PortfolioHeader
        portfolio={portfolio}
        performance={performance}
        isLoading={portfolioLoading || perfLoading}
      />

      <Tabs defaultValue="holdings" className="space-y-4">
        <div className="flex items-center justify-between">
          <TabsList>
            <TabsTrigger value="holdings">Holdings</TabsTrigger>
            <TabsTrigger value="transactions">Transactions</TabsTrigger>
            <TabsTrigger value="performance">Performance</TabsTrigger>
            <TabsTrigger value="analytics">Analytics</TabsTrigger>
          </TabsList>
          <Button
            size="sm"
            className="gap-2"
            onClick={() => setTxFormOpen(true)}
          >
            <Plus className="h-4 w-4" />
            Add Transaction
          </Button>
        </div>

        <TabsContent value="holdings" className="space-y-4">
          <Card>
            <CardHeader>
              <CardTitle>Current Holdings</CardTitle>
            </CardHeader>
            <CardContent>
              <HoldingsTable
                holdings={holdings}
                isLoading={holdingsLoading}
              />
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="transactions" className="space-y-4">
          <Card>
            <CardHeader>
              <CardTitle>Transaction History</CardTitle>
            </CardHeader>
            <CardContent>
              <TransactionHistory
                transactions={txData?.items}
                isLoading={txLoading}
              />
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="performance" className="space-y-4">
          <Card>
            <CardHeader>
              <CardTitle>Portfolio Performance</CardTitle>
            </CardHeader>
            <CardContent>
              <Skeleton className="h-[400px] w-full" />
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="analytics" className="space-y-4">
          <div className="grid gap-4 md:grid-cols-2">
            <Card>
              <CardHeader>
                <CardTitle>Risk Metrics</CardTitle>
              </CardHeader>
              <CardContent>
                <Skeleton className="h-[200px] w-full" />
              </CardContent>
            </Card>
            <Card>
              <CardHeader>
                <CardTitle>Correlation</CardTitle>
              </CardHeader>
              <CardContent>
                <Skeleton className="h-[200px] w-full" />
              </CardContent>
            </Card>
          </div>
        </TabsContent>
      </Tabs>

      <TransactionForm
        portfolioId={id}
        open={txFormOpen}
        onOpenChange={setTxFormOpen}
      />
    </div>
  );
}
