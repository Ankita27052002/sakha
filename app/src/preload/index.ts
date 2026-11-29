import { contextBridge, ipcRenderer, type IpcRendererEvent } from 'electron';
import { IPC, type BackendExit, type VedBridge } from '../shared/bridge';

const bridge: VedBridge = {
  getConnection: () => ipcRenderer.invoke(IPC.getConnection),
  onBackendExit(listener) {
    const wrapped = (_e: IpcRendererEvent, info: BackendExit): void => listener(info);
    ipcRenderer.on(IPC.backendExit, wrapped);
    return () => ipcRenderer.removeListener(IPC.backendExit, wrapped);
  },
  quit: () => ipcRenderer.send(IPC.quit),
};

contextBridge.exposeInMainWorld('ved', bridge);
