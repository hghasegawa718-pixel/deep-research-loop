"""Offline public-video route tests. No real player, browser, account or executable."""
import io
import json
import subprocess
from unittest.mock import Mock
from urllib.error import HTTPError

import pytest

import research_bilibili_video as bili
import research_public_json as public
import research_youtube_video as yt
import research_youtube_subtitle as legacy

BV = 'BV1xx411c7mD'
VIDEO = dict(bvid=BV, aid=2, cid=123, title='标题', desc='简介', owner={'name': 'UP'}, stat={'view': 42})
VID = 'jNQXAC9IVRw'
TIMED = 'https://www.youtube.com/api/timedtext?v=' + VID + '&sig=hiddenvalue'
VTT = ('WEBVTT\nKind: captions\n\nNOTE header\nignore\n\nabc\n00:00.000 --> 00:01.000\n'
       '<c>甲 &amp; 乙</c>\n\n00:00:01.000 --> 00:00:02.000 align:start\n甲 &amp; 乙\n123\n')


@pytest.fixture
def wire(monkeypatch):
    opener = Mock()
    for module in (bili, public, yt):
        monkeypatch.setattr(module, 'build_opener', lambda *handlers: opener)
    return opener.open


def response(data):
    return io.BytesIO((data if isinstance(data, str) else json.dumps(data)).encode())


def api(data):
    return response(dict(code=0, data=data))


def player(tracks=(), vid=VID, status='OK'):
    data = dict(playabilityStatus={'status': status},
                videoDetails=dict(videoId=vid, title='title', shortDescription='description', author='channel'),
                captions={'playerCaptionsTracklistRenderer': {'captionTracks': tracks}})
    return response('<script>var ytInitialPlayerResponse = ' + json.dumps(data) + ';</script>')


def run(module, tmp_path, *args):
    code = module.main(['--output-dir', str(tmp_path), '--timeout', '7', *args])
    raw = (tmp_path / 'result.json').read_text(encoding='utf-8')
    assert 'hiddenvalue' not in raw
    assert (tmp_path / 'run-summary.json').read_text(encoding='utf-8') == raw
    receipt = json.loads(raw)
    assert (code == 0) == receipt['ok'] == bool(receipt['items'])
    assert receipt['rows_returned'] == len(receipt['items'])
    assert not receipt['complete'] and receipt['access_mode'] == 'anonymous'
    for item in receipt['items']:
        assert {'title', 'text', 'id', 'url', 'kind'} <= item.keys()
    return receipt


def urls(wire):
    for call in wire.call_args_list:
        assert not {'cookie', 'authorization'} & {k.lower() for k, _ in call.args[0].header_items()}
        assert 0 < call.kwargs['timeout'] <= 7
    return [call.args[0].full_url for call in wire.call_args_list]


def test_bili_read_uses_canonical_id(wire, tmp_path):
    wire.return_value = api(VIDEO)
    result = run(bili, tmp_path, '--url', 'https://www.bilibili.com/video/av2?spm=hiddenvalue')
    assert urls(wire) == [bili.API + '/x/web-interface/view?aid=2']
    row, = result['items']
    assert (row['id'], row['text'], row['author'], row['stat']) == (BV, '简介', 'UP', {'view': 42})
    assert result['action'] == 'read' and result['status'] == 'ok'


def test_bili_hot_order_bound_and_dedupe(wire, tmp_path):
    wire.return_value = api({'list': [VIDEO, VIDEO, dict(VIDEO, bvid='BV1GJ411x7h7'), dict(VIDEO, bvid='BV1234567890')]})
    result = run(bili, tmp_path, '--action', 'hot', '--limit', '2')
    assert [r['id'] for r in result['items']] == [BV, 'BV1GJ411x7h7']
    assert urls(wire) == [bili.API + '/x/web-interface/popular?ps=2&pn=1']


def test_bili_subtitle_part_and_sanitized_output(wire, tmp_path):
    track = dict(lan='zh-CN', subtitle_url='//aisubtitle.hdslb.com/abc.json?key=hiddenvalue')
    wire.side_effect = [api(dict(VIDEO, pages=[dict(page=2, cid=455, part='第2集')])),
                        api({'subtitle': {'subtitles': [track]}}), response({'body': [{'content': '一'}, {'content': '二'}]})]
    result = run(bili, tmp_path, '--url', bili.VIDEO + BV + '?p=2', '--action', 'subtitle')
    row, = result['items']
    assert (row['cid'], row['text'], row['language_code']) == (455, '一\n二', 'zh-CN')
    assert urls(wire)[1:] == [bili.API + '/x/player/v2?bvid=' + BV + '&cid=455', 'https:' + track['subtitle_url']]


