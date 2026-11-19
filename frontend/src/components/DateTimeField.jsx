import { useEffect, useRef, useState } from "react";
import DateField from "@/components/DateField";

// value: "YYYY-MM-DDTHH:mm" (Europe/Rome local) or ""
export default function DateTimeField({ value, onChange, error, testId }) {
  const [date, time] = value ? value.split("T") : ["", ""];
  const [timeText, setTimeText] = useState(time || "");
  const dateRef = useRef(date);
  useEffect(() => { dateRef.current = date; }, [date]);
  useEffect(() => setTimeText(time || ""), [time]);

  const setDate = (d) => {
    dateRef.current = d;
    const t = /^([01]\d|2[0-3]):[0-5]\d$/.test(timeText) ? timeText : time || "18:00";
    onChange(d ? `${d}T${t}` : "");
  };
  const commitTime = (t) => {
    setTimeText(t);
    if (/^([01]\d|2[0-3]):[0-5]\d$/.test(t) && dateRef.current) onChange(`${dateRef.current}T${t}`);
  };

  return (
    <div className="flex flex-wrap sm:flex-nowrap gap-2 items-start min-w-0">
      <DateField value={date} onChange={setDate} error={error} testId={`${testId}-date-input`} buttonTestId={`${testId}-date`} className="w-full sm:w-auto sm:flex-1" />
      <input value={timeText} onChange={(e) => commitTime(e.target.value.replace(/[^\d:]/g, "").slice(0, 5))} placeholder="HH:mm" inputMode="numeric"
        disabled={!date && !dateRef.current} className={`input-lux w-24 font-code text-center ${error ? "input-error" : ""}`} data-testid={`${testId}-time`} />
      {value && <button type="button" onClick={() => onChange("")} className="text-xs text-[#8C8379] hover:text-[#1A1816] px-1 py-3" data-testid={`${testId}-clear`}>×</button>}
    </div>
  );
}
