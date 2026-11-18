import httpx
from conftest import B, contact, sfx
def test_requires_email_or_phone(A):
    r=httpx.post(f"{B}/contacts",json={"nome":"tscheck-x","cognome":"y"},headers=A); assert r.status_code in(400,422) and "Inserisci almeno email o telefono" in r.text
def test_csv_import_dupes_and_search(A):
    s=sfx(); csv=f"nome,cognome,email,telefono,tipo\ntscheck-imp{s},A,delivered+imp{s}@resend.dev,,lead\ntscheck-imp{s},A,delivered+imp{s}@resend.dev,,lead\n"
    r=httpx.post(f"{B}/contacts/import",files={"file":("c.csv",csv,"text/csv")},headers=A); assert r.status_code==200,r.text
    assert "Importati 1 contatti, 1 duplicati saltati" in r.text, r.text
    l=httpx.get(f"{B}/contacts",params={"q":f"tscheck-imp{s}"},headers=A).json(); l=l if isinstance(l,list) else l.get("items",l)
    assert len(l)==1
def test_xlsx_import(A):
    import io, openpyxl
    s=sfx(); wb=openpyxl.Workbook(); ws=wb.active; ws.append(["nome","cognome","email"]); ws.append([f"tscheck-x{s}","B",f"delivered+x{s}@resend.dev"])
    b=io.BytesIO(); wb.save(b)
    r=httpx.post(f"{B}/contacts/import",files={"file":("c.xlsx",b.getvalue(),"application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},headers=A)
    assert r.status_code==200 and "Importati 1 contatti, 0 duplicati saltati" in r.text, r.text
def test_tipo_filter(A):
    c=contact(A,tipo="cliente")
    l=httpx.get(f"{B}/contacts",params={"q":c["nome"],"tipo":"cliente"},headers=A).json(); l=l if isinstance(l,list) else l.get("items",l); assert len(l)==1
    l=httpx.get(f"{B}/contacts",params={"q":c["nome"],"tipo":"lead"},headers=A).json(); l=l if isinstance(l,list) else l.get("items",l); assert len(l)==0
