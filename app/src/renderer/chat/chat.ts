export type Speaker = 'ved' | 'user' | 'system';

/** Minimal chat overlay: message list + input. Text is always set via textContent (no HTML). */
export class ChatView {
  private readonly list: HTMLElement;
  private readonly form: HTMLFormElement;
  private readonly input: HTMLInputElement;

  constructor(root: HTMLElement, onSend: (text: string) => boolean) {
    this.list = must(root.querySelector<HTMLElement>('#messages'));
    this.form = must(root.querySelector<HTMLFormElement>('#chat-form'));
    this.input = must(root.querySelector<HTMLInputElement>('#chat-input'));

    this.form.addEventListener('submit', (e) => {
      e.preventDefault();
      const text = this.input.value.trim();
      if (!text) return;
      if (onSend(text)) {
        this.add('user', text);
        this.input.value = '';
      }
    });
  }

  add(who: Speaker, text: string): void {
    const bubble = document.createElement('div');
    bubble.className = `bubble ${who}`;
    bubble.textContent = text;
    this.list.append(bubble);
    this.list.scrollTop = this.list.scrollHeight;
  }

  setEnabled(enabled: boolean): void {
    this.input.disabled = !enabled;
    this.input.placeholder = enabled ? 'Talk to Ved…' : 'Waiting for Ved…';
  }
}

function must<T>(el: T | null): T {
  if (!el) throw new Error('chat markup is missing an element');
  return el;
}
