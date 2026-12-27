import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:energy_app/screens/ai_assistant/ai_assistant_screen.dart';
import 'package:energy_app/services/api_service.dart';

final _cjk = RegExp(r'[\u3400-\u9fff]');

// Domestic editions are Chinese only, international editions English only.
bool _isDomestic() => true;

Map<String, dynamic> _answer() => {
      'message': '一句话结论：内部收益率约 8.5%。',
      'structured': {
        'style': 'plain',
        'headline': '内部收益率约 8.5%。',
        'key_numbers': [
          {'value': '8.5%', 'label': '内部收益率'},
        ],
        'basis': [
          {'ref': 'S1', 'title': 'NREL ATB', 'publisher': 'NREL', 'published_at': '2025', 'url': 'https://atb.nrel.gov'},
        ],
        'risks': ['电价假设可能变化。'],
        'glossary': [
          {'term': 'IRR', 'plain': '内部收益率：让项目净现值刚好为零的年化折现率。'},
        ],
        'limitations': [],
      },
    };

Widget _host(AiChatFn chat) => MaterialApp(home: AiAssistantScreen(chat: chat));

void main() {
  test('cleanAnswerText strips markdown symbols', () {
    expect(cleanAnswerText('### 1. Heading\n**bold** and `code`\n- item'), '1. Heading\nbold and code\n• item');
    expect(cleanAnswerText('a\n\n\n\nb'), 'a\n\nb');
  });

  testWidgets('empty state offers prompts that are sent', (t) async {
    String? asked;
    await t.pumpWidget(_host((m, s) async {
      asked = m;
      return _answer();
    }));
    await t.tap(find.text('内部收益率是什么意思'));
    await t.pumpAndSettle();
    expect(asked, '内部收益率是什么意思');
    expect(find.byKey(const Key('answerCard')), findsOneWidget);
  });

  testWidgets('answer shows conclusion first, key figures, cited basis, risks and a term explanation', (t) async {
    final gate = Completer<Map<String, dynamic>>();
    await t.pumpWidget(_host((m, s) => gate.future));
    await t.enterText(find.byKey(const Key('aiInput')), 'q');
    await t.tap(find.byKey(const Key('aiSend')));
    await t.pump();
    expect(find.byKey(const Key('aiThinking')), findsOneWidget);
    expect(t.widget<IconButton>(find.byKey(const Key('aiSend'))).onPressed, isNull); // no double send while waiting
    gate.complete(_answer());
    await t.pumpAndSettle();
    expect(find.text('内部收益率约 8.5%。'), findsOneWidget);
    expect(find.text('8.5%'), findsOneWidget);
    expect(find.text('[S1] NREL ATB'), findsOneWidget);
    expect(find.byKey(const Key('risksCard')), findsOneWidget);
    // the headline sits above the key figures
    expect(t.getTopLeft(find.byKey(const Key('answerHeadline'))).dy, lessThan(t.getTopLeft(find.byKey(const Key('keyNumber'))).dy));
    await t.tap(find.byKey(const Key('term_IRR')));
    await t.pumpAndSettle();
    expect(find.text('内部收益率：让项目净现值刚好为零的年化折现率。'), findsOneWidget);
  });

  testWidgets('long key-number labels stay complete and wrap instead of being clipped', (t) async {
    const label = '该 20 兆瓦光伏项目在当前电价假设下的内部收益率';
    await t.pumpWidget(_host((m, s) async => {
          'message': '一句话结论：内部收益率约 8.5%。',
          'structured': {
            'headline': '内部收益率约 8.5%。',
            'key_numbers': [
              {'value': '8.5%', 'label': label},
            ],
            'basis': [],
            'risks': ['电价假设变化会影响测算结果。'],
            'glossary': [],
            'limitations': [],
          },
        }));
    await t.enterText(find.byKey(const Key('aiInput')), '完整标签');
    await t.tap(find.byKey(const Key('aiSend')));
    await t.pumpAndSettle();
    expect(find.text(label), findsOneWidget);
    expect(find.text('内部收益率'), findsNothing);
  });

  testWidgets('several key figures keep distinct Wrap keys and the speaker stays on the answer', (t) async {
    // One shared Key('keyNumber') used to throw "Duplicate keys found" inside the
    // answer Material as soon as structured.key_numbers had two entries. The card
    // never finished building, so the read-aloud control was missing after send.
    // A single basis item does not avoid that: the colliding key is the figure chip.
    await t.pumpWidget(_host((m, s) async => {
          'message': '一句话结论：内部收益率约 8.5%，回收期约 7 年。',
          'structured': {
            'style': 'plain',
            'headline': '内部收益率约 8.5%，回收期约 7 年。',
            'key_numbers': [
              {'value': '8.5%', 'label': '内部收益率'},
              {'value': '7年', 'label': '回收期'},
            ],
            'basis': [
              {'ref': 'S1', 'title': '资料甲', 'publisher': '机构甲', 'published_at': '2025', 'url': ''},
            ],
            'risks': ['电价假设可能变化。'],
            'glossary': [],
            'limitations': [],
          },
        }));
    await t.enterText(find.byKey(const Key('aiInput')), '两个关键数字');
    await t.tap(find.byKey(const Key('aiSend')));
    await t.pumpAndSettle();

    expect(find.text('8.5%'), findsOneWidget);
    expect(find.text('7年'), findsOneWidget);
    expect(find.text('[S1] 资料甲'), findsOneWidget);
    expect(find.byKey(const Key('voiceSpeak')), findsOneWidget);
    expect(find.byTooltip('朗读'), findsOneWidget);
    expect(find.byIcon(Icons.volume_up_rounded), findsOneWidget);

    final figureWrap = t.widget<Wrap>(find.byKey(const Key('keyNumber')));
    final keys = [for (final child in figureWrap.children) child.key];
    expect(keys, hasLength(2));
    expect(keys.toSet(), hasLength(keys.length));
    expect(keys, isNot(contains(const Key('keyNumber'))));
  });

  testWidgets('several cited sources keep distinct keys on the answer column', (t) async {
    await t.pumpWidget(_host((m, s) async => {
          'message': '两条依据。',
          'structured': {
            'headline': '两条依据。',
            'key_numbers': [
              {'value': '8.5%', 'label': '内部收益率'},
            ],
            'basis': [
              {'ref': 'S1', 'title': '资料甲', 'publisher': '机构甲', 'published_at': '2025', 'url': ''},
              {'ref': 'S2', 'title': '资料乙', 'publisher': '机构乙', 'published_at': '2024', 'url': ''},
            ],
            'risks': [],
            'glossary': [],
            'limitations': [],
          },
        }));
    await t.enterText(find.byKey(const Key('aiInput')), '两条依据');
    await t.tap(find.byKey(const Key('aiSend')));
    await t.pumpAndSettle();

    expect(find.text('[S1] 资料甲'), findsOneWidget);
    expect(find.text('[S2] 资料乙'), findsOneWidget);
    expect(find.byKey(const Key('voiceSpeak')), findsOneWidget);
    final basisKeys = t
        .widgetList<Padding>(find.byWidgetPredicate((w) => w.key is Key && w.key.toString().contains('basisItem')))
        .map((w) => w.key)
        .toList();
    expect(basisKeys, hasLength(2));
    expect(basisKeys.toSet(), hasLength(basisKeys.length));
  });

  testWidgets('an answer without sources says so instead of implying support', (t) async {
    await t.pumpWidget(_host((m, s) async => {
          'message': 'x answer',
          'structured': {'headline': 'x', 'key_numbers': [], 'basis': [], 'risks': [], 'glossary': [], 'limitations': []},
        }));
    await t.enterText(find.byKey(const Key('aiInput')), 'q');
    await t.tap(find.byKey(const Key('aiSend')));
    await t.pumpAndSettle();
    expect(find.byKey(const Key('noBasis')), findsOneWidget);
    expect(find.byKey(const Key('basisItem')), findsNothing);
  });

  testWidgets('the style switch changes what is sent', (t) async {
    final styles = <String>[];
    await t.pumpWidget(_host((m, s) async {
      styles.add(s);
      return _answer();
    }));
    await t.enterText(find.byKey(const Key('aiInput')), 'one');
    await t.tap(find.byKey(const Key('aiSend')));
    await t.pumpAndSettle();
    await t.tap(find.text('专业'));
    await t.pumpAndSettle();
    await t.enterText(find.byKey(const Key('aiInput')), 'two');
    await t.tap(find.byKey(const Key('aiSend')));
    await t.pumpAndSettle();
    expect(styles, ['plain', 'pro']);
  });

  testWidgets('a failure keeps the question and offers a retry that works', (t) async {
    var calls = 0;
    await t.pumpWidget(_host((m, s) async {
      calls++;
      if (calls == 1) throw ApiException(503, 'down');
      return _answer();
    }));
    await t.enterText(find.byKey(const Key('aiInput')), 'my question');
    await t.tap(find.byKey(const Key('aiSend')));
    await t.pumpAndSettle();
    expect(find.byKey(const Key('aiError')), findsOneWidget);
    expect(find.text('网络或服务暂时不可用，你的问题已保留，可以重试。'), findsOneWidget);
    await t.tap(find.byKey(const Key('aiRetry')));
    await t.pumpAndSettle();
    expect(calls, 2);
    expect(find.byKey(const Key('answerCard')), findsOneWidget);
  });

  testWidgets('quota exhausted points to the plan & usage page rather than retrying', (t) async {
    await t.pumpWidget(_host((m, s) async => throw ApiException(429, 'quota')));
    await t.enterText(find.byKey(const Key('aiInput')), 'q');
    await t.tap(find.byKey(const Key('aiSend')));
    await t.pumpAndSettle();
    expect(find.text('今日 AI 提问次数已用完。可明天再试，或在“会员权益与用量”里查看额度。'), findsOneWidget);
    expect(find.byKey(const Key('aiRetry')), findsNothing);
    expect(find.byKey(const Key('aiOpenPlan')), findsOneWidget);
  });

  testWidgets('a reply without structure still shows clean text', (t) async {
    await t.pumpWidget(_host((m, s) async => {'message': '### 1. Title\n**bold** text'}));
    await t.enterText(find.byKey(const Key('aiInput')), 'q');
    await t.tap(find.byKey(const Key('aiSend')));
    await t.pumpAndSettle();
    expect(find.textContaining('###'), findsNothing);
    expect(find.textContaining('**'), findsNothing);
    expect(find.textContaining('bold text'), findsOneWidget);
  });

  testWidgets('input and send button are labelled for screen readers', (t) async {
    final h = t.ensureSemantics();
    await t.pumpWidget(_host((m, s) async => _answer()));
    expect(find.byTooltip('发送'), findsOneWidget); // the tooltip is what a screen reader announces
    expect(find.bySemanticsLabel('回答风格'), findsWidgets);
    h.dispose();
  });

  testWidgets('screen text follows the edition language', (t) async {
    await t.pumpWidget(_host((m, s) async => _answer()));
    final texts = t.widgetList<Text>(find.byType(Text)).map((w) => w.data ?? '').where((s) => RegExp(r'[A-Za-z\u3400-\u9fff]').hasMatch(s)).toList();
    final expectCjk = _isDomestic();
    if (expectCjk) {
      expect(texts.where((s) => !_cjk.hasMatch(s)), isEmpty);
    } else {
      expect(texts.where(_cjk.hasMatch), isEmpty);
    }
  });
}
