import 'dart:async';

import 'package:flutter/material.dart';

import 'platform_voice.dart';
import 'voice_engines.dart';
import 'voice_locale.dart';

/// Turns a recorded clip into text. The app supplies the backend call.
typedef VoiceTranscribe = Future<String> Function(List<int> bytes);

/// Microphone for a phone chat composer.
///
/// Sits in the thumb row beside the text field. Tap starts dictation; tap
/// again stops. Partial text replaces the in-progress phrase.
///
/// When the OS recognizer is missing (common on phones without Google
/// services), tap starts a native recording and [transcribe] sends it to
/// the server.
class VoiceMicButton extends StatefulWidget {
  const VoiceMicButton({
    super.key,
    required this.controller,
    required this.locale,
    required this.startLabel,
    required this.stopLabel,
    required this.deniedMessage,
    required this.unavailableMessage,
    this.enabled = true,
    this.voice,
    this.recorder,
    this.transcribe,
    this.retryLabel = '重试',
    this.recordingHint = '正在录音，再点一次结束并转成文字。',
    this.transcribingHint = '正在转写语音…',
    this.fallbackFailedMessage = '语音转写失败。请重试，或改用键盘输入。',
    this.maxRecord = const Duration(seconds: 30),
  });

  final TextEditingController controller;
  final VoiceLocale locale;
  final String startLabel;
  final String stopLabel;
  final String deniedMessage;
  final String unavailableMessage;
  final bool enabled;
  final VoiceIo? voice;
  final VoiceRecorder? recorder;
  final VoiceTranscribe? transcribe;
  final String retryLabel;
  final String recordingHint;
  final String transcribingHint;
  final String fallbackFailedMessage;
  final Duration maxRecord;

  @override
  State<VoiceMicButton> createState() => _VoiceMicButtonState();
}

class _VoiceMicButtonState extends State<VoiceMicButton> {
  var _listening = false;
  var _recording = false;
  var _busy = false;
  var _started = false;
  var _heard = false;
  var _base = '';
  VoiceIo? _io;
  Timer? _recordLimit;

  VoiceIo get _voice {
    if (widget.voice != null) return widget.voice!;
    linkPlatformVoice();
    return _io ??= VoiceIo.platform;
  }

  VoiceRecorder? get _recorder {
    if (widget.recorder != null) return widget.recorder;
    if (widget.transcribe == null) return null;
    return PlatformVoiceRecorder();
  }

  @override
  void dispose() {
    _recordLimit?.cancel();
    if (_started) {
      _voice.dictation.stop();
    }
    super.dispose();
  }

  void _show(String message, {VoidCallback? retry}) {
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(
        content: Text(message),
        action: retry == null
            ? null
            : SnackBarAction(label: widget.retryLabel, onPressed: retry),
      ),
    );
  }

  Future<void> _toggle() async {
    if (!widget.enabled || _busy) return;
    if (_recording) {
      await _finishRecording();
      return;
    }
    final voice = _voice;
    if (_listening) {
      await voice.dictation.stop();
      if (mounted) setState(() => _listening = false);
      return;
    }
    await voice.speaker.stop();
    _base = widget.controller.text;
    _started = true;
    _heard = false;
    setState(() => _listening = true);
    var failedCode = 'unavailable';
    var ok = false;
    try {
      ok = await voice.dictation
          .start(
            localeId: widget.locale.recognitionId,
            onText: (words) {
              if (!mounted) return;
              _heard = true;
              final next = composeDictation(_base, words);
              widget.controller.value = TextEditingValue(
                text: next,
                selection: TextSelection.collapsed(offset: next.length),
              );
            },
            onDone: () {
              if (mounted) setState(() => _listening = false);
            },
            onError: (code) {
              failedCode = code;
              if (!mounted) return;
              setState(() => _listening = false);
              if (code != 'denied' && !_heard) {
                _startFallback();
              }
            },
          )
          .timeout(const Duration(milliseconds: 2800), onTimeout: () async {
            await voice.dictation.stop();
            return false;
          });
    } catch (_) {
      ok = false;
    }
    if (ok) return;
    if (mounted) setState(() => _listening = false);
    if (failedCode == 'denied') {
      if (mounted) _show(widget.deniedMessage, retry: _toggle);
      return;
    }
    final startedFallback = await _startFallback();
    if (startedFallback) return;
    if (mounted) _show(widget.unavailableMessage, retry: _toggle);
  }

  Future<bool> _startFallback() async {
    final recorder = _recorder;
    final transcribe = widget.transcribe;
    if (recorder == null || transcribe == null) return false;
    final allowed = await recorder.hasPermission();
    if (!allowed) {
      if (mounted) _show(widget.deniedMessage, retry: _toggle);
      return true;
    }
    final started = await recorder.start();
    if (!started) return false;
    if (!mounted) return true;
    setState(() => _recording = true);
    _show(widget.recordingHint);
    _recordLimit?.cancel();
    _recordLimit = Timer(widget.maxRecord, () {
      if (mounted && _recording) _finishRecording();
    });
    return true;
  }

  Future<void> _finishRecording() async {
    final recorder = _recorder;
    final transcribe = widget.transcribe;
    if (recorder == null || transcribe == null) {
      setState(() => _recording = false);
      return;
    }
    _recordLimit?.cancel();
    setState(() {
      _recording = false;
      _busy = true;
    });
    _show(widget.transcribingHint);
    try {
      final bytes = await recorder.stop();
      if (bytes == null || bytes.isEmpty) {
        if (mounted) _show(widget.fallbackFailedMessage, retry: _toggle);
        return;
      }
      final text = (await transcribe(bytes)).trim();
      if (!mounted) return;
      if (text.isEmpty) {
        _show(widget.fallbackFailedMessage, retry: _toggle);
        return;
      }
      final next = composeDictation(_base, text);
      widget.controller.value = TextEditingValue(
        text: next,
        selection: TextSelection.collapsed(offset: next.length),
      );
    } catch (error) {
      final detail = error.toString().replaceFirst('Bad state: ', '').trim();
      final message = RegExp(r'[\u4e00-\u9fff]').hasMatch(detail) ? detail : widget.fallbackFailedMessage;
      if (mounted) _show(message, retry: _toggle);
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final active = _listening || _recording;
    final label = active ? widget.stopLabel : widget.startLabel;
    return IconButton(
      tooltip: label,
      onPressed: widget.enabled && !_busy ? _toggle : null,
      icon: Icon(
        active ? Icons.stop_rounded : Icons.mic_rounded,
        color: active ? Theme.of(context).colorScheme.error : null,
      ),
    );
  }
}

