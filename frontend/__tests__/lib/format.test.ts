import { describe, it, expect } from "vitest";
import {
  formatCurrency,
  formatCompactCurrency,
  formatPercent,
  formatNumber,
  formatVolume,
  gainLossColor,
} from "@/lib/format";

describe("formatCurrency", () => {
  it("formats positive amounts", () => {
    expect(formatCurrency(1234.56)).toBe("$1,234.56");
  });

  it("formats zero", () => {
    expect(formatCurrency(0)).toBe("$0.00");
  });

  it("formats negative amounts", () => {
    expect(formatCurrency(-500)).toBe("-$500.00");
  });

  it("formats large amounts", () => {
    expect(formatCurrency(1000000)).toBe("$1,000,000.00");
  });
});

describe("formatCompactCurrency", () => {
  it("compacts thousands", () => {
    const result = formatCompactCurrency(1500);
    expect(result).toContain("$");
    expect(result).toContain("K");
  });

  it("compacts millions", () => {
    const result = formatCompactCurrency(2500000);
    expect(result).toContain("$");
    expect(result).toContain("M");
  });
});

describe("formatPercent", () => {
  it("formats positive percentages with sign", () => {
    const result = formatPercent(5.25);
    expect(result).toBe("+5.25%");
  });

  it("formats negative percentages", () => {
    const result = formatPercent(-3.5);
    expect(result).toBe("-3.50%");
  });

  it("formats zero", () => {
    const result = formatPercent(0);
    // Intl may render "+0.00%" or "0.00%"
    expect(result).toContain("0.00%");
  });
});

describe("formatNumber", () => {
  it("formats integers", () => {
    expect(formatNumber(1000)).toBe("1,000");
  });

  it("formats decimals with max 2 places", () => {
    expect(formatNumber(99.999)).toBe("100");
  });
});

describe("formatVolume", () => {
  it("formats large volumes compactly", () => {
    const result = formatVolume(1500000);
    expect(result).toContain("M");
  });
});

describe("gainLossColor", () => {
  it("returns gain class for positive", () => {
    expect(gainLossColor(10)).toBe("price-gain");
  });

  it("returns loss class for negative", () => {
    expect(gainLossColor(-5)).toBe("price-loss");
  });

  it("returns muted class for zero", () => {
    expect(gainLossColor(0)).toBe("text-muted-foreground");
  });
});
