/**
 * 话筒状态：浏览器不支持语音识别时仍显示话筒，改走录音上传。
 * 识别失败或没有权限时在话筒旁显示一行字。
 */
export const MIC_UNSUPPORTED = '当前浏览器不支持语音识别，将改为录音后转写';

export function micFailureMessage(code: string): string | null {
  switch (code) {
    case 'aborted':
    case 'no-speech':
      return null;
    case 'not-allowed':
    case 'service-not-allowed':
      return '需要麦克风权限才能把您说的话填进输入框';
    case 'audio-capture':
      return '没有检测到麦克风，请改用键盘输入';
    case 'network':
      return '语音识别连不上，将改为录音后转写';
    case 'language-not-supported':
      return '这个浏览器不能识别中文语音，将改为录音后转写';
    default:
      return '没听清，请再试一次或改用键盘输入';
  }
}

/** 不支持时仍显示话筒，便于改走录音上传。 */
export function micView(error: string | null): { hidden: boolean; visibleHint: string | null } {
  return { hidden: false, visibleHint: error };
}