@pytest.mark.parametrize('code,reason', [(-101, 'LOGIN_REQUIRED'), (-352, 'PLATFORM_BLOCKED'),
                                         (-412, 'PLATFORM_BLOCKED'), (-509, 'RATE_LIMITED'), (-404, 'NOT_FOUND')])
def test_bili_stops_on_api_error(wire, tmp_path, code, reason):
    wire.return_value = response({'code': code, 'message': 'hiddenvalue'})
    assert run(bili, tmp_path, '--url', BV, '--action', 'subtitle')['stop_reason'] == reason
    wire.assert_called_once()


@pytest.mark.parametrize('extra,reason', [({'v_voucher': 'hiddenvalue'}, 'PLATFORM_BLOCKED'),
                                          ({'rights': {'pay': 1}}, 'ACCESS_DENIED'),
                                          ({'need_login_subtitle': True}, 'LOGIN_REQUIRED'),
                                          ({'bvid': 'BV1234567890'}, 'IDENTITY_MISMATCH')])
def test_bili_stops_on_success_envelope_with_boundary(wire, tmp_path, extra, reason):
    wire.return_value = api({**VIDEO, **extra})
    result = run(bili, tmp_path, '--url', BV, '--action', 'subtitle')
    assert not result['items'] and result['stop_reason'] == reason
    wire.assert_called_once()


@pytest.mark.parametrize('module,url', [(bili, 'https://bilibili.com.evil/video/' + BV),
                                        (bili, 'https://user@www.bilibili.com/video/' + BV),
                                        (bili, 'https://www.bilibili.com/video/' + BV + '?p=1&p=2'),
                                        (yt, 'https://youtube.com/playlist?list=123'),
                                        (yt, 'https://youtube.com.evil/watch?v=' + VID),
                                        (yt, 'https://youtu.be/' + VID + '/playlist'),
                                        (yt, 'https://youtube.com/watch?v=' + VID + '&v=' + VID)])
def test_url_rejected_locally(wire, tmp_path, module, url):
    assert run(module, tmp_path, '--url', url)['stop_reason'] == 'BAD_INPUT'
    wire.assert_not_called()


def test_shortlink_cannot_redirect_to_foreign_host(wire, tmp_path):
    wire.side_effect = HTTPError('https://b23.tv/abc', 302, '', {'Location': 'https://example.org/video/' + BV}, None)
    assert run(bili, tmp_path, '--url', 'https://b23.tv/abc?key=hiddenvalue')['stop_reason'] == 'BAD_INPUT'
    assert urls(wire) == ['https://b23.tv/abc']
    assert wire.call_args.args[0].method == 'HEAD'


@pytest.mark.parametrize('module,url', [(bili, BV), (yt, VID)])
@pytest.mark.parametrize('code,reason', [(401, 'LOGIN_REQUIRED'), (403, 'ACCESS_DENIED'),
                                         (429, 'RATE_LIMITED'), (302, 'PLATFORM_BLOCKED')])
def test_boundary_does_not_retry(wire, tmp_path, module, url, code, reason):
    wire.side_effect = HTTPError(url, code, 'hiddenvalue', {}, None)
    assert run(module, tmp_path, '--url', url, '--action', 'subtitle')['stop_reason'] == reason
    wire.assert_called_once()


@pytest.mark.parametrize('url', ['https://youtube.com/watch?v=' + VID + '&list=hiddenvalue',
                                 'https://m.youtube.com/shorts/' + VID, 'https://youtu.be/' + VID])
def test_yt_read_strips_playlist_and_binds_id(wire, tmp_path, url):
    wire.return_value = player()
    row, = run(yt, tmp_path, '--url', url)['items']
    assert row['text'] == 'description' and row['url'] == yt.WATCH + VID and row['id'] == VID
    assert urls(wire) == [yt.WATCH + VID]


@pytest.mark.parametrize('which', [yt, legacy])
def test_yt_track_manual_before_auto_one_request(wire, tmp_path, which):
    wire.side_effect = [player([dict(languageCode='zh', kind='asr', baseUrl=TIMED + '&lang=zh'),
                               dict(languageCode='en', baseUrl=TIMED + '&lang=en')]), response(VTT)]
    options = ['--action', 'subtitle'] if which is yt else []
    row, = run(which, tmp_path, '--video-id', VID, *options)['items']
    assert urls(wire) == [yt.WATCH + VID, TIMED + '&lang=en&fmt=vtt']
    assert not row['automatic'] and row['language_code'] == 'en' and row['text'] == '甲 & 乙\n123'


