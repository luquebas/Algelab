import { describe, expect, it } from "vitest";
import { CHOICE_LABELS, nextChoice, parseChoice, resolveTheme, type ThemeChoice } from "./theme";

describe("parseChoice", () => {
  it("aceita claro e escuro", () => {
    expect(parseChoice("light")).toBe("light");
    expect(parseChoice("dark")).toBe("dark");
  });

  it("trata ausente ou desconhecido como automático", () => {
    expect(parseChoice(null)).toBe("system");
    expect(parseChoice(undefined)).toBe("system");
    expect(parseChoice("")).toBe("system");
    expect(parseChoice("DARK")).toBe("system");
    expect(parseChoice("system")).toBe("system");
  });
});

describe("nextChoice", () => {
  it("percorre automático → claro → escuro → automático", () => {
    expect(nextChoice("system")).toBe("light");
    expect(nextChoice("light")).toBe("dark");
    expect(nextChoice("dark")).toBe("system");
  });

  it("volta ao início depois de três cliques", () => {
    for (const c of ["system", "light", "dark"] as ThemeChoice[]) {
      expect(nextChoice(nextChoice(nextChoice(c)))).toBe(c);
    }
  });
});

describe("resolveTheme", () => {
  it("automático segue o sistema", () => {
    expect(resolveTheme("system", true)).toBe("dark");
    expect(resolveTheme("system", false)).toBe("light");
  });

  it("escolha explícita ignora o sistema", () => {
    expect(resolveTheme("light", true)).toBe("light");
    expect(resolveTheme("dark", false)).toBe("dark");
  });
});

describe("CHOICE_LABELS", () => {
  it("tem rótulo em pt-BR para cada escolha", () => {
    expect(Object.keys(CHOICE_LABELS).sort()).toEqual(["dark", "light", "system"]);
  });
});
