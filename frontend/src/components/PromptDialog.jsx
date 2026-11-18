import { useEffect, useState } from "react";
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from "@/components/ui/dialog";

export default function PromptDialog({ open, title, description, label, initial = "", type = "text", submitLabel, onSubmit, onClose, testId }) {
  const [value, setValue] = useState(initial);
  useEffect(() => { if (open) setValue(initial); }, [open, initial]);
  const submit = (e) => { e.preventDefault(); onSubmit(value); };
  return (
    <Dialog open={open} onOpenChange={(o) => !o && onClose()}>
      <DialogContent className="max-w-md rounded-none bg-[#FAF8F5]" data-testid={testId}>
        <DialogHeader>
          <DialogTitle className="font-display text-3xl font-normal">{title}</DialogTitle>
          <DialogDescription className="text-sm text-[#736B63]">{description}</DialogDescription>
        </DialogHeader>
        <form onSubmit={submit} className="space-y-4">
          <label className="block"><span className="eyebrow block mb-2">{label}</span>
            <input autoFocus type={type} value={value} onChange={(e) => setValue(e.target.value)} className="input-lux" data-testid={`${testId}-input`} /></label>
          <button type="submit" className="btn-primary w-full" data-testid={`${testId}-submit`}>{submitLabel}</button>
        </form>
      </DialogContent>
    </Dialog>
  );
}
