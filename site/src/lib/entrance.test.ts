import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { describe, expect, it } from "vitest";
import { ENTRANCE_ATTR, type EntranceWindow, entranceInlineScript, installEntrancePolicy } from "./entrance";

type Listener = (e: { viewTransition?: unknown; persisted?: boolean }) => void;

function fakeWindow(navType?: string, { throws = false } = {}) {
  const attrs: Record<string, string> = {};
  const listeners: Record<string, Listener[]> = {};
  const w: EntranceWindow = {
    document: { documentElement: { setAttribute: (k, v) => void (attrs[k] = v) } },
    performance: {
      getEntriesByType: () => {
        if (throws) throw new Error("sem suporte");
        return navType ? [{ type: navType }] : [];
      },
    },
    addEventListener: (type, fn) => void (listeners[type] ??= []).push(fn),
  };
  const fire = (type: string, e: { viewTransition?: unknown; persisted?: boolean }) =>
    listeners[type]?.forEach((fn) => fn(e));
  return { w, attrs, fire };
}

describe("installEntrancePolicy (bug: título e matriz invisíveis ao voltar para a home)", () => {
  it("primeira visita: a entrada animada toca", () => {
    const { w, attrs, fire } = fakeWindow("navigate");
    installEntrancePolicy(w);
    fire("pagereveal", { viewTransition: null });
    fire("pageshow", { persisted: false });
    expect(attrs[ENTRANCE_ATTR]).toBeUndefined();
  });

  it("recarregar a página também anima", () => {
    const { w, attrs } = fakeWindow("reload");
    installEntrancePolicy(w);
    expect(attrs[ENTRANCE_ATTR]).toBeUndefined();
  });

  it("voltar pelo histórico desliga a entrada", () => {
    const { w, attrs } = fakeWindow("back_forward");
    installEntrancePolicy(w);
    expect(attrs[ENTRANCE_ATTR]).toBe("off");
  });

  it("chegar por transição de página (link Aulas no menu) desliga a entrada", () => {
    const { w, attrs, fire } = fakeWindow("navigate");
    installEntrancePolicy(w);
    fire("pagereveal", { viewTransition: {} });
    expect(attrs[ENTRANCE_ATTR]).toBe("off");
  });

  it("restaurar do cache de páginas (bfcache) desliga a entrada", () => {
    const { w, attrs, fire } = fakeWindow("navigate");
    installEntrancePolicy(w);
    fire("pageshow", { persisted: true });
    expect(attrs[ENTRANCE_ATTR]).toBe("off");
  });

  it("navegador sem Navigation Timing não quebra a página", () => {
    const { w, attrs } = fakeWindow(undefined, { throws: true });
    expect(() => installEntrancePolicy(w)).not.toThrow();
    expect(attrs[ENTRANCE_ATTR]).toBeUndefined();
  });

  it("o script inline é a própria função, autocontida", () => {
    const { w, attrs } = fakeWindow("back_forward");
    // Roda o texto injetado no <head> como o navegador rodaria.
    new Function("window", entranceInlineScript())(w);
    expect(attrs[ENTRANCE_ATTR]).toBe("off");
  });
});

describe("global.css: toda animação de entrada respeita data-entrance", () => {
  const css = readFileSync(fileURLToPath(new URL("../styles/global.css", import.meta.url)), "utf8");
  // Keyframes de entrada (começam invisíveis): rise, flip, bracket-in, ring-in, spin-in.
  const entrance = /animation:\s*(rise|flip|bracket-in|ring-in|spin-in)\b/;
  // Regras de primeiro nível: "seletor { corpo }" sem chaves aninhadas.
  const rules = [...css.matchAll(/([^{}]+)\{([^{}]*)\}/g)].map((m) => ({
    selector: m[1]!.trim(),
    body: m[2]!,
  }));

  it("encontra as regras de entrada", () => {
    expect(rules.filter((r) => entrance.test(r.body)).length).toBeGreaterThanOrEqual(5);
  });

  it.each(["rise", "flip", "bracket-in", "spin-in"])("%s só roda fora de data-entrance=off ou por ação", (name) => {
    const offending = rules.filter(
      (r) =>
        new RegExp(`animation:\\s*${name}\\b`).test(r.body) &&
        !r.selector.includes(':not([data-entrance="off"])') &&
        !r.selector.includes(".is-switching"),
    );
    expect(offending.map((r) => r.selector)).toEqual([]);
  });

  it("o círculo do pivô da home só aparece animado na entrada", () => {
    const home = rules.filter((r) => /animation:\s*ring-in/.test(r.body) && r.selector.includes(".hm-cell"));
    expect(home.length).toBe(1);
    expect(home[0]!.selector).toContain(':not([data-entrance="off"])');
  });
});
