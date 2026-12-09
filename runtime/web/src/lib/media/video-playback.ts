/** 视频只有在地址、字幕和使用授权都由调用方给出时才播放。 */

export function videoPlaybackGate(input: { src?: string; captions?: string; rights?: string }): string | null {
    if (!String(input.src ?? '').trim()) return '没有视频地址，不播放。';
    if (!String(input.captions ?? '').trim()) return '没有字幕，不播放。';
    if (!String(input.rights ?? '').trim()) return '没有使用授权说明，不播放。';
    return null;
}