@pytest.mark.parametrize('flag', ['--cookies-file', '--cookies-from-browser', '--proxy', '--instance'])
def test_old_options_rejected_without_access(wire, tmp_path, flag):
    assert run(legacy, tmp_path, '--url', VID, flag, 'hiddenvalue')['stop_reason'] == 'UNSUPPORTED_ACCESS_MODE'
    wire.assert_not_called()


@pytest.mark.parametrize('module,url', [(yt, VID), (bili, BV)])
def test_foreign_track_is_not_requested(wire, tmp_path, module, url):
    other = 'https://example.org/api/timedtext?v=' + VID
    wire.return_value = (player([dict(languageCode='en', baseUrl=other)]) if module is yt else
                         api(dict(VIDEO, subtitle={'list': [dict(lan='en', subtitle_url=other)]})))
    assert run(module, tmp_path, '--action', 'subtitle', '--url', url)['stop_reason'] == 'INVALID_SUBTITLE_URL'
    wire.assert_called_once()


def test_missing_track_never_returns_description(wire, tmp_path):
    wire.return_value = player()
    result = run(yt, tmp_path, '--action', 'subtitle', '--url', VID)
    assert result['stop_reason'] == 'SUBTITLE_UNAVAILABLE' and not result['items']
    wire.assert_called_once()


def test_yt_blocked_player_never_changes_client(wire, tmp_path):
    wire.return_value = player(status='LOGIN_REQUIRED')
    assert run(yt, tmp_path, '--action', 'subtitle', '--url', VID)['stop_reason'] == 'LOGIN_REQUIRED'
    wire.assert_called_once()


def test_yt_search_isolated_and_flat(monkeypatch, tmp_path, wire):
    row = dict(id=VID, title='one', url='https://example.org/hiddenvalue', description='match')
    lines = [row, row, dict(row, id='abcdefghijk'), dict(row, id='abc12345678')]
    proc = Mock(return_value=subprocess.CompletedProcess([], 0, '\n'.join(map(json.dumps, lines)), ''))
    monkeypatch.setattr(yt.shutil, 'which', lambda name: 'yt-dlp.exe')
    monkeypatch.setattr(yt.subprocess, 'run', proc)
    monkeypatch.setenv('HTTP_PROXY', 'hiddenvalue')
    result = run(yt, tmp_path, '--action', 'search', '--query', 'test', '--limit', '2')
    assert [i['id'] for i in result['items']] == [VID, 'abcdefghijk']
    assert result['items'][0]['url'] == yt.WATCH + VID
    proc.assert_called_once()
    args, = proc.call_args.args
    kwargs = proc.call_args.kwargs
    assert args[-2:] == ['--', 'ytsearch2:test']
    assert {'--ignore-config', '--no-plugin-dirs', '--skip-download', '--no-playlist', '--flat-playlist'} <= set(args)
    assert args[args.index('--extractor-retries') + 1] == args[args.index('--retries') + 1] == '0'
    assert kwargs['env']['YTDLP_NO_PLUGINS'] == '1' and 'HTTP_PROXY' not in kwargs['env']
    assert kwargs['timeout'] == 7 and not any('cookie' in arg for arg in args)
    wire.assert_not_called()


@pytest.mark.parametrize('body,reason', [('<html>captcha</html>', 'PLATFORM_BLOCKED'),
                                        ('', 'SUBTITLE_UNAVAILABLE'), ('WEBVTT\n', 'SUBTITLE_UNAVAILABLE')])
def test_yt_empty_or_blocked_caption_never_tries_second_language(wire, tmp_path, body, reason):
    wire.side_effect = [player([dict(languageCode='en', baseUrl=TIMED),
                                dict(languageCode='fr', baseUrl=TIMED + '&lang=fr')]), response(body)]
    result = run(yt, tmp_path, '--action', 'subtitle', '--url', VID)
    assert not result['items'] and result['stop_reason'] == reason
    assert len(urls(wire)) == 2


def test_search_stops_on_throttle_even_with_stdout(monkeypatch, tmp_path):
    proc = Mock(return_value=subprocess.CompletedProcess([], 1, '{}', 'HTTP Error 429 hiddenvalue'))
    monkeypatch.setattr(yt.shutil, 'which', lambda name: 'yt-dlp.exe')
    monkeypatch.setattr(yt.subprocess, 'run', proc)
    result = run(yt, tmp_path, '--action', 'search', '--query', 'q')
    assert not result['items'] and result['stop_reason'] == 'RATE_LIMITED'
    proc.assert_called_once()
