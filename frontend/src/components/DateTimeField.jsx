import { useEffect, useState } from "react";
import { CalendarDays } from "lucide-react";
import { it } from "date-fns/locale";
import { Popover, PopoverContent, PopoverTrigger } from "@/components/ui/popover";
import { Calendar } from "@/components/ui/calendar";

const pad = (n) => String(n).padStart(2, "0");

// value: "YYYY-MM-DDTHH:mm" (Europe/Rome local) or ""
export default function DateTimeField({ value, onChange, error, testId }) {
  const [date, time] = value ? value.split("T") : ["", ""];
  const [open, setOpen] = useState(false);
  const [timeText, setTimeText] = useState(time || "");
  useEffect(() => setTimeText(time || ""), [time]);

  const selected = date ? new Date(`${date}T12:00:00`) : undefined;
  const label = date ? date.split("-").reverse().join("/") : "gg/mm/aaaa";
  const pickDate = (d) => {
    if (!d) return;
    onChange(`${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}T${time || "18:00"}`);
    setOpen(false);
  };
  const commitTime = (t) => {
    setTimeText(t);
    if (/^([01]\d|2[0-3]):[0-5]\d$/.test(t) && date) onChange(`${date}T${t}`);
  };

  return (
    <div className="flex gap-2">
      <Popover open={open} onOpenChange={setOpen}>
        <PopoverTrigger asChild>
          <button type="button" className={`input-lux flex items-center gap-2 text-left ${error ? "input-error" : ""} ${date ? "" : "text-[#B5ACA1]"}`} data-testid={`${testId}-date`}>
            <CalendarDays size={14} className="text-[#B89758] shrink-0" />{label}
          </button>
        </PopoverTrigger>
        <PopoverContent className="w-auto p-0 rounded-none" align="start">
          <Calendar mode="single" selected={selected} onSelect={pickDate} locale={it} weekStartsOn={1} defaultMonth={selected} initialFocus />
        </PopoverContent>
      </Popover>
      <input value={timeText} onChange={(e) => commitTime(e.target.value.replace(/[^\d:]/g, "").slice(0, 5))} placeholder="HH:mm" inputMode="numeric"
        disabled={!date} className={`input-lux w-28 font-code text-center ${error ? "input-error" : ""}`} data-testid={`${testId}-time`} />
      {value && <button type="button" onClick={() => onChange("")} className="text-xs text-[#8C8379] hover:text-[#1A1816] px-1" data-testid={`${testId}-clear`}>×</button>}
    </div>
  );
}
