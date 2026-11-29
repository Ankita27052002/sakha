import { join, resolve } from 'node:path';
import { app, BrowserWindow, ipcMain, screen, shell } from 'electron';
import { IPC, type BackendConnection, type BackendExit } from '../shared/bridge';
import { startBackend, type BackendHandle } from './backend';

const WINDOW_WIDTH = 380;
const WINDOW_HEIGHT = 560;
const MARGIN = 16;

let mainWindow: BrowserWindow | null = null;
let backend: BackendHandle | null = null;

const devRendererUrl = process.env['ELECTRON_RENDERER_URL'];

/** Origins the renderer can have; the backend rejects any other Origin header. */
function rendererOrigins(): string[] {
  // Packaged/preview builds load from file://; Electron 33 sends "Origin: file://" (verified).
  // The startup token is still required on top of this check.
  return devRendererUrl ? [new URL(devRendererUrl).origin] : ['file://'];
}

function backendDir(): string {
  // In dev, app.getAppPath() is <repo>/app. Packaging (step 8) will ship a bundled backend.
  return resolve(app.getAppPath(), '..', 'backend');
}

function createWindow(): BrowserWindow {
  const { workArea } = screen.getPrimaryDisplay();
  const win = new BrowserWindow({
    width: WINDOW_WIDTH,
    height: WINDOW_HEIGHT,
    x: workArea.x + workArea.width - WINDOW_WIDTH - MARGIN,
    y: workArea.y + workArea.height - WINDOW_HEIGHT - MARGIN,
    frame: false,
    transparent: true,
    alwaysOnTop: true,
    resizable: false,
    skipTaskbar: false,
    show: false,
    webPreferences: {
      preload: join(__dirname, '../preload/index.js'),
      contextIsolation: true,
      sandbox: true,
      nodeIntegration: false,
    },
  });

  win.once('ready-to-show', () => win.show());

  // The renderer never navigates or opens windows itself; external links go to the browser.
  win.webContents.setWindowOpenHandler(({ url }) => {
    if (url.startsWith('https://')) void shell.openExternal(url);
    return { action: 'deny' };
  });
  win.webContents.on('will-navigate', (e) => e.preventDefault());

  if (devRendererUrl) void win.loadURL(devRendererUrl);
  else void win.loadFile(join(__dirname, '../renderer/index.html'));

  return win;
}

function registerIpc(): void {
  ipcMain.handle(IPC.getConnection, (event): BackendConnection => {
    if (event.sender !== mainWindow?.webContents || !backend) {
      throw new Error('backend not available');
    }
    return {
      url: `ws://127.0.0.1:${backend.port}/ws`,
      token: backend.token,
      appVersion: app.getVersion(),
    };
  });
  ipcMain.on(IPC.quit, () => app.quit());
}

if (!app.requestSingleInstanceLock()) {
  app.quit();
} else {
  app.on('second-instance', () => mainWindow?.show());

  void app.whenReady().then(async () => {
    registerIpc();
    backend = await startBackend({
      backendDir: backendDir(),
      allowedOrigins: rendererOrigins(),
      onExit: (code, signal) => {
        const info: BackendExit = { code, signal };
        console.error(`[backend] exited (code=${code}, signal=${signal})`);
        mainWindow?.webContents.send(IPC.backendExit, info);
      },
    });
    mainWindow = createWindow();
  });

  app.on('window-all-closed', () => app.quit());
  app.on('will-quit', () => backend?.stop());
}
