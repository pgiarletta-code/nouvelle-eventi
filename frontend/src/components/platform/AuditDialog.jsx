import { useEffect, useState } from "react";
import { Dialog, DialogContent, DialogTitle } from "@/components/ui/dialog";
import { api } from "@/lib/api";
import { fmtDateTime } from "@/lib/format";

export function AuditDialog({ tenant, onClose }) {
  const [list, setList] = useState(null);
  useEffect(() => { api.get(`/platform/tenants/${tenant.id}/audit`).then((r) => setList(r.data)); }, [tenant.id]);
  return (
    <Dialog open onOpenChange={(o) => !o && onClose()}>
      <DialogContent className="max-w-2xl rounded-none max-h-[85vh] overflow-y-auto" data-testid="audit-dialog">
        <DialogTitle className="font-display text-3xl font-normal">Registro accessi Studio Nouvelle · {tenant.nome}</DialogTitle>
        <div className="border-t border-[#EBE3D7] mt-4 text-sm">
          {list?.map((a) => (
            <div key={a.id} className="grid grid-cols-[130px_1fr] gap-3 py-3 border-b border-[#EBE3D7]" data-testid="audit-row">
              <span className="text-xs text-[#8C8379]">{fmtDateTime(a.at)}</span>
              <span><b className="font-medium">{a.user_name}</b> · {a.method === "ENTRA" ? a.path : `${a.method} ${a.path.replace("/api", "")}`}</span>
            </div>
          ))}
          {list && !list.length && <p className="py-4 text-[#8C8379]">Nessuna attività registrata</p>}
        </div>
      </DialogContent>
    </Dialog>
  );
}
