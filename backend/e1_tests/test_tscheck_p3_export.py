import httpx, io, openpyxl
from conftest import B
from p3 import p3event, confirmed, ci
def test_export(A,O):
    e=p3event(A); c,inv,_=confirmed(A,e["id"]); ci(O,e["id"],inv["id"],punto="Ingresso A")
    r=httpx.get(f"{B}/events/{e['id']}/export.xlsx",headers=A); assert r.status_code==200,r.text[:200]
    wb=openpyxl.load_workbook(io.BytesIO(r.content)); assert {"Invitati","Presenze","Riepilogo"}<=set(wb.sheetnames),wb.sheetnames
    txt=lambda s:" ".join(str(v) for row in wb[s].iter_rows(values_only=True) for v in row if v is not None)
    assert c["nome"] in txt("Invitati") and c["nome"] in txt("Presenze") and "Ingresso A" in txt("Presenze")
    assert httpx.get(f"{B}/events/{e['id']}/export.xlsx",headers=O).status_code==403
