import { useEffect, useState } from "react";
import { ApiClient, ApiError, browserStorage, type User } from "../lib/api/client";
import { CompletedLessons } from "../lib/completed-lessons";
import { DEFAULT_API_URL } from "../lib/lab/api";
import { safeNext } from "../lib/session";

const API_URL = import.meta.env.PUBLIC_API_URL || DEFAULT_API_URL;

export default function AuthForm({ base }: { base: string }) {
  const [api] = useState(() => new ApiClient(browserStorage(), API_URL));
  const [mode, setMode] = useState<"entrar" | "cadastrar">("entrar");
  const [nome, setNome] = useState("");
  const [email, setEmail] = useState("");
  const [senha, setSenha] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [user, setUser] = useState<User | null>(null);

  useEffect(() => {
    if (api.loggedIn) api.me().then(setUser, () => setUser(null));
  }, [api]);

  const next = safeNext(new URLSearchParams(window.location.search).get("next"), `${base}exercicios/`);

  async function submit(e: React.SyntheticEvent<HTMLFormElement>) {
    e.preventDefault();
    setError(null);
    setBusy(true);
    try {
      if (mode === "cadastrar") await api.register(nome.trim(), email.trim(), senha);
      await api.login(email.trim(), senha);
      // Aulas marcadas sem login sobem para a conta (uma vez).
      await new CompletedLessons(browserStorage(), API_URL).syncLocal().catch(() => undefined);
      window.location.assign(next);
    } catch (exc) {
      setError(exc instanceof ApiError ? exc.message : String(exc));
      setBusy(false);
    }
  }

  if (user) {
    return (
      <div className="auth-card">
        <p>
          Você entrou como <strong>{user.nome}</strong> ({user.email}).
        </p>
        <div className="auth-actions">
          <a className="btn btn-primary" href={next}>
            Continuar
          </a>
          <button
            type="button"
            onClick={() => {
              api.logout();
              setUser(null);
            }}
          >
            Sair
          </button>
        </div>
      </div>
    );
  }

  return (
    <form className="auth-card" onSubmit={submit}>
      <div className="auth-tabs" role="tablist">
        {(["entrar", "cadastrar"] as const).map((m) => (
          <button
            key={m}
            type="button"
            role="tab"
            aria-selected={mode === m}
            className={mode === m ? "is-active" : undefined}
            onClick={() => {
              setMode(m);
              setError(null);
            }}
          >
            {m === "entrar" ? "Entrar" : "Criar conta"}
          </button>
        ))}
      </div>
      {mode === "cadastrar" && (
        <label>
          Nome
          <input id="auth-nome" value={nome} onChange={(e) => setNome(e.target.value)} required maxLength={120} autoComplete="name" />
        </label>
      )}
      <label>
        E-mail
        <input id="auth-email" type="email" value={email} onChange={(e) => setEmail(e.target.value)} required autoComplete="email" />
      </label>
      <label>
        Senha
        <input
          id="auth-senha"
          type="password"
          value={senha}
          onChange={(e) => setSenha(e.target.value)}
          required
          minLength={8}
          autoComplete={mode === "entrar" ? "current-password" : "new-password"}
        />
        {mode === "cadastrar" && <span className="help">Pelo menos 8 caracteres.</span>}
      </label>
      <button type="submit" disabled={busy}>
        {busy ? "Aguarde…" : mode === "entrar" ? "Entrar" : "Criar conta e entrar"}
      </button>
      {error && (
        <p className="error" role="alert">
          {error}
        </p>
      )}
    </form>
  );
}
