import httpx
from conftest import B, event
from p2 import new_inv
def test_texts(A):
    e=event(A); c,i=new_inv(A,e["id"])
    t={"whatsapp":"Ciao {nome} tscheck-WA","email_oggetto":"tscheck {nome}","email_intestazione":"H","email_corpo":"Gentile {nome} tscheck-BODY","email_condizioni":"","landing":""}
    assert httpx.put(f"{B}/events/{e['id']}/testi",json=t,headers=A).status_code==200
    a=httpx.get(f"{B}/events/{e['id']}/anteprima",headers=A).json(); assert "tscheck-BODY" in a["email_html"] and "{nome}" not in a["email_oggetto"], a.get("email_oggetto")
    w=httpx.post(f"{B}/invitations/{i['id']}/whatsapp",headers=A).json()["whatsapp_url"]
    from urllib.parse import unquote; assert "tscheck-WA" in unquote(w) and c["nome"] in unquote(w), w
