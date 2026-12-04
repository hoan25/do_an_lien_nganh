"""FastAPI entry point. Run from the repository: uvicorn webdemo.backend.app:app."""
from __future__ import annotations

from contextlib import asynccontextmanager
from typing import Annotated
from uuid import uuid4

from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.concurrency import run_in_threadpool

from .config import settings_for
from .schemas import ClickEvent, CompareRequest, CreateSession, DatasetId, ProductSearch
from .catalog import Catalog
from .service import RecommendationService
from .storage import SessionStore, StoreError


def create_app(bundle_root=None, database_path=None) -> FastAPI:
    settings = settings_for(bundle_root, database_path)

    @asynccontextmanager
    async def lifespan(application):
        store = SessionStore(settings.database_path)
        application.state.store = store
        application.state.service = await run_in_threadpool(RecommendationService, settings, store)
        application.state.catalog = await run_in_threadpool(Catalog, settings.bundle_root, application.state.service.registry)
        yield

    application = FastAPI(title="SRS Recommendation Lab", version="1.0.0", lifespan=lifespan)
    application.state.settings = settings
    application.add_middleware(
        CORSMiddleware, allow_origins=list(settings.cors_origins),
        allow_methods=["GET", "POST", "DELETE"], allow_headers=["Content-Type"],
    )

    @application.exception_handler(StoreError)
    async def handle_store_error(_request, exc):
        headers = {"Retry-After": "1"} if exc.status_code == 429 else None
        return JSONResponse(status_code=exc.status_code, content={"detail": exc.detail}, headers=headers)

    @application.get("/api/health")
    def health():
        datasets = [dataset.info() for dataset in application.state.service.registry.values()]
        status = "ok" if all(dataset["model_status"] == "ready" for dataset in datasets) else "degraded"
        return {"status": status, "datasets": datasets}

    @application.get("/api/datasets")
    def datasets():
        return {"datasets": [{**dataset.info(), 'metadata_available': key in application.state.catalog.items,
                              'metadata_error': application.state.catalog.errors.get(key)}
                for key, dataset in application.state.service.registry.items()]}

    @application.get('/api/products')
    def products(dataset: DatasetId, ids: Annotated[str, Query(max_length=2000)]):
        try:
            numbers = list(dict.fromkeys(int(value) for value in ids.split(',')))
        except ValueError:
            raise StoreError(422, 'Danh sách ID không hợp lệ.')
        if len(numbers) > 100:
            raise StoreError(422, 'Tối đa 100 sản phẩm mỗi lần tra cứu.')
        return {'items': [application.state.catalog.product(dataset, number) for number in numbers]}

    @application.post('/api/products/search')
    def product_search(payload: ProductSearch):
        session = application.state.store.get(payload.session_id)
        query = payload.query.strip()
        result = application.state.catalog.search(session['dataset'], query, payload.cursor, payload.limit)
        result.update(request_id=str(uuid4()), session_id=payload.session_id,
                      session_revision=session['revision'], dataset=session['dataset'], query=query)
        application.state.store.save_impression({**result, 'search_items': result['items']},
                                                query if payload.cursor == 0 and payload.record_history else None)
        return result

    @application.get('/api/sessions/{session_id}/search-history')
    def search_history(session_id: str):
        return application.state.store.search_history(session_id)

    @application.delete('/api/sessions/{session_id}/search-history')
    def clear_search_history(session_id: str):
        return application.state.store.search_history(session_id, clear=True)

    @application.get("/api/users")
    def users(dataset: DatasetId, cursor: Annotated[int, Query(ge=0)] = 0,
              limit: Annotated[int, Query(ge=1, le=100)] = 20,
              q: Annotated[str, Query(max_length=64)] = "", random: bool = False):
        return application.state.service.list_users(dataset, cursor, limit, q, random)

    @application.get("/api/users/{user_id}/history")
    def history(user_id: str, dataset: DatasetId):
        ids = application.state.service.dataset(dataset).history(user_id)
        return {"dataset": dataset, "user_id": user_id, "history_ids": ids,
                "history_length_used": min(20, len(ids))}

    @application.post("/api/sessions", status_code=201)
    def create_session(payload: CreateSession):
        return application.state.service.create_session(payload.dataset, payload.user_id)

    @application.get("/api/sessions/{session_id}")
    def session(session_id: str):
        return application.state.store.get(session_id)

    @application.post("/api/sessions/{session_id}/reset")
    def reset(session_id: str):
        return application.state.store.reset(session_id)

    @application.post("/api/recommendations/compare")
    def compare(payload: CompareRequest):
        # A synchronous route runs in Starlette's worker pool. The service also
        # rejects work exceeding the configured CPU inference concurrency limit.
        return application.state.service.compare(payload)

    @application.post("/api/events")
    def event(payload: ClickEvent):
        return application.state.store.click(payload.model_dump())

    @application.get("/api/benchmarks")
    def benchmarks():
        return application.state.service.benchmarks()

    @application.get("/api/benchmarks/{dataset}/download")
    def download_benchmark(dataset: DatasetId):
        path = application.state.service.benchmark_path(dataset)
        return FileResponse(path, media_type="application/json", filename=path.name)

    @application.api_route("/api/{unknown_path:path}", methods=["GET", "POST", "PUT", "DELETE", "PATCH"])
    def unknown_api(unknown_path: str):
        raise StoreError(404, "API không tồn tại.")

    dist = settings.bundle_root / "frontend" / "dist"
    if (dist / "index.html").is_file():
        application.mount("/", StaticFiles(directory=dist, html=True), name="frontend")
    else:
        @application.get("/")
        def root():
            return {"application": "SRS Recommendation Lab", "docs": "/docs",
                    "message": "Frontend chưa build. Chạy Vite tại http://127.0.0.1:5173 hoặc build frontend/dist."}
    return application


app = create_app()
