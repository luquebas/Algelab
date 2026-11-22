import { describe, expect, it } from "vitest";
import { activeHeading } from "./scrollspy";

const hs = (...tops: number[]) => tops.map((top, i) => ({ id: `h${i}`, top }));

describe("activeHeading", () => {
  it("nenhum título passou da linha: nenhuma seção ativa", () => {
    expect(activeHeading(hs(200, 800), 120)).toBeNull();
  });

  it("escolhe o último título acima da linha", () => {
    expect(activeHeading(hs(-500, -20, 100, 900), 120)).toBe("h2");
  });

  it("título exatamente na linha conta como lido", () => {
    expect(activeHeading(hs(-10, 120, 400), 120)).toBe("h1");
  });

  it("depois do último título, ele continua ativo", () => {
    expect(activeHeading(hs(-900, -400), 120)).toBe("h1");
  });

  it("lista vazia", () => {
    expect(activeHeading([], 120)).toBeNull();
  });
});
