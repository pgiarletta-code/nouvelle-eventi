import { Download } from "lucide-react";
import { DropdownMenu, DropdownMenuContent, DropdownMenuItem, DropdownMenuLabel, DropdownMenuTrigger } from "@/components/ui/dropdown-menu";
import { PLATFORM_LOGO } from "@/lib/brand";

export const PlatformLogo = ({ className = "h-10", variant = "horizontal" }) => (
  <img src={PLATFORM_LOGO[variant]} alt="Nouvelle Eventi" className={`${className} w-auto object-contain`} data-testid="platform-logo" />
);

export const PoweredBy = ({ className = "" }) => (
  <a href="/" className={`inline-flex items-center gap-1.5 text-[10px] uppercase tracking-[0.18em] text-[#9A948C] hover:text-[#1B2A5E] transition-colors ${className}`} data-testid="powered-by">
    Powered by <img src="/platform/icon-32.png" alt="" className="h-3.5 w-3.5" /> <span className="font-semibold text-[#1B2A5E]">Nouvelle Eventi</span>
  </a>
);

const DOWNLOADS = [
  ["nouvelle-eventi-logo.png", "Logo completo (trasparente)"], ["nouvelle-eventi-logo-white.png", "Logo completo – testo bianco"],
  ["nouvelle-eventi-horizontal.png", "Logo orizzontale"], ["nouvelle-eventi-horizontal-white.png", "Logo orizzontale – testo bianco"],
  ["nouvelle-eventi-wordmark.png", "Solo scritta"], ["icon-512.png", "Icona 512 px"], ["icon-192.png", "Icona 192 px"],
];

export const LogoDownloads = () => (
  <DropdownMenu>
    <DropdownMenuTrigger className="inline-flex items-center gap-2 text-xs uppercase tracking-[0.16em] text-[#1B2A5E] hover:text-[#12B886]" data-testid="logo-download-button">
      <Download size={14} /><span className="hidden md:inline">Scarica logo PNG</span>
    </DropdownMenuTrigger>
    <DropdownMenuContent align="end" className="rounded-none w-64">
      <DropdownMenuLabel className="text-[10px] uppercase tracking-[0.18em] text-[#12B886]">PNG con sfondo trasparente</DropdownMenuLabel>
      {DOWNLOADS.map(([f, l]) => (
        <DropdownMenuItem key={f} asChild>
          <a href={`/platform/${f}`} download={f} data-testid={`logo-download-${f.replace(".png", "")}`}>{l}</a>
        </DropdownMenuItem>
      ))}
    </DropdownMenuContent>
  </DropdownMenu>
);
