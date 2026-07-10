"""LiteChroma REST API (FastAPI) — optional ``[server]`` extra."""

import shutil
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

from litechroma import __version__
from litechroma.api.client import LiteClient
from litechroma.config.settings import Settings, load_settings
from litechroma.utils.logging import configure_logging, startup_banner
from litechroma.utils.memory import rss_mb

try:
    from fastapi import Body, FastAPI, HTTPException
    from pydantic import BaseModel, Field
except ImportError:  # optional until server extra is installed
    Body = FastAPI = HTTPException = BaseModel = Field = None  # type: ignore[misc, assignment]


if BaseModel is not None:

    class CreateCollection(BaseModel):
        name: str
        dimension: int
        metric: str = "cosine"
        index: Optional[str] = None

    class PatchCollection(BaseModel):
        name: Optional[str] = None

    class VectorUpsert(BaseModel):
        collection: str
        ids: List[str]
        embeddings: List[List[float]]
        metadatas: Optional[List[Optional[Dict[str, Any]]]] = None
        documents: Optional[List[Optional[str]]] = None

    class VectorDelete(BaseModel):
        collection: str
        ids: List[str]

    class SearchRequest(BaseModel):
        collection: str
        query_embeddings: List[List[float]]
        top_k: int = Field(default=10, ge=1)
        where: Optional[Dict[str, Any]] = None
        score_threshold: Optional[float] = None
        include_metadata: bool = True
        include_documents: bool = True
        include_embeddings: bool = False
        include_distances: bool = True

    class BackupRequest(BaseModel):
        destination: str

    class RestoreRequest(BaseModel):
        source: str


def create_app(settings: Optional[Settings] = None, client: Optional[LiteClient] = None):
    if FastAPI is None or BaseModel is None:
        raise ImportError(
            "LiteChroma server requires FastAPI. Install with: pip install 'litechroma[server]'"
        )

    settings = settings or load_settings()
    configure_logging(settings.logging.level)
    db = client or LiteClient(path=settings.storage.path, settings=settings)

    app = FastAPI(title="LiteChroma", version=__version__)
    app.state.settings = settings
    app.state.db = db
    app.state.started_at = time.time()

    @app.on_event("startup")
    def _startup() -> None:
        names = db.list_collections()
        startup_banner(
            version=__version__,
            port=settings.server.port,
            collections=len(names),
            memory_mb=rss_mb(),
        )

    def _check_api_key(authorization: Optional[str] = None, x_api_key: Optional[str] = None) -> None:
        expected = settings.security.api_key
        if not expected:
            return
        token = x_api_key
        if authorization and authorization.lower().startswith("bearer "):
            token = authorization.split(" ", 1)[1]
        if token != expected:
            raise HTTPException(status_code=401, detail="invalid api key")

    @app.get("/health")
    def health() -> Dict[str, Any]:
        return {"status": "ok", "uptime_s": time.time() - app.state.started_at}

    @app.get("/version")
    def version() -> Dict[str, str]:
        return {"version": __version__, "name": "LiteChroma"}

    @app.get("/stats")
    def stats() -> Dict[str, Any]:
        s = db.stats()
        s["memory_mb"] = rss_mb()
        return s

    @app.get("/collections")
    def list_collections() -> Dict[str, Any]:
        return {"collections": db.list_collections()}

    @app.post("/collections")
    def create_collection(body: CreateCollection = Body(...)) -> Dict[str, Any]:
        try:
            col = db.create_collection(
                body.name, body.dimension, metric=body.metric, index=body.index
            )
        except ValueError as e:
            raise HTTPException(status_code=409, detail=str(e)) from e
        return col.stats()

    @app.delete("/collections/{name}")
    def delete_collection(name: str) -> Dict[str, str]:
        try:
            db.delete_collection(name)
        except FileNotFoundError as e:
            raise HTTPException(status_code=404, detail=str(e)) from e
        return {"status": "deleted", "name": name}

    @app.patch("/collections/{name}")
    def patch_collection(name: str, body: PatchCollection = Body(...)) -> Dict[str, Any]:
        if not body.name:
            raise HTTPException(status_code=400, detail="name is required")
        try:
            col = db.rename_collection(name, body.name)
        except (FileNotFoundError, ValueError) as e:
            raise HTTPException(status_code=400, detail=str(e)) from e
        return col.stats()

    @app.post("/vectors")
    def add_vectors(body: VectorUpsert = Body(...)) -> Dict[str, Any]:
        try:
            col = db.get_collection(body.collection)
        except FileNotFoundError as e:
            raise HTTPException(status_code=404, detail=str(e)) from e
        col.add(
            body.ids,
            body.embeddings,
            metadatas=body.metadatas,
            documents=body.documents,
        )
        return {"status": "ok", "count": len(body.ids)}

    @app.put("/vectors")
    def upsert_vectors(body: VectorUpsert = Body(...)) -> Dict[str, Any]:
        return add_vectors(body)

    @app.delete("/vectors")
    def delete_vectors(body: VectorDelete = Body(...)) -> Dict[str, Any]:
        try:
            col = db.get_collection(body.collection)
        except FileNotFoundError as e:
            raise HTTPException(status_code=404, detail=str(e)) from e
        removed = col.delete(body.ids)
        return {"status": "ok", "deleted": removed}

    @app.get("/vectors/{collection}/{vector_id}")
    def get_vector(collection: str, vector_id: str) -> Dict[str, Any]:
        try:
            col = db.get_collection(collection)
        except FileNotFoundError as e:
            raise HTTPException(status_code=404, detail=str(e)) from e
        result = col.get(ids=[vector_id], include_embeddings=True)
        if not result["ids"]:
            raise HTTPException(status_code=404, detail="vector not found")
        return {
            "id": result["ids"][0],
            "metadata": result["metadatas"][0],
            "document": result["documents"][0],
            "embedding": result.get("embeddings", [None])[0],
        }

    @app.post("/search")
    def search(body: SearchRequest = Body(...)) -> Dict[str, Any]:
        try:
            col = db.get_collection(body.collection)
        except FileNotFoundError as e:
            raise HTTPException(status_code=404, detail=str(e)) from e
        return col.search(
            body.query_embeddings,
            top_k=body.top_k,
            where=body.where,
            score_threshold=body.score_threshold,
            include_metadata=body.include_metadata,
            include_documents=body.include_documents,
            include_embeddings=body.include_embeddings,
            include_distances=body.include_distances,
        )

    @app.post("/backup")
    def backup(body: BackupRequest = Body(...)) -> Dict[str, str]:
        dest = Path(body.destination)
        if dest.exists():
            raise HTTPException(status_code=409, detail="destination exists")
        shutil.copytree(db.path, dest)
        return {"status": "ok", "destination": str(dest)}

    @app.post("/restore")
    def restore(body: RestoreRequest = Body(...)) -> Dict[str, str]:
        src = Path(body.source)
        if not src.exists():
            raise HTTPException(status_code=404, detail="source not found")
        db.close()
        if db.path.exists():
            shutil.rmtree(db.path)
        shutil.copytree(src, db.path)
        app.state.db = LiteClient(path=db.path, settings=settings)
        return {"status": "ok", "source": str(src)}

    return app


def main() -> None:
    settings = load_settings()
    try:
        import uvicorn
    except ImportError as e:
        raise ImportError(
            "Install server extras: pip install 'litechroma[server]'"
        ) from e
    app = create_app(settings)
    uvicorn.run(
        app,
        host=settings.server.host,
        port=settings.server.port,
        log_level=settings.logging.level,
    )


if __name__ == "__main__":
    main()
