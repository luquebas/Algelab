/** Escolha de tema do usuário: "system" segue o sistema operacional. */
export type ThemeChoice = "system" | "light" | "dark";
export type Theme = "light" | "dark";

/** Chave no localStorage. O script inline do <head> em Base.astro usa o mesmo valor. */
export const THEME_KEY = "algelab-theme";

const ORDER: readonly ThemeChoice[] = ["system", "light", "dark"];

export const CHOICE_LABELS: Record<ThemeChoice, string> = {
  system: "Tema: automático",
  light: "Tema: claro",
  dark: "Tema: escuro",
};

/** Lê um valor salvo; qualquer coisa desconhecida vira "system". */
export function parseChoice(value: string | null | undefined): ThemeChoice {
  return value === "light" || value === "dark" ? value : "system";
}

/** Próxima escolha do botão: automático → claro → escuro → automático. */
export function nextChoice(choice: ThemeChoice): ThemeChoice {
  return ORDER[(ORDER.indexOf(choice) + 1) % ORDER.length]!;
}

/** Tema efetivo, dado o que o sistema prefere. */
export function resolveTheme(choice: ThemeChoice, prefersDark: boolean): Theme {
  if (choice === "system") return prefersDark ? "dark" : "light";
  return choice;
}
