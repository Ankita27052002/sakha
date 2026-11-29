/// <reference types="vite/client" />
import type { VedBridge } from '../shared/bridge';

declare global {
  interface Window {
    ved: VedBridge;
  }
}
