interface ImportMetaEnv {
  readonly PUBLIC_API_URL?: string;
}

interface ImportMeta {
  readonly env: ImportMetaEnv;
}

// Build pronto do Mermaid (mesma API do pacote, sem arquivo de tipos próprio).
declare module "mermaid/dist/mermaid.esm.min.mjs" {
  import mermaid from "mermaid";
  export default mermaid;
}
