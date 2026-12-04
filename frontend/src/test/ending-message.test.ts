import { describe, expect, it } from "vitest";

import {
  MAX_MUSEUM_DESCRIPTION,
  MIN_MUSEUM_DESCRIPTION,
  validateMuseumDescription,
} from "@/lib/ending-message";

describe("Museum ending description", () => {
  it("accepts a trimmed description at the minimum length", () => {
    const description = "a".repeat(MIN_MUSEUM_DESCRIPTION);
    expect(validateMuseumDescription(`  ${description}  `)).toBeNull();
  });

  it("rejects empty and too-short descriptions", () => {
    expect(validateMuseumDescription("   ")).toMatch(/Describe your museum/);
    expect(validateMuseumDescription("a".repeat(MIN_MUSEUM_DESCRIPTION - 1))).toMatch(/at least 20/);
  });

  it("rejects descriptions over the maximum length", () => {
    expect(validateMuseumDescription("a".repeat(MAX_MUSEUM_DESCRIPTION + 1))).toMatch(/under 1200/);
  });

  it("rejects non-string input at the public boundary", () => {
    expect(validateMuseumDescription(null)).toMatch(/Describe your museum/);
  });
});
