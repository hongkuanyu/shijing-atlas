from modules.textbook_crawler import parse_tang_json_links, to_raw_url


def test_parse_tang_json_links() -> None:
    html = '''
    <a href="/chinese-poetry/chinese-poetry/blob/master/%E5%85%A8%E5%94%90%E8%AF%97/poet.tang.1000.json">poet.tang.1000.json</a>
    <a href="/chinese-poetry/chinese-poetry/blob/master/%E5%85%A8%E5%94%90%E8%AF%97/poet.tang.0.json">poet.tang.0.json</a>
    <a href="/chinese-poetry/chinese-poetry/blob/master/%E5%85%A8%E5%94%90%E8%AF%97/poet.song.0.json">poet.song.0.json</a>
    '''
    links = parse_tang_json_links(html)
    assert len(links) == 2
    assert links[0].endswith('poet.tang.0.json')
    assert links[1].endswith('poet.tang.1000.json')


def test_parse_embedded_tang_filenames() -> None:
    html = 'payload={"name":"poet.tang.1000.json"},{"name":"poet.tang.0.json"},{"name":"poet.song.0.json"}'
    links = parse_tang_json_links(html)
    assert len(links) == 2
    assert links[0].endswith('poet.tang.0.json')
    assert links[1].endswith('poet.tang.1000.json')


def test_to_raw_url() -> None:
    blob = 'https://github.com/chinese-poetry/chinese-poetry/blob/master/%E5%85%A8%E5%94%90%E8%AF%97/poet.tang.0.json'
    raw = to_raw_url(blob)
    assert raw.startswith('https://raw.githubusercontent.com/chinese-poetry/chinese-poetry/master/')
    assert raw.endswith('poet.tang.0.json')
