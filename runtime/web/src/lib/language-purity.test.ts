import { execFileSync } from 'child_process';
import path from 'path';

describe('国内版语言纯净度', () => {
  it('中文页面可见文案不含非白名单英文', () => {
    const root = path.resolve(__dirname, '../..');
    const out = execFileSync('node', ['scripts/check-language-purity.mjs'], { cwd: root, encoding: 'utf8' });
    expect(out).toContain('检查通过');
  });

  it('国内安卓和 iOS 界面字符串扫描通过', () => {
    const repo = path.resolve(__dirname, '../../../..');
    const out = execFileSync('python3', ['scripts/verify_zh_ui_dart.py', '--app', 'android-cn', '--app', 'ios-cn'], {
      cwd: repo,
      encoding: 'utf8',
    });
    expect(out).toContain('通过');
  });
});
