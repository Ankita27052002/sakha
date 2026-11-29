import './styles.css';
import { ChatView } from './chat/chat';
import { VedClient, type ConnectionState } from './ws/client';
import { isError, isReplyChunk } from './ws/protocol';

const STATUS_TEXT: Record<ConnectionState, string> = {
  connecting: 'connecting…',
  connected: 'online',
  disconnected: 'reconnecting…',
  unauthorized: 'rejected by backend',
};

async function start(): Promise<void> {
  const app = document.querySelector<HTMLElement>('#app');
  const status = document.querySelector<HTMLElement>('#status');
  const closeBtn = document.querySelector<HTMLButtonElement>('#close');
  if (!app || !status || !closeBtn) throw new Error('index.html is missing required elements');

  closeBtn.addEventListener('click', () => window.ved.quit());

  let client: VedClient | null = null;
  const chat = new ChatView(app, (text) => client?.sendText(text) ?? false);
  chat.setEnabled(false);

  window.ved.onBackendExit(() => {
    chat.add('system', 'Backend stopped. Restart the app.');
    client?.close();
  });

  const conn = await window.ved.getConnection();
  client = new VedClient(conn, {
    onState(state) {
      status.textContent = STATUS_TEXT[state];
      status.dataset['state'] = state;
      chat.setEnabled(state === 'connected');
    },
    onMessage(msg) {
      if (isReplyChunk(msg)) chat.add('ved', msg.data.text);
      else if (isError(msg)) chat.add('system', msg.data.message);
    },
  });
  client.connect();
}

void start();
