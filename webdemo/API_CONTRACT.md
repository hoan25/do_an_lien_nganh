# Contract for the local SRS demo

All endpoints are under `/api`. Errors use `{detail: string}` (422 may use FastAPI's validation array). Dataset identifiers: `beauty`, `sports`. Rank is one-based; item IDs are integers; user IDs are strings. No target is included in recommendation input.

- `GET /health`: `{status: "ok"|"degraded", datasets: DatasetInfo[]}`.
- `GET /datasets`: `{datasets: DatasetInfo[]}`.
- `DatasetInfo`: `{id, label, users, items, interactions, epoch, model_status: "ready"|"error", model_error: string|null, model_version: string|null}`. `/datasets` additionally includes `metadata_available` and `metadata_error`.
- `GET /users?dataset=beauty&cursor=0&limit=20&q=1&random=false`: `{items: [{user_id, history_length}], next_cursor: number|null, total: number}`. `q` searches ID; `random=true` returns one random user.
- `GET /users/{user_id}/history?dataset=beauty`: `{dataset,user_id,history_ids,history_length_used}`. History excludes the final test target.
- `POST /sessions`: `{dataset,user_id: string|null}`. Null means a cold-start session. Returns `Session`.
- `GET /sessions/{session_id}` returns `Session`.
- `POST /sessions/{session_id}/reset` returns `Session` (revision increments).
- `Session`: `{session_id,dataset,user_id,history_ids:number[],original_history_ids:number[],added_item_ids:number[],revision:number,history_length_used:number}`.
- `POST /recommendations/compare`: `{session_id,k:5|10|20,alpha_mode:"auto"|"manual",alpha?:number,candidate_count?:number}`. Candidate count defaults 200; range 20..500 and >= k. Manual alpha is required in [0,1]. Returns `Comparison`.
- `Comparison`: `{request_id,session_id,session_revision,dataset,model_version,mode:"personalized"|"popular",k,history_length_used,candidate_count_after_filter,alpha_used:number|null,baseline_items:RecommendationItem[],srs_items:RecommendationItem[],baseline_ild:number,srs_ild:number,shared_item_ids:number[],slate_score:number|null,timing_ms:{retrieval:number,selection:number,total:number},warnings:string[]}`.
- `RecommendationItem`: `{item_id:number,rank:number,relevance:number,similarity_penalty:number|null,marginal_gain:number|null}`. Popularity mode uses training counts for relevance (UI labels them accordingly), not ICSRec scores.
- `POST /events`: `{event_id:string,session_id,request_id,method:"icsrec"|"srs"|"search",item_id:number,type:"click"}` returns `{duplicate:boolean,session:Session}`. Validate item membership, source method and impression/session revision. Deduplicate event_id atomically; reject reuse with a different payload. Old impressions after a new click/reset are stale (409).
- `GET /benchmarks`: `{benchmarks:[{dataset,label,epoch,source:"kaggle_saved",metrics:original_results_json}]}`.
- `GET /benchmarks/{dataset}/download`: original JSON attachment.

## Product catalog (17 October 2026)

- `GET /products?dataset=beauty&ids=1,2,3`: `{items: Product[]}`. At most 100 distinct valid model IDs per request. Sports returns neutral ID-only products.
- `Product`: `{item_id,title,asin,image_url,price,brand,category,metadata_available}`. Title is preserved from the metadata file; generated extraction fallback names become `Item #ID`. Image URL is external and nullable. Price is a nullable historical dataset value, not a live price or a claimed currency.
- `POST /products/search`: `{session_id,query?:string,cursor?:number,limit?:number,record_history?:boolean}`. Query at most 200 characters, cursor 0..100000, limit 1..50 (default 6), record_history defaults true. Returns `{request_id,session_id,session_revision,dataset,query,items:Product[],total,cursor,next_cursor}`. Search uses case/accent-insensitive substrings across name, ASIN, ID, brand and category; all query tokens must match. Empty query browses catalog. Missing metadata returns 503. Automatic catalog refresh after click/reset sends record_history=false: it creates a valid impression for the new revision without adding a keyword-history entry.
- Every search page is saved as an immutable impression with `search_items`, allowing validated clicks using `method:"search"`. Search itself never changes the interaction history/model input.
- `GET /sessions/{session_id}/search-history`: `{items:[{request_id,query,created_at}]}`, latest 50 query submissions in descending order. UTC timestamp format `YYYY-MM-DD HH:MM:SS`. Pagination and blank-query browsing do not add search-history entries.
- `DELETE /sessions/{session_id}/search-history`: clears keyword history only and returns `{items:[]}`. Impressions/events remain for click validation and audit; interaction history is unchanged.

Inference: model eval/inference mode, no exploration, no per-request mutation of shared model configuration. Retrieve top-M once, then remove all seen items; both methods use this exact pool. User history is sequence[:-1], truncate to last 20 only for encoding. Popularity counts use all sequences[:-2]. Manual alpha is request-local. No raw history injection endpoint.

The server is local-only, defaults 127.0.0.1:8000. Vite defaults 127.0.0.1:5173 and proxies `/api` to the backend. Backend can serve the built frontend from `frontend/dist` for a one-port local demo.
