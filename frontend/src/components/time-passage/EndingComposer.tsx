import { useEffect, useState, type FormEvent } from "react";
import { useServerFn } from "@tanstack/react-start";
import { ArrowRight, LoaderCircle, Sparkles, X } from "lucide-react";

import { Button } from "@/components/ui/button";
import { generateEndingMessage } from "@/lib/ending-message.functions";
import {
  MAX_MUSEUM_DESCRIPTION,
  validateMuseumDescription,
} from "@/lib/ending-message";

type EndingComposerProps = {
  open: boolean;
  onClose: () => void;
  onGenerated: (message: string) => void;
};

export function EndingComposer({ open, onClose, onGenerated }: EndingComposerProps) {
  const [description, setDescription] = useState("");
  const [pending, setPending] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const generate = useServerFn(generateEndingMessage);

  useEffect(() => {
    if (!open) return;
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape" && !pending) onClose();
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [open, onClose, pending]);

  if (!open) return null;

  const submit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const validationError = validateMuseumDescription(description);
    if (validationError) {
      setError(validationError);
      return;
    }

    setPending(true);
    setError(null);
    try {
      const result = await generate({ data: { description: description.trim() } });
      if (result.error || !result.message) {
        setError(result.error ?? "The ending couldn’t be written. Please try again.");
        return;
      }
      onGenerated(result.message);
    } catch {
      setError("The ending couldn’t be written. Your description is still here; please try again.");
    } finally {
      setPending(false);
    }
  };

  return (
    <div
      className="composer-backdrop"
      onMouseDown={(event) => {
        if (event.target === event.currentTarget && !pending) onClose();
      }}
    >
      <section
        className="ending-composer"
        role="dialog"
        aria-modal="true"
        aria-labelledby="ending-composer-title"
        aria-describedby="ending-composer-description"
      >
        <button
          type="button"
          className="composer-close"
          onClick={onClose}
          disabled={pending}
          aria-label="Close ending composer"
          title="Close"
        >
          <X />
        </button>
        <div className="eyebrow">Museum staff studio</div>
        <h2 id="ending-composer-title">Give the journey<br /><em>your ending.</em></h2>
        <p id="ending-composer-description" className="composer-intro">
          Describe your museum’s collections, atmosphere, history, or mission. AI will shape those details into a message for the moment visitors emerge from the clock tunnel.
        </p>
        <form onSubmit={submit}>
          <div className="composer-label-row">
            <label htmlFor="museum-description">About your museum</label>
            <span className={description.length > MAX_MUSEUM_DESCRIPTION ? "over-limit" : ""}>
              {description.length} / {MAX_MUSEUM_DESCRIPTION}
            </span>
          </div>
          <textarea
            id="museum-description"
            value={description}
            onChange={(event) => {
              setDescription(event.target.value);
              if (error) setError(null);
            }}
            placeholder="For example: A small maritime museum beside the old harbour, holding sailors’ journals, hand-carved figureheads, and stories of the families who lived by the sea…"
            disabled={pending}
            autoFocus
            aria-invalid={Boolean(error)}
            aria-describedby={error ? "ending-composer-error" : "ending-composer-note"}
          />
          <p id="ending-composer-note" className="composer-note">
            Your description is used only to write this message and is not saved.
          </p>
          {error && <p id="ending-composer-error" className="composer-error" role="alert">{error}</p>}
          <Button type="submit" className="composer-submit" disabled={pending}>
            {pending ? (
              <><LoaderCircle className="composer-spinner" /> Writing your ending…</>
            ) : (
              <><Sparkles /> Write my ending <ArrowRight /></>
            )}
          </Button>
        </form>
      </section>
    </div>
  );
}
