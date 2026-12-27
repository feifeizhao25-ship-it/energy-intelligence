import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:mobile_voice/mobile_voice.dart';

// Test note: dictation appends beside existing composer text, and the speaker
// toggles play then stop for one bubble. No device recognizer is required.

class _Dictation implements VoiceDictation {
  @override
  bool isListening = false;
  String? localeId;

  @override
  Future<bool> start({
    required String localeId,
    required void Function(String text) onText,
    void Function()? onDone,
    void Function(String code)? onError,
  }) async {
    this.localeId = localeId;
    isListening = true;
    onText('光伏');
    return true;
  }

  @override
  Future<void> stop() async {
    isListening = false;
  }
}

class _UnavailableDictation implements VoiceDictation {
  @override
  bool isListening = false;

  @override
  Future<bool> start({
    required String localeId,
    required void Function(String text) onText,
    void Function()? onDone,
    void Function(String code)? onError,
  }) async {
    onError?.call('unavailable');
    return false;
  }

  @override
  Future<void> stop() async {}
}

class _Recorder implements VoiceRecorder {
  var started = false;
  @override
  Future<bool> hasPermission() async => true;

  @override
  Future<bool> start() async {
    started = true;
    return true;
  }

  @override
  Future<List<int>?> stop() async {
    started = false;
    return [1, 2, 3, 4];
  }
}

class _Speaker extends VoiceSpeaker {
  final events = <String>[];

  @override
  bool isSpeaking = false;

  @override
  String? activeId;

  @override
  Future<void> speak(String id, String text, {required String language}) async {
    events.add('speak:$language:$text');
    isSpeaking = true;
    activeId = id;
    notifyListeners();
  }

  @override
  Future<void> stop() async {
    events.add('stop');
    isSpeaking = false;
    activeId = null;
    notifyListeners();
  }
}

void main() {
  test('composeDictation replaces the live hypothesis and keeps typed text', () {
    expect(composeDictation('', '光伏'), '光伏');
    expect(composeDictation('已有问题', '光伏'), '已有问题 光伏');
    expect(composeDictation('已有问题', '   '), '已有问题');
  });

  testWidgets('mic writes into the field and the speaker toggles', (t) async {
    final controller = TextEditingController(text: '已有');
    addTearDown(controller.dispose);
    final voice = VoiceIo(dictation: _Dictation(), speaker: _Speaker());
    await t.pumpWidget(MaterialApp(
      home: Scaffold(
        body: Column(children: [
          VoiceMicButton(
            controller: controller,
            locale: VoiceLocale.chinese,
            voice: voice,
            startLabel: '语音输入',
            stopLabel: '停止语音',
            deniedMessage: '需要麦克风权限',
            unavailableMessage: '无法使用语音输入',
          ),
          SpeakAloudButton(
            utteranceId: 'a1',
            text: '内部收益率约 8.5%。',
            locale: VoiceLocale.chinese,
            voice: voice,
            playLabel: '朗读',
            stopLabel: '停止朗读',
          ),
        ]),
      ),
    ));

    expect(find.byIcon(Icons.mic_rounded), findsOneWidget);
    await t.tap(find.byTooltip('语音输入'));
    await t.pump();
    expect(controller.text, '已有 光伏');
    expect(find.byIcon(Icons.stop_rounded), findsOneWidget);

    await t.tap(find.byTooltip('朗读'));
    await t.pump();
    final speaker = voice.speaker as _Speaker;
    expect(speaker.events.last, 'speak:zh-CN:内部收益率约 8.5%。');
    expect(find.byTooltip('停止朗读'), findsOneWidget);
    expect(
      find.descendant(of: find.byTooltip('停止朗读'), matching: find.byIcon(Icons.stop_rounded)),
      findsOneWidget,
    );

    await t.tap(find.byTooltip('停止朗读'));
    await t.pump();
    expect(speaker.events.last, 'stop');
    expect(find.byTooltip('朗读'), findsOneWidget);
  });

  testWidgets('recognizer unavailable falls back to recording and server transcript', (t) async {
    final controller = TextEditingController();
    addTearDown(controller.dispose);
    final recorder = _Recorder();
    await t.pumpWidget(MaterialApp(
      home: Scaffold(
        body: VoiceMicButton(
          controller: controller,
          locale: VoiceLocale.chinese,
          voice: VoiceIo(dictation: _UnavailableDictation(), speaker: _Speaker()),
          recorder: recorder,
          transcribe: (bytes) async {
            expect(bytes, [1, 2, 3, 4]);
            return '江苏电价';
          },
          startLabel: '语音输入',
          stopLabel: '停止语音',
          deniedMessage: '需要麦克风权限',
          unavailableMessage: '无法使用语音输入',
        ),
      ),
    ));

    await t.tap(find.byTooltip('语音输入'));
    await t.pump();
    expect(recorder.started, isTrue);
    expect(find.byTooltip('停止语音'), findsOneWidget);

    await t.tap(find.byTooltip('停止语音'));
    await t.pumpAndSettle();
    expect(controller.text, '江苏电价');
  });

  test('speakableText strips markdown before readout', () {
    expect(speakableText('### 结论\n**8.5%** 见 [依据](https://example.com)'), '结论 8.5% 见 依据');
  });

  testWidgets('native start that never returns falls back to recording', (t) async {
    final controller = TextEditingController();
    addTearDown(controller.dispose);
    final recorder = _Recorder();
    await t.pumpWidget(MaterialApp(
      home: Scaffold(
        body: VoiceMicButton(
          controller: controller,
          locale: VoiceLocale.chinese,
          voice: VoiceIo(dictation: _HangingDictation(), speaker: _Speaker()),
          recorder: recorder,
          transcribe: (bytes) async => '储能电站',
          startLabel: '语音输入',
          stopLabel: '停止语音',
          deniedMessage: '需要麦克风权限',
          unavailableMessage: '无法使用语音输入',
        ),
      ),
    ));
    await t.tap(find.byTooltip('语音输入'));
    await t.pump(const Duration(milliseconds: 2900));
    expect(recorder.started, isTrue);
    await t.tap(find.byTooltip('停止语音'));
    await t.pumpAndSettle();
    await t.pump(const Duration(seconds: 8));
  });
}

class _HangingDictation implements VoiceDictation {
  @override
  bool isListening = false;

  @override
  Future<bool> start({
    required String localeId,
    required void Function(String text) onText,
    void Function()? onDone,
    void Function(String code)? onError,
  }) {
    return Future<bool>.delayed(const Duration(seconds: 8), () => true);
  }

  @override
  Future<void> stop() async {}
}
