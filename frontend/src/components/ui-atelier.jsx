export const Field = ({ label, error, children, hint, testId }) => (
  <label className="block" data-testid={testId}>
    <span className="eyebrow block mb-2">{label}</span>
    {children}
    {hint && !error && <span className="block mt-1.5 text-xs text-[#8C8379]">{hint}</span>}
    {error && <span className="block mt-1.5 text-xs text-[#B91C1C]" data-testid={testId ? `${testId}-error` : undefined}>{error}</span>}
  </label>
);

export const NSelect = ({ value, onChange, options, placeholder, testId, className = "" }) => (
  <select
    value={value}
    onChange={(e) => onChange(e.target.value)}
    data-testid={testId}
    className={`input-lux appearance-none pr-10 bg-[url("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='12' height='12' viewBox='0 0 24 24' fill='none' stroke='%238C7A5B' stroke-width='2'><path d='M6 9l6 6 6-6'/></svg>")] bg-no-repeat bg-[right_1rem_center] ${className}`}
  >
    {placeholder !== undefined && <option value="">{placeholder}</option>}
    {Object.entries(options).map(([k, v]) => (
      <option key={k} value={k}>{v}</option>
    ))}
  </select>
);

export const PageHeader = ({ eyebrow, title, children }) => (
  <div className="flex flex-col gap-6 md:flex-row md:items-end md:justify-between mb-10 fade-up">
    <div>
      {eyebrow && <p className="eyebrow mb-3">{eyebrow}</p>}
      <h1 className="font-display text-4xl sm:text-5xl lg:text-6xl font-normal tracking-tight leading-[1.05]">{title}</h1>
    </div>
    {children && <div className="flex flex-wrap gap-3">{children}</div>}
  </div>
);

export const Empty = ({ text, testId }) => (
  <div className="py-16 text-center text-sm text-[#8C8379] border border-dashed border-[#DDD2C1]" data-testid={testId}>{text}</div>
);
