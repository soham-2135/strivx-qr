import { useEffect, useRef, useState } from "react";

interface WidgetAPI {
  render(element: HTMLElement, options: Record<string, unknown>): string;
  remove(id: string): void;
  reset(id: string): void;
}
declare global {
  interface Window {
    turnstile?: WidgetAPI;
  }
}

export default function Turnstile({
  siteKey,
  onToken,
  reset,
}: {
  siteKey: string;
  onToken: (token: string) => void;
  reset: number;
}) {
  const container = useRef<HTMLDivElement>(null);
  const widget = useRef<string | null>(null);
  const [error, setError] = useState(false);
  useEffect(() => {
    let disposed = false;
    const render = () => {
      if (
        disposed ||
        !container.current ||
        !window.turnstile ||
        widget.current !== null
      )
        return;
      widget.current = window.turnstile.render(container.current, {
        sitekey: siteKey,
        action: "draft",
        callback: onToken,
        "expired-callback": () => onToken(""),
        "error-callback": () => {
          onToken("");
          setError(true);
        },
      });
    };
    let script = document.getElementById(
      "strivx-turnstile",
    ) as HTMLScriptElement | null;
    if (!script) {
      script = document.createElement("script");
      script.id = "strivx-turnstile";
      script.src =
        "https://challenges.cloudflare.com/turnstile/v0/api.js?render=explicit";
      script.async = true;
      document.head.appendChild(script);
    }
    const failed = () => {
      onToken("");
      setError(true);
    };
    script.addEventListener("load", render);
    script.addEventListener("error", failed);
    render();
    return () => {
      disposed = true;
      script.removeEventListener("load", render);
      script.removeEventListener("error", failed);
      if (widget.current !== null) window.turnstile?.remove(widget.current);
      widget.current = null;
    };
  }, [siteKey, onToken]);
  useEffect(() => {
    if (widget.current !== null) window.turnstile?.reset(widget.current);
  }, [reset]);
  return (
    <div>
      <div ref={container} aria-label="Security check" />
      {error && (
        <p role="alert">
          Security check could not load. Check your connection and reload this
          page.
        </p>
      )}
    </div>
  );
}