/// Small speaker on a chat answer. Tap speaks the bubble; tap again stops.
class SpeakAloudButton extends StatefulWidget {
  const SpeakAloudButton({
    super.key,
    required this.utteranceId,
    required this.text,
    required this.locale,
    required this.playLabel,
    required this.stopLabel,
    this.voice,
    this.cloudSpeak,
  });

  final String utteranceId;
  final String text;
  final VoiceLocale locale;
  final String playLabel;
  final String stopLabel;
  final VoiceIo? voice;
  final VoiceCloudSpeak? cloudSpeak;

  @override
  State<SpeakAloudButton> createState() => _SpeakAloudButtonState();
}

class _SpeakAloudButtonState extends State<SpeakAloudButton> {
  VoiceIo? _io;
  var _bound = false;

  @override
  void initState() {
    super.initState();
    if (widget.voice != null) {
      widget.voice!.speaker.addListener(_onSpeaker);
      _bound = true;
    }
  }

  @override
  void dispose() {
    if (_bound) widget.voice?.speaker.removeListener(_onSpeaker);
    super.dispose();
  }

  void _onSpeaker() {
    if (mounted) setState(() {});
  }

  VoiceSpeaker? get _boundSpeaker => widget.voice?.speaker ?? _io?.speaker;

  bool get _playing {
    final speaker = _boundSpeaker;
    if (speaker == null) return false;
    return speaker.isSpeaking && speaker.activeId == widget.utteranceId;
  }

  Future<void> _toggle() async {
    final text = speakableText(widget.text);
    if (text.isEmpty) return;
    if (widget.voice == null) linkPlatformVoice();
    final voice = widget.voice ?? (_io ??= VoiceIo.platform);
    if (!_bound) {
      voice.speaker.addListener(_onSpeaker);
      _bound = true;
    }
    if (voice.speaker.isSpeaking && voice.speaker.activeId == widget.utteranceId) {
      await voice.speaker.stop();
      return;
    }
    await voice.dictation.stop();
    final speaker = voice.speaker;
    if (speaker is PlatformVoiceSpeaker) {
      speaker.cloudSpeak = widget.cloudSpeak;
    }
    await speaker.speak(widget.utteranceId, text, language: widget.locale.ttsLanguage);
  }

  @override
  Widget build(BuildContext context) {
    final playing = _playing;
    final label = playing ? widget.stopLabel : widget.playLabel;
    return IconButton(
      tooltip: label,
      visualDensity: VisualDensity.compact,
      onPressed: widget.text.trim().isEmpty ? null : _toggle,
      icon: playing
          ? const _PlayingSpeakerIcon()
          : const Icon(Icons.volume_up_rounded, size: 20),
    );
  }
}

class _PlayingSpeakerIcon extends StatefulWidget {
  const _PlayingSpeakerIcon();

  @override
  State<_PlayingSpeakerIcon> createState() => _PlayingSpeakerIconState();
}

class _PlayingSpeakerIconState extends State<_PlayingSpeakerIcon> with SingleTickerProviderStateMixin {
  late final AnimationController _pulse = AnimationController(vsync: this, duration: const Duration(milliseconds: 700))..repeat(reverse: true);

  @override
  void dispose() {
    _pulse.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return FadeTransition(
      opacity: Tween<double>(begin: 0.35, end: 1).animate(_pulse),
      child: const Icon(Icons.volume_up_rounded, size: 20),
    );
  }
}
