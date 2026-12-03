import { ArrowLeft, X } from 'lucide-react';
import { useEffect, useId, useRef } from 'react';
import type { ReactNode } from 'react';
import { IconButton } from './Primitives';

export function Drawer({
  title,
  eyebrow,
  children,
  onClose,
  onBack,
}: {
  title: string;
  eyebrow?: string;
  children: ReactNode;
  onClose: () => void;
  onBack?: () => void;
}) {
  const ref = useRef<HTMLDialogElement>(null);
  const titleId = useId();
  useEffect(() => {
    const dialog = ref.current;
    const previous = document.activeElement as HTMLElement | null;
    dialog?.showModal();
    return () => {
      dialog?.close();
      previous?.focus();
    };
  }, []);
  return (
    <dialog
      className="detail-drawer"
      ref={ref}
      aria-labelledby={titleId}
      onCancel={(event) => {
        event.preventDefault();
        onClose();
      }}
      onClick={(event) => {
        if (event.target === event.currentTarget) {
          const bounds = event.currentTarget.getBoundingClientRect();
          if (event.clientX < bounds.left) onClose();
        }
      }}
    >
      <div className="drawer-heading">
        <div className="drawer-heading-text">
          {onBack && (
            <IconButton label="Back to previous detail" onClick={onBack}>
              <ArrowLeft size={16} />
            </IconButton>
          )}
          <div>
            {eyebrow && <span className="eyebrow">{eyebrow}</span>}
            <h2 id={titleId}>{title}</h2>
          </div>
        </div>
        <IconButton label="Close detail" onClick={onClose}>
          <X size={18} />
        </IconButton>
      </div>
      <div className="drawer-body">{children}</div>
    </dialog>
  );
}
export function Modal({
  title,
  children,
  onClose,
  className = '',
}: {
  title: string;
  children: ReactNode;
  onClose: () => void;
  className?: string;
}) {
  const ref = useRef<HTMLDialogElement>(null);
  const titleId = useId();
  useEffect(() => {
    const dialog = ref.current;
    const previous = document.activeElement as HTMLElement | null;
    dialog?.showModal();
    return () => {
      dialog?.close();
      previous?.focus();
    };
  }, []);
  return (
    <dialog
      ref={ref}
      className={`modal ${className}`}
      aria-labelledby={titleId}
      onCancel={(event) => {
        event.preventDefault();
        onClose();
      }}
    >
      <div className="modal-heading">
        <h2 id={titleId}>{title}</h2>
        <IconButton label="Close dialog" onClick={onClose}>
          <X size={17} />
        </IconButton>
      </div>
      <div className="modal-body">{children}</div>
    </dialog>
  );
}
