import { spawn, type ChildProcess } from 'node:child_process';
import { randomBytes } from 'node:crypto';
import { existsSync } from 'node:fs';
import { createServer } from 'node:net';
import { join } from 'node:path';

export interface BackendOptions {
  /** Directory that contains the `ved` Python package. */
  backendDir: string;
  /** Origins the backend should accept WebSocket connections from. */
  allowedOrigins: string[];
  onExit: (code: number | null, signal: NodeJS.Signals | null) => void;
}

export interface BackendHandle {
  port: number;
  token: string;
  stop(): void;
}

/** Ask the OS for a free loopback port. */
export function findFreePort(): Promise<number> {
  return new Promise((resolve, reject) => {
    const srv = createServer();
    srv.unref();
    srv.on('error', reject);
    srv.listen(0, '127.0.0.1', () => {
      const addr = srv.address();
      srv.close(() => {
        if (addr && typeof addr === 'object') resolve(addr.port);
        else reject(new Error('could not determine a free port'));
      });
    });
  });
}

export function resolvePython(backendDir: string): string {
  const fromEnv = process.env['VED_PYTHON'];
  if (fromEnv) return fromEnv;
  const venv =
    process.platform === 'win32'
      ? join(backendDir, '.venv', 'Scripts', 'python.exe')
      : join(backendDir, '.venv', 'bin', 'python');
  return existsSync(venv) ? venv : process.platform === 'win32' ? 'python' : 'python3';
}

/**
 * Start the Python backend as a child process.
 * The token is passed through the environment, not argv, so it doesn't show up in process lists.
 */
export async function startBackend(opts: BackendOptions): Promise<BackendHandle> {
  const port = await findFreePort();
  const token = randomBytes(32).toString('hex');
  const python = resolvePython(opts.backendDir);

  const child: ChildProcess = spawn(python, ['-m', 'ved'], {
    cwd: opts.backendDir,
    env: {
      ...process.env,
      VED_TOKEN: token,
      VED_PORT: String(port),
      VED_ALLOWED_ORIGINS: opts.allowedOrigins.join(','),
      PYTHONUNBUFFERED: '1',
      PYTHONIOENCODING: 'utf-8',
    },
    stdio: ['ignore', 'pipe', 'pipe'],
    windowsHide: true,
  });

  child.stdout?.on('data', (b: Buffer) => process.stdout.write(`[backend] ${b.toString()}`));
  child.stderr?.on('data', (b: Buffer) => process.stderr.write(`[backend] ${b.toString()}`));

  let stopping = false;
  child.on('error', (err) => {
    console.error(`[backend] failed to start (${python}): ${err.message}`);
    opts.onExit(null, null);
  });
  child.on('exit', (code, signal) => {
    if (!stopping) opts.onExit(code, signal);
  });

  return {
    port,
    token,
    stop() {
      stopping = true;
      if (child.exitCode === null && !child.killed) child.kill();
    },
  };
}
