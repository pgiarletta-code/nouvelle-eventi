from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from core import db, oid, require_admin
from models import Cluster

router = APIRouter(prefix="/clusters", tags=["cluster"], dependencies=[Depends(require_admin)])


class ClusterIn(BaseModel):
    nome: str
    filtri: dict = {}


@router.get("")
async def list_clusters():
    return [Cluster.from_mongo(d).out() for d in await db.clusters.find().sort("nome", 1).to_list(500)]


@router.post("")
async def create_cluster(body: ClusterIn):
    nome = body.nome.strip()
    if not nome:
        raise HTTPException(status_code=422, detail="Il nome del cluster è obbligatorio")
    filtri = {k: v for k, v in body.filtri.items() if v not in (None, "", False)}
    existing = await db.clusters.find_one({"nome": nome})
    if existing:
        await db.clusters.update_one({"_id": existing["_id"]}, {"$set": {"filtri": filtri}})
        return Cluster.from_mongo({**existing, "filtri": filtri}).out()
    c = Cluster(nome=nome, filtri=filtri)
    c.id = str((await db.clusters.insert_one(c.to_mongo())).inserted_id)
    return c.out()


@router.delete("/{cluster_id}")
async def delete_cluster(cluster_id: str):
    await db.clusters.delete_one({"_id": oid(cluster_id)})
    return {"ok": True}
