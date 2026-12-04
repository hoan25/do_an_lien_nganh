import json
from uuid import uuid4


def search(client, session, query='OPI', **options):
    result = client.post('/api/products/search', json={'session_id': session['session_id'], 'query': query, **options})
    assert result.status_code == 200, result.text
    return result.json()


def test_catalog_preserves_original_names_and_mapping(client, bundle):
    original = json.loads((bundle / 'data/beauty_items_metadata.json').read_text(encoding='utf-8'))
    products = client.get('/api/products', params={'dataset': 'beauty', 'ids': '1,2,3,4,5'}).json()['items']
    for product in products:
        source = original[str(product['item_id'])]
        assert product['title'] == source['title']
        assert product['asin'] == source['asin']
        assert product['price'] == source['price']
    missing = [k for k, value in original.items() if value['price'] is None][:3]
    products = client.get('/api/products', params={'dataset': 'beauty', 'ids': ','.join(missing)}).json()['items']
    assert all(p['price'] is None for p in products)
    assert client.get('/api/products', params={'dataset': 'beauty', 'ids': '0,12102'}).status_code == 422
    assert client.get('/api/products', params={'dataset': 'beauty', 'ids': 'bad'}).status_code == 422


def test_search_pagination_history_and_isolation(client, make_session):
    session = make_session()
    other = make_session()
    first = search(client, session, 'opi', limit=3)
    second = search(client, session, 'opi', limit=3, cursor=first['next_cursor'])
    assert first['total'] > 3
    assert not set(p['item_id'] for p in first['items']) & set(p['item_id'] for p in second['items'])
    exact = search(client, session, 'B004756YJA')
    assert [p['item_id'] for p in exact['items']] == [1]
    assert search(client, session, 'no-such-product-123456789')['total'] == 0
    history_url = f"/api/sessions/{session['session_id']}/search-history"
    assert len(client.get(history_url).json()['items']) == 3
    refreshed = search(client, session, 'opi', record_history=False)
    assert refreshed['items']
    assert len(client.get(history_url).json()['items']) == 3
    assert client.get(f"/api/sessions/{other['session_id']}/search-history").json()['items'] == []
    assert client.delete(history_url).json()['items'] == []
    assert client.get(history_url).json()['items'] == []
    assert client.get(f"/api/sessions/{session['session_id']}").json()['history_ids'] == session['history_ids']


def test_search_click_is_validated_idempotent_and_changes_inference(client, make_session, compare):
    session = make_session(user_id=None)
    result = search(client, session, 'B004756YJA')
    payload = dict(event_id=str(uuid4()), session_id=session['session_id'], request_id=result['request_id'],
                   item_id=1, method='search', type='click')
    assert client.post('/api/events', json={**payload, 'item_id': 12}).status_code == 422
    assert client.post('/api/events', json={**payload, 'method': 'srs'}).status_code == 422
    other = make_session()
    assert client.post('/api/events', json={**payload, 'session_id': other['session_id']}).status_code == 404
    clicked = client.post('/api/events', json=payload).json()
    assert clicked['session']['history_ids'] == [1]
    assert client.post('/api/events', json=payload).json()['duplicate'] is True
    assert client.post('/api/events', json={**payload, 'event_id': str(uuid4())}).status_code == 409
    recommended = compare(clicked['session'])
    assert recommended['mode'] == 'personalized'
    assert 1 not in [p['item_id'] for p in recommended['srs_items']]
    assert client.post('/api/events', json={**payload, 'event_id': str(uuid4()), 'request_id': recommended['request_id']}).status_code == 422


def test_sports_metadata_and_search_validation(client, make_session, bundle):
    sports = make_session('sports')
    result = search(client, sports, '2094869245')
    assert [p['item_id'] for p in result['items']] == [156]
    item = client.get('/api/products', params={'dataset': 'sports', 'ids': '1'}).json()['items'][0]
    assert item['asin'] == '1881509818' and item['metadata_available']
    original = json.loads((bundle / 'data/sports_items_metadata.json').read_text(encoding='utf-8'))
    assert item['title'] == original['1']['title']
    missing = next(k for k, v in original.items() if v['title'] == f'Item #{k}')
    fallback = client.get('/api/products', params={'dataset': 'sports', 'ids': missing}).json()['items'][0]
    assert fallback['title'] == f'Item #{missing}'
    session = make_session()
    for options in ({'query': 'x' * 201}, {'cursor': -1}, {'limit': 51}):
        assert client.post('/api/products/search', json={'session_id': session['session_id'], **options}).status_code == 422
    assert client.get('/api/sessions/nonexistent/search-history').status_code == 404
