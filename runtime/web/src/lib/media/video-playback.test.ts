import assert from 'node:assert/strict';
import { videoPlaybackGate } from './video-playback.ts';

assert.equal(videoPlaybackGate({ src: '', captions: 'a.vtt', rights: '已获授权' }), '没有视频地址，不播放。');
assert.equal(videoPlaybackGate({ src: 'https://example.com/a.mp4', rights: '已获授权' }), '没有字幕，不播放。');
assert.equal(videoPlaybackGate({ src: 'https://example.com/a.mp4', captions: 'a.vtt' }), '没有使用授权说明，不播放。');
assert.equal(videoPlaybackGate({
    src: 'https://example.com/a.mp4',
    captions: 'https://example.com/a.vtt',
    rights: '权利人许可播放',
}), null);

for (const message of ['没有视频地址，不播放。', '没有字幕，不播放。', '没有使用授权说明，不播放。']) {
    assert.equal(/\d/.test(message), false);
}

console.log('video-playback ok');
