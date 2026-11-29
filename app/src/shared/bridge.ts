/** The API the preload script exposes to the renderer as `window.ved`. */

export interface BackendConnection {
  /** e.g. ws://127.0.0.1:53211/ws */
  url: string;
  /** Random per-launch token; the backend rejects any connection without it. */
  token: string;
  appVersion: string;
}

export interface BackendExit {
  code: number | null;
  signal: string | null;
}

export interface VedBridge {
  getConnection(): Promise<BackendConnection>;
  onBackendExit(listener: (info: BackendExit) => void): () => void;
  quit(): void;
}

export const IPC = {
  getConnection: 'ved:get-connection',
  backendExit: 'ved:backend-exit',
  quit: 'ved:quit',
} as const;
