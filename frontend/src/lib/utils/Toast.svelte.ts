import Toast from "#lib/components/Toast.svelte";
import { mount, unmount } from "svelte";

export type ToastKind = "positive" | "neutral" | "negative";

export interface ToastData {
  title: string;
  description?: string;
  kind: ToastKind
}

class ToastManager {
  private toasts: Map<string, Record<string, any>> = new Map();

  private deleteToast(id: string) {
    const toast = this.toasts.get(id);
    if (!toast) {
      return;
    }
    unmount(toast);
  }

  addToast(data: ToastData) {
    const showDuration = 5000;

    const toastSection = document.getElementById("toastSection") as HTMLDivElement;
    const id = crypto.randomUUID();
    const deleteCallback = () => {
      this.deleteToast(id);
    }

    const newToast = mount(Toast, {
      target: toastSection,
      props: {
        data: data,
        onDestroySelf: deleteCallback,
      },
    })

    this.toasts.set(id, newToast);

    setTimeout(() => {
      newToast.startDestroying();
    }, showDuration);
  }
}

export const toastManager = new ToastManager();
