import { useEffect, useRef, useState, type ReactNode } from "react";
import { message } from "./api";
export function Alert({ children }: { children: ReactNode }) {
  return (
    <p className="alert" role="alert">
      {children}
    </p>
  );
}
export function Empty({ children }: { children: ReactNode }) {
  return <div className="empty">{children}</div>;
}
export function ConfirmButton({
  label,
  description,
  onConfirm,
  requireReason = false,
}: {
  label: string;
  description: string;
  onConfirm: (reason: string) => Promise<void>;
  requireReason?: boolean;
}) {
  const [open, setOpen] = useState(false);
  const [reason, setReason] = useState("");
  const [pending, setPending] = useState(false);
  const [error, setError] = useState("");
  const dialog = useRef<HTMLDialogElement>(null);
  const trigger = useRef<HTMLButtonElement>(null);
  const cancel = useRef<HTMLButtonElement>(null);
  useEffect(() => {
    if (!open || !dialog.current) return;
    const element = dialog.current;
    const button = trigger.current;
    element.showModal();
    cancel.current?.focus();
    return () => {
      element.close();
      button?.focus();
    };
  }, [open]);
  return (
    <>
      <button
        ref={trigger}
        type="button"
        className="secondary"
        onClick={() => {
          setError("");
          setReason("");
          setOpen(true);
        }}
      >
        {label}
      </button>
      {open && (
        <div className="modal-backdrop">
          <dialog
            ref={dialog}
            onCancel={() => setOpen(false)}
            role="dialog"
            aria-modal="true"
            aria-labelledby="confirm-title"
            className="modal"
          >
            <h2 id="confirm-title">{label}?</h2>
            <p>{description}</p>
            <label>
              Reason ({requireReason ? "required" : "optional"})
              <input
                maxLength={300}
                value={reason}
                onChange={(event) => setReason(event.target.value)}
              />
            </label>
            {error && <Alert>{error}</Alert>}
            <div className="actions">
              <button
                ref={cancel}
                autoFocus
                onClick={() => setOpen(false)}
                disabled={pending}
              >
                Cancel
              </button>
              <button
                disabled={pending}
                onClick={async () => {
                  if (requireReason && !reason.trim()) {
                    setError("Enter a reason before confirming.");
                    return;
                  }
                  setPending(true);
                  try {
                    await onConfirm(reason);
                    setOpen(false);
                  } catch (cause) {
                    setError(message(cause));
                  } finally {
                    setPending(false);
                  }
                }}
              >
                {pending ? "Saving…" : `Confirm ${label.toLowerCase()}`}
              </button>
            </div>
          </dialog>
        </div>
      )}
    </>
  );
}
