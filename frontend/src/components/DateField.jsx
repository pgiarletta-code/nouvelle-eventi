import { useEffect, useState } from "react";
import { CalendarDays } from "lucide-react";
import { it } from "date-fns/locale";
import { Popover, PopoverContent, PopoverTrigger } from "@/components/ui/popover";
import { Calendar } from "@/components/ui/calendar";

const pad = (n) => String(n).padStart(2, "0");
export const isoToIt = (iso) => (iso ? iso.slice(0, 10).split("-").reverse().join("/") : "");

const CAL_CLASSES = {
  caption_label: "font-display text-lg capitalize text-[#1A1816]",
  head_cell: "text-[#8C8379] w-9 font-normal text-[0.7rem] uppercase tracking-[0.08em]",
  day: "h-9 w-9 p-0 font-normal rounded-none hover:bg-[#F5EFE6] aria-selected:opacity-100",
  day_selected: "bg-[#1A1816] text-[#FAF8F5] hover:bg-[#1A1816] hover:text-[#FAF8F5] focus:bg-[#1A1816] focus:text-[#FAF8F5]",
  day_today: "border border-[#B89758] text-[#1A1816]",
  day_outside: "text-[#C9C0B4] opacity-60",
};

export const AtelierCalendar = (props) => (
  <Calendar locale={it} weekStartsOn={1} classNames={CAL_CLASSES} className="p-3 bg-[#FAF8F5]" {...props} />
);

function parseIt(text) {
  const m = text.match(/^(\d{2})\/(\d{2})\/(\d{4})$/) || text.match(/^(\d{4})-(\d{2})-(\d{2})$/);
  if (!m) return null;
  const [d, mo, y] = text.includes("-") ? [m[3], m[2], m[1]] : [m[1], m[2], m[3]];
  const dt = new Date(Number(y), Number(mo) - 1, Number(d));
  if (dt.getFullYear() !== Number(y) || dt.getMonth() !== Number(mo) - 1 || dt.getDate() !== Number(d)) return null;
  return `${y}-${mo}-${d}`;
}

function mask(raw) {
  if (/^\d{4}-\d{2}-\d{2}$/.test(raw)) return raw;
  const digits = raw.replace(/\D/g, "").slice(0, 8);
  return [digits.slice(0, 2), digits.slice(2, 4), digits.slice(4)].filter(Boolean).join("/");
}

// value/onChange: "YYYY-MM-DD" or ""
export default function DateField({ value, onChange, error, testId, buttonTestId, disabled, className = "", compact }) {
  const [text, setText] = useState(isoToIt(value));
  const [open, setOpen] = useState(false);
  const [invalid, setInvalid] = useState(false);
  useEffect(() => { setText(isoToIt(value)); setInvalid(false); }, [value]);

  const type = (e) => {
    const prev = text;
    let raw = e.target.value;
    const digits = raw.replace(/\D/g, "");
    if (parseIt(prev) && digits.length > 8) raw = digits.slice(-1);
    const t = mask(raw);
    setText(/^\d{4}-/.test(t) ? isoToIt(t) : t);
    if (!t) { setInvalid(false); return onChange(""); }
    const iso = parseIt(t);
    if (iso) { setInvalid(false); onChange(iso); }
  };
  const blur = () => setInvalid(!!text && !parseIt(text));
  const pick = (d) => {
    if (!d) return;
    onChange(`${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`);
    setOpen(false);
  };
  const selected = value ? new Date(`${value.slice(0, 10)}T12:00:00`) : undefined;
  const bad = error || invalid;
  return (
    <div className={`min-w-0 ${className}`}>
      <div className={`flex items-stretch border bg-white ${bad ? "border-[#EF4444]" : "border-[#DDD2C1] focus-within:border-[#1A1816]"} ${disabled ? "opacity-60" : ""}`}>
        <input value={text} onChange={type} onBlur={blur} onFocus={(e) => parseIt(e.target.value) && e.target.select()} placeholder="gg/mm/aaaa" inputMode="numeric" disabled={disabled} aria-invalid={!!bad}
          className={`flex-1 min-w-0 bg-transparent outline-none px-3 ${compact ? "py-2" : "py-3"} text-sm font-code tracking-wide`} data-testid={testId} />
        <Popover open={open} onOpenChange={setOpen}>
          <PopoverTrigger asChild>
            <button type="button" disabled={disabled} className="px-3 text-[#B89758] hover:text-[#1A1816] border-l border-[#EBE3D7]" aria-label="Apri calendario"
              data-testid={buttonTestId || `${testId}-calendar-button`}><CalendarDays size={15} /></button>
          </PopoverTrigger>
          <PopoverContent className="w-auto max-w-[calc(100vw-24px)] p-0 rounded-none border-[#DDD2C1]" align="start" collisionPadding={12}>
            <AtelierCalendar mode="single" selected={selected} onSelect={pick} defaultMonth={selected} initialFocus />
          </PopoverContent>
        </Popover>
      </div>
      {invalid && !error && <p className="text-[11px] text-[#B91C1C] mt-1" data-testid={`${testId}-invalid`}>Data non valida (gg/mm/aaaa)</p>}
    </div>
  );
}
